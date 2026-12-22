import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.common.pagination import PageParams, page_params, paginate
from app.common.schemas import Page
from app.core.deps import AuthContext, get_auth_context
from app.core.errors import NotFound
from app.database.session import get_db
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import NotificationOut
from app.modules.notifications.service import mark_read

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationOut])
def list_notifications(
    params: PageParams = Depends(page_params),
    unread_only: bool = False,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> Page[NotificationOut]:
    stmt = select(Notification).where(
        Notification.tenant_id == ctx.tenant_id, Notification.user_id == ctx.user_id
    )
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))
    stmt = stmt.order_by(Notification.created_at.desc())
    return paginate(db, stmt, params)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def read_notification(
    notification_id: uuid.UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> NotificationOut:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.tenant_id == ctx.tenant_id,
            Notification.user_id == ctx.user_id,
        )
    )
    if notification is None:
        raise NotFound("Notification not found")
    mark_read(notification)
    db.commit()
    db.refresh(notification)
    return NotificationOut.model_validate(notification)


@router.post("/read-all")
def read_all(
    ctx: AuthContext = Depends(get_auth_context), db: Session = Depends(get_db)
) -> dict:
    from datetime import datetime, timezone

    db.execute(
        update(Notification)
        .where(
            Notification.tenant_id == ctx.tenant_id,
            Notification.user_id == ctx.user_id,
            Notification.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    db.commit()
    return {"message": "All notifications marked as read"}
