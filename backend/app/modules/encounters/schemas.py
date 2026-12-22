import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class EncounterCreate(BaseModel):
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    appointment_id: uuid.UUID | None = None
    encounter_type: str = "opd"


class EncounterUpdate(BaseModel):
    status: str | None = None
    encounter_type: str | None = None


class EncounterOut(BaseModel):
    id: uuid.UUID
    encounter_number: str
    branch_id: uuid.UUID
    patient_id: uuid.UUID
    patient_name: str
    doctor_id: uuid.UUID
    doctor_name: str
    appointment_id: uuid.UUID | None = None
    encounter_type: str
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class VitalsCreate(BaseModel):
    height: Decimal | None = None
    weight: Decimal | None = None
    temperature: Decimal | None = None
    pulse: int | None = None
    blood_pressure_systolic: int | None = None
    blood_pressure_diastolic: int | None = None
    respiratory_rate: int | None = None
    oxygen_saturation: int | None = None


class VitalsOut(ORMModel):
    id: uuid.UUID
    encounter_id: uuid.UUID
    height: Decimal | None = None
    weight: Decimal | None = None
    temperature: Decimal | None = None
    pulse: int | None = None
    blood_pressure_systolic: int | None = None
    blood_pressure_diastolic: int | None = None
    respiratory_rate: int | None = None
    oxygen_saturation: int | None = None
    recorded_by: uuid.UUID | None = None
    recorded_at: datetime | None = None
    created_at: datetime


class DiagnosisCreate(BaseModel):
    diagnosis_code: str | None = None
    diagnosis_name: str = Field(min_length=2, max_length=255)
    diagnosis_type: str = "primary"
    notes: str | None = None


class DiagnosisOut(ORMModel):
    id: uuid.UUID
    encounter_id: uuid.UUID
    diagnosis_code: str | None = None
    diagnosis_name: str
    diagnosis_type: str
    notes: str | None = None


class ClinicalNoteCreate(BaseModel):
    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    examination: str | None = None
    assessment: str | None = None
    treatment_plan: str | None = None
    follow_up_date: date | None = None
    status: str = "draft"


class ClinicalNoteUpdate(BaseModel):
    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    examination: str | None = None
    assessment: str | None = None
    treatment_plan: str | None = None
    follow_up_date: date | None = None
    status: str | None = None
    reason: str | None = None


class ClinicalNoteOut(ORMModel):
    id: uuid.UUID
    encounter_id: uuid.UUID
    chief_complaint: str | None = None
    history_of_present_illness: str | None = None
    examination: str | None = None
    assessment: str | None = None
    treatment_plan: str | None = None
    follow_up_date: date | None = None
    status: str
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class ClinicalNoteVersionOut(ORMModel):
    id: uuid.UUID
    clinical_note_id: uuid.UUID
    version_number: int
    previous_content: str
    changed_by: uuid.UUID | None = None
    changed_at: datetime | None = None


class EncounterDetail(EncounterOut):
    vitals: list[VitalsOut] = []
    diagnoses: list[DiagnosisOut] = []
    notes: list[ClinicalNoteOut] = []
    prescriptions: list[dict] = []
    lab_orders: list[dict] = []


class MedicalHistoryOut(BaseModel):
    patient_id: uuid.UUID
    encounters: list[dict] = []
    prescriptions: list[dict] = []
    lab_orders: list[dict] = []
    admissions: list[dict] = []
