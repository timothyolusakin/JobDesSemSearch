from __future__ import annotations
from domain.models import VisitorMetrics
from infrastructure.analytics_repository import AnalyticsRepository


class AnalyticsService:
    """Application use case for visitor and match analytics tracking."""

    def __init__(self, repository: AnalyticsRepository | None = None) -> None:
        self.repository = repository or AnalyticsRepository()

    def log_page_visit(self, visitor_ip_or_id: str | None = None) -> VisitorMetrics:
        return self.repository.record_visit(visitor_id=visitor_ip_or_id)

    def log_match_evaluation(self) -> VisitorMetrics:
        return self.repository.record_match()

    def fetch_metrics(self) -> VisitorMetrics:
        return self.repository.get_metrics()
