import os
import tempfile
import unittest
from domain.models import MatchResult, CategoryReport
from domain.taxonomies import DEFAULT_TAXONOMIES
from infrastructure.postgres_taxonomy_repository import PostgresTaxonomyRepository
from application.taxonomy_service import TaxonomyApplicationService
from application.learning_path_service import LearningPathApplicationService


class TestLearningPathAndVersionedRollback(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.fallback_file = os.path.join(self.temp_dir.name, "taxonomy_learning_test.json")
        self.repo = PostgresTaxonomyRepository(db_url=None, fallback_file=self.fallback_file)
        self.taxonomy_service = TaxonomyApplicationService(repository=self.repo)
        self.learning_service = LearningPathApplicationService(repository=self.repo)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_remediation_plan_generation(self):
        # Create mock MatchResult with missing skills "Airflow" and "dbt"
        cat_report = CategoryReport(
            score=0.5,
            matched={"SQL"},
            missing={"Airflow", "dbt"},
            required_count=3
        )
        match_result = MatchResult(
            final_score=0.75,
            semantic_score=0.8,
            skill_score=0.5,
            category_reports={"Orchestration": cat_report}
        )

        plan = self.learning_service.generate_remediation_plan(match_result, "Data Engineering")

        self.assertEqual(plan.missing_skills, ["Airflow", "dbt"])
        self.assertIn("Airflow", plan.recommended_resources)
        self.assertIn("dbt", plan.recommended_resources)
        self.assertGreater(plan.total_est_hours, 0)

        airflow_res = plan.recommended_resources["Airflow"]
        self.assertGreaterEqual(len(airflow_res), 1)
        self.assertIn("Apache Airflow", airflow_res[0].name)

    def test_version_rollback_removes_added_learning_resources(self):
        # V1: Airflow has initial 2 resources from DEFAULT_TAXONOMIES
        aggregate_v1, _ = self.repo.get_latest_state()
        v1_de_tax = aggregate_v1.get_taxonomy("Data Engineering")
        v1_airflow_res = v1_de_tax.get("resources", {}).get("Airflow", [])
        self.assertEqual(len(v1_airflow_res), 2)

        # V2: Admin edits "Data Engineering" taxonomy to add a 3rd custom resource for Airflow
        updated_de_tax = json_deep_copy(v1_de_tax)
        updated_de_tax["resources"]["Airflow"].append({
            "name": "Custom Advanced Airflow Mastery",
            "url": "https://example.com/airflow-mastery",
            "type": "Course",
            "est_hours": 20.0,
            "cost": "$299"
        })

        v2 = self.taxonomy_service.edit_taxonomy("Data Engineering", updated_de_tax, updated_by="admin_test")
        self.assertEqual(v2, 2)

        # Verify V2 returns 3 resources
        cat_report = CategoryReport(score=0.0, matched=set(), missing={"Airflow"}, required_count=1)
        match_result = MatchResult(final_score=0.5, semantic_score=0.5, skill_score=0.0, category_reports={"Orchestration": cat_report})

        plan_v2 = self.learning_service.generate_remediation_plan(match_result, "Data Engineering")
        self.assertEqual(len(plan_v2.recommended_resources["Airflow"]), 3)

        # Rollback to V1
        v3 = self.taxonomy_service.rollback_to_version(1, updated_by="admin_test")
        self.assertEqual(v3, 3)

        # Verify state restored to V1: Only original 2 resources exist (the 3rd added in V2 is removed!)
        plan_v3 = self.learning_service.generate_remediation_plan(match_result, "Data Engineering")
        self.assertEqual(len(plan_v3.recommended_resources["Airflow"]), 2)
        res_names = [r.name for r in plan_v3.recommended_resources["Airflow"]]
        self.assertNotIn("Custom Advanced Airflow Mastery", res_names)


def json_deep_copy(obj):
    import json
    return json.loads(json.dumps(obj))


if __name__ == "__main__":
    unittest.main()
