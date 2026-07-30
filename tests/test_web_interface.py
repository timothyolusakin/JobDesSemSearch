import os
import tempfile
import unittest
from interfaces.web.app import create_app
from infrastructure.analytics_repository import AnalyticsRepository
from application.analytics_service import AnalyticsService


class TestWebInterfaceAndAnalytics(unittest.TestCase):

    def setUp(self):
        # Create temp analytics data file
        self.temp_dir = tempfile.TemporaryDirectory()
        self.analytics_file = os.path.join(self.temp_dir.name, "analytics_test.json")
        self.repo = AnalyticsRepository(data_file=self.analytics_file)
        self.analytics_service = AnalyticsService(repository=self.repo)

        # Create test Flask client
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_analytics_repository_counters(self):
        # Test visits recording
        m1 = self.repo.record_visit("visitor_1")
        self.assertEqual(m1.total_visits, 1)
        self.assertEqual(m1.unique_visitors, 1)

        m2 = self.repo.record_visit("visitor_1")
        self.assertEqual(m2.total_visits, 2)
        self.assertEqual(m2.unique_visitors, 1)

        m3 = self.repo.record_visit("visitor_2")
        self.assertEqual(m3.total_visits, 3)
        self.assertEqual(m3.unique_visitors, 2)

        # Test match recording
        m4 = self.repo.record_match()
        self.assertEqual(m4.total_matches, 1)

    def test_web_index_route(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"JobDesSemSearch", response.data)
        self.assertIn(b"Domain Role Taxonomy", response.data)

    def test_web_match_route_empty_inputs(self):
        response = self.client.post("/match", data={
            "cv_text": "",
            "jd_text": "",
            "taxonomy": "Data Engineering",
            "semantic_weight": "0.6"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Please provide both a CV and a Job Description", response.data)

    def test_web_match_route_successful_eval(self):
        response = self.client.post("/match", data={
            "cv_text": "Experienced Data Engineer skilled in Python, SQL, Airflow, and Snowflake.",
            "jd_text": "Looking for Data Engineer with SQL, Airflow, and Snowflake experience.",
            "taxonomy": "Data Engineering",
            "semantic_weight": "0.6"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Overall Match Score", response.data)
        self.assertIn(b"Candidate Strength &amp; Archetype Profile", response.data)


if __name__ == "__main__":
    unittest.main()
