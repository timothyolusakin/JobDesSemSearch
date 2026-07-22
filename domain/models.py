from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class CategoryReport:
    score: float
    matched: set[str]
    missing: set[str]
    required_count: int


@dataclass(frozen=True)
class MatchResult:
    final_score: float
    semantic_score: float
    skill_score: float
    category_reports: dict[str, CategoryReport]