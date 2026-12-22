import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Ward(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "wards"
    __table_args__ = (UniqueConstraint("tenant_id", "branch_id", "name", name="uq_wards_tenant_branch_name"),)

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    ward_type: Mapped[str | None] = mapped_column(String(60))
    floor: Mapped[str | None] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class Room(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "rooms"
    __table_args__ = (UniqueConstraint("tenant_id", "ward_id", "room_number", name="uq_rooms_ward_number"),)

    ward_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("wards.id", ondelete="CASCADE"), nullable=False)
    room_number: Mapped[str] = mapped_column(String(30), nullable=False)
    room_type: Mapped[str | None] = mapped_column(String(60))
    capacity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class Bed(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "beds"
    __table_args__ = (UniqueConstraint("tenant_id", "room_id", "bed_number", name="uq_beds_room_number"),)

    room_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    bed_number: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)


class Admission(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "admissions"
    __table_args__ = (UniqueConstraint("tenant_id", "admission_number", name="uq_admissions_tenant_number"),)

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id"), nullable=False)
    attending_doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id"), nullable=False)
    admission_number: Mapped[str] = mapped_column(String(40), nullable=False)
    admission_type: Mapped[str] = mapped_column(String(30), default="planned", nullable=False)
    admission_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expected_discharge_date: Mapped[date | None] = mapped_column(Date)
    actual_discharge_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="admitted", nullable=False)
    admission_reason: Mapped[str | None] = mapped_column(Text)
    admitted_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))


class BedAllocation(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "bed_allocations"
    __table_args__ = (
        Index(
            "uq_bed_allocations_active_bed",
            "bed_id",
            unique=True,
            postgresql_where=text("released_at IS NULL"),
            sqlite_where=text("released_at IS NULL"),
        ),
    )

    admission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("admissions.id", ondelete="CASCADE"), nullable=False)
    bed_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("beds.id"), nullable=False)
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)


class NursingNote(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "nursing_notes"

    admission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("admissions.id", ondelete="CASCADE"), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id"), nullable=False)
    nurse_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MedicationAdministration(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "medication_administrations"

    admission_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("admissions.id", ondelete="CASCADE"), nullable=False)
    prescription_item_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("prescription_items.id", ondelete="SET NULL")
    )
    administered_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    administered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="given", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class DischargeSummary(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "discharge_summaries"

    admission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("admissions.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    diagnosis: Mapped[str | None] = mapped_column(Text)
    treatment_given: Mapped[str | None] = mapped_column(Text)
    discharge_medications: Mapped[str | None] = mapped_column(Text)
    follow_up_instructions: Mapped[str | None] = mapped_column(Text)
    prepared_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
