import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification


def notify(
    db: Session,
    *,
    tenant_id: uuid.UUID,
    title: str,
    message: str,
    notification_type: str,
    user_id: uuid.UUID | None = None,
    channel: str = "in_app",
    metadata: dict | None = None,
) -> Notification:
    notification = Notification(
        tenant_id=tenant_id,
        user_id=user_id,
        notification_type=notification_type,
        channel=channel,
        title=title,
        message=message,
        metadata_json=metadata,
    )
    db.add(notification)
    return notification


def mark_read(notification: Notification) -> None:
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
