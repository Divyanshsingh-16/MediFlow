import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.common.schemas import ORMModel
from app.common.validators import normalize_phone


class PatientCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def phone_valid(cls, value: str | None) -> str | None:
        return normalize_phone(value)

    @field_validator("date_of_birth")
    @classmethod
    def dob_not_future(cls, value: date | None) -> date | None:
        if value and value > date.today():
            raise ValueError("Date of birth cannot be in the future")
        return value


class PatientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    status: str | None = None

    @field_validator("phone", "emergency_contact_phone")
    @classmethod
    def phone_valid(cls, value: str | None) -> str | None:
        return normalize_phone(value)


class PatientOut(ORMModel):
    id: uuid.UUID
    patient_number: str
    first_name: str
    last_name: str
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    registration_date: date
    status: str
    created_at: datetime


class AllergyCreate(BaseModel):
    allergen: str
    reaction: str | None = None
    severity: str | None = None
    notes: str | None = None


class AllergyOut(ORMModel):
    id: uuid.UUID
    allergen: str
    reaction: str | None = None
    severity: str | None = None
    notes: str | None = None


class ContactCreate(BaseModel):
    contact_name: str
    relationship: str | None = None
    phone: str | None = None
    is_primary: bool = False


class ContactOut(ORMModel):
    id: uuid.UUID
    contact_name: str
    relationship: str | None = None
    phone: str | None = None
    is_primary: bool


class DocumentOut(ORMModel):
    id: uuid.UUID
    document_type: str
    original_filename: str
    content_type: str | None = None
    size_bytes: int | None = None
    created_at: datetime


class DocumentDownload(BaseModel):
    url: str
    expires_in: int


class PatientDetail(PatientOut):
    allergies: list[AllergyOut] = []
    contacts: list[ContactOut] = []
    documents: list[DocumentOut] = []


class TimelineItem(BaseModel):
    type: str
    id: uuid.UUID
    title: str
    status: str | None = None
    occurred_at: datetime
    metadata: dict = {}
