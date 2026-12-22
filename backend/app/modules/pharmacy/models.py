import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDMixin

MONEY = Numeric(14, 2)


class MedicineCategory(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "medicine_categories"
    __table_args__ = (UniqueConstraint("tenant_id", "name", name="uq_medicine_categories_tenant_name"),)

    name: Mapped[str] = mapped_column(String(120), nullable=False)


class Supplier(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "suppliers"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_person: Mapped[str | None] = mapped_column(String(150))
    phone: Mapped[str | None] = mapped_column(String(30))
    email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)


class Medicine(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "medicines"
    __table_args__ = (UniqueConstraint("tenant_id", "medicine_code", name="uq_medicines_tenant_code"),)

    medicine_code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    generic_name: Mapped[str | None] = mapped_column(String(200))
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("medicine_categories.id", ondelete="SET NULL")
    )
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    dosage_form: Mapped[str | None] = mapped_column(String(60))
    strength: Mapped[str | None] = mapped_column(String(60))
    unit: Mapped[str] = mapped_column(String(20), default="unit", nullable=False)
    reorder_level: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)


class MedicineBatch(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "medicine_batches"
    __table_args__ = (
        UniqueConstraint("tenant_id", "medicine_id", "batch_number", name="uq_medicine_batches"),
        CheckConstraint("quantity_available >= 0", name="ck_batch_quantity_non_negative"),
    )

    medicine_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicines.id"), nullable=False)
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("suppliers.id", ondelete="SET NULL"))
    purchase_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    purchase_price: Mapped[Decimal] = mapped_column(MONEY, default=0)
    selling_price: Mapped[Decimal] = mapped_column(MONEY, default=0)
    quantity_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PharmacyPurchase(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "pharmacy_purchases"
    __table_args__ = (UniqueConstraint("tenant_id", "purchase_number", name="uq_purchases_tenant_number"),)

    supplier_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("suppliers.id", ondelete="SET NULL"))
    purchase_number: Mapped[str] = mapped_column(String(40), nullable=False)
    purchase_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(MONEY, default=0)
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)


class PharmacyPurchaseItem(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "pharmacy_purchase_items"

    purchase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("pharmacy_purchases.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicines.id"), nullable=False)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("medicine_batches.id"))
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(MONEY, default=0)
    total_cost: Mapped[Decimal] = mapped_column(MONEY, default=0)


class PharmacySale(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "pharmacy_sales"
    __table_args__ = (UniqueConstraint("tenant_id", "sale_number", name="uq_sales_tenant_number"),)

    patient_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("patients.id", ondelete="SET NULL"))
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("invoices.id", ondelete="SET NULL"))
    prescription_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("prescriptions.id", ondelete="SET NULL")
    )
    sale_number: Mapped[str] = mapped_column(String(40), nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(MONEY, default=0)
    status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)


class PharmacySaleItem(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "pharmacy_sale_items"

    sale_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("pharmacy_sales.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicines.id"), nullable=False)
    batch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicine_batches.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(MONEY, default=0)
    total_amount: Mapped[Decimal] = mapped_column(MONEY, default=0)


class StockTransaction(Base, UUIDMixin, TimestampMixin, TenantMixin):
    __tablename__ = "stock_transactions"

    medicine_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicines.id"), nullable=False)
    batch_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("medicine_batches.id"), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(40), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)  # positive in, negative out
    reference_type: Mapped[str | None] = mapped_column(String(40))
    reference_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    notes: Mapped[str | None] = mapped_column(String(500))
    performed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id", ondelete="SET NULL"))
