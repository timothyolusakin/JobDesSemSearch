import unittest
from domain.taxonomies import BaseTaxonomy, DEFAULT_TAXONOMIES
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from infrastructure.chunker import TextChunker
from application.strength_service import CandidateStrengthAnalyzer
from application.matcher_service import CVJobMatcherService


class TestCandidateStrengthAnalyzer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.taxonomy = BaseTaxonomy(categories=DEFAULT_TAXONOMIES["Data Science"])
        cls.extractor = SpaCySkillExtractor(taxonomy=cls.taxonomy)
        cls.semantic_matcher = SBERTSemanticMatcher()
        cls.chunker = TextChunker()
        cls.analyzer = CandidateStrengthAnalyzer(
            skill_extractor=cls.extractor,
            semantic_matcher=cls.semantic_matcher,
            chunker=cls.chunker,
            all_taxonomies=DEFAULT_TAXONOMIES
        )

    def test_chunker_splitting(self):
        sample_cv = """
        • Architected deep learning models in PyTorch for image classification.
        • Deployed REST API endpoints using FastAPI inside Docker containers.
        • Optimized SQL queries and statistical hypothesis testing.
        """
        chunks = self.chunker.chunk_text(sample_cv)
        self.assertGreaterEqual(len(chunks), 3)

    def test_strength_profile_generation(self):
        cv = """
        Experienced Data Scientist skilled in Python, PyTorch, and XGBoost.
        Built deep learning models using PyTorch for computer vision.
        Deployed microservices via FastAPI on Docker containers.
        Also proficient in Snowflake and Airflow for data pipelines.
        """
        jd = """
        Seeking a Data Scientist proficient in Machine Learning (XGBoost), Deep Learning with PyTorch, and FastAPI API deployment.
        """
        matcher = CVJobMatcherService(
            skill_extractor=self.extractor,
            semantic_matcher=self.semantic_matcher
        )
        matcher.strength_analyzer.all_taxonomies = DEFAULT_TAXONOMIES
        result = matcher.evaluate(cv, jd)

        self.assertIsNotNone(result.strength_profile)
        sp = result.strength_profile
        self.assertTrue(len(sp.top_strengths) > 0)
        self.assertIsNotNone(sp.primary_archetype)

        top_strength = sp.top_strengths[0]
        self.assertTrue(len(top_strength.cv_evidence) > 0)
        self.assertTrue(len(top_strength.matched_requirement) > 0)


if __name__ == "__main__":
    unittest.main()
