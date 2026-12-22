import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class MemberOut(BaseModel):
    membership_id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    phone: str | None = None
    roles: list[str] = []
    branch_id: uuid.UUID | None = None
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class MemberCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: EmailStr
    phone: str | None = None
    password: str | None = Field(default=None, min_length=8)
    role_names: list[str] = Field(min_length=1)
    branch_id: uuid.UUID | None = None


class MemberCreated(MemberOut):
    temporary_password: str | None = None


class MemberUpdate(BaseModel):
    branch_id: uuid.UUID | None = None
    is_active: bool | None = None
    role_names: list[str] | None = None
    reset_password: bool = False


class RoleOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None = None
    permissions: list[str] = []
    member_count: int = 0


class RoleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    permissions: list[str] = []


class RoleUpdate(BaseModel):
    description: str | None = None
    permissions: list[str] | None = None


class PermissionOut(BaseModel):
    key: str
    description: str | None = None
