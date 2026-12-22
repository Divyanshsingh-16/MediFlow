import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.common.schemas import ORMModel


class OrganizationAdminOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    organization_type: str
    email: str
    status: str
    created_at: datetime
    branch_count: int = 0
    user_count: int = 0
    patient_count: int = 0
    plan_name: str | None = None
    subscription_status: str | None = None


class ModuleAdminOut(BaseModel):
    module_key: str
    is_enabled: bool


class SubscriptionAdminOut(BaseModel):
    plan_name: str
    status: str
    starts_at: datetime
    expires_at: datetime | None = None
    trial_ends_at: datetime | None = None


class OrganizationAdminDetail(OrganizationAdminOut):
    phone: str | None = None
    address: str | None = None
    timezone: str
    currency: str
    modules: list[ModuleAdminOut] = []
    subscription: SubscriptionAdminOut | None = None


class OrganizationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(active|suspended)$")
    reason: str | None = None


class PlanCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    limits_json: dict | None = None
    modules_json: list | None = None
    price_monthly: Decimal = Decimal("0")


class PlanUpdate(BaseModel):
    description: str | None = None
    limits_json: dict | None = None
    modules_json: list | None = None
    price_monthly: Decimal | None = None
    is_active: bool | None = None


class PlanOut(ORMModel):
    id: uuid.UUID
    name: str
    description: str | None = None
    limits_json: dict | None = None
    modules_json: list | None = None
    price_monthly: Decimal
    is_active: bool


class PlatformStats(BaseModel):
    organizations: int
    active_organizations: int
    suspended_organizations: int
    hospitals: int
    clinics: int
    nursing_homes: int
    users: int
    patients: int
    appointments: int
    active_admissions: int
