import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class OpdToken(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "opd_tokens"
    __table_args__ = (
        UniqueConstraint("tenant_id", "branch_id", "token_date", "token_number", name="uq_opd_token_number"),
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False)
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("appointments.id", ondelete="SET NULL")
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id"), nullable=False)
    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id"), nullable=False)
    token_number: Mapped[int] = mapped_column(Integer, nullable=False)
    token_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="waiting", nullable=False)
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WaitingQueueEvent(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "waiting_queue_events"

    token_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("opd_tokens.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    performed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
