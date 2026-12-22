import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Encounter(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "encounters"
    __table_args__ = (UniqueConstraint("tenant_id", "encounter_number", name="uq_encounters_tenant_number"),)

    branch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("branches.id"), nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id"), nullable=False)
    doctor_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("doctors.id"), nullable=False)
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("appointments.id", ondelete="SET NULL"), unique=True
    )
    encounter_number: Mapped[str] = mapped_column(String(40), nullable=False)
    encounter_type: Mapped[str] = mapped_column(String(30), default="opd", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="in_progress", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Vitals(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "vitals"

    encounter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False)
    height: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    weight: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    pulse: Mapped[int | None] = mapped_column(Integer)
    blood_pressure_systolic: Mapped[int | None] = mapped_column(Integer)
    blood_pressure_diastolic: Mapped[int | None] = mapped_column(Integer)
    respiratory_rate: Mapped[int | None] = mapped_column(Integer)
    oxygen_saturation: Mapped[int | None] = mapped_column(Integer)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Diagnosis(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "diagnoses"

    encounter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False)
    diagnosis_code: Mapped[str | None] = mapped_column(String(30))
    diagnosis_name: Mapped[str] = mapped_column(String(255), nullable=False)
    diagnosis_type: Mapped[str] = mapped_column(String(30), default="primary", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class ClinicalNote(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "clinical_notes"

    encounter_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False)
    chief_complaint: Mapped[str | None] = mapped_column(Text)
    history_of_present_illness: Mapped[str | None] = mapped_column(Text)
    examination: Mapped[str | None] = mapped_column(Text)
    assessment: Mapped[str | None] = mapped_column(Text)
    treatment_plan: Mapped[str | None] = mapped_column(Text)
    follow_up_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))


class ClinicalNoteVersion(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "clinical_note_versions"

    clinical_note_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("clinical_notes.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_content: Mapped[str] = mapped_column(Text, nullable=False)
    changed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
