import uuid
from datetime import date

from fastapi import APIRouter, Depends, Request, Response
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pdf import BODY, SECTION, build_pdf, data_table
from app.common.pagination import PageParams, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, require_permission
from app.core.errors import NotFound
from app.database.session import get_db
from app.modules.branches_helpers import branch_label
from app.modules.doctors.models import Doctor
from app.modules.encounters.models import Encounter
from app.modules.organizations.models import Branch
from app.modules.patients.models import Patient
from app.modules.patients.service import get_patient
from app.modules.prescriptions.models import Prescription, PrescriptionItem
from app.modules.prescriptions.schemas import (
    PrescriptionCreate,
    PrescriptionOut,
    ReleaseUpdate,
)
from app.modules.prescriptions.service import create_prescription, get_prescription, prescription_out
from app.modules.users.models import User

router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])


@router.post("", response_model=PrescriptionOut, status_code=201)
def issue_prescription(
    payload: PrescriptionCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("prescriptions.create")),
    db: Session = Depends(get_db),
) -> PrescriptionOut:
    prescription = create_prescription(
        db, ctx, patient_id=payload.patient_id, encounter_id=payload.encounter_id,
        instructions=payload.instructions, released_to_patient=payload.released_to_patient,
        items=payload.items,
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="prescription.created",
        resource_type="prescription", resource_id=prescription.id, **client_meta(request),
    )
    db.commit()
    db.refresh(prescription)
    return PrescriptionOut(**prescription_out(db, prescription))


@router.get("", response_model=Page[PrescriptionOut])
def list_prescriptions(
    params: PageParams = Depends(page_params),
    status: str | None = None,
    patient_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_permission("prescriptions.read")),
    db: Session = Depends(get_db),
) -> Page[PrescriptionOut]:
    stmt = select(Prescription).where(Prescription.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(Prescription.status == status)
    if patient_id:
        stmt = stmt.where(Prescription.patient_id == patient_id)
    stmt = stmt.order_by(Prescription.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [PrescriptionOut(**prescription_out(db, p)) for p in page["items"]]
    return page


@router.get("/patients/{patient_id}/prescriptions", response_model=list[PrescriptionOut])
def patient_prescriptions(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("prescriptions.read")),
    db: Session = Depends(get_db),
) -> list[PrescriptionOut]:
    get_patient(db, ctx.tenant_id, patient_id)
    rows = db.scalars(
        select(Prescription).where(
            Prescription.tenant_id == ctx.tenant_id, Prescription.patient_id == patient_id
        ).order_by(Prescription.created_at.desc())
    )
    return [PrescriptionOut(**prescription_out(db, p)) for p in rows]


@router.get("/{prescription_id}", response_model=PrescriptionOut)
def read_prescription(
    prescription_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("prescriptions.read")),
    db: Session = Depends(get_db),
) -> PrescriptionOut:
    return PrescriptionOut(**prescription_out(db, get_prescription(db, ctx.tenant_id, prescription_id)))


@router.get("/{prescription_id}/pdf")
def prescription_pdf(
    prescription_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("prescriptions.read")),
    db: Session = Depends(get_db),
) -> Response:
    prescription = get_prescription(db, ctx.tenant_id, prescription_id)
    patient = db.get(Patient, prescription.patient_id)
    encounter = db.get(Encounter, prescription.encounter_id)
    branch = db.get(Branch, encounter.branch_id) if encounter else None
    doctor = db.get(Doctor, prescription.doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    items = list(db.scalars(select(PrescriptionItem).where(PrescriptionItem.prescription_id == prescription.id)))
    age = ""
    if patient and patient.date_of_birth:
        today = date.today()
        age = str(today.year - patient.date_of_birth.year - ((today.month, today.day) < (patient.date_of_birth.month, patient.date_of_birth.day)))
    rows = [["Medicine", "Dosage", "Route", "Frequency", "Duration", "Qty"]]
    rows += [[i.medicine_name, i.dosage, i.route or "-", i.frequency or "-", i.duration or "-", str(i.quantity)] for i in items]
    story = [
        Paragraph("Medicines", SECTION),
        data_table(rows, [52 * mm, 26 * mm, 20 * mm, 26 * mm, 24 * mm, 12 * mm]),
        Spacer(1, 8),
    ]
    if prescription.instructions:
        story += [Paragraph("Instructions", SECTION), Paragraph(prescription.instructions, BODY)]
    if patient and patient.emergency_contact_name:
        story += [Spacer(1, 6), Paragraph(f"Emergency contact: {patient.emergency_contact_name} ({patient.emergency_contact_phone or '-'})", BODY)]
    story += [
        Spacer(1, 28),
        Paragraph(f"Dr. {doctor_user.full_name if doctor_user else ''}", BODY),
        Paragraph(f"Registration No: {doctor.registration_number or '-'}" if doctor else "", BODY),
    ]
    pdf = build_pdf(
        title="Prescription",
        organization=ctx.tenant.name,
        subtitle=branch_label(branch),
        meta_rows=[
            ("Prescription No", prescription.prescription_number),
            ("Date", prescription.created_at.strftime("%d %b %Y %H:%M")),
            ("Patient", f"{patient.first_name} {patient.last_name} ({patient.patient_number})" if patient else "-"),
            ("Age / Gender", f"{age or '-'} / {patient.gender or '-'}" if patient else "-"),
            ("Doctor", doctor_user.full_name if doctor_user else "-"),
        ],
        story=story,
        footer_text="This prescription is issued by a registered clinician. Verify medicine details at dispensing.",
    )
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{prescription.prescription_number}.pdf"'},
    )


@router.patch("/{prescription_id}/release", response_model=PrescriptionOut)
def release_prescription(
    prescription_id: uuid.UUID,
    payload: ReleaseUpdate,
    ctx: AuthContext = Depends(require_permission("prescriptions.create")),
    db: Session = Depends(get_db),
) -> PrescriptionOut:
    prescription = get_prescription(db, ctx.tenant_id, prescription_id)
    prescription.released_to_patient = payload.released_to_patient
    db.commit()
    db.refresh(prescription)
    return PrescriptionOut(**prescription_out(db, prescription))
