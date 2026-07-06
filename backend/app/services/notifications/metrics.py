from datetime import datetime
from typing import Optional

from app.schemas.notification import NotificationHealth, NotificationMetrics
from app.services.notifications.providers import get_email_provider
from app.services.settings import config_cache


class NotificationMetricsStore:
    """
    In-memory singleton store for Notification Metrics.
    """

    _instance = None

    def __init__(self):
        self.emails_sent = 0
        self.emails_failed = 0
        self.retries = 0
        self.total_send_time_seconds = 0.0
        self.daily_notifications = 0
        self.weekly_notifications = 0
        self.duplicates_prevented = 0

        self.status = "Idle"
        self.last_email_sent: Optional[datetime] = None
        self.last_failure: Optional[datetime] = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = NotificationMetricsStore()
        return cls._instance

    def record_success(self, latency: float, retries: int, notif_type: str):
        self.emails_sent += 1
        self.total_send_time_seconds += latency
        self.retries += retries
        if notif_type == "DAILY":
            self.daily_notifications += 1
        elif notif_type == "WEEKLY":
            self.weekly_notifications += 1

        self.last_email_sent = datetime.utcnow()

    def record_failure(self, latency: float, retries: int):
        self.emails_failed += 1
        self.total_send_time_seconds += latency
        self.retries += retries
        self.last_failure = datetime.utcnow()

    def record_duplicate_prevented(self):
        self.duplicates_prevented += 1

    def get_metrics(self, current_queue_size: int) -> NotificationMetrics:
        avg_lat = 0.0
        total_attempts = self.emails_sent + self.emails_failed
        if total_attempts > 0:
            avg_lat = self.total_send_time_seconds / total_attempts

        return NotificationMetrics(
            emails_sent=self.emails_sent,
            emails_failed=self.emails_failed,
            retries=self.retries,
            average_send_time_seconds=avg_lat,
            daily_notifications=self.daily_notifications,
            weekly_notifications=self.weekly_notifications,
            duplicates_prevented=self.duplicates_prevented,
            current_queue_size=current_queue_size,
        )

    async def get_health(self) -> NotificationHealth:
        provider = get_email_provider()
        is_connected = await provider.check_connectivity(config_cache.get_all())

        return NotificationHealth(
            status=self.status,
            smtp_connectivity=is_connected,
            last_email_sent=self.last_email_sent,
            last_failure=self.last_failure,
            provider_status="Connected" if is_connected else "Disconnected",
        )


notification_metrics = NotificationMetricsStore.get_instance()
