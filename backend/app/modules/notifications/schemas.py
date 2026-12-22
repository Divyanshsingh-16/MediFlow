import uuid
from datetime import datetime

from app.common.schemas import ORMModel


class NotificationOut(ORMModel):
    id: uuid.UUID
    notification_type: str
    channel: str
    title: str
    message: str
    read_at: datetime | None = None
    created_at: datetime
