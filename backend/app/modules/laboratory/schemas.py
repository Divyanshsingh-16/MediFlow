import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class LabTestCreate(BaseModel):
    test_code: str | None = None
    name: str = Field(min_length=1, max_length=200)
    category: str | None = None
    description: str | None = None
    price: Decimal = Decimal("0")
    sample_type: str | None = None
    turnaround_time: str | None = None


class LabTestUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    description: str | None = None
    price: Decimal | None = None
    sample_type: str | None = None
    turnaround_time: str | None = None
    is_active: bool | None = None


class LabTestOut(ORMModel):
    id: uuid.UUID
    test_code: str
    name: str
    category: str | None = None
    description: str | None = None
    price: Decimal
    sample_type: str | None = None
    turnaround_time: str | None = None
    is_active: bool


class LabOrderCreate(BaseModel):
    patient_id: uuid.UUID
    encounter_id: uuid.UUID | None = None
    doctor_id: uuid.UUID | None = None
    priority: str = "routine"
    test_ids: list[uuid.UUID] = Field(min_length=1)


class SampleOut(ORMModel):
    id: uuid.UUID
    order_item_id: uuid.UUID
    sample_number: str
    sample_type: str | None = None
    collected_by: uuid.UUID | None = None
    collected_at: datetime | None = None
    status: str


class LabResultOut(ORMModel):
    id: uuid.UUID
    order_item_id: uuid.UUID
    result_value: str
    result_unit: str | None = None
    reference_range: str | None = None
    interpretation: str | None = None
    entered_by: uuid.UUID | None = None
    verified_by: uuid.UUID | None = None
    verified_at: datetime | None = None
    status: str
    released_to_patient: bool


class LabOrderItemOut(BaseModel):
    id: uuid.UUID
    lab_test_id: uuid.UUID
    test_code: str
    test_name: str
    status: str
    price: Decimal
    sample: SampleOut | None = None
    result: LabResultOut | None = None


class LabOrderOut(BaseModel):
    id: uuid.UUID
    order_number: str
    patient_id: uuid.UUID
    patient_name: str
    encounter_id: uuid.UUID | None = None
    doctor_id: uuid.UUID | None = None
    priority: str
    status: str
    ordered_at: datetime | None = None
    created_at: datetime
    items: list[LabOrderItemOut] = []


class SampleCollectRequest(BaseModel):
    order_item_id: uuid.UUID
    sample_type: str | None = None


class LabResultCreate(BaseModel):
    order_item_id: uuid.UUID
    result_value: str = Field(min_length=1)
    result_unit: str | None = None
    reference_range: str | None = None
    interpretation: str | None = None


class LabResultUpdate(BaseModel):
    result_value: str = Field(min_length=1)
    result_unit: str | None = None
    reference_range: str | None = None
    interpretation: str | None = None
    reason: str | None = None


class AmendmentOut(ORMModel):
    id: uuid.UUID
    lab_result_id: uuid.UUID
    previous_value: str
    new_value: str
    reason: str | None = None
    amended_by: uuid.UUID | None = None
    created_at: datetime
