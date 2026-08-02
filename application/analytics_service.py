from __future__ import annotations
from domain.models import VisitorMetrics
from infrastructure.analytics_repository import AnalyticsRepository


class AnalyticsService:
    """Application use case for visitor and match analytics tracking."""

    def __init__(self, repository: AnalyticsRepository | None = None) -> None:
        self.repository = repository or AnalyticsRepository()

    def log_page_visit(self, visitor_ip_or_id: str | None = None) -> VisitorMetrics:
        return self.repository.record_visit(visitor_id=visitor_ip_or_id)

    def log_match_evaluation(
        self,
        score: float = 0.0,
        latency_sec: float = 0.0,
        cv_char_count: int = 0,
        jd_char_count: int = 0,
        missing_skills: list[str] | None = None,
        job_category: str = "Unknown"
    ) -> VisitorMetrics:
        return self.repository.record_match(
            score=score,
            latency_sec=latency_sec,
            cv_char_count=cv_char_count,
            jd_char_count=jd_char_count,
            missing_skills=missing_skills,
            job_category=job_category
        )

    def fetch_metrics(self) -> VisitorMetrics:
        return self.repository.get_metrics()
