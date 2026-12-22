import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class PatientPortalAccount(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "patient_portal_accounts"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_portal_tenant_user"),
        UniqueConstraint("tenant_id", "patient_id", name="uq_portal_tenant_patient"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    invited_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    linked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PatientCorrectionRequest(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "patient_correction_requests"

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    field_name: Mapped[str] = mapped_column(String(60), nullable=False)
    current_value: Mapped[str | None] = mapped_column(String(500))
    requested_value: Mapped[str] = mapped_column(String(500), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_notes: Mapped[str | None] = mapped_column(String(500))
