import uuid
from datetime import date, time

from pydantic import BaseModel, Field, model_validator

from app.common.schemas import ORMModel


class AppointmentCreate(BaseModel):
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    appointment_date: date
    start_time: time
    end_time: time
    appointment_type: str = "opd"
    booking_source: str = "reception"
    reason: str | None = None

    @model_validator(mode="after")
    def times_valid(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AppointmentUpdate(BaseModel):
    reason: str | None = None
    status: str | None = None


class AppointmentReschedule(BaseModel):
    appointment_date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def times_valid(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class CancelRequest(BaseModel):
    reason: str | None = None


class AppointmentOut(BaseModel):
    id: uuid.UUID
    appointment_number: str
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    patient_number: str
    doctor_id: uuid.UUID
    doctor_name: str
    appointment_date: date
    start_time: time
    end_time: time
    appointment_type: str
    status: str
    booking_source: str
    reason: str | None = None


class AvailabilitySlot(BaseModel):
    start_time: time
    end_time: time
    available: bool
