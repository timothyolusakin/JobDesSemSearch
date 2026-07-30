import os
import tempfile
import unittest
from domain.models import TaxonomyAggregate, TaxonomyEvent, ActionType
from infrastructure.postgres_taxonomy_repository import PostgresTaxonomyRepository
from application.taxonomy_service import TaxonomyApplicationService


class TestVersionedTaxonomyRepository(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fallback_file = os.path.join(self.temp_dir.name, "taxonomy_test.json")
        self.repo = PostgresTaxonomyRepository(db_url=None, fallback_file=self.fallback_file)
        self.service = TaxonomyApplicationService(repository=self.repo)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_initial_seeding(self):
        aggregate, version = self.repo.get_latest_state()
        self.assertEqual(version, 1)
        taxonomies = aggregate.to_dict()
        self.assertIn("Data Engineering", taxonomies)
        self.assertIn("Data Science", taxonomies)
        self.assertIn("Analytics Engineering", taxonomies)

    def test_create_and_edit_taxonomy_event_sourcing(self):
        # Create new taxonomy
        v2 = self.service.create_taxonomy(
            name="MLOps Engineering",
            categories={"Model Registry": ["MLflow", "W&B"], "Serving": ["Triton", "TorchServe"]},
            updated_by="admin_test"
        )
        self.assertEqual(v2, 2)

        active = self.service.get_active_taxonomies()
        self.assertIn("MLOps Engineering", active)

        # Edit existing taxonomy
        v3 = self.service.edit_taxonomy(
            name="MLOps Engineering",
            categories={"Model Registry": ["MLflow", "Neptune"], "Serving": ["Triton", "FastAPI"]},
            updated_by="admin_test"
        )
        self.assertEqual(v3, 3)

        updated_tax = self.service.read_taxonomy("MLOps Engineering")
        self.assertEqual(updated_tax["Model Registry"], ["MLflow", "Neptune"])

    def test_version_rollback(self):
        # Create V2
        self.service.create_taxonomy(
            name="Cybersecurity",
            categories={"Network": ["Wireshark", "Nmap"]},
            updated_by="admin_test"
        )
        
        active_v2 = self.service.get_active_taxonomies()
        self.assertIn("Cybersecurity", active_v2)

        # Rollback to V1
        v3 = self.service.rollback_to_version(1, updated_by="admin_test")
        self.assertEqual(v3, 3)

        # Active state at V3 should equal historical V1 (Cybersecurity no longer in active aggregate)
        active_v3 = self.service.get_active_taxonomies()
        self.assertNotIn("Cybersecurity", active_v3)
        self.assertIn("Data Science", active_v3)

    def test_audit_history_log(self):
        self.service.create_taxonomy("DevOps", {"CI/CD": ["GitHub Actions"]}, updated_by="admin_1")
        history = self.service.get_history()
        self.assertGreaterEqual(len(history), 2)
        latest_event = history[0]
        self.assertEqual(latest_event["version"], 2)
        self.assertEqual(latest_event["action_type"], ActionType.ADDED.value)


if __name__ == "__main__":
    unittest.main()
