import uuid
from datetime import date, datetime, time, timedelta

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.common.numbers import next_number
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.modules.appointments.models import Appointment
from app.modules.appointments.schemas import AppointmentCreate
from app.modules.doctors.models import Doctor, DoctorSchedule
from app.modules.patients.models import Patient
from app.modules.users.models import User

ACTIVE_STATUSES = ("booked", "checked_in", "in_consultation")


def get_appointment(db: Session, tenant_id: uuid.UUID, appointment_id: uuid.UUID) -> Appointment:
    appointment = db.scalar(
        select(Appointment).where(Appointment.id == appointment_id, Appointment.tenant_id == tenant_id)
    )
    if appointment is None:
        raise NotFound("Appointment not found")
    return appointment


def lock_doctor(db: Session, tenant_id: uuid.UUID, doctor_id: uuid.UUID) -> Doctor:
    """Lock the doctor row so concurrent bookings for the same doctor serialise (PostgreSQL)."""
    doctor = db.scalar(
        select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == tenant_id).with_for_update()
    )
    if doctor is None:
        raise NotFound("Doctor not found")
    return doctor


def ensure_no_conflict(
    db: Session,
    tenant_id: uuid.UUID,
    doctor_id: uuid.UUID,
    appointment_date: date,
    start_time: time,
    end_time: time,
    exclude_id: uuid.UUID | None = None,
) -> None:
    lock_doctor(db, tenant_id, doctor_id)
    stmt = select(Appointment).where(
        Appointment.tenant_id == tenant_id,
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status.in_(ACTIVE_STATUSES),
        Appointment.start_time < end_time,
        Appointment.end_time > start_time,
    )
    if exclude_id:
        stmt = stmt.where(Appointment.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise Conflict("The doctor already has an appointment in this slot")


def create_appointment(db: Session, tenant_id: uuid.UUID, payload: AppointmentCreate, created_by: uuid.UUID) -> Appointment:
    patient = db.scalar(select(Patient).where(Patient.id == payload.patient_id, Patient.tenant_id == tenant_id))
    if patient is None:
        raise NotFound("Patient not found")
    ensure_no_conflict(
        db, tenant_id, payload.doctor_id, payload.appointment_date, payload.start_time, payload.end_time
    )
    if payload.appointment_date < date.today():
        raise ValidationFailed("Cannot book an appointment in the past")
    appointment = Appointment(
        tenant_id=tenant_id,
        appointment_number=next_number(db, tenant_id, "appointment", "APT"),
        created_by=created_by,
        **payload.model_dump(),
    )
    db.add(appointment)
    db.flush()
    return appointment


def availability(db: Session, tenant_id: uuid.UUID, doctor_id: uuid.UUID, branch_id: uuid.UUID, day: date) -> list[dict]:
    doctor = db.scalar(select(Doctor).where(Doctor.id == doctor_id, Doctor.tenant_id == tenant_id))
    if doctor is None:
        raise NotFound("Doctor not found")
    schedules = list(
        db.scalars(
            select(DoctorSchedule).where(
                DoctorSchedule.doctor_id == doctor_id,
                DoctorSchedule.branch_id == branch_id,
                DoctorSchedule.weekday == day.weekday(),
                (DoctorSchedule.effective_from.is_(None)) | (DoctorSchedule.effective_from <= day),
                (DoctorSchedule.effective_until.is_(None)) | (DoctorSchedule.effective_until >= day),
            )
        )
    )
    booked = list(
        db.scalars(
            select(Appointment).where(
                Appointment.tenant_id == tenant_id,
                Appointment.doctor_id == doctor_id,
                Appointment.appointment_date == day,
                Appointment.status.in_(ACTIVE_STATUSES),
            )
        )
    )
    slots: list[dict] = []
    for schedule in schedules:
        cursor = datetime.combine(day, schedule.start_time)
        end = datetime.combine(day, schedule.end_time)
        while cursor + timedelta(minutes=schedule.slot_duration_minutes) <= end:
            slot_start, slot_end = cursor.time(), (cursor + timedelta(minutes=schedule.slot_duration_minutes)).time()
            taken = any(a.start_time < slot_end and a.end_time > slot_start for a in booked)
            slots.append({"start_time": slot_start, "end_time": slot_end, "available": not taken})
            cursor += timedelta(minutes=schedule.slot_duration_minutes)
    return slots


def appointment_out(db: Session, appointment: Appointment) -> dict:
    patient = db.get(Patient, appointment.patient_id)
    doctor = db.get(Doctor, appointment.doctor_id)
    doctor_user = db.get(User, doctor.user_id) if doctor else None
    return {
        "id": appointment.id,
        "appointment_number": appointment.appointment_number,
        "branch_id": appointment.branch_id,
        "patient_id": appointment.patient_id,
        "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "",
        "patient_number": patient.patient_number if patient else "",
        "doctor_id": appointment.doctor_id,
        "doctor_name": doctor_user.full_name if doctor_user else "",
        "appointment_date": appointment.appointment_date,
        "start_time": appointment.start_time,
        "end_time": appointment.end_time,
        "appointment_type": appointment.appointment_type,
        "status": appointment.status,
        "booking_source": appointment.booking_source,
        "reason": appointment.reason,
    }
