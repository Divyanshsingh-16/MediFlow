from celery import Celery

from app.core.config import settings

celery_app = Celery("mediflow", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone=settings.default_timezone,
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)
celery_app.conf.beat_schedule = {
    "appointment-reminders-hourly": {
        "task": "app.tasks.notifications.send_appointment_reminders",
        "schedule": 3600.0,
    },
    "medicine-expiry-daily": {
        "task": "app.tasks.notifications.flag_expiring_batches",
        "schedule": 86400.0,
    },
    "low-stock-daily": {
        "task": "app.tasks.notifications.send_low_stock_alerts",
        "schedule": 86400.0,
    },
}
