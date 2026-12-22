import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import Conflict, NotFound
from app.modules.doctors.models import Doctor
from app.modules.ipd.models import Admission, Bed, BedAllocation, DischargeSummary, Room, Ward
from app.modules.patients.models import Patient


def _now() -> datetime:
    return datetime.now(timezone.utc)


def get_admission(db: Session, tenant_id: uuid.UUID, admission_id: uuid.UUID, *, lock: bool = False) -> Admission:
    stmt = select(Admission).where(Admission.id == admission_id, Admission.tenant_id == tenant_id)
    if lock:
        stmt = stmt.with_for_update()
    admission = db.scalar(stmt)
    if admission is None:
        raise NotFound("Admission not found")
    return admission


def active_allocation(db: Session, admission_id: uuid.UUID) -> BedAllocation | None:
    return db.scalar(
        select(BedAllocation).where(BedAllocation.admission_id == admission_id, BedAllocation.released_at.is_(None))
    )


def lock_bed(db: Session, tenant_id: uuid.UUID, bed_id: uuid.UUID) -> Bed:
    bed = db.scalar(select(Bed).where(Bed.id == bed_id, Bed.tenant_id == tenant_id).with_for_update())
    if bed is None:
        raise NotFound("Bed not found")
    existing = db.scalar(
        select(BedAllocation).where(BedAllocation.bed_id == bed.id, BedAllocation.released_at.is_(None))
    )
    if existing is not None or bed.status not in {"available", "reserved"}:
        raise Conflict("Bed is not available")
    return bed


def allocate_bed(db: Session, *, tenant_id: uuid.UUID, admission_id: uuid.UUID, bed_id: uuid.UUID) -> BedAllocation:
    bed = lock_bed(db, tenant_id, bed_id)
    allocation = BedAllocation(
        tenant_id=tenant_id, admission_id=admission_id, bed_id=bed.id, allocated_at=_now(), status="active"
    )
    db.add(allocation)
    bed.status = "occupied"
    db.flush()
    return allocation


def create_admission(db: Session, tenant_id: uuid.UUID, payload, admitted_by: uuid.UUID) -> Admission:
    patient = db.scalar(select(Patient).where(Patient.id == payload.patient_id, Patient.tenant_id == tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    doctor = db.scalar(
        select(Doctor).where(Doctor.id == payload.attending_doctor_id, Doctor.tenant_id == tenant_id)
    )
    if doctor is None:
        raise NotFound("Doctor not found")
    admission = Admission(
        tenant_id=tenant_id, branch_id=payload.branch_id, patient_id=payload.patient_id,
        attending_doctor_id=payload.attending_doctor_id,
        admission_number=next_number(db, tenant_id, "admission", "ADM"),
        admission_type=payload.admission_type, admission_date=_now(),
        expected_discharge_date=payload.expected_discharge_date, admission_reason=payload.admission_reason,
        status="admitted", admitted_by=admitted_by,
    )
    db.add(admission)
    db.flush()
    allocate_bed(db, tenant_id=tenant_id, admission_id=admission.id, bed_id=payload.bed_id)
    return admission


def transfer_bed(db: Session, tenant_id: uuid.UUID, admission_id: uuid.UUID, new_bed_id: uuid.UUID) -> BedAllocation:
    admission = get_admission(db, tenant_id, admission_id, lock=True)
    if admission.status != "admitted":
        raise Conflict("Only admitted patients can be transferred")
    current = active_allocation(db, admission.id)
    if current is None:
        raise Conflict("Admission has no active bed allocation")
    new_allocation = allocate_bed(db, tenant_id=tenant_id, admission_id=admission.id, bed_id=new_bed_id)
    old_bed = db.get(Bed, current.bed_id)
    current.released_at = _now()
    current.status = "transferred"
    if old_bed is not None:
        old_bed.status = "available"
    return new_allocation


def discharge(
    db: Session, tenant_id: uuid.UUID, admission_id: uuid.UUID, payload, user_id: uuid.UUID
) -> DischargeSummary:
    admission = get_admission(db, tenant_id, admission_id, lock=True)
    if admission.status == "discharged":
        raise Conflict("Admission is already discharged")
    summary = db.scalar(select(DischargeSummary).where(DischargeSummary.admission_id == admission.id))
    if summary is None:
        summary = DischargeSummary(tenant_id=tenant_id, admission_id=admission.id, prepared_by=user_id, summary=payload.summary)
        db.add(summary)
    for field in ("summary", "diagnosis", "treatment_given", "discharge_medications", "follow_up_instructions"):
        value = getattr(payload, field)
        if value is not None:
            setattr(summary, field, value)
    if payload.finalize:
        summary.finalized_at = _now()
        summary.approved_by = user_id
        allocation = active_allocation(db, admission.id)
        if allocation is not None:
            allocation.released_at = _now()
            allocation.status = "released"
            bed = db.get(Bed, allocation.bed_id)
            if bed is not None:
                bed.status = "available"
        admission.status = "discharged"
        admission.actual_discharge_date = _now()
    db.flush()
    return summary
