import uuid
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import NotFound
from app.modules.appointments.models import Appointment
from app.modules.billing.models import Invoice
from app.modules.encounters.models import Encounter
from app.modules.laboratory.models import LabOrder
from app.modules.patients.models import Patient
from app.modules.patients.schemas import PatientCreate, PatientUpdate


def patient_number(db: Session, tenant_id: uuid.UUID) -> str:
    return next_number(db, tenant_id, "patient", "PAT")


def create_patient(db: Session, tenant_id: uuid.UUID, payload: PatientCreate) -> Patient:
    patient = Patient(tenant_id=tenant_id, patient_number=patient_number(db, tenant_id), **payload.model_dump())
    db.add(patient)
    db.flush()
    return patient


def get_patient(db: Session, tenant_id: uuid.UUID, patient_id: uuid.UUID) -> Patient:
    patient = db.scalar(select(Patient).where(Patient.id == patient_id, Patient.tenant_id == tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    return patient


def update_patient(db: Session, tenant_id: uuid.UUID, patient_id: uuid.UUID, payload: PatientUpdate) -> Patient:
    patient = get_patient(db, tenant_id, patient_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    db.flush()
    return patient


def search_patients(db: Session, tenant_id: uuid.UUID, *, q: str | None, status: str | None):
    stmt = select(Patient).where(Patient.tenant_id == tenant_id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(
                Patient.first_name.ilike(like),
                Patient.last_name.ilike(like),
                Patient.phone.ilike(like),
                Patient.patient_number.ilike(like),
            )
        )
    if status:
        stmt = stmt.where(Patient.status == status)
    return stmt.order_by(Patient.created_at.desc())


def patient_timeline(db: Session, tenant_id: uuid.UUID, patient_id: uuid.UUID) -> list[dict]:
    get_patient(db, tenant_id, patient_id)
    items: list[dict] = []
    for appointment in db.scalars(
        select(Appointment).where(Appointment.tenant_id == tenant_id, Appointment.patient_id == patient_id)
    ):
        items.append({
            "type": "appointment", "id": appointment.id, "title": f"Appointment {appointment.appointment_number}",
            "status": appointment.status, "occurred_at": appointment.created_at,
            "metadata": {"date": str(appointment.appointment_date), "time": str(appointment.start_time)},
        })
    for encounter in db.scalars(
        select(Encounter).where(Encounter.tenant_id == tenant_id, Encounter.patient_id == patient_id)
    ):
        items.append({
            "type": "encounter", "id": encounter.id, "title": f"Encounter {encounter.encounter_number}",
            "status": encounter.status, "occurred_at": encounter.created_at, "metadata": {},
        })
    for invoice in db.scalars(
        select(Invoice).where(Invoice.tenant_id == tenant_id, Invoice.patient_id == patient_id)
    ):
        items.append({
            "type": "invoice", "id": invoice.id, "title": f"Invoice {invoice.invoice_number}",
            "status": invoice.status, "occurred_at": invoice.created_at,
            "metadata": {"total": str(invoice.total_amount), "balance": str(invoice.balance_amount)},
        })
    for order in db.scalars(
        select(LabOrder).where(LabOrder.tenant_id == tenant_id, LabOrder.patient_id == patient_id)
    ):
        items.append({
            "type": "lab_order", "id": order.id, "title": f"Lab order {order.order_number}",
            "status": order.status, "occurred_at": order.created_at, "metadata": {},
        })
    return sorted(items, key=lambda item: item["occurred_at"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
