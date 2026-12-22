import uuid
from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.common.schemas import ORMModel


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None


class DepartmentOut(ORMModel):
    id: uuid.UUID
    name: str
    description: str | None = None


class DoctorCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = None
    password: str | None = Field(default=None, min_length=8)
    department_id: uuid.UUID | None = None
    registration_number: str | None = None
    specialty: str | None = None
    qualifications: str | None = None
    consultation_fee: Decimal = Decimal("0")


class DoctorUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    department_id: uuid.UUID | None = None
    registration_number: str | None = None
    specialty: str | None = None
    qualifications: str | None = None
    consultation_fee: Decimal | None = None
    is_active: bool | None = None


class DoctorOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    phone: str | None = None
    department_id: uuid.UUID | None = None
    department_name: str | None = None
    registration_number: str | None = None
    specialty: str | None = None
    qualifications: str | None = None
    consultation_fee: Decimal
    is_active: bool


class DoctorCreated(DoctorOut):
    temporary_password: str | None = None


class StaffCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = None
    password: str | None = Field(default=None, min_length=8)
    role_name: str = "Receptionist"
    department_id: uuid.UUID | None = None
    designation: str | None = None
    employee_code: str | None = None
    branch_id: uuid.UUID | None = None


class StaffUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    department_id: uuid.UUID | None = None
    designation: str | None = None
    employment_status: str | None = None


class StaffOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    membership_id: uuid.UUID | None = None
    full_name: str
    email: str
    phone: str | None = None
    designation: str | None = None
    department_id: uuid.UUID | None = None
    employee_code: str | None = None
    employment_status: str
    roles: list[str] = []


class StaffCreated(StaffOut):
    temporary_password: str | None = None


class ScheduleCreate(BaseModel):
    branch_id: uuid.UUID
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(default=15, ge=5, le=180)
    effective_from: date | None = None
    effective_until: date | None = None

    @model_validator(mode="after")
    def times_valid(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class ScheduleOut(ORMModel):
    id: uuid.UUID
    doctor_id: uuid.UUID
    branch_id: uuid.UUID
    weekday: int
    start_time: time
    end_time: time
    slot_duration_minutes: int
    effective_from: date | None = None
    effective_until: date | None = None
