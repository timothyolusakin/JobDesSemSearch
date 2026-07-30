from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class CategoryReport:
    score: float
    matched: set[str]
    missing: set[str]
    required_count: int


@dataclass(frozen=True)
class CandidateStrength:
    title: str
    category: str
    cv_evidence: str
    matched_requirement: str
    similarity_score: float
    skills: set[str]




@dataclass(frozen=True)
class CandidateStrengthProfile:
    primary_archetype: str
    top_strengths: list[CandidateStrength]
    category_dominance: dict[str, float]
    value_add_strengths: list[str]


@dataclass(frozen=True)
class MatchResult:
    final_score: float
    semantic_score: float
    skill_score: float
    category_reports: dict[str, CategoryReport]
    strength_profile: CandidateStrengthProfile | None = None


@dataclass(frozen=True)
class VisitorMetrics:
    total_visits: int
    total_matches: int
    unique_visitors: int