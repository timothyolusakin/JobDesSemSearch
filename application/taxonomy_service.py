from __future__ import annotations
from typing import Dict, List, Optional
from domain.models import TaxonomyEvent, ActionType, TaxonomyAggregate
from domain.taxonomies import ITaxonomyRepository
from infrastructure.postgres_taxonomy_repository import PostgresTaxonomyRepository


class TaxonomyApplicationService:
    """Application Use Case Service for Dynamic, Versioned Taxonomy Management."""

    def __init__(self, repository: ITaxonomyRepository | None = None):
        self.repository = repository or PostgresTaxonomyRepository()

    def get_active_taxonomies(self) -> Dict[str, Dict[str, List[str]]]:
        """Fetch latest state of all active taxonomies."""
        aggregate, _ = self.repository.get_latest_state()
        return aggregate.to_dict()

    def create_taxonomy(self, name: str, categories: Dict[str, List[str]], updated_by: str = "system") -> int:
        """Add a new taxonomy and store new version snapshot."""
        aggregate, _ = self.repository.get_latest_state()
        aggregate.add_taxonomy(name, categories)
        event = TaxonomyEvent(ActionType.ADDED, target_taxonomy=name, updated_by=updated_by)
        return self.repository.save(aggregate, event)

    def edit_taxonomy(self, name: str, categories: Dict[str, List[str]], updated_by: str = "system") -> int:
        """Update an existing taxonomy and store new version snapshot."""
        aggregate, _ = self.repository.get_latest_state()
        aggregate.update_taxonomy(name, categories)
        event = TaxonomyEvent(ActionType.EDITED, target_taxonomy=name, updated_by=updated_by)
        return self.repository.save(aggregate, event)

    def read_taxonomy(self, name: str) -> Optional[Dict[str, List[str]]]:
        """Fetch categories for a specific taxonomy by name."""
        aggregate, _ = self.repository.get_latest_state()
        return aggregate.get_taxonomy(name)

    def rollback_to_version(self, target_version: int, updated_by: str = "system") -> int:
        """Restore aggregate state from a past version and append a new version with ActionType.ROLLBACK."""
        historical_aggregate, _ = self.repository.get_state_at_version(target_version)
        event = TaxonomyEvent(ActionType.ROLLBACK, target_taxonomy=f"V_{target_version}", updated_by=updated_by)
        return self.repository.save(historical_aggregate, event)

    def get_history(self) -> List[dict]:
        """Fetch audit log of all version history snapshots."""
        return self.repository.get_version_history()
