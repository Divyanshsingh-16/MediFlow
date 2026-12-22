import uuid
from datetime import datetime

from app.common.schemas import ORMModel


class AuditLogOut(ORMModel):
    id: uuid.UUID
    tenant_id: uuid.UUID | None = None
    actor_user_id: uuid.UUID | None = None
    action: str
    resource_type: str | None = None
    resource_id: str | None = None
    metadata_json: dict | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    created_at: datetime
