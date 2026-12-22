import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.common.schemas import ORMModel


class RegisterOrganizationRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    organization_type: Literal["clinic", "hospital", "nursing_home"] = "clinic"
    organization_email: EmailStr
    organization_phone: str | None = None
    timezone: str = "Asia/Kolkata"
    currency: str = "INR"
    branch_name: str = "Main Branch"
    admin_full_name: str = Field(min_length=2, max_length=200)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=128)

    @field_validator("admin_password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one letter and one digit")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    organization_slug: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(ORMModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None = None
    is_platform_admin: bool
    last_login_at: datetime | None = None


class OrganizationOut(ORMModel):
    id: uuid.UUID
    name: str
    slug: str
    organization_type: str
    email: str
    timezone: str
    currency: str
    status: str


class BranchOut(ORMModel):
    id: uuid.UUID
    name: str
    branch_code: str
    is_active: bool


class SessionOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: str | None = None
    user: UserOut
    organization: OrganizationOut | None = None
    membership_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    roles: list[str] = []
    permissions: list[str] = []
    modules: list[str] = []
    branches: list[BranchOut] = []


class OrganizationOption(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    roles: list[str]


class MessageOut(BaseModel):
    message: str


class MembershipOption(BaseModel):
    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    membership_id: uuid.UUID
    roles: list[str]


class MeOut(BaseModel):
    user: UserOut
    organization: OrganizationOut | None = None
    membership_id: uuid.UUID | None = None
    branch_id: uuid.UUID | None = None
    roles: list[str] = []
    permissions: list[str] = []
    modules: list[str] = []
    branches: list[BranchOut] = []
    is_platform_admin: bool = False
