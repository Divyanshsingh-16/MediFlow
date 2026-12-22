import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class CategoryOut(ORMModel):
    id: uuid.UUID
    name: str


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


class SupplierOut(ORMModel):
    id: uuid.UUID
    name: str
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


class MedicineCreate(BaseModel):
    medicine_code: str | None = None
    name: str = Field(min_length=1, max_length=200)
    generic_name: str | None = None
    category_id: uuid.UUID | None = None
    manufacturer: str | None = None
    dosage_form: str | None = None
    strength: str | None = None
    unit: str = "unit"
    reorder_level: int = Field(default=10, ge=0)


class MedicineUpdate(BaseModel):
    name: str | None = None
    generic_name: str | None = None
    category_id: uuid.UUID | None = None
    manufacturer: str | None = None
    dosage_form: str | None = None
    strength: str | None = None
    unit: str | None = None
    reorder_level: int | None = None
    is_active: bool | None = None


class MedicineOut(BaseModel):
    id: uuid.UUID
    medicine_code: str
    name: str
    generic_name: str | None = None
    category_id: uuid.UUID | None = None
    category_name: str | None = None
    manufacturer: str | None = None
    dosage_form: str | None = None
    strength: str | None = None
    unit: str
    reorder_level: int
    is_active: bool
    stock_available: int = 0


class BatchOut(BaseModel):
    id: uuid.UUID
    medicine_id: uuid.UUID
    medicine_name: str
    batch_number: str
    supplier_id: uuid.UUID | None = None
    purchase_date: date | None = None
    expiry_date: date
    purchase_price: Decimal
    selling_price: Decimal
    quantity_received: int
    quantity_available: int
    is_expired: bool = False


class PurchaseItemCreate(BaseModel):
    medicine_id: uuid.UUID
    batch_number: str = Field(min_length=1, max_length=80)
    expiry_date: date
    quantity: int = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)
    selling_price: Decimal = Field(ge=0)


class PurchaseCreate(BaseModel):
    supplier_id: uuid.UUID | None = None
    purchase_date: date | None = None
    items: list[PurchaseItemCreate] = Field(min_length=1)


class PurchaseItemOut(ORMModel):
    id: uuid.UUID
    medicine_id: uuid.UUID
    batch_id: uuid.UUID | None = None
    quantity: int
    unit_cost: Decimal
    total_cost: Decimal


class PurchaseOut(BaseModel):
    id: uuid.UUID
    purchase_number: str
    supplier_id: uuid.UUID | None = None
    purchase_date: date
    total_amount: Decimal
    status: str
    items: list[PurchaseItemOut] = []


class SaleItemCreate(BaseModel):
    batch_id: uuid.UUID
    quantity: int = Field(gt=0)


class SaleCreate(BaseModel):
    patient_id: uuid.UUID | None = None
    items: list[SaleItemCreate] = Field(min_length=1)


class SaleItemOut(ORMModel):
    id: uuid.UUID
    medicine_id: uuid.UUID
    batch_id: uuid.UUID
    quantity: int
    unit_price: Decimal
    total_amount: Decimal


class SaleOut(BaseModel):
    id: uuid.UUID
    sale_number: str
    patient_id: uuid.UUID | None = None
    invoice_id: uuid.UUID | None = None
    prescription_id: uuid.UUID | None = None
    sale_date: date
    total_amount: Decimal
    status: str
    items: list[SaleItemOut] = []


class DispenseRequest(BaseModel):
    prescription_id: uuid.UUID
    create_invoice: bool = True


class DispenseResult(BaseModel):
    sale: SaleOut
    invoice_id: uuid.UUID | None = None
    prescription_status: str


class StockAdjustmentCreate(BaseModel):
    batch_id: uuid.UUID
    quantity: int
    reason: str = Field(min_length=3, max_length=500)


class StockSummary(BaseModel):
    medicine_id: uuid.UUID
    medicine_name: str
    total_available: int
    reorder_level: int
    batches: int


class LowStockItem(BaseModel):
    medicine_id: uuid.UUID
    name: str
    total_available: int
    reorder_level: int


class StockTransactionOut(ORMModel):
    id: uuid.UUID
    medicine_id: uuid.UUID
    batch_id: uuid.UUID
    transaction_type: str
    quantity: int
    reference_type: str | None = None
    reference_id: uuid.UUID | None = None
    performed_by: uuid.UUID | None = None
    created_at: datetime
