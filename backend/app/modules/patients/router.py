import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, apply_sort, page_params, paginate
from app.common.schemas import Page
from app.common.storage import resolve_storage_key, save_upload, sign_download_token, verify_download_token
from app.core.deps import AuthContext, client_meta, require_permission
from app.core.errors import NotFound
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.patients.models import Patient, PatientAllergy, PatientContact, PatientDocument
from app.modules.patients.schemas import (
    AllergyCreate,
    AllergyOut,
    ContactCreate,
    ContactOut,
    DocumentDownload,
    DocumentOut,
    PatientCreate,
    PatientDetail,
    PatientOut,
    PatientUpdate,
    TimelineItem,
)
from app.modules.patients.service import create_patient, get_patient, search_patients, update_patient

router = APIRouter(prefix="/patients", tags=["patients"])


def _detail(db: Session, patient: Patient) -> PatientDetail:
    allergies = db.scalars(select(PatientAllergy).where(PatientAllergy.patient_id == patient.id))
    contacts = db.scalars(select(PatientContact).where(PatientContact.patient_id == patient.id))
    documents = db.scalars(
        select(PatientDocument).where(PatientDocument.patient_id == patient.id).order_by(PatientDocument.created_at.desc())
    )
    return PatientDetail(
        **PatientOut.model_validate(patient).model_dump(),
        allergies=[AllergyOut.model_validate(a) for a in allergies],
        contacts=[ContactOut.model_validate(c) for c in contacts],
        documents=[DocumentOut.model_validate(d) for d in documents],
    )


@router.get("", response_model=Page[PatientOut])
def list_patients(
    params: PageParams = Depends(page_params),
    status: str | None = Query(None),
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> Page[PatientOut]:
    stmt = search_patients(db, ctx.tenant_id, q=params.q, status=status)
    stmt = apply_sort(stmt, Patient, params, {"first_name", "last_name", "created_at", "registration_date"}, Patient.created_at)
    return paginate(db, stmt, params)


@router.post("", response_model=PatientOut, status_code=201)
def register_patient(
    payload: PatientCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("patients.create")),
    db: Session = Depends(get_db),
) -> PatientOut:
    patient = create_patient(db, ctx.tenant_id, payload)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="patient.created",
        resource_type="patient", resource_id=patient.id, **client_meta(request),
    )
    db.commit()
    db.refresh(patient)
    return PatientOut.model_validate(patient)


@router.get("/{patient_id}", response_model=PatientDetail)
def read_patient(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> PatientDetail:
    return _detail(db, get_patient(db, ctx.tenant_id, patient_id))


@router.patch("/{patient_id}", response_model=PatientOut)
def edit_patient(
    patient_id: uuid.UUID,
    payload: PatientUpdate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("patients.update")),
    db: Session = Depends(get_db),
) -> PatientOut:
    patient = update_patient(db, ctx.tenant_id, patient_id, payload)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="patient.updated",
        resource_type="patient", resource_id=patient.id,
        metadata={"fields": list(payload.model_dump(exclude_unset=True))}, **client_meta(request),
    )
    db.commit()
    db.refresh(patient)
    return PatientOut.model_validate(patient)


@router.get("/{patient_id}/timeline", response_model=list[TimelineItem])
def timeline(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> list[TimelineItem]:
    from app.modules.patients.service import patient_timeline

    return [TimelineItem(**item) for item in patient_timeline(db, ctx.tenant_id, patient_id)]


@router.get("/{patient_id}/appointments")
def patient_appointments(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    get_patient(db, ctx.tenant_id, patient_id)
    rows = db.scalars(
        select(Appointment)
        .where(Appointment.tenant_id == ctx.tenant_id, Appointment.patient_id == patient_id)
        .order_by(Appointment.appointment_date.desc())
    )
    return [
        {
            "id": str(a.id), "appointment_number": a.appointment_number, "date": str(a.appointment_date),
            "start_time": str(a.start_time), "end_time": str(a.end_time), "status": a.status,
            "doctor_id": str(a.doctor_id), "appointment_type": a.appointment_type,
        }
        for a in rows
    ]


@router.get("/{patient_id}/allergies", response_model=list[AllergyOut])
def list_allergies(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> list[AllergyOut]:
    get_patient(db, ctx.tenant_id, patient_id)
    rows = db.scalars(select(PatientAllergy).where(PatientAllergy.patient_id == patient_id))
    return [AllergyOut.model_validate(a) for a in rows]


@router.post("/{patient_id}/allergies", response_model=AllergyOut, status_code=201)
def add_allergy(
    patient_id: uuid.UUID,
    payload: AllergyCreate,
    ctx: AuthContext = Depends(require_permission("patients.update")),
    db: Session = Depends(get_db),
) -> AllergyOut:
    get_patient(db, ctx.tenant_id, patient_id)
    allergy = PatientAllergy(tenant_id=ctx.tenant_id, patient_id=patient_id, **payload.model_dump())
    db.add(allergy)
    db.commit()
    db.refresh(allergy)
    return AllergyOut.model_validate(allergy)


@router.get("/{patient_id}/contacts", response_model=list[ContactOut])
def list_contacts(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> list[ContactOut]:
    get_patient(db, ctx.tenant_id, patient_id)
    rows = db.scalars(select(PatientContact).where(PatientContact.patient_id == patient_id))
    return [ContactOut.model_validate(c) for c in rows]


@router.post("/{patient_id}/contacts", response_model=ContactOut, status_code=201)
def add_contact(
    patient_id: uuid.UUID,
    payload: ContactCreate,
    ctx: AuthContext = Depends(require_permission("patients.update")),
    db: Session = Depends(get_db),
) -> ContactOut:
    get_patient(db, ctx.tenant_id, patient_id)
    contact = PatientContact(tenant_id=ctx.tenant_id, patient_id=patient_id, **payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return ContactOut.model_validate(contact)


@router.get("/{patient_id}/documents", response_model=list[DocumentOut])
def list_documents(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    get_patient(db, ctx.tenant_id, patient_id)
    rows = db.scalars(select(PatientDocument).where(PatientDocument.patient_id == patient_id))
    return [DocumentOut.model_validate(d) for d in rows]


@router.post("/{patient_id}/documents", response_model=DocumentOut, status_code=201)
def upload_document(
    patient_id: uuid.UUID,
    request: Request,
    file: UploadFile = File(...),
    document_type: str = Form("general"),
    ctx: AuthContext = Depends(require_permission("patients.update")),
    db: Session = Depends(get_db),
) -> DocumentOut:
    get_patient(db, ctx.tenant_id, patient_id)
    key, size, filename, content_type = save_upload(file, tenant_id=ctx.tenant_id, patient_id=patient_id)
    document = PatientDocument(
        tenant_id=ctx.tenant_id, patient_id=patient_id, document_type=document_type, storage_key=key,
        original_filename=filename, content_type=content_type, size_bytes=size, uploaded_by=ctx.user_id,
    )
    db.add(document)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="patient.document_uploaded",
        resource_type="patient_document", resource_id=document.id, **client_meta(request),
    )
    db.commit()
    db.refresh(document)
    return DocumentOut.model_validate(document)


@router.get("/{patient_id}/documents/{document_id}/download-url", response_model=DocumentDownload)
def document_download_url(
    patient_id: uuid.UUID,
    document_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> DocumentDownload:
    get_patient(db, ctx.tenant_id, patient_id)
    document = db.scalar(
        select(PatientDocument).where(
            PatientDocument.id == document_id, PatientDocument.patient_id == patient_id,
            PatientDocument.tenant_id == ctx.tenant_id,
        )
    )
    if document is None:
        raise NotFound("Document not found")
    token = sign_download_token(resource="patient_document", resource_id=document.id)
    from app.core.config import settings

    return DocumentDownload(
        url=f"/api/v1/patients/{patient_id}/documents/{document_id}/download?token={token}",
        expires_in=settings.download_url_ttl_minutes * 60,
    )


@router.get("/{patient_id}/documents/{document_id}/download")
def download_document(
    patient_id: uuid.UUID,
    document_id: uuid.UUID,
    token: str,
    request: Request,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> FileResponse:
    get_patient(db, ctx.tenant_id, patient_id)
    document = db.scalar(
        select(PatientDocument).where(
            PatientDocument.id == document_id, PatientDocument.patient_id == patient_id,
            PatientDocument.tenant_id == ctx.tenant_id,
        )
    )
    if document is None:
        raise NotFound("Document not found")
    verify_download_token(token, resource="patient_document", resource_id=document.id)
    path = resolve_storage_key(document.storage_key)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="patient.document_downloaded",
        resource_type="patient_document", resource_id=document.id, **client_meta(request),
    )
    db.commit()
    return FileResponse(path, media_type=document.content_type or "application/octet-stream", filename=document.original_filename)
