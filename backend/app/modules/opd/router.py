import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.numbers import next_sequence
from app.core.deps import AuthContext, client_meta, enforce_branch, require_permission
from app.core.errors import Conflict, NotFound
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.doctors.models import Doctor
from app.modules.opd.models import OpdToken, WaitingQueueEvent
from app.modules.opd.schemas import QueueEventOut, TokenCreate, TokenOut
from app.modules.patients.models import Patient
from app.modules.users.models import User

router = APIRouter(prefix="/opd", tags=["opd"])


def _token_out(db: Session, token: OpdToken) -> TokenOut:
    patient = db.get(Patient, token.patient_id)
    doctor = db.get(Doctor, token.doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    queue_position = None
    if token.status == "waiting":
        queue_position = (
            db.scalar(
                select(func.count(OpdToken.id)).where(
                    OpdToken.tenant_id == token.tenant_id,
                    OpdToken.branch_id == token.branch_id,
                    OpdToken.token_date == token.token_date,
                    OpdToken.doctor_id == token.doctor_id,
                    OpdToken.status == "waiting",
                    OpdToken.token_number <= token.token_number,
                )
            )
            or 0
        )
    return TokenOut(
        id=token.id,
        token_number=token.token_number,
        token_date=token.token_date,
        branch_id=token.branch_id,
        appointment_id=token.appointment_id,
        patient_id=token.patient_id,
        patient_name=f"{patient.first_name} {patient.last_name}" if patient else "",
        doctor_id=token.doctor_id,
        doctor_name=doctor_user.full_name if doctor_user else "",
        status=token.status,
        queue_position=queue_position,
        called_at=token.called_at,
        completed_at=token.completed_at,
    )


def _get_token(db: Session, tenant_id: uuid.UUID, token_id: uuid.UUID) -> OpdToken:
    token = db.scalar(select(OpdToken).where(OpdToken.id == token_id, OpdToken.tenant_id == tenant_id))
    if token is None:
        raise NotFound("Token not found")
    return token


def _event(db: Session, token: OpdToken, event_type: str, user_id: uuid.UUID) -> None:
    db.add(WaitingQueueEvent(tenant_id=token.tenant_id, token_id=token.id, event_type=event_type, performed_by=user_id))


@router.post("/tokens", response_model=TokenOut, status_code=201)
def create_token(
    payload: TokenCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("appointments.create")),
    db: Session = Depends(get_db),
) -> TokenOut:
    enforce_branch(ctx, payload.branch_id)
    patient = db.scalar(select(Patient).where(Patient.id == payload.patient_id, Patient.tenant_id == ctx.tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    doctor = db.scalar(select(Doctor).where(Doctor.id == payload.doctor_id, Doctor.tenant_id == ctx.tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    appointment = None
    if payload.appointment_id:
        appointment = db.scalar(
            select(Appointment).where(
                Appointment.id == payload.appointment_id, Appointment.tenant_id == ctx.tenant_id
            )
        )
        if appointment is None:
            raise NotFound("Appointment not found")
        if appointment.patient_id != payload.patient_id or appointment.doctor_id != payload.doctor_id:
            raise Conflict("Appointment does not match the patient and doctor")
        if appointment.status == "cancelled":
            raise Conflict("Cannot create a token for a cancelled appointment")
        appointment.status = "checked_in"

    token_date = date.today()
    number = next_sequence(db, ctx.tenant_id, f"opd-{payload.branch_id}-{token_date.isoformat()}")
    token = OpdToken(
        tenant_id=ctx.tenant_id,
        branch_id=payload.branch_id,
        appointment_id=payload.appointment_id,
        patient_id=payload.patient_id,
        doctor_id=payload.doctor_id,
        token_number=number,
        token_date=token_date,
        status="waiting",
    )
    db.add(token)
    db.flush()
    _event(db, token, "created", ctx.user_id)
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="opd.token_created",
        resource_type="opd_token", resource_id=token.id, **client_meta(request),
    )
    db.commit()
    db.refresh(token)
    return _token_out(db, token)


@router.get("/queue", response_model=list[TokenOut])
def queue(
    token_date: date = Query(default_factory=date.today, alias="date"),
    doctor_id: uuid.UUID | None = None,
    branch_id: uuid.UUID | None = None,
    status: str | None = None,
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> list[TokenOut]:
    stmt = select(OpdToken).where(OpdToken.tenant_id == ctx.tenant_id, OpdToken.token_date == token_date)
    if doctor_id:
        stmt = stmt.where(OpdToken.doctor_id == doctor_id)
    if branch_id:
        stmt = stmt.where(OpdToken.branch_id == branch_id)
    if ctx.branch_id:
        stmt = stmt.where(OpdToken.branch_id == ctx.branch_id)
    if status:
        stmt = stmt.where(OpdToken.status == status)
    return [_token_out(db, t) for t in db.scalars(stmt.order_by(OpdToken.token_number))]


@router.post("/tokens/{token_id}/call", response_model=TokenOut)
def call_token(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> TokenOut:
    token = _get_token(db, ctx.tenant_id, token_id)
    if token.status not in {"waiting", "skipped"}:
        raise Conflict(f"Cannot call a token that is {token.status}")
    token.status = "called"
    token.called_at = datetime.now(timezone.utc)
    _event(db, token, "called", ctx.user_id)
    db.commit()
    db.refresh(token)
    return _token_out(db, token)


@router.post("/tokens/{token_id}/start", response_model=TokenOut)
def start_consultation(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> TokenOut:
    token = _get_token(db, ctx.tenant_id, token_id)
    if token.status != "called":
        raise Conflict("Token must be called first")
    token.status = "in_consultation"
    _event(db, token, "consultation_started", ctx.user_id)
    db.commit()
    db.refresh(token)
    return _token_out(db, token)


@router.post("/tokens/{token_id}/complete", response_model=TokenOut)
def complete_token(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> TokenOut:
    token = _get_token(db, ctx.tenant_id, token_id)
    if token.status not in {"called", "in_consultation"}:
        raise Conflict("Token is not in consultation")
    token.status = "completed"
    token.completed_at = datetime.now(timezone.utc)
    _event(db, token, "completed", ctx.user_id)
    db.commit()
    db.refresh(token)
    return _token_out(db, token)


@router.post("/tokens/{token_id}/skip", response_model=TokenOut)
def skip_token(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("consultations.create")),
    db: Session = Depends(get_db),
) -> TokenOut:
    token = _get_token(db, ctx.tenant_id, token_id)
    if token.status not in {"waiting", "called"}:
        raise Conflict(f"Cannot skip a token that is {token.status}")
    token.status = "skipped"
    _event(db, token, "skipped", ctx.user_id)
    db.commit()
    db.refresh(token)
    return _token_out(db, token)


@router.get("/tokens/{token_id}/events", response_model=list[QueueEventOut])
def token_events(
    token_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> list[QueueEventOut]:
    token = _get_token(db, ctx.tenant_id, token_id)
    rows = db.scalars(select(WaitingQueueEvent).where(WaitingQueueEvent.token_id == token.id))
    return [QueueEventOut.model_validate(e) for e in rows]
