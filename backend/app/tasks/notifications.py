import logging
from datetime import date, timedelta

from sqlalchemy import func, select

from app.database.session import SessionLocal
from app.modules.appointments.models import Appointment
from app.modules.doctors.models import Doctor
from app.modules.notifications.models import Notification
from app.modules.notifications.service import notify
from app.modules.pharmacy.models import Medicine, MedicineBatch
from app.modules.rbac.models import MembershipRole, Role
from app.modules.users.models import Membership

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def _user_ids_with_role(db, tenant_id, role_name: str) -> list:
    return list(
        db.scalars(
            select(Membership.user_id)
            .join(MembershipRole, MembershipRole.membership_id == Membership.id)
            .join(Role, Role.id == MembershipRole.role_id)
            .where(Membership.tenant_id == tenant_id, Membership.is_active.is_(True), Role.name == role_name)
        )
    )


@celery_app.task
def send_appointment_reminders() -> int:
    tomorrow = date.today() + timedelta(days=1)
    created = 0
    with SessionLocal() as db:
        appointments = list(
            db.scalars(
                select(Appointment).where(
                    Appointment.appointment_date == tomorrow, Appointment.status == "booked"
                )
            )
        )
        for appointment in appointments:
            if appointment.created_by is None:
                continue
            exists = db.scalar(
                select(Notification).where(
                    Notification.tenant_id == appointment.tenant_id,
                    Notification.user_id == appointment.created_by,
                    Notification.notification_type == "appointment_reminder",
                    Notification.message.like(f"%{appointment.appointment_number}%"),
                )
            )
            if exists:
                continue
            notify(
                db, tenant_id=appointment.tenant_id, user_id=appointment.created_by,
                title="Appointment reminder",
                message=f"Appointment {appointment.appointment_number} is scheduled for {tomorrow}.",
                notification_type="appointment_reminder",
                metadata={"appointment_id": str(appointment.id)},
            )
            created += 1
        db.commit()
    logger.info("appointment reminders created: %s", created)
    return created


@celery_app.task
def flag_expiring_batches() -> int:
    cutoff = date.today() + timedelta(days=30)
    created = 0
    with SessionLocal() as db:
        rows = db.execute(
            select(MedicineBatch.tenant_id, Medicine.name, MedicineBatch.batch_number, MedicineBatch.expiry_date)
            .join(Medicine, Medicine.id == MedicineBatch.medicine_id)
            .where(MedicineBatch.quantity_available > 0, MedicineBatch.expiry_date <= cutoff)
        ).all()
        for tenant_id, name, batch_number, expiry in rows:
            for user_id in _user_ids_with_role(db, tenant_id, "Pharmacist"):
                notify(
                    db, tenant_id=tenant_id, user_id=user_id, title="Medicine expiring soon",
                    message=f"{name} batch {batch_number} expires on {expiry}.",
                    notification_type="medicine_expiry_alert",
                )
                created += 1
        db.commit()
    logger.info("expiry notifications created: %s", created)
    return created


@celery_app.task
def send_low_stock_alerts() -> int:
    created = 0
    with SessionLocal() as db:
        rows = db.execute(
            select(Medicine.tenant_id, Medicine.id, Medicine.name, Medicine.reorder_level,
                   func.coalesce(func.sum(MedicineBatch.quantity_available), 0))
            .outerjoin(MedicineBatch, MedicineBatch.medicine_id == Medicine.id)
            .where(Medicine.is_active.is_(True))
            .group_by(Medicine.tenant_id, Medicine.id, Medicine.name, Medicine.reorder_level)
            .having(func.coalesce(func.sum(MedicineBatch.quantity_available), 0) <= Medicine.reorder_level)
        ).all()
        for tenant_id, _medicine_id, name, reorder, available in rows:
            for user_id in _user_ids_with_role(db, tenant_id, "Pharmacist"):
                notify(
                    db, tenant_id=tenant_id, user_id=user_id, title="Low stock",
                    message=f"{name} is low on stock ({available} left, reorder level {reorder}).",
                    notification_type="low_pharmacy_stock",
                )
                created += 1
        db.commit()
    logger.info("low stock notifications created: %s", created)
    return created
