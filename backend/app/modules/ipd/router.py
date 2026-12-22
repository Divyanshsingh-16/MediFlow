import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, require_access
from app.core.errors import NotFound
from app.database.session import get_db
from app.modules.branches_helpers import branch_label
from app.modules.doctors.models import Doctor
from app.modules.ipd.models import Admission, Bed, BedAllocation, DischargeSummary, MedicationAdministration, NursingNote, Room, Ward
from app.modules.ipd.schemas import (
    AdmissionCreate,
    AdmissionDetail,
    AdmissionOut,
    BedAllocationOut,
    BedAvailability,
    BedCreate,
    BedOut,
    DischargeCreate,
    DischargeOut,
    MedicationAdminCreate,
    MedicationAdminOut,
    NursingNoteCreate,
    NursingNoteOut,
    RoomCreate,
    RoomOut,
    TransferBedRequest,
    WardCreate,
    WardOut,
    WardUpdate,
)
from app.modules.ipd.service import (
    active_allocation,
    create_admission,
    discharge,
    get_admission,
    transfer_bed,
)
from app.modules.patients.models import Patient
from app.modules.users.models import User

router = APIRouter(tags=["ipd"])


def _bed_out(db: Session, bed: Bed) -> BedOut:
    room = db.get(Room, bed.room_id)
    ward = db.get(Ward, room.ward_id) if room else None
    allocation = db.scalar(
        select(BedAllocation).where(BedAllocation.bed_id == bed.id, BedAllocation.released_at.is_(None))
    )
    patient_name = None
    if allocation:
        admission = db.get(Admission, allocation.admission_id)
        patient = db.get(Patient, admission.patient_id) if admission else None
        patient_name = f"{patient.first_name} {patient.last_name}" if patient else None
    return BedOut(
        id=bed.id, room_id=bed.room_id, room_number=room.room_number if room else "",
        ward_id=ward.id if ward else uuid.UUID(int=0), ward_name=ward.name if ward else "",
        bed_number=bed.bed_number, status=bed.status,
        current_admission_id=allocation.admission_id if allocation else None,
        current_patient_name=patient_name,
    )


def _admission_out(db: Session, admission: Admission) -> dict:
    patient = db.get(Patient, admission.patient_id)
    doctor = db.get(Doctor, admission.attending_doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    allocation = active_allocation(db, admission.id)
    bed = db.get(Bed, allocation.bed_id) if allocation else None
    room = db.get(Room, bed.room_id) if bed else None
    ward = db.get(Ward, room.ward_id) if room else None
    return {
        "id": admission.id, "admission_number": admission.admission_number,
        "branch_id": admission.branch_id, "patient_id": admission.patient_id,
        "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "",
        "attending_doctor_id": admission.attending_doctor_id,
        "doctor_name": doctor_user.full_name if doctor_user else "",
        "admission_type": admission.admission_type, "admission_date": admission.admission_date,
        "expected_discharge_date": admission.expected_discharge_date,
        "actual_discharge_date": admission.actual_discharge_date, "status": admission.status,
        "admission_reason": admission.admission_reason,
        "bed_id": bed.id if bed else None, "bed_number": bed.bed_number if bed else None,
        "ward_name": ward.name if ward else None, "room_number": room.room_number if room else None,
    }


@router.get("/wards", response_model=list[WardOut])
def list_wards(
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")), db: Session = Depends(get_db)
) -> list[WardOut]:
    rows = db.scalars(select(Ward).where(Ward.tenant_id == ctx.tenant_id).order_by(Ward.name))
    return [WardOut.model_validate(w) for w in rows]


@router.post("/wards", response_model=WardOut, status_code=201)
def add_ward(
    payload: WardCreate,
    ctx: AuthContext = Depends(require_access("beds.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> WardOut:
    ward = Ward(tenant_id=ctx.tenant_id, **payload.model_dump())
    db.add(ward)
    db.commit()
    db.refresh(ward)
    return WardOut.model_validate(ward)


@router.patch("/wards/{ward_id}", response_model=WardOut)
def edit_ward(
    ward_id: uuid.UUID,
    payload: WardUpdate,
    ctx: AuthContext = Depends(require_access("beds.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> WardOut:
    ward = db.scalar(select(Ward).where(Ward.id == ward_id, Ward.tenant_id == ctx.tenant_id))
    if ward is None:
        raise NotFound("Ward not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ward, field, value)
    db.commit()
    db.refresh(ward)
    return WardOut.model_validate(ward)


@router.get("/rooms", response_model=list[RoomOut])
def list_rooms(
    ward_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")), db: Session = Depends(get_db)
) -> list[RoomOut]:
    stmt = select(Room).where(Room.tenant_id == ctx.tenant_id)
    if ward_id:
        stmt = stmt.where(Room.ward_id == ward_id)
    return [RoomOut.model_validate(r) for r in db.scalars(stmt)]


@router.post("/rooms", response_model=RoomOut, status_code=201)
def add_room(
    payload: RoomCreate,
    ctx: AuthContext = Depends(require_access("beds.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> RoomOut:
    ward = db.scalar(select(Ward).where(Ward.id == payload.ward_id, Ward.tenant_id == ctx.tenant_id))
    if ward is None:
        raise NotFound("Ward not found")
    room = Room(tenant_id=ctx.tenant_id, **payload.model_dump())
    db.add(room)
    db.commit()
    db.refresh(room)
    return RoomOut.model_validate(room)


@router.get("/beds/availability", response_model=list[BedAvailability])
def bed_availability(
    ward_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")), db: Session = Depends(get_db)
) -> list[BedAvailability]:
    stmt = (
        select(Bed, Room, Ward)
        .join(Room, Room.id == Bed.room_id)
        .join(Ward, Ward.id == Room.ward_id)
        .where(Bed.tenant_id == ctx.tenant_id, Bed.status == "available")
    )
    if ward_id:
        stmt = stmt.where(Ward.id == ward_id)
    rows = db.execute(stmt).all()
    return [
        BedAvailability(
            bed_id=bed.id, bed_number=bed.bed_number, room_number=room.room_number,
            ward_name=ward.name, ward_id=ward.id, status=bed.status,
        )
        for bed, room, ward in rows
    ]


@router.get("/beds", response_model=list[BedOut])
def list_beds(
    ward_id: uuid.UUID | None = None,
    room_id: uuid.UUID | None = None,
    status: str | None = None,
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")), db: Session = Depends(get_db)
) -> list[BedOut]:
    stmt = select(Bed).where(Bed.tenant_id == ctx.tenant_id)
    if room_id:
        stmt = stmt.where(Bed.room_id == room_id)
    if status:
        stmt = stmt.where(Bed.status == status)
    if ward_id:
        stmt = stmt.join(Room, Room.id == Bed.room_id).where(Room.ward_id == ward_id)
    return [_bed_out(db, b) for b in db.scalars(stmt.order_by(Bed.bed_number))]


@router.post("/beds", response_model=BedOut, status_code=201)
def add_bed(
    payload: BedCreate,
    ctx: AuthContext = Depends(require_access("beds.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> BedOut:
    room = db.scalar(select(Room).where(Room.id == payload.room_id, Room.tenant_id == ctx.tenant_id))
    if room is None:
        raise NotFound("Room not found")
    bed = Bed(tenant_id=ctx.tenant_id, room_id=payload.room_id, bed_number=payload.bed_number, status="available")
    db.add(bed)
    db.commit()
    db.refresh(bed)
    return _bed_out(db, bed)


@router.post("/admissions", response_model=AdmissionOut, status_code=201)
def admit_patient(
    payload: AdmissionCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("admissions.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> AdmissionOut:
    try:
        admission = create_admission(db, ctx.tenant_id, payload, ctx.user_id)
        record_audit(
            db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="admission.created",
            resource_type="admission", resource_id=admission.id, metadata={"bed_id": str(payload.bed_id)},
            **client_meta(request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(admission)
    return AdmissionOut(**_admission_out(db, admission))


@router.get("/admissions", response_model=Page[AdmissionOut])
def list_admissions(
    params: PageParams = Depends(page_params),
    status: str | None = None,
    patient_id: uuid.UUID | None = None,
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")),
    db: Session = Depends(get_db),
) -> Page[AdmissionOut]:
    stmt = select(Admission).where(Admission.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(Admission.status == status)
    if patient_id:
        stmt = stmt.where(Admission.patient_id == patient_id)
    stmt = stmt.order_by(Admission.created_at.desc())
    page = paginate(db, stmt, params)
    page["items"] = [AdmissionOut(**_admission_out(db, a)) for a in page["items"]]
    return page


@router.get("/admissions/{admission_id}", response_model=AdmissionDetail)
def read_admission(
    admission_id: uuid.UUID,
    ctx: AuthContext = Depends(require_access("admissions.read", module="ipd")),
    db: Session = Depends(get_db),
) -> AdmissionDetail:
    admission = get_admission(db, ctx.tenant_id, admission_id)
    allocations = db.scalars(select(BedAllocation).where(BedAllocation.admission_id == admission.id))
    notes = db.scalars(select(NursingNote).where(NursingNote.admission_id == admission.id).order_by(NursingNote.recorded_at.desc()))
    meds = db.scalars(select(MedicationAdministration).where(MedicationAdministration.admission_id == admission.id))
    summary = db.scalar(select(DischargeSummary).where(DischargeSummary.admission_id == admission.id))
    return AdmissionDetail(
        **_admission_out(db, admission),
        allocations=[BedAllocationOut.model_validate(a) for a in allocations],
        nursing_notes=[NursingNoteOut.model_validate(n) for n in notes],
        medications=[MedicationAdminOut.model_validate(m) for m in meds],
        discharge_summary=DischargeOut.model_validate(summary) if summary else None,
    )


@router.post("/admissions/{admission_id}/transfer-bed", response_model=BedAllocationOut)
def transfer(
    admission_id: uuid.UUID,
    payload: TransferBedRequest,
    request: Request,
    ctx: AuthContext = Depends(require_access("admissions.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> BedAllocationOut:
    try:
        allocation = transfer_bed(db, ctx.tenant_id, admission_id, payload.bed_id)
        record_audit(
            db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="admission.bed_transferred",
            resource_type="admission", resource_id=admission_id,
            metadata={"new_bed_id": str(payload.bed_id), "reason": payload.reason}, **client_meta(request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(allocation)
    return BedAllocationOut.model_validate(allocation)


@router.post("/admissions/{admission_id}/nursing-notes", response_model=NursingNoteOut, status_code=201)
def add_nursing_note(
    admission_id: uuid.UUID,
    payload: NursingNoteCreate,
    ctx: AuthContext = Depends(require_access("nursing.notes.create", module="ipd")),
    db: Session = Depends(get_db),
) -> NursingNoteOut:
    admission = get_admission(db, ctx.tenant_id, admission_id)
    note = NursingNote(
        tenant_id=ctx.tenant_id, admission_id=admission.id, patient_id=admission.patient_id,
        nurse_id=ctx.user_id, note=payload.note, recorded_at=datetime.now(timezone.utc),
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return NursingNoteOut.model_validate(note)


@router.post("/admissions/{admission_id}/medications", response_model=MedicationAdminOut, status_code=201)
def add_medication_admin(
    admission_id: uuid.UUID,
    payload: MedicationAdminCreate,
    ctx: AuthContext = Depends(require_access("medications.administer", module="ipd")),
    db: Session = Depends(get_db),
) -> MedicationAdminOut:
    admission = get_admission(db, ctx.tenant_id, admission_id)
    record = MedicationAdministration(
        tenant_id=ctx.tenant_id, admission_id=admission.id, administered_by=ctx.user_id,
        administered_at=payload.administered_at or datetime.now(timezone.utc),
        **payload.model_dump(exclude={"administered_at"}),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return MedicationAdminOut.model_validate(record)


@router.post("/admissions/{admission_id}/discharge", response_model=DischargeOut)
def discharge_patient(
    admission_id: uuid.UUID,
    payload: DischargeCreate,
    request: Request,
    ctx: AuthContext = Depends(require_access("discharge.manage", module="ipd")),
    db: Session = Depends(get_db),
) -> DischargeOut:
    try:
        summary = discharge(db, ctx.tenant_id, admission_id, payload, ctx.user_id)
        record_audit(
            db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="admission.discharged",
            resource_type="admission", resource_id=admission_id, metadata={"finalized": payload.finalize},
            **client_meta(request),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(summary)
    return DischargeOut.model_validate(summary)
