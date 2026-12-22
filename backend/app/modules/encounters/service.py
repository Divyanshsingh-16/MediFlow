import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.deps import AuthContext
from app.core.errors import Conflict, Forbidden, NotFound
from app.modules.doctors.models import Doctor
from app.modules.encounters.models import ClinicalNote, ClinicalNoteVersion, Encounter
from app.modules.patients.models import Patient
from app.modules.users.models import User


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_encounter(db: Session, tenant_id: uuid.UUID, encounter_id: uuid.UUID) -> Encounter:
    encounter = db.scalar(select(Encounter).where(Encounter.id == encounter_id, Encounter.tenant_id == tenant_id))
    if encounter is None:
        raise NotFound("Encounter not found")
    return encounter


def ensure_clinician_access(db: Session, ctx: AuthContext, encounter: Encounter) -> None:
    """Doctors may only modify their own encounters; admins without a doctor profile may manage all."""
    doctor = db.scalar(
        select(Doctor).where(Doctor.tenant_id == ctx.tenant_id, Doctor.user_id == ctx.user_id)
    )
    if doctor is not None and encounter.doctor_id != doctor.id:
        raise Forbidden("You can only access your own encounters")


def create_encounter(db: Session, ctx: AuthContext, *, branch_id, patient_id, doctor_id, appointment_id, encounter_type) -> Encounter:
    patient = db.scalar(select(Patient).where(Patient.id == patient_id, Patient.tenant_id == ctx.tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    if appointment_id:
        from app.modules.appointments.models import Appointment

        appointment = db.scalar(
            select(Appointment).where(Appointment.id == appointment_id, Appointment.tenant_id == ctx.tenant_id)
        )
        if appointment is None:
            raise NotFound("Appointment not found")
        if appointment.patient_id != patient_id or appointment.doctor_id != doctor_id:
            raise Conflict("Appointment does not match the patient and doctor")
        existing = db.scalar(select(Encounter).where(Encounter.appointment_id == appointment_id))
        if existing is not None:
            raise Conflict("An encounter already exists for this appointment")
        appointment.status = "in_consultation"
    encounter = Encounter(
        tenant_id=ctx.tenant_id,
        branch_id=branch_id,
        patient_id=patient_id,
        doctor_id=doctor_id,
        appointment_id=appointment_id,
        encounter_number=next_number(db, ctx.tenant_id, "encounter", "ENC"),
        encounter_type=encounter_type,
        status="in_progress",
        started_at=_now(),
    )
    db.add(encounter)
    db.flush()
    return encounter


def encounter_out(db: Session, encounter: Encounter) -> dict:
    patient = db.get(Patient, encounter.patient_id)
    doctor = db.get(Doctor, encounter.doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    return {
        "id": encounter.id,
        "encounter_number": encounter.encounter_number,
        "branch_id": encounter.branch_id,
        "patient_id": encounter.patient_id,
        "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "",
        "doctor_id": encounter.doctor_id,
        "doctor_name": doctor_user.full_name if doctor_user else "",
        "appointment_id": encounter.appointment_id,
        "encounter_type": encounter.encounter_type,
        "status": encounter.status,
        "started_at": encounter.started_at,
        "completed_at": encounter.completed_at,
        "created_at": encounter.created_at,
    }


def update_encounter(db: Session, encounter: Encounter, *, status: str | None, encounter_type: str | None) -> Encounter:
    if encounter.status in {"completed", "cancelled"} and status not in {None, encounter.status}:
        raise Conflict("Completed encounters are closed; add a clinical note amendment instead")
    if status is not None:
        if status not in {"in_progress", "completed", "cancelled"}:
            raise Conflict("Invalid encounter status")
        encounter.status = status
        if status == "completed":
            encounter.completed_at = _now()
            if encounter.appointment_id:
                from app.modules.appointments.models import Appointment

                appointment = db.get(Appointment, encounter.appointment_id)
                if appointment:
                    appointment.status = "completed"
    if encounter_type is not None:
        encounter.encounter_type = encounter_type
    db.flush()
    return encounter


def add_note(db: Session, encounter: Encounter, payload: dict, user_id: uuid.UUID) -> ClinicalNote:
    note = ClinicalNote(tenant_id=encounter.tenant_id, encounter_id=encounter.id, created_by=user_id, **payload)
    db.add(note)
    db.flush()
    return note


def update_note(db: Session, note: ClinicalNote, payload: dict, user_id: uuid.UUID) -> ClinicalNote:
    reason = payload.pop("reason", None)
    if note.status == "finalized":
        if not reason:
            raise Conflict("A reason is required to amend a finalized clinical note")
        version_count = len(
            list(db.scalars(select(ClinicalNoteVersion).where(ClinicalNoteVersion.clinical_note_id == note.id)))
        )
        snapshot = {
            key: getattr(note, key)
            for key in ("chief_complaint", "history_of_present_illness", "examination", "assessment", "treatment_plan")
        }
        db.add(
            ClinicalNoteVersion(
                tenant_id=note.tenant_id,
                clinical_note_id=note.id,
                version_number=version_count + 1,
                previous_content=json.dumps(snapshot, default=str),
                changed_by=user_id,
                changed_at=_now(),
            )
        )
    for field, value in payload.items():
        if value is not None or field == "follow_up_date":
            setattr(note, field, value)
    db.flush()
    return note
