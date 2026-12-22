import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field

from app.common.schemas import ORMModel


class BranchOut(ORMModel):
    id: uuid.UUID
    name: str
    branch_code: str
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    is_active: bool


class BranchCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    branch_code: str = Field(min_length=1, max_length=30)
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None


class BranchUpdate(BaseModel):
    name: str | None = None
    address: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    is_active: bool | None = None


class ModuleOut(ORMModel):
    module_key: str
    is_enabled: bool
    configuration_json: dict | None = None


class ModuleUpdate(BaseModel):
    module_key: str
    is_enabled: bool
    configuration_json: dict | None = None


class OrganizationDetail(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    organization_type: str
    registration_number: str | None = None
    email: str
    phone: str | None = None
    address: str | None = None
    logo_url: str | None = None
    timezone: str
    currency: str
    status: str
    created_at: datetime
    branches: list[BranchOut] = []
    modules: list[ModuleOut] = []


class OrganizationUpdate(BaseModel):
    name: str | None = None
    registration_number: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    address: str | None = None
    logo_url: str | None = None
    timezone: str | None = None
    currency: str | None = None


class SubscriptionOut(BaseModel):
    id: uuid.UUID
    plan_name: str
    status: str
    starts_at: datetime
    expires_at: datetime | None = None
    trial_ends_at: datetime | None = None
    price_monthly: Decimal = Decimal("0")
