import uuid
from datetime import date, time

from sqlalchemy import Date, ForeignKey, String, Text, Time, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Appointment(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "appointments"
    __table_args__ = (UniqueConstraint("tenant_id", "appointment_number", name="uq_appointments_tenant_number"),)

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id"), nullable=False)
    appointment_number: Mapped[str] = mapped_column(String(40), nullable=False)
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    appointment_type: Mapped[str] = mapped_column(String(30), default="opd", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="booked", nullable=False)
    booking_source: Mapped[str] = mapped_column(String(30), default="reception", nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
