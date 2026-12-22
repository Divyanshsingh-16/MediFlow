import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.common.schemas import ORMModel


class InvoiceItemCreate(BaseModel):
    item_type: str = "service"
    description: str = Field(min_length=1, max_length=255)
    quantity: Decimal = Field(default=Decimal("1"), gt=0)
    unit_price: Decimal = Field(default=Decimal("0"), ge=0)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)


class InvoiceCreate(BaseModel):
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None = None
    admission_id: uuid.UUID | None = None
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    tax_amount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None
    items: list[InvoiceItemCreate] = Field(min_length=1)


class InvoiceItemOut(ORMModel):
    id: uuid.UUID
    item_type: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    payment_method: str = "cash"
    transaction_reference: str | None = None


class PaymentOut(ORMModel):
    id: uuid.UUID
    invoice_id: uuid.UUID
    receipt_number: str
    amount: Decimal
    payment_method: str
    transaction_reference: str | None = None
    status: str
    received_by: uuid.UUID | None = None
    paid_at: datetime | None = None
    created_at: datetime


class RefundCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    reason: str = Field(min_length=3)


class RefundOut(ORMModel):
    id: uuid.UUID
    payment_id: uuid.UUID
    amount: Decimal
    reason: str
    status: str
    approved_by: uuid.UUID | None = None
    refunded_at: datetime | None = None
    created_at: datetime


class InvoiceOut(BaseModel):
    id: uuid.UUID
    invoice_number: str
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    encounter_id: uuid.UUID | None = None
    admission_id: uuid.UUID | None = None
    invoice_date: date
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    balance_amount: Decimal
    status: str
    notes: str | None = None
    created_at: datetime
    items: list[InvoiceItemOut] = []
    payments: list[PaymentOut] = []
    refunds: list[RefundOut] = []
