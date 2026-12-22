import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class LabTest(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_tests"
    __table_args__ = (UniqueConstraint("tenant_id", "test_code", name="uq_lab_tests_tenant_code"),)

    test_code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    sample_type: Mapped[str | None] = mapped_column(String(50))
    turnaround_time: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class LabOrder(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_orders"
    __table_args__ = (UniqueConstraint("tenant_id", "order_number", name="uq_lab_orders_tenant_number"),)

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("patients.id"), nullable=False)
    encounter_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("encounters.id", ondelete="SET NULL"))
    doctor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("doctors.id", ondelete="SET NULL"))
    order_number: Mapped[str] = mapped_column(String(40), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="routine", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="ordered", nullable=False)
    ordered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LabOrderItem(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_order_items"

    order_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("lab_orders.id", ondelete="CASCADE"), nullable=False)
    lab_test_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("lab_tests.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="ordered", nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)


class LabSample(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_samples"

    order_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lab_order_items.id", ondelete="CASCADE"), nullable=False
    )
    sample_number: Mapped[str] = mapped_column(String(40), nullable=False)
    sample_type: Mapped[str | None] = mapped_column(String(50))
    collected_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="collected", nullable=False)


class LabResult(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_results"

    order_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lab_order_items.id", ondelete="CASCADE"), nullable=False
    )
    result_value: Mapped[str] = mapped_column(Text, nullable=False)
    result_unit: Mapped[str | None] = mapped_column(String(40))
    reference_range: Mapped[str | None] = mapped_column(String(120))
    interpretation: Mapped[str | None] = mapped_column(String(60))
    entered_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    released_to_patient: Mapped[bool] = mapped_column(default=False, nullable=False)


class LabResultAmendment(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_result_amendments"

    lab_result_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lab_results.id", ondelete="CASCADE"), nullable=False
    )
    previous_value: Mapped[str] = mapped_column(Text, nullable=False)
    new_value: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    amended_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))


class LabResultFile(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "lab_result_files"

    lab_result_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lab_results.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
