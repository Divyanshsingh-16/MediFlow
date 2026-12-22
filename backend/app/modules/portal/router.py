import uuid
from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.storage import resolve_storage_key, sign_download_token, verify_download_token
from app.core.config import settings
from app.core.deps import AuthContext, client_meta, get_auth_context, require_access, require_permission
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.appointments.service import appointment_out
from app.modules.billing.service import invoice_out
from app.modules.doctors.models import Doctor
from app.modules.laboratory.models import LabOrder, LabOrderItem, LabResult, LabTest
from app.modules.organizations.models import Branch
from app.modules.patients.models import Patient, PatientDocument
from app.modules.portal.models import PatientCorrectionRequest, PatientPortalAccount
from app.modules.portal.schemas import (
    CorrectionRequestCreate,
    CorrectionRequestOut,
    CorrectionReview,
    PortalAppointmentOut,
    PortalAppointmentRequest,
    PortalInvite,
    PortalInviteResult,
    PortalLabReport,
    PortalProfile,
    PortalProfileUpdate,
)
from app.modules.portal.service import get_portal_account
from app.modules.prescriptions.models import Prescription
from app.modules.prescriptions.schemas import PrescriptionOut
from app.modules.prescriptions.service import prescription_out
from app.modules.users.models import User
from app.modules.users.service import create_member

router = APIRouter(tags=["patient portal"])


def portal_ctx(
    ctx: AuthContext = Depends(require_access(module="patient_portal")), db: Session = Depends(get_db)
):
    account = get_portal_account(db, ctx.tenant_id, ctx.user_id)
    return ctx, account


@router.post("/portal/invitations", response_model=PortalInviteResult, status_code=201)
def invite_patient(
    payload: PortalInvite,
    request: Request,
    ctx: AuthContext = Depends(require_permission("portal.manage")),
    db: Session = Depends(get_db),
) -> PortalInviteResult:
    patient = db.scalar(select(Patient).where(Patient.id == payload.patient_id, Patient.tenant_id == ctx.tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    existing = db.scalar(
        select(PatientPortalAccount).where(
            PatientPortalAccount.tenant_id == ctx.tenant_id, PatientPortalAccount.patient_id == patient.id
        )
    )
    if existing:
        raise Conflict("This patient already has a portal account")
    user, membership, temp = create_member(
        db, ctx.tenant_id, full_name=payload.full_name or f"{patient.first_name} {patient.last_name}",
        email=payload.email, role_name="Patient", password=payload.password,
    )
    account = PatientPortalAccount(
        tenant_id=ctx.tenant_id, patient_id=patient.id, user_id=user.id, status="active",
        invited_by=ctx.user_id, linked_at=datetime.now(timezone.utc),
    )
    db.add(account)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="portal.invited",
        resource_type="patient_portal_account", resource_id=account.id, **client_meta(request),
    )
    db.commit()
    db.refresh(account)
    return PortalInviteResult(
        portal_account_id=account.id, user_id=user.id, membership_id=membership.id,
        temporary_password=temp,
    )


@router.get("/portal/profile", response_model=PortalProfile)
def profile(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> PortalProfile:
    ctx, account = data
    patient = db.get(Patient, account.patient_id)
    user = db.get(User, account.user_id)
    return PortalProfile(
        patient_id=patient.id, patient_number=patient.patient_number,
        full_name=f"{patient.first_name} {patient.last_name}", email=patient.email,
        login_email=user.email, phone=patient.phone, date_of_birth=patient.date_of_birth,
        gender=patient.gender, blood_group=patient.blood_group, address=patient.address,
        emergency_contact_name=patient.emergency_contact_name, emergency_contact_phone=patient.emergency_contact_phone,
    )


@router.patch("/portal/profile", response_model=PortalProfile)
def update_profile(
    payload: PortalProfileUpdate, data=Depends(portal_ctx), db: Session = Depends(get_db)
) -> PortalProfile:
    ctx, account = data
    patient = db.get(Patient, account.patient_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    db.commit()
    return profile((ctx, account), db)


@router.get("/portal/doctors")
def portal_doctors(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[dict]:
    ctx, _account = data
    rows = db.execute(
        select(Doctor, User)
        .join(User, User.id == Doctor.user_id)
        .where(Doctor.tenant_id == ctx.tenant_id, Doctor.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    return [
        {
            "id": str(doctor.id), "full_name": user.full_name, "specialty": doctor.specialty,
            "consultation_fee": str(doctor.consultation_fee),
        }
        for doctor, user in rows
    ]


@router.get("/portal/appointments", response_model=list[PortalAppointmentOut])
def portal_appointments(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[PortalAppointmentOut]:
    ctx, account = data
    rows = db.scalars(
        select(Appointment).where(
            Appointment.tenant_id == ctx.tenant_id, Appointment.patient_id == account.patient_id
        ).order_by(Appointment.appointment_date.desc())
    )
    result = []
    for appointment in rows:
        doctor = db.get(Doctor, appointment.doctor_id)
        doctor_user = db.get(User, doctor.user_id) if doctor else None
        result.append(
            PortalAppointmentOut(
                id=appointment.id, appointment_number=appointment.appointment_number,
                doctor_name=doctor_user.full_name if doctor_user else "",
                appointment_date=appointment.appointment_date, start_time=appointment.start_time,
                end_time=appointment.end_time, status=appointment.status, reason=appointment.reason,
            )
        )
    return result


@router.post("/portal/appointments", response_model=PortalAppointmentOut, status_code=201)
def request_appointment(
    payload: PortalAppointmentRequest, data=Depends(portal_ctx), db: Session = Depends(get_db)
) -> PortalAppointmentOut:
    ctx, account = data
    doctor = db.scalar(select(Doctor).where(Doctor.id == payload.doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    branch = db.scalar(select(Branch).where(Branch.tenant_id == ctx.tenant_id).order_by(Branch.name))
    if branch is None:
        raise ValidationFailed("Organization has no branch configured")
    if payload.preferred_date < datetime.now(timezone.utc).date():
        raise ValidationFailed("Preferred date cannot be in the past")
    start = payload.preferred_time
    end_dt = (datetime.combine(payload.preferred_date, start) + timedelta(minutes=15))
    from app.common.numbers import next_number

    appointment = Appointment(
        tenant_id=ctx.tenant_id, branch_id=branch.id, patient_id=account.patient_id, doctor_id=doctor.id,
        appointment_number=next_number(db, ctx.tenant_id, "appointment", "APT"),
        appointment_date=payload.preferred_date, start_time=start, end_time=end_dt.time(),
        appointment_type="opd", status="requested", booking_source="portal", reason=payload.reason,
        created_by=ctx.user_id,
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    doctor_user = db.get(User, doctor.user_id)
    return PortalAppointmentOut(
        id=appointment.id, appointment_number=appointment.appointment_number,
        doctor_name=doctor_user.full_name if doctor_user else "",
        appointment_date=appointment.appointment_date, start_time=appointment.start_time,
        end_time=appointment.end_time, status=appointment.status, reason=appointment.reason,
    )


@router.get("/portal/prescriptions", response_model=list[PrescriptionOut])
def portal_prescriptions(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[PrescriptionOut]:
    ctx, account = data
    rows = db.scalars(
        select(Prescription).where(
            Prescription.tenant_id == ctx.tenant_id, Prescription.patient_id == account.patient_id,
            Prescription.released_to_patient.is_(True),
        ).order_by(Prescription.created_at.desc())
    )
    return [PrescriptionOut(**prescription_out(db, p)) for p in rows]


@router.get("/portal/lab-reports", response_model=list[PortalLabReport])
def portal_lab_reports(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[PortalLabReport]:
    ctx, account = data
    rows = db.execute(
        select(LabResult, LabOrderItem, LabTest, LabOrder)
        .join(LabOrderItem, LabOrderItem.id == LabResult.order_item_id)
        .join(LabTest, LabTest.id == LabOrderItem.lab_test_id)
        .join(LabOrder, LabOrder.id == LabOrderItem.order_id)
        .where(
            LabResult.tenant_id == ctx.tenant_id, LabOrder.patient_id == account.patient_id,
            LabResult.status == "verified", LabResult.released_to_patient.is_(True),
        )
        .order_by(LabResult.verified_at.desc())
    ).all()
    return [
        PortalLabReport(
            result_id=result.id, order_number=order.order_number, test_name=test.name,
            result_value=result.result_value, result_unit=result.result_unit,
            reference_range=result.reference_range, interpretation=result.interpretation,
            verified_at=result.verified_at,
        )
        for result, _item, test, order in rows
    ]


@router.get("/portal/invoices")
def portal_invoices(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[dict]:
    from app.modules.billing.models import Invoice

    ctx, account = data
    rows = db.scalars(
        select(Invoice).where(
            Invoice.tenant_id == ctx.tenant_id, Invoice.patient_id == account.patient_id
        ).order_by(Invoice.created_at.desc())
    )
    return [invoice_out(db, i) for i in rows]


@router.get("/portal/documents")
def portal_documents(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[dict]:
    ctx, account = data
    rows = db.scalars(select(PatientDocument).where(PatientDocument.patient_id == account.patient_id))
    return [
        {
            "id": str(d.id), "document_type": d.document_type, "original_filename": d.original_filename,
            "size_bytes": d.size_bytes, "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


@router.get("/portal/documents/{document_id}/download-url")
def portal_document_url(document_id: uuid.UUID, data=Depends(portal_ctx), db: Session = Depends(get_db)) -> dict:
    ctx, account = data
    document = db.scalar(
        select(PatientDocument).where(
            PatientDocument.id == document_id, PatientDocument.patient_id == account.patient_id,
            PatientDocument.tenant_id == ctx.tenant_id,
        )
    )
    if document is None:
        raise NotFound("Document not found")
    token = sign_download_token(resource="portal_document", resource_id=document.id)
    return {
        "url": f"/api/v1/portal/documents/{document.id}/download?token={token}",
        "expires_in": settings.download_url_ttl_minutes * 60,
    }


@router.get("/portal/documents/{document_id}/download")
def portal_document_download(
    document_id: uuid.UUID, token: str, data=Depends(portal_ctx), db: Session = Depends(get_db)
) -> FileResponse:
    ctx, account = data
    document = db.scalar(
        select(PatientDocument).where(
            PatientDocument.id == document_id, PatientDocument.patient_id == account.patient_id,
            PatientDocument.tenant_id == ctx.tenant_id,
        )
    )
    if document is None:
        raise NotFound("Document not found")
    verify_download_token(token, resource="portal_document", resource_id=document.id)
    path = resolve_storage_key(document.storage_key)
    return FileResponse(path, media_type=document.content_type or "application/octet-stream", filename=document.original_filename)


@router.post("/portal/correction-requests", response_model=CorrectionRequestOut, status_code=201)
def request_correction(
    payload: CorrectionRequestCreate, data=Depends(portal_ctx), db: Session = Depends(get_db)
) -> CorrectionRequestOut:
    ctx, account = data
    patient = db.get(Patient, account.patient_id)
    if not hasattr(patient, payload.field_name) or payload.field_name in {"id", "tenant_id", "patient_number", "status"}:
        raise ValidationFailed("This field cannot be corrected through the portal")
    request = PatientCorrectionRequest(
        tenant_id=ctx.tenant_id, patient_id=patient.id, requested_by=ctx.user_id,
        field_name=payload.field_name, current_value=str(getattr(patient, payload.field_name) or ""),
        requested_value=payload.requested_value, reason=payload.reason, status="pending",
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return CorrectionRequestOut.model_validate(request)


@router.get("/portal/correction-requests", response_model=list[CorrectionRequestOut])
def my_corrections(data=Depends(portal_ctx), db: Session = Depends(get_db)) -> list[CorrectionRequestOut]:
    ctx, account = data
    rows = db.scalars(
        select(PatientCorrectionRequest).where(
            PatientCorrectionRequest.tenant_id == ctx.tenant_id,
            PatientCorrectionRequest.patient_id == account.patient_id,
        )
    )
    return [CorrectionRequestOut.model_validate(r) for r in rows]


@router.get("/correction-requests", response_model=list[CorrectionRequestOut])
def list_corrections(
    status: str | None = None,
    ctx: AuthContext = Depends(require_permission("patients.update")), db: Session = Depends(get_db),
) -> list[CorrectionRequestOut]:
    stmt = select(PatientCorrectionRequest).where(PatientCorrectionRequest.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(PatientCorrectionRequest.status == status)
    return [CorrectionRequestOut.model_validate(r) for r in db.scalars(stmt.order_by(PatientCorrectionRequest.created_at.desc()))]


@router.post("/correction-requests/{request_id}/review", response_model=CorrectionRequestOut)
def review_correction(
    request_id: uuid.UUID,
    payload: CorrectionReview,
    ctx: AuthContext = Depends(require_permission("patients.update")),
    db: Session = Depends(get_db),
) -> CorrectionRequestOut:
    request = db.scalar(
        select(PatientCorrectionRequest).where(
            PatientCorrectionRequest.id == request_id, PatientCorrectionRequest.tenant_id == ctx.tenant_id
        )
    )
    if request is None:
        raise NotFound("Correction request not found")
    if request.status != "pending":
        raise Conflict("Request already reviewed")
    request.status = payload.status
    request.review_notes = payload.review_notes
    request.reviewed_by = ctx.user_id
    request.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(request)
    return CorrectionRequestOut.model_validate(request)
