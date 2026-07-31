from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from domain.models import TaxonomyAggregate, TaxonomyEvent

# Default taxonomy data with embedded learning resources for initial Version 1 database seeding
DEFAULT_TAXONOMIES: dict[str, dict] = {
    "Data Engineering": {
        "categories": {
            "Orchestration": ["Airflow", "Dagster", "Prefect"],
            "Transformation & Modeling": ["dbt", "SQL", "Data Modeling", "Star Schema", "Python"],
            "Data Warehousing": ["Snowflake", "BigQuery", "Redshift", "Databricks"],
            "Cloud & Infrastructure": ["AWS", "GCP", "Terraform", "Docker", "Azure"]
        },
        "resources": {
            "Airflow": [
                { "name": "Apache Airflow Official Fundamentals", "url": "https://airflow.apache.org/docs/", "type": "Documentation", "est_hours": 8.0, "cost": "Free" },
                { "name": "Astronomer Airflow Certification Course", "url": "https://academy.astronomer.io/", "type": "Course", "est_hours": 12.0, "cost": "$150" }
            ],
            "dbt": [
                { "name": "dbt Fundamentals Official Course", "url": "https://courses.getdbt.com/courses/dbt-fundamentals", "type": "Course", "est_hours": 5.0, "cost": "Free" }
            ],
            "Snowflake": [
                { "name": "Snowflake Hands-on Essentials", "url": "https://learn.snowflake.com/", "type": "Course", "est_hours": 10.0, "cost": "Free" }
            ],
            "Docker": [
                { "name": "Docker & Containerization Deep Dive", "url": "https://docs.docker.com/get-started/", "type": "Documentation", "est_hours": 6.0, "cost": "Free" }
            ]
        }
    },
    "Data Science": {
        "categories": {
            "Machine Learning": ["Scikit-Learn", "XGBoost", "Random Forest", "Regression"],
            "Deep Learning": ["PyTorch", "TensorFlow", "Keras", "Transformers"],
            "Analytics & Math": ["Python", "Pandas", "NumPy", "Statistics", "Hypothesis Testing"],
            "Deployment": ["MLflow", "FastAPI", "Docker", "ONNX"]
        },
        "resources": {
            "PyTorch": [
                { "name": "Deep Learning with PyTorch Official Tutorial", "url": "https://pytorch.org/tutorials/", "type": "Documentation", "est_hours": 15.0, "cost": "Free" }
            ],
            "XGBoost": [
                { "name": "XGBoost Machine Learning Guide", "url": "https://xgboost.readthedocs.io/", "type": "Documentation", "est_hours": 6.0, "cost": "Free" }
            ],
            "FastAPI": [
                { "name": "Building High-Performance APIs with FastAPI", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "Documentation", "est_hours": 4.0, "cost": "Free" }
            ]
        }
    },
    "Analytics Engineering": {
        "categories": {
            "Data Transformation & Modeling": ["dbt", "SQL", "Kimball", "Data Vault"],
            "Business Intelligence & Viz": ["Looker", "Tableau", "Power BI", "Metabase"],
            "Data Quality & Testing": ["Great Expectations", "dbt-expectations", "Soda"],
            "Version Control & Orchestration": ["Git", "GitHub Actions", "Airflow", "Dagster"]
        },
        "resources": {
            "Looker": [
                { "name": "Looker Business Intelligence Training", "url": "https://cloud.google.com/training/looker", "type": "Course", "est_hours": 8.0, "cost": "Free" },
            ],
            "Power BI": [
                { "name": "Microsoft Power BI Data Analyst Certification", "url": "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/", "type": "Certification", "est_hours": 20.0, "cost": "$165" }
            ]
        }
    }
}


@dataclass(frozen=True, kw_only=True)
class BaseTaxonomy:
    """Dynamic wrapper holding taxonomy categories and learning resources dictionary."""
    categories: dict[str, list[str]] | dict = field(default_factory=dict)
    resources: dict[str, list[dict]] = field(default_factory=dict)

    def get_categories(self) -> dict[str, list[str]]:
        if "categories" in self.categories and isinstance(self.categories["categories"], dict):
            return self.categories["categories"]
        return self.categories

    def get_resources(self) -> dict[str, list[dict]]:
        if "resources" in self.categories and isinstance(self.categories["resources"], dict):
            return self.categories["resources"]
        return self.resources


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