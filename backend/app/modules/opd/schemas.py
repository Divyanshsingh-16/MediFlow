import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.common.schemas import ORMModel


class TokenCreate(BaseModel):
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    appointment_id: uuid.UUID | None = None


class TokenOut(BaseModel):
    id: uuid.UUID
    token_number: int
    token_date: date
    branch_id: uuid.UUID
    appointment_id: uuid.UUID | None = None
    patient_id: uuid.UUID
    patient_name: str
    doctor_id: uuid.UUID
    doctor_name: str
    status: str
    queue_position: int | None = None
    called_at: datetime | None = None
    completed_at: datetime | None = None


class QueueEventOut(ORMModel):
    id: uuid.UUID
    token_id: uuid.UUID
    event_type: str
    performed_by: uuid.UUID | None = None
    created_at: datetime
