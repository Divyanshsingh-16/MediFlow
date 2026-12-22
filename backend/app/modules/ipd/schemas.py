import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class WardCreate(BaseModel):
    branch_id: uuid.UUID
    name: str = Field(min_length=1, max_length=120)
    ward_type: str | None = None
    floor: str | None = None


class WardUpdate(BaseModel):
    name: str | None = None
    ward_type: str | None = None
    floor: str | None = None
    is_active: bool | None = None


class WardOut(ORMModel):
    id: uuid.UUID
    branch_id: uuid.UUID
    name: str
    ward_type: str | None = None
    floor: str | None = None
    is_active: bool


class RoomCreate(BaseModel):
    ward_id: uuid.UUID
    room_number: str = Field(min_length=1, max_length=30)
    room_type: str | None = None
    capacity: int = Field(default=1, ge=1)


class RoomOut(ORMModel):
    id: uuid.UUID
    ward_id: uuid.UUID
    room_number: str
    room_type: str | None = None
    capacity: int


class BedCreate(BaseModel):
    room_id: uuid.UUID
    bed_number: str = Field(min_length=1, max_length=30)


class BedOut(BaseModel):
    id: uuid.UUID
    room_id: uuid.UUID
    room_number: str
    ward_id: uuid.UUID
    ward_name: str
    bed_number: str
    status: str
    current_admission_id: uuid.UUID | None = None
    current_patient_name: str | None = None


class AdmissionCreate(BaseModel):
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    attending_doctor_id: uuid.UUID
    bed_id: uuid.UUID
    admission_type: str = "planned"
    admission_reason: str | None = None
    expected_discharge_date: date | None = None


class BedAllocationOut(ORMModel):
    id: uuid.UUID
    admission_id: uuid.UUID
    bed_id: uuid.UUID
    allocated_at: datetime
    released_at: datetime | None = None
    status: str


class NursingNoteCreate(BaseModel):
    note: str = Field(min_length=3)


class NursingNoteOut(ORMModel):
    id: uuid.UUID
    admission_id: uuid.UUID
    patient_id: uuid.UUID
    nurse_id: uuid.UUID | None = None
    note: str
    recorded_at: datetime


class MedicationAdminCreate(BaseModel):
    prescription_item_id: uuid.UUID | None = None
    scheduled_at: datetime | None = None
    administered_at: datetime | None = None
    status: str = "given"
    notes: str | None = None


class MedicationAdminOut(ORMModel):
    id: uuid.UUID
    admission_id: uuid.UUID
    prescription_item_id: uuid.UUID | None = None
    administered_by: uuid.UUID | None = None
    scheduled_at: datetime | None = None
    administered_at: datetime | None = None
    status: str
    notes: str | None = None


class DischargeCreate(BaseModel):
    summary: str = Field(min_length=10)
    diagnosis: str | None = None
    treatment_given: str | None = None
    discharge_medications: str | None = None
    follow_up_instructions: str | None = None
    finalize: bool = False


class DischargeOut(ORMModel):
    id: uuid.UUID
    admission_id: uuid.UUID
    summary: str
    diagnosis: str | None = None
    treatment_given: str | None = None
    discharge_medications: str | None = None
    follow_up_instructions: str | None = None
    prepared_by: uuid.UUID | None = None
    approved_by: uuid.UUID | None = None
    finalized_at: datetime | None = None


class AdmissionOut(BaseModel):
    id: uuid.UUID
    admission_number: str
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    attending_doctor_id: uuid.UUID
    doctor_name: str
    admission_type: str
    admission_date: datetime
    expected_discharge_date: date | None = None
    actual_discharge_date: datetime | None = None
    status: str
    admission_reason: str | None = None
    bed_id: uuid.UUID | None = None
    bed_number: str | None = None
    ward_name: str | None = None
    room_number: str | None = None


class AdmissionDetail(AdmissionOut):
    allocations: list[BedAllocationOut] = []
    nursing_notes: list[NursingNoteOut] = []
    medications: list[MedicationAdminOut] = []
    discharge_summary: DischargeOut | None = None


class TransferBedRequest(BaseModel):
    bed_id: uuid.UUID
    reason: str | None = None


class BedAvailability(BaseModel):
    bed_id: uuid.UUID
    bed_number: str
    room_number: str
    ward_name: str
    ward_id: uuid.UUID
    status: str
