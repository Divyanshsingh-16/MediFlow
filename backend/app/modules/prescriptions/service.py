import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.deps import AuthContext
from app.core.errors import NotFound, ValidationFailed
from app.modules.doctors.models import Doctor
from app.modules.encounters.service import ensure_clinician_access, get_encounter
from app.modules.patients.models import Patient
from app.modules.pharmacy.models import Medicine
from app.modules.prescriptions.models import Prescription, PrescriptionItem
from app.modules.users.models import User


def get_prescription(db: Session, tenant_id: uuid.UUID, prescription_id: uuid.UUID) -> Prescription:
    prescription = db.scalar(
        select(Prescription).where(Prescription.id == prescription_id, Prescription.tenant_id == tenant_id)
    )
    if prescription is None:
        raise NotFound("Prescription not found")
    return prescription


def create_prescription(
    db: Session, ctx: AuthContext, *, patient_id, encounter_id, instructions, released_to_patient, items
) -> Prescription:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    ensure_clinician_access(db, ctx, encounter)
    if encounter.patient_id != patient_id:
        raise ValidationFailed("Encounter does not belong to the patient")
    patient = db.scalar(select(Patient).where(Patient.id == patient_id, Patient.tenant_id == ctx.tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    for item in items:
        if item.medicine_id:
            medicine = db.scalar(
                select(Medicine).where(Medicine.id == item.medicine_id, Medicine.tenant_id == ctx.tenant_id)
            )
            if medicine is None:
                raise NotFound("Medicine not found in this organization's catalogue")
    prescription = Prescription(
        tenant_id=ctx.tenant_id,
        patient_id=patient_id,
        encounter_id=encounter.id,
        doctor_id=encounter.doctor_id,
        prescription_number=next_number(db, ctx.tenant_id, "prescription", "RX"),
        status="issued",
        instructions=instructions,
        released_to_patient=released_to_patient,
    )
    db.add(prescription)
    db.flush()
    for item in items:
        db.add(PrescriptionItem(tenant_id=ctx.tenant_id, prescription_id=prescription.id, **item.model_dump()))
    db.flush()
    return prescription


def prescription_out(db: Session, prescription: Prescription) -> dict:
    patient = db.get(Patient, prescription.patient_id)
    doctor = db.get(Doctor, prescription.doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    items = db.scalars(select(PrescriptionItem).where(PrescriptionItem.prescription_id == prescription.id))
    return {
        "id": prescription.id,
        "prescription_number": prescription.prescription_number,
        "patient_id": prescription.patient_id,
        "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "",
        "encounter_id": prescription.encounter_id,
        "doctor_id": prescription.doctor_id,
        "doctor_name": doctor_user.full_name if doctor_user else "",
        "status": prescription.status,
        "instructions": prescription.instructions,
        "released_to_patient": prescription.released_to_patient,
        "created_at": prescription.created_at,
        "items": items,
    }
