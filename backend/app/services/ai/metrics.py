from datetime import datetime
from typing import Optional

from app.schemas.ai import AIHealth, AIMetrics
from app.services.settings import config_cache


class AIMetricsStore:
    """
    In-memory singleton store for AI Metrics.
    """

    _instance = None

    def __init__(self):
        self.requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.total_latency_seconds = 0.0
        self.total_cost_estimate = 0.0
        self.token_usage = 0
        self.retries = 0
        self.cache_hits = 0

        self.status = "Idle"
        self.last_run: Optional[datetime] = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = AIMetricsStore()
        return cls._instance

    def record_success(
        self, latency: float, tokens: int, cost: float, retries: int, cache_hit: bool
    ):
        self.requests += 1
        self.successful_requests += 1
        self.total_latency_seconds += latency
        self.total_cost_estimate += cost
        self.token_usage += tokens
        self.retries += retries
        if cache_hit:
            self.cache_hits += 1
        self.last_run = datetime.utcnow()

    def record_failure(self, latency: float, retries: int):
        self.requests += 1
        self.failed_requests += 1
        self.total_latency_seconds += latency
        self.retries += retries
        self.last_run = datetime.utcnow()

    def get_metrics(self, current_queue_size: int) -> AIMetrics:
        avg_lat = 0.0
        avg_cost = 0.0
        hit_rate = 0.0

        if self.requests > 0:
            avg_lat = self.total_latency_seconds / self.requests
            avg_cost = self.total_cost_estimate / self.requests
            hit_rate = (self.cache_hits / self.requests) * 100.0

        return AIMetrics(
            requests=self.requests,
            successful_requests=self.successful_requests,
            failed_requests=self.failed_requests,
            average_latency_seconds=avg_lat,
            average_cost_estimate=avg_cost,
            token_usage=self.token_usage,
            retries=self.retries,
            cache_hit_rate=hit_rate,
            current_queue_size=current_queue_size,
        )

    def get_health(self) -> AIHealth:
        fail_rate = 0.0
        avg_lat = 0.0

        if self.requests > 0:
            fail_rate = (self.failed_requests / self.requests) * 100.0
            avg_lat = self.total_latency_seconds / self.requests

        provider = config_cache.get("ai.provider", "unknown")
        model = config_cache.get("ai.model", "unknown")

        return AIHealth(
            status=self.status,
            provider=provider,
            model=model,
            last_run=self.last_run,
            average_response_time=avg_lat,
            failure_rate=fail_rate,
        )


ai_metrics = AIMetricsStore.get_instance()
