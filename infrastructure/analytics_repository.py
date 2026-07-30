from __future__ import annotations
import json
import os
import threading
from domain.models import VisitorMetrics


class AnalyticsRepository:
    """Thread-safe persistent repository for visitor and match analytics."""

    def __init__(self, data_file: str = "data/analytics.json") -> None:
        self.data_file = data_file
        self._lock = threading.Lock()
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        if not os.path.exists(self.data_file):
            initial_data = {
                "total_visits": 0,
                "total_matches": 0,
                "visitors": []
            }
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(initial_data, f, indent=2)

    def _read_data(self) -> dict:
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"total_visits": 0, "total_matches": 0, "visitors": []}

    def _write_data(self, data: dict) -> None:
        temp_file = f"{self.data_file}.tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(temp_file, self.data_file)

    def record_visit(self, visitor_id: str | None = None) -> VisitorMetrics:
        """Increment page visits and record unique visitor if provided."""
        with self._lock:
            data = self._read_data()
            data["total_visits"] = data.get("total_visits", 0) + 1

            visitors = set(data.get("visitors", []))
            if visitor_id:
                visitors.add(visitor_id)
            data["visitors"] = list(visitors)

            self._write_data(data)

            return VisitorMetrics(
                total_visits=data["total_visits"],
                total_matches=data.get("total_matches", 0),
                unique_visitors=len(visitors)
            )

    def record_match(self) -> VisitorMetrics:
        """Increment match evaluation count."""
        with self._lock:
            data = self._read_data()
            data["total_matches"] = data.get("total_matches", 0) + 1
            self._write_data(data)

            return VisitorMetrics(
                total_visits=data.get("total_visits", 0),
                total_matches=data["total_matches"],
                unique_visitors=len(data.get("visitors", []))
            )

    def get_metrics(self) -> VisitorMetrics:
        """Retrieve current metrics snapshot."""
        with self._lock:
            data = self._read_data()
            return VisitorMetrics(
                total_visits=data.get("total_visits", 0),
                total_matches=data.get("total_matches", 0),
                unique_visitors=len(data.get("visitors", []))
            )
