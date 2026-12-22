import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class PrescriptionItemCreate(BaseModel):
    medicine_id: uuid.UUID | None = None
    medicine_name: str = Field(min_length=1, max_length=200)
    dosage: str = Field(min_length=1, max_length=100)
    route: str | None = None
    frequency: str | None = None
    duration: str | None = None
    quantity: int = Field(default=1, ge=1)
    instructions: str | None = None


class PrescriptionCreate(BaseModel):
    patient_id: uuid.UUID
    encounter_id: uuid.UUID
    instructions: str | None = None
    released_to_patient: bool = False
    items: list[PrescriptionItemCreate] = Field(min_length=1)


class PrescriptionItemOut(ORMModel):
    id: uuid.UUID
    medicine_id: uuid.UUID | None = None
    medicine_name: str
    dosage: str
    route: str | None = None
    frequency: str | None = None
    duration: str | None = None
    quantity: int
    dispensed_quantity: int
    instructions: str | None = None


class PrescriptionOut(BaseModel):
    id: uuid.UUID
    prescription_number: str
    patient_id: uuid.UUID
    patient_name: str
    encounter_id: uuid.UUID
    doctor_id: uuid.UUID
    doctor_name: str
    status: str
    instructions: str | None = None
    released_to_patient: bool
    created_at: datetime
    items: list[PrescriptionItemOut] = []


class ReleaseUpdate(BaseModel):
    released_to_patient: bool
