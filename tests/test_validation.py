import unittest
from unittest.mock import MagicMock
from utils.validation import InputValidator


class TestInputValidator(unittest.TestCase):

    def setUp(self):
        # Set up a mock semantic matcher
        self.mock_semantic_matcher = MagicMock()
        self.mock_semantic_matcher.compute_similarity.return_value = 0.5

        # Set up a mock skill extractor
        self.mock_skill_extractor = MagicMock()
        self.mock_skill_extractor.extract_skills.return_value = {"Programming": {"Python"}}

        # Set up a mock CV/Job Matcher service
        self.mock_matcher_service = MagicMock()
        self.mock_matcher_service.semantic_matcher = self.mock_semantic_matcher
        self.mock_matcher_service.skill_extractor = self.mock_skill_extractor

    def test_validate_word_count(self):
        short_text = "This is short"
        long_text = " ".join(["word"] * 40)
        self.assertFalse(InputValidator.validate_word_count(short_text, min_words=20))
        self.assertTrue(InputValidator.validate_word_count(long_text, min_words=20))

    def test_is_gibberish(self):
        # Gibberish check: random keys
        self.assertTrue(InputValidator.is_gibberish("asdfghjklqwertyuiopasdfghjkl"))
        # Too low alphanumeric ratio
        self.assertTrue(InputValidator.is_gibberish("!!! @@@ ### $$$ %%% ^^^ &&&"))
        # Natural text with stopwords
        self.assertFalse(InputValidator.is_gibberish(
            "Experienced software engineer with strong experience in building web applications."
        ))

    def test_has_cv_patterns(self):
        # Text with resume section headers and contact details
        valid_cv = "Contact: test@example.com. Experience: worked as developer from 2018-2022. Education: BS in CS."
        self.assertTrue(InputValidator.has_cv_patterns(valid_cv))

        # Text with no resume signatures
        invalid_cv = "This is a random paragraph without any dates or email addresses or experience sections."
        self.assertFalse(InputValidator.has_cv_patterns(invalid_cv))

    def test_has_jd_patterns(self):
        # Text with job description headings
        valid_jd = "Responsibilities: Design databases. Requirements: 5 years experience with SQL."
        self.assertTrue(InputValidator.has_jd_patterns(valid_jd))

        # Text without job description headings
        invalid_jd = "Just a friendly message saying hello."
        self.assertFalse(InputValidator.has_jd_patterns(invalid_jd))

    def test_validate_all_successful(self):
        cv = (
            "Experienced Software Engineer with a strong background in developing scalable applications. "
            "Email: alice@example.com. Employment: 2019-2023 at TechCorp. Education: BS in CS. "
            "Skills: Python, SQL, Docker, AWS, Git, Java, C++, Kubernetes, Linux, databases, and microservices design."
        )
        jd = (
            "Looking for a Software Engineer to join our team. Responsibilities include building backend services, "
            "optimizing database queries, and deploying Docker containers. Requirements: BS in CS and 3+ years of experience with Python."
        )
        
        is_valid, error_msg, warnings = InputValidator.validate_all(
            cv, jd, "Data Engineering", self.mock_matcher_service
        )
        self.assertTrue(is_valid)
        self.assertIsNone(error_msg)
        self.assertEqual(len(warnings), 0)

    def test_validate_all_empty(self):
        is_valid, error_msg, warnings = InputValidator.validate_all(
            "", "Looking for software engineer to join our team and build services.", "Data Engineering", self.mock_matcher_service
        )
        self.assertFalse(is_valid)
        self.assertIn("Please provide the Candidate CV", error_msg)

    def test_validate_all_low_similarity_and_no_skills(self):
        # Low similarity mock
        self.mock_semantic_matcher.compute_similarity.return_value = 0.05
        # No skills extracted mock
        self.mock_skill_extractor.extract_skills.return_value = {"Programming": set()}

        cv = (
            "Experienced Software Engineer with a strong background in developing scalable applications. "
            "Email: alice@example.com. Employment: 2019-2023 at TechCorp. Education: BS in CS. "
            "Skills: Python, SQL, Docker, AWS, Git, Java, C++, Kubernetes, Linux, databases, and microservices design."
        )
        jd = (
            "Looking for a Software Engineer to join our team. Responsibilities include building backend services, "
            "optimizing database queries, and deploying Docker containers. Requirements: BS in CS and 3+ years of experience with Python."
        )

        is_valid, error_msg, warnings = InputValidator.validate_all(
            cv, jd, "Data Engineering", self.mock_matcher_service
        )
        self.assertTrue(is_valid)
        self.assertIsNone(error_msg)
        self.assertGreater(len(warnings), 0)
        self.assertTrue(any("Low semantic alignment" in w for w in warnings))
        self.assertTrue(any("No relevant skills extracted" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
