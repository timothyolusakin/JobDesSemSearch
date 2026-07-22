from __future__ import annotations
from dataclasses import dataclass, field

@dataclass(frozen=True)
class BaseTaxonomy:
    categories: dict[str, list[str]]

    def get_categories(self) -> dict[str, list[str]]:
        return self.categories

@dataclass(frozen=True)
class DataScience(BaseTaxonomy):
    """Predefined taxonomy for Data Science roles."""
    categories: dict[str, list[str]] = field(default_factory=lambda: {
        "Machine Learning": ["Scikit-Learn", "XGBoost", "Random Forest", "Regression"],
        "Deep Learning": ["PyTorch", "TensorFlow", "Keras", "Transformers"],
        "Analytics & Math": ["Python", "Pandas", "NumPy", "Statistics", "Hypothesis Testing"],
        "Deployment": ["MLflow", "FastAPI", "Docker", "ONNX"]
    })


@dataclass(frozen=True)
class DataEngineering(BaseTaxonomy):
    """Predefined taxonomy for Data Engineering roles."""
    categories: dict[str, list[str]] = field(default_factory=lambda: {
        "Orchestration": ["Airflow", "Dagster", "Prefect"],
        "Transformation & Modeling": ["dbt", "SQL", "Data Modeling", "Star Schema"],
        "Data Warehousing": ["Snowflake", "BigQuery", "Redshift", "Databricks"],
        "Cloud & Infrastructure": ["AWS", "GCP", "Terraform", "Docker"]
    })