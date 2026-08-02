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
    average_score: float = 0.0
    score_distribution: dict[str, int] = None
    avg_latency_sec: float = 0.0
    avg_cv_char_count: float = 0.0
    avg_jd_char_count: float = 0.0
    top_missing_skills: dict[str, list[tuple[str, int]]] = None


@dataclass(frozen=True)
class LearningResource:
    name: str
    url: str
    type: str = "Course"       # Course, Documentation, Certification, Book
    est_hours: float = 5.0
    cost: str = "Free"


@dataclass(frozen=True)
class SkillGapRemediationPlan:
    missing_skills: list[str]
    total_est_hours: float
    recommended_resources: dict[str, list[LearningResource]]



from enum import Enum
from typing import Dict, List, Optional


class ActionType(str, Enum):
    ADDED = "ADDED"
    EDITED = "EDITED"
    ROLLBACK = "ROLLBACK"


@dataclass(frozen=True)
class TaxonomyEvent:
    action_type: ActionType
    target_taxonomy: str
    updated_by: str = "system"


class TaxonomyAggregate:
    """Aggregate Root enforcing taxonomy state invariants."""

    def __init__(self, taxonomies: Optional[Dict[str, Dict[str, List[str]]]] = None):
        self._taxonomies: Dict[str, Dict[str, List[str]]] = taxonomies or {}

    def get_taxonomy(self, name: str) -> Optional[Dict[str, List[str]]]:
        return self._taxonomies.get(name)

    def add_taxonomy(self, name: str, categories: Dict[str, List[str]]):
        if name in self._taxonomies:
            raise ValueError(f"Domain Error: Taxonomy '{name}' already exists.")
        self._taxonomies[name] = categories

    def update_taxonomy(self, name: str, categories: Dict[str, List[str]]):
        if name not in self._taxonomies:
            raise ValueError(f"Domain Error: Taxonomy '{name}' does not exist.")
        self._taxonomies[name] = categories

    def to_dict(self) -> dict:
        return self._taxonomies