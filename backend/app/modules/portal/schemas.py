import uuid
from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr, Field

from app.common.schemas import ORMModel


class PortalInvite(BaseModel):
    patient_id: uuid.UUID
    email: EmailStr
    full_name: str | None = None
    password: str | None = Field(default=None, min_length=8)


class PortalInviteResult(BaseModel):
    portal_account_id: uuid.UUID
    user_id: uuid.UUID
    membership_id: uuid.UUID
    temporary_password: str | None = None


class PortalProfile(BaseModel):
    patient_id: uuid.UUID
    patient_number: str
    full_name: str
    email: str | None = None
    login_email: str
    phone: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None


class PortalProfileUpdate(BaseModel):
    phone: str | None = None
    email: EmailStr | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None


class PortalAppointmentRequest(BaseModel):
    doctor_id: uuid.UUID
    preferred_date: date
    preferred_time: time
    reason: str | None = None


class PortalAppointmentOut(BaseModel):
    id: uuid.UUID
    appointment_number: str
    doctor_name: str
    appointment_date: date
    start_time: time
    end_time: time
    status: str
    reason: str | None = None


class PortalLabReport(BaseModel):
    result_id: uuid.UUID
    order_number: str
    test_name: str
    result_value: str
    result_unit: str | None = None
    reference_range: str | None = None
    interpretation: str | None = None
    verified_at: datetime | None = None


class CorrectionRequestCreate(BaseModel):
    field_name: str = Field(min_length=1, max_length=60)
    requested_value: str = Field(min_length=1, max_length=500)
    reason: str | None = Field(default=None, max_length=500)


class CorrectionRequestOut(ORMModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    field_name: str
    current_value: str | None = None
    requested_value: str
    reason: str | None = None
    status: str
    reviewed_by: uuid.UUID | None = None
    reviewed_at: datetime | None = None
    review_notes: str | None = None
    created_at: datetime


class CorrectionReview(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    review_notes: str | None = None
