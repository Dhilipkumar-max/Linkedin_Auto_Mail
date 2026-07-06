from datetime import datetime
from typing import Optional

from app.schemas.recruiter import RecruiterHealth, RecruiterMetrics


class RecruiterMetricsStore:
    """
    In-memory singleton store for Recruiter Extraction Metrics.
    """

    _instance = None

    def __init__(self):
        self.recruiters_processed = 0
        self.recruiters_created = 0
        self.recruiters_updated = 0
        self.duplicates_merged = 0
        self.failures = 0
        self.total_processing_time_seconds = 0.0

        self.status = "Idle"
        self.last_run: Optional[datetime] = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = RecruiterMetricsStore()
        return cls._instance

    def record_run(
        self,
        processed: int,
        created: int,
        updated: int,
        dups: int,
        failures: int,
        time_taken: float,
    ):
        self.recruiters_processed += processed
        self.recruiters_created += created
        self.recruiters_updated += updated
        self.duplicates_merged += dups
        self.failures += failures
        self.total_processing_time_seconds += time_taken
        self.last_run = datetime.utcnow()

    def get_metrics(self, current_queue_size: int) -> RecruiterMetrics:
        avg = 0.0
        if self.recruiters_processed > 0:
            avg = self.total_processing_time_seconds / self.recruiters_processed

        return RecruiterMetrics(
            recruiters_processed=self.recruiters_processed,
            recruiters_created=self.recruiters_created,
            recruiters_updated=self.recruiters_updated,
            duplicates_merged=self.duplicates_merged,
            failures=self.failures,
            average_processing_time_seconds=avg,
            current_queue_size=current_queue_size,
        )

    def get_health(self) -> RecruiterHealth:
        success_rate = 0.0
        failure_rate = 0.0
        avg_runtime = 0.0

        if self.recruiters_processed > 0:
            successes = (
                self.recruiters_created
                + self.recruiters_updated
                + self.duplicates_merged
            )
            success_rate = (successes / self.recruiters_processed) * 100.0
            failure_rate = (self.failures / self.recruiters_processed) * 100.0
            avg_runtime = self.total_processing_time_seconds / self.recruiters_processed

        return RecruiterHealth(
            status=self.status,
            last_run=self.last_run,
            success_rate=success_rate,
            failure_rate=failure_rate,
            average_runtime=avg_runtime,
        )


recruiter_metrics = RecruiterMetricsStore.get_instance()
