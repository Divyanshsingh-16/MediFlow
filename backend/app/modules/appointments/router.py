import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.common.audit import record_audit
from app.common.pagination import PageParams, apply_sort, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, client_meta, require_permission
from app.database.session import get_db
from app.modules.appointments.models import Appointment
from app.modules.appointments.schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentReschedule,
    AppointmentUpdate,
    AvailabilitySlot,
    CancelRequest,
)
from app.modules.appointments.service import (
    appointment_out,
    availability,
    create_appointment,
    ensure_no_conflict,
    get_appointment,
)
from app.modules.notifications.service import notify

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.get("/availability", response_model=list[AvailabilitySlot])
def get_availability(
    doctor_id: uuid.UUID,
    branch_id: uuid.UUID,
    day: date = Query(..., alias="date"),
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> list[AvailabilitySlot]:
    return [AvailabilitySlot(**slot) for slot in availability(db, ctx.tenant_id, doctor_id, branch_id, day)]


@router.get("", response_model=Page[AppointmentOut])
def list_appointments(
    params: PageParams = Depends(page_params),
    status: str | None = Query(None),
    doctor_id: uuid.UUID | None = Query(None),
    patient_id: uuid.UUID | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> Page[AppointmentOut]:
    stmt = select(Appointment).where(Appointment.tenant_id == ctx.tenant_id)
    if status:
        stmt = stmt.where(Appointment.status == status)
    if doctor_id:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)
    if patient_id:
        stmt = stmt.where(Appointment.patient_id == patient_id)
    if date_from:
        stmt = stmt.where(Appointment.appointment_date >= date_from)
    if date_to:
        stmt = stmt.where(Appointment.appointment_date <= date_to)
    if ctx.branch_id:
        stmt = stmt.where(Appointment.branch_id == ctx.branch_id)
    stmt = apply_sort(stmt, Appointment, params, {"appointment_date", "created_at"}, Appointment.created_at)
    page = paginate(db, stmt, params)
    page["items"] = [appointment_out(db, a) for a in page["items"]]
    return page


@router.post("", response_model=AppointmentOut, status_code=201)
def book_appointment(
    payload: AppointmentCreate,
    request: Request,
    ctx: AuthContext = Depends(require_permission("appointments.create")),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    from app.core.deps import enforce_branch

    enforce_branch(ctx, payload.branch_id)
    appointment = create_appointment(db, ctx.tenant_id, payload, ctx.user_id)
    notify(
        db, tenant_id=ctx.tenant_id, title="Appointment booked",
        message=f"Appointment {appointment.appointment_number} scheduled for {appointment.appointment_date}.",
        notification_type="appointment_confirmation", metadata={"appointment_id": str(appointment.id)},
    )
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="appointment.created",
        resource_type="appointment", resource_id=appointment.id, **client_meta(request),
    )
    db.commit()
    db.refresh(appointment)
    return AppointmentOut(**appointment_out(db, appointment))


@router.get("/{appointment_id}", response_model=AppointmentOut)
def read_appointment(
    appointment_id: uuid.UUID,
    ctx: AuthContext = Depends(require_permission("appointments.read")),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    return AppointmentOut(**appointment_out(db, get_appointment(db, ctx.tenant_id, appointment_id)))


@router.patch("/{appointment_id}", response_model=AppointmentOut)
def update_appointment(
    appointment_id: uuid.UUID,
    payload: AppointmentUpdate,
    ctx: AuthContext = Depends(require_permission("appointments.create")),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appointment = get_appointment(db, ctx.tenant_id, appointment_id)
    allowed = {"booked", "checked_in", "in_consultation", "completed", "cancelled", "no_show"}
    if payload.status is not None:
        if payload.status not in allowed:
            from app.core.errors import ValidationFailed

            raise ValidationFailed("Invalid appointment status")
        appointment.status = payload.status
    if payload.reason is not None:
        appointment.reason = payload.reason
    db.commit()
    db.refresh(appointment)
    return AppointmentOut(**appointment_out(db, appointment))


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: uuid.UUID,
    payload: CancelRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("appointments.create")),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appointment = get_appointment(db, ctx.tenant_id, appointment_id)
    if appointment.status in {"completed", "cancelled"}:
        from app.core.errors import Conflict

        raise Conflict(f"Cannot cancel an appointment that is {appointment.status}")
    appointment.status = "cancelled"
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="appointment.cancelled",
        resource_type="appointment", resource_id=appointment.id, metadata={"reason": payload.reason},
        **client_meta(request),
    )
    db.commit()
    db.refresh(appointment)
    return AppointmentOut(**appointment_out(db, appointment))


@router.post("/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(
    appointment_id: uuid.UUID,
    payload: AppointmentReschedule,
    request: Request,
    ctx: AuthContext = Depends(require_permission("appointments.reschedule")),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appointment = get_appointment(db, ctx.tenant_id, appointment_id)
    if appointment.status in {"completed", "cancelled"}:
        from app.core.errors import Conflict

        raise Conflict(f"Cannot reschedule an appointment that is {appointment.status}")
    ensure_no_conflict(
        db, ctx.tenant_id, appointment.doctor_id, payload.appointment_date, payload.start_time,
        payload.end_time, exclude_id=appointment.id,
    )
    appointment.appointment_date = payload.appointment_date
    appointment.start_time = payload.start_time
    appointment.end_time = payload.end_time
    appointment.status = "booked"
    record_audit(
        db, tenant_id=ctx.tenant_id, actor_user_id=ctx.user_id, action="appointment.rescheduled",
        resource_type="appointment", resource_id=appointment.id,
        metadata={"date": str(payload.appointment_date), "start": str(payload.start_time)},
        **client_meta(request),
    )
    db.commit()
    db.refresh(appointment)
    return AppointmentOut(**appointment_out(db, appointment))
