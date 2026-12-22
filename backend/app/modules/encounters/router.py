import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.core.deps import (
    AuthContext,
    client_meta,
    require_any_permission,
    require_permission,
)
from app.core.errors import Conflict, NotFound
from app.database.session import get_db
from app.modules.encounters.models import ClinicalNote, ClinicalNoteVersion, Diagnosis, Encounter, Vitals
from app.modules.encounters.schemas import (
    ClinicalNoteCreate,
    ClinicalNoteOut,
    ClinicalNoteUpdate,
    ClinicalNoteVersionOut,
    DiagnosisCreate,
    DiagnosisOut,
    EncounterCreate,
    EncounterDetail,
    EncounterOut,
    EncounterUpdate,
    MedicalHistoryOut,
    VitalsCreate,
    VitalsOut,
)
from app.modules.encounters.service import (
    add_note,
    create_encounter,
    encounter_out,
    ensure_clinician_access,
    get_encounter,
    update_encounter,
    update_note,
)
from app.modules.ipd.models import Admission
from app.modules.laboratory.models import LabOrder
from app.modules.patients.models import Patient
from app.modules.patients.service import get_patient
from app.modules.prescriptions.models import Prescription

router = APIRouter(tags=["clinical records"])


@router.post("/encounters", response_model=EncounterOut, status_code=201)
def start_encounter(
    payload: EncounterCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> EncounterOut:
    encounter = create_encounter(
        db, ctx, branch_id=payload.branch_id, patient_id=payload.patient_id, doctor_id=payload.doctor_id,
        appointment_id=payload.appointment_id, encounter_type=payload.encounter_type,
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="encounter.created",
        resource_type="encounter", resource_id=encounter.id, **client_meta(request),
    )
    db.commit()
    db.refresh(encounter)
    return EncounterOut(**encounter_out(db, encounter))


@router.get("/encounters/{encounter_id}", response_model=EncounterDetail)
def read_encounter(
    encounter_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.read")),
    db: Session = Depends(get_db),
) -> EncounterDetail:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    vitals = db.scalars(select(Vitals).where(Vitals.encounter_id == encounter.id).order_by(Vitals.created_at.desc()))
    diagnoses = db.scalars(select(Diagnosis).where(Diagnosis.encounter_id == encounter.id))
    notes = db.scalars(select(ClinicalNote).where(ClinicalNote.encounter_id == encounter.id).order_by(ClinicalNote.created_at.desc()))
    prescriptions = db.scalars(select(Prescription).where(Prescription.encounter_id == encounter.id))
    lab_orders = db.scalars(select(LabOrder).where(LabOrder.encounter_id == encounter.id))
    return EncounterDetail(
        **encounter_out(db, encounter),
        vitals=[VitalsOut.model_validate(v) for v in vitals],
        diagnoses=[DiagnosisOut.model_validate(d) for d in diagnoses],
        notes=[ClinicalNoteOut.model_validate(n) for n in notes],
        prescriptions=[
            {"id": str(p.id), "prescription_number": p.prescription_number, "status": p.status}
            for p in prescriptions
        ],
        lab_orders=[{"id": str(o.id), "order_number": o.order_number, "status": o.status} for o in lab_orders],
    )


@router.patch("/encounters/{encounter_id}", response_model=EncounterOut)
def edit_encounter(
    encounter_id: uuid.UUID,
    payload: EncounterUpdate,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> EncounterOut:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    ensure_clinician_access(db, ctx, encounter)
    update_encounter(db, encounter, status=payload.status, encounter_type=payload.encounter_type)
    db.commit()
    db.refresh(encounter)
    return EncounterOut(**encounter_out(db, encounter))


@router.post("/encounters/{encounter_id}/vitals", response_model=VitalsOut, status_code=201)
def record_vitals(
    encounter_id: uuid.UUID,
    payload: VitalsCreate,
    ctx: AuthContext = Depends(require_any_permission("consultations.create", "nursing.notes.create")),
    db: Session = Depends(get_db),
) -> VitalsOut:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    if encounter.status != "in_progress":
        raise Conflict("Encounter is not in progress")
    vitals = Vitals(
        tenant_id=ctx.tenant_id, encounter_id=encounter.id, recorded_by=ctx.user_id,
        recorded_at=datetime.now(timezone.utc), **payload.model_dump(),
    )
    db.add(vitals)
    db.commit()
    db.refresh(vitals)
    return VitalsOut.model_validate(vitals)


@router.post("/encounters/{encounter_id}/diagnoses", response_model=DiagnosisOut, status_code=201)
def add_diagnosis(
    encounter_id: uuid.UUID,
    payload: DiagnosisCreate,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> DiagnosisOut:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    ensure_clinician_access(db, ctx, encounter)
    if encounter.status != "in_progress":
        raise Conflict("Encounter is not in progress")
    diagnosis = Diagnosis(tenant_id=ctx.tenant_id, encounter_id=encounter.id, **payload.model_dump())
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)
    return DiagnosisOut.model_validate(diagnosis)


@router.post("/encounters/{encounter_id}/notes", response_model=ClinicalNoteOut, status_code=201)
def create_note(
    encounter_id: uuid.UUID,
    payload: ClinicalNoteCreate,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> ClinicalNoteOut:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    ensure_clinician_access(db, ctx, encounter)
    note = add_note(db, encounter, payload.model_dump(), ctx.user_id)
    db.commit()
    db.refresh(note)
    return ClinicalNoteOut.model_validate(note)


@router.patch("/encounters/{encounter_id}/notes/{note_id}", response_model=ClinicalNoteOut)
def amend_note(
    encounter_id: uuid.UUID,
    note_id: uuid.UUID,
    payload: ClinicalNoteUpdate,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> ClinicalNoteOut:
    encounter = get_encounter(db, ctx.tenant_id, encounter_id)
    ensure_clinician_access(db, ctx, encounter)
    note = db.scalar(
        select(ClinicalNote).where(
            ClinicalNote.id == note_id, ClinicalNote.encounter_id == encounter.id,
            ClinicalNote.tenant_id == ctx.tenant_id,
        )
    )
    if note is None:
        raise NotFound("Clinical note not found")
    update_note(db, note, payload.model_dump(exclude_unset=True), ctx.user_id)
    db.commit()
    db.refresh(note)
    return ClinicalNoteOut.model_validate(note)


@router.get("/encounters/{encounter_id}/notes/{note_id}/versions", response_model=list[ClinicalNoteVersionOut])
def note_versions(
    encounter_id: uuid.UUID,
    note_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.read")),
    db: Session = Depends(get_db),
) -> list[ClinicalNoteVersionOut]:
    get_encounter(db, ctx.tenant_id, encounter_id)
    rows = db.scalars(
        select(ClinicalNoteVersion).where(
            ClinicalNoteVersion.clinical_note_id == note_id, ClinicalNoteVersion.tenant_id == ctx.tenant_id
        )
    )
    return [ClinicalNoteVersionOut.model_validate(v) for v in rows]


@router.get("/patients/{patient_id}/medical-history", response_model=MedicalHistoryOut)
def medical_history(
    patient_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("patients.read")),
    db: Session = Depends(get_db),
) -> MedicalHistoryOut:
    patient = get_patient(db, ctx.tenant_id, patient_id)
    encounters = db.scalars(
        select(Encounter).where(Encounter.tenant_id == ctx.tenant_id, Encounter.patient_id == patient_id)
        .order_by(Encounter.created_at.desc())
    )
    prescriptions = db.scalars(
        select(Prescription).where(Prescription.tenant_id == ctx.tenant_id, Prescription.patient_id == patient_id)
    )
    lab_orders = db.scalars(
        select(LabOrder).where(LabOrder.tenant_id == ctx.tenant_id, LabOrder.patient_id == patient_id)
    )
    admissions = db.scalars(
        select(Admission).where(Admission.tenant_id == ctx.tenant_id, Admission.patient_id == patient_id)
    )
    return MedicalHistoryOut(
        patient_id=patient.id,
        encounters=[
            {
                "id": str(e.id), "encounter_number": e.encounter_number, "status": e.status,
                "started_at": e.started_at.isoformat() if e.started_at else None,
                "diagnoses": [
                    {"name": d.diagnosis_name, "code": d.diagnosis_code}
                    for d in db.scalars(select(Diagnosis).where(Diagnosis.encounter_id == e.id))
                ],
            }
            for e in encounters
        ],
        prescriptions=[
            {"id": str(p.id), "number": p.prescription_number, "status": p.status, "created_at": p.created_at.isoformat()}
            for p in prescriptions
        ],
        lab_orders=[
            {"id": str(o.id), "number": o.order_number, "status": o.status, "ordered_at": o.created_at.isoformat()}
            for o in lab_orders
        ],
        admissions=[
            {"id": str(a.id), "number": a.admission_number, "status": a.status, "admission_date": a.admission_date.isoformat()}
            for a in admissions
        ],
    )
