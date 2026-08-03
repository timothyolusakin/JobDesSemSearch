from __future__ import annotations
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from infrastructure.semantic import SBERTSemanticMatcher
    from application.matcher_service import CVJobMatcherService


class InputValidator:
    """Validator for verifying if user inputs are proper CVs and Job Descriptions."""

    COMMON_ENGLISH_STOPWORDS = {
        "the", "and", "to", "of", "in", "with", "for", "a", "an", "is", "on", "at", "by", "this", "it", "that", "from", "as"
    }

    CV_REFERENCE_BASELINE = (
        "Professional profile summary of qualifications. Employment work history: Senior Software Engineer, Developer, "
        "Analyst, Manager. Education background: Bachelor of Science in Computer Science, Master's Degree. Technical skills: "
        "programming languages, databases, web frameworks, systems. Projects and professional achievements."
    )

    JD_REFERENCE_BASELINE = (
        "Job description role summary. We are looking for a candidate responsible for designing, building, and maintaining "
        "applications. Requirements and qualifications: bachelor's degree, years of experience, expertise in technical stack. "
        "Key responsibilities and duties: write clean code, collaborate with cross-functional teams, solve problems."
    )

    @classmethod
    def validate_word_count(cls, text: str, min_words: int = 30) -> bool:
        """Returns True if the text contains at least min_words."""
        words = text.split()
        return len(words) >= min_words

    @classmethod
    def is_gibberish(cls, text: str) -> bool:
        """Heuristic check to determine if the input text is gibberish/nonsense.
        
        Checks:
        1. Alphanumeric ratio (should be >= 40% of non-whitespace characters).
        2. Presence of basic English stop words.
        3. Average word length (natural text is typically between 3 and 10 characters).
        """
        cleaned = text.strip()
        if not cleaned:
            return True

        # 1. Alphanumeric check
        total_chars = len(cleaned.replace(" ", "").replace("\n", "").replace("\t", ""))
        if total_chars == 0:
            return True
        alnum_chars = sum(1 for c in cleaned if c.isalnum())
        alnum_ratio = alnum_chars / len(cleaned)
        if alnum_ratio < 0.4:
            return True

        # 2. Stop words check
        words = [w.lower().strip(".,;:!?()[]{}") for w in cleaned.split()]
        stopword_count = sum(1 for w in words if w in cls.COMMON_ENGLISH_STOPWORDS)
        if len(words) > 10 and stopword_count == 0:
            return True

        # 3. Average word length check
        if words:
            avg_len = sum(len(w) for w in words) / len(words)
            if avg_len > 15 or avg_len < 2.5:
                return True

        return False

    @classmethod
    def has_cv_patterns(cls, text: str) -> bool:
        """Checks for resume-specific indicators (contact details, year ranges, section headers)."""
        text_lower = text.lower()

        # Check contact details (email or typical resume profile link)
        email_pattern = r'[\w\.-]+@[\w\.-]+\.\w+'
        profile_pattern = r'(linkedin\.com/in/|github\.com/|portfolio)'
        has_contact = bool(re.search(email_pattern, text) or re.search(profile_pattern, text_lower))

        # Check year/date ranges (e.g. 2018 - 2021, Jan 2020)
        year_range_pattern = r'\b(19\d{2}|20\d{2})\s*[-–—/]\s*(20\d{2}|[Pp]resent|[Cc]urrent)\b'
        month_year_pattern = r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b'
        has_dates = bool(re.search(year_range_pattern, text) or re.search(month_year_pattern, text))

        # Check section headers with word boundaries to avoid false substring matches
        cv_headers = ["experience", "education", "skills", "employment", "history", "projects", "contact", "email", "phone"]
        header_matches = sum(1 for h in cv_headers if re.search(rf"\b{h}\b", text_lower))

        # A valid CV typically has contact details, date ranges, or multiple standard section headings
        return has_contact or has_dates or header_matches >= 3

    @classmethod
    def has_jd_patterns(cls, text: str) -> bool:
        """Checks for job description-specific indicators (requirements, responsibilities, etc.)."""
        text_lower = text.lower()

        jd_headers = ["requirements", "responsibilities", "qualifications", "role", "duties", "we are looking for", "about the role", "required skills"]
        header_matches = sum(1 for h in jd_headers if h in text_lower)
        return header_matches >= 1

    @classmethod
    def check_semantic_similarity(
        cls, text: str, doc_type: str, semantic_matcher: SBERTSemanticMatcher
    ) -> float:
        """Computes semantic similarity of text against a prototype CV or JD."""
        baseline = cls.CV_REFERENCE_BASELINE if doc_type == "cv" else cls.JD_REFERENCE_BASELINE
        try:
            return semantic_matcher.compute_similarity(text, baseline)
        except Exception:
            return 0.0

    @classmethod
    def validate_all(
        cls, cv_text: str, jd_text: str, taxonomy_key: str, matcher_service: CVJobMatcherService
    ) -> tuple[bool, str | None, list[str]]:
        """Performs a full suite of validation on CV and JD.
        
        Returns:
            (is_valid, error_message, list_of_warnings)
        """
        warnings = []

        # Clean/strip inputs
        cv_clean = cv_text.strip()
        jd_clean = jd_text.strip()

        # 1. Empty checks
        if not cv_clean:
            return False, "Please provide the Candidate CV / Resume text.", []
        if not jd_clean:
            return False, "Please provide the Job Description text.", []

        # 2. Word Count check (Hard block at less than 20 words)
        if not cls.validate_word_count(cv_clean, min_words=20):
            return False, "The CV text is too short to be processed (minimum 20 words).", []
        if not cls.validate_word_count(jd_clean, min_words=20):
            return False, "The Job Description text is too short to be processed (minimum 20 words).", []

        # 3. Gibberish checks
        if cls.is_gibberish(cv_clean):
            return False, "The CV text appears to be gibberish or non-English text.", []
        if cls.is_gibberish(jd_clean):
            return False, "The Job Description text appears to be gibberish or non-English text.", []

        # 4. Pattern checks (Non-blocking warnings)
        if not cls.has_cv_patterns(cv_clean):
            warnings.append("CV Warning: Standard resume patterns (dates, contact info, or section headers) were not detected.")
        if not cls.has_jd_patterns(jd_clean):
            warnings.append("Job Description Warning: Standard JD headings (requirements, responsibilities, or qualifications) were not detected.")

        # 5. Semantic similarity baseline check (Non-blocking warnings)
        cv_sim = cls.check_semantic_similarity(cv_clean, "cv", matcher_service.semantic_matcher)
        jd_sim = cls.check_semantic_similarity(jd_clean, "jd", matcher_service.semantic_matcher)

        if cv_sim < 0.20:
            warnings.append(f"CV Warning: Low semantic alignment with standard resume structures (score: {cv_sim:.2f}).")
        if jd_sim < 0.20:
            warnings.append(f"Job Description Warning: Low semantic alignment with standard job listings (score: {jd_sim:.2f}).")

        # 6. Zero skills extraction check (Non-blocking warnings)
        try:
            cv_skills = matcher_service.skill_extractor.extract_skills(cv_clean)
            total_cv_skills = sum(len(skills) for skills in cv_skills.values())
            if total_cv_skills == 0:
                warnings.append(f"Taxonomy Warning: No relevant skills extracted from the CV for the '{taxonomy_key}' role.")
        except Exception:
            pass

        return True, None, warnings
