from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from domain.models import TaxonomyAggregate, TaxonomyEvent

# Default taxonomy data used for initial Version 1 database seeding
DEFAULT_TAXONOMIES: dict[str, dict[str, list[str]]] = {
    "Data Engineering": {
        "Orchestration": ["Airflow", "Dagster", "Prefect"],
        "Transformation & Modeling": ["dbt", "SQL", "Data Modeling", "Star Schema", "Python"],
        "Data Warehousing": ["Snowflake", "BigQuery", "Redshift", "Databricks"],
        "Cloud & Infrastructure": ["AWS", "GCP", "Terraform", "Docker", "Azure"]
    },
    "Data Science": {
        "Machine Learning": ["Scikit-Learn", "XGBoost", "Random Forest", "Regression"],
        "Deep Learning": ["PyTorch", "TensorFlow", "Keras", "Transformers"],
        "Analytics & Math": ["Python", "Pandas", "NumPy", "Statistics", "Hypothesis Testing"],
        "Deployment": ["MLflow", "FastAPI", "Docker", "ONNX"]
    },
    "Analytics Engineering": {
        "Data Transformation & Modeling": ["dbt", "SQL", "Kimball", "Data Vault"],
        "Business Intelligence & Viz": ["Looker", "Tableau", "Power BI", "Metabase"],
        "Data Quality & Testing": ["Great Expectations", "dbt-expectations", "Soda"],
        "Version Control & Orchestration": ["Git", "GitHub Actions", "Airflow", "Dagster"]
    }
}


@dataclass(frozen=True, kw_only=True)
class BaseTaxonomy:
    """Dynamic wrapper holding taxonomy categories dictionary."""
    categories: dict[str, list[str]] = field(default_factory=dict)

    def get_categories(self) -> dict[str, list[str]]:
        return self.categories


class ITaxonomyRepository(ABC):
    """Abstract Repository Interface for Versioned Taxonomy Persistence."""

    @abstractmethod
    def get_latest_state(self) -> tuple[TaxonomyAggregate, int]:
        """Returns tuple of (TaxonomyAggregate, latest_version)."""
        pass

    @abstractmethod
    def save(self, aggregate: TaxonomyAggregate, event: TaxonomyEvent) -> int:
        """Saves a new version snapshot and event log. Returns new version number."""
        pass

    @abstractmethod
    def get_version_history(self) -> list[dict]:
        """Returns audit history list of all version snapshots."""
        pass

    @abstractmethod
    def get_state_at_version(self, version: int) -> tuple[TaxonomyAggregate, int]:
        """Returns aggregate snapshot at a specific version."""
        pass