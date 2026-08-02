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
                "visitors": [],
                "total_score_sum": 0.0,
                "total_latency_sum": 0.0,
                "total_cv_char_count": 0,
                "total_jd_char_count": 0,
                "score_distribution": {
                    "0-25": 0,
                    "25-50": 0,
                    "50-75": 0,
                    "75-100": 0
                },
                "missing_skills_frequency": {}
            }
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(initial_data, f, indent=2)

    def _read_data(self) -> dict:
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
        
        # Ensure all keys exist for backward compatibility / schema migration
        data.setdefault("total_visits", 0)
        data.setdefault("total_matches", 0)
        data.setdefault("visitors", [])
        data.setdefault("total_score_sum", 0.0)
        data.setdefault("total_latency_sum", 0.0)
        data.setdefault("total_cv_char_count", 0)
        data.setdefault("total_jd_char_count", 0)
        data.setdefault("score_distribution", {"0-25": 0, "25-50": 0, "50-75": 0, "75-100": 0})
        
        freq = data.setdefault("missing_skills_frequency", {})
        # Migration: if the keys map to ints (legacy flat dictionary), convert them under "Unknown" category
        if freq and any(isinstance(val, int) for val in freq.values()):
            data["missing_skills_frequency"] = {"Unknown": freq}
            
        return data

    def _write_data(self, data: dict) -> None:
        temp_file = f"{self.data_file}.tmp"
        with open(temp_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(temp_file, self.data_file)

    def _build_metrics_obj(self, data: dict) -> VisitorMetrics:
        matches = data.get("total_matches", 0)
        
        avg_score = (data["total_score_sum"] / matches) if matches > 0 else 0.0
        avg_latency = (data["total_latency_sum"] / matches) if matches > 0 else 0.0
        avg_cv_len = (data["total_cv_char_count"] / matches) if matches > 0 else 0.0
        avg_jd_len = (data["total_jd_char_count"] / matches) if matches > 0 else 0.0
        
        # Build category-based top missing skills mapping
        freq_by_cat = data.get("missing_skills_frequency", {})
        top_skills_by_cat = {}
        for cat, freq in freq_by_cat.items():
            if isinstance(freq, dict):
                sorted_skills = sorted(freq.items(), key=lambda item: item[1], reverse=True)[:10]
                top_skills_by_cat[cat] = sorted_skills

        return VisitorMetrics(
            total_visits=data["total_visits"],
            total_matches=matches,
            unique_visitors=len(data.get("visitors", [])),
            average_score=round(avg_score * 100, 1), # Store/show as percentage 0-100
            score_distribution=data["score_distribution"],
            avg_latency_sec=round(avg_latency, 2),
            avg_cv_char_count=round(avg_cv_len, 0),
            avg_jd_char_count=round(avg_jd_len, 0),
            top_missing_skills=top_skills_by_cat
        )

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
            return self._build_metrics_obj(data)

    def record_match(
        self,
        score: float = 0.0,
        latency_sec: float = 0.0,
        cv_char_count: int = 0,
        jd_char_count: int = 0,
        missing_skills: list[str] | None = None,
        job_category: str = "Unknown"
    ) -> VisitorMetrics:
        """Increment match evaluation count and track detailed metrics."""
        with self._lock:
            data = self._read_data()
            data["total_matches"] = data.get("total_matches", 0) + 1
            
            # Sums
            data["total_score_sum"] += score
            data["total_latency_sum"] += latency_sec
            data["total_cv_char_count"] += cv_char_count
            data["total_jd_char_count"] += jd_char_count
            
            # Score Distribution Buckets (assuming score is 0.0 to 1.0)
            dist = data["score_distribution"]
            score_pct = score * 100.0
            if score_pct <= 25.0:
                dist["0-25"] += 1
            elif score_pct <= 50.0:
                dist["25-50"] += 1
            elif score_pct <= 75.0:
                dist["50-75"] += 1
            else:
                dist["75-100"] += 1
            
            # Missing Skills Frequencies by Job Category
            if missing_skills:
                freq_by_cat = data.setdefault("missing_skills_frequency", {})
                cat_freq = freq_by_cat.setdefault(job_category, {})
                for skill in missing_skills:
                    cat_freq[skill] = cat_freq.get(skill, 0) + 1
            
            self._write_data(data)
            return self._build_metrics_obj(data)

    def get_metrics(self) -> VisitorMetrics:
        """Retrieve current metrics snapshot."""
        with self._lock:
            data = self._read_data()
            return self._build_metrics_obj(data)
