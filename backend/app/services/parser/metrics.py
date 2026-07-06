from datetime import datetime
from typing import Optional

from app.schemas.parser import ParserHealth, ParserMetrics


class ParserMetricsStore:
    """
    In-memory singleton store for Parser Metrics since DB architecture is frozen.
    """

    _instance = None

    def __init__(self):
        self.posts_processed = 0
        self.successful_parses = 0
        self.failed_parses = 0
        self.duplicates = 0
        self.total_parse_time_seconds = 0.0

        self.status = "Idle"
        self.last_run: Optional[datetime] = None
        self.last_error: Optional[str] = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = ParserMetricsStore()
        return cls._instance

    def record_run(
        self,
        processed: int,
        success: int,
        failed: int,
        dups: int,
        time_taken: float,
        error: Optional[str] = None,
    ):
        self.posts_processed += processed
        self.successful_parses += success
        self.failed_parses += failed
        self.duplicates += dups
        self.total_parse_time_seconds += time_taken
        self.last_run = datetime.utcnow()
        if error:
            self.last_error = error

    def get_metrics(self, current_queue_size: int) -> ParserMetrics:
        avg = 0.0
        if self.posts_processed > 0:
            avg = self.total_parse_time_seconds / self.posts_processed

        return ParserMetrics(
            posts_processed=self.posts_processed,
            successful_parses=self.successful_parses,
            failed_parses=self.failed_parses,
            duplicates=self.duplicates,
            average_parse_time_seconds=avg,
            current_queue_size=current_queue_size,
        )

    def get_health(self) -> ParserHealth:
        rate = 0.0
        if self.posts_processed > 0:
            rate = (self.successful_parses / self.posts_processed) * 100.0

        return ParserHealth(
            status=self.status,
            last_run=self.last_run,
            last_error=self.last_error,
            success_rate=rate,
        )


metrics_store = ParserMetricsStore.get_instance()
