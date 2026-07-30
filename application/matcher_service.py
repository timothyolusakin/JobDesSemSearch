from __future__ import annotations
from domain.models import MatchResult, CategoryReport
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.strength_service import CandidateStrengthAnalyzer

class CVJobMatcherService:
    def __init__(
        self,
        skill_extractor: SpaCySkillExtractor,
        semantic_matcher: SBERTSemanticMatcher,
        semantic_weight: float = 0.50
    ) -> None:
        self.skill_extractor = skill_extractor
        self.semantic_matcher = semantic_matcher
        self.semantic_weight = semantic_weight
        self.skill_weight = 1.0 - semantic_weight
        self.strength_analyzer = CandidateStrengthAnalyzer(
            skill_extractor=self.skill_extractor,
            semantic_matcher=self.semantic_matcher
        )

    def evaluate(self, cv_text: str, jd_text: str) -> MatchResult:
        semantic_score = self.semantic_matcher.compute_similarity(cv_text, jd_text)
        cv_skills = self.skill_extractor.extract_skills(cv_text)
        jd_skills = self.skill_extractor.extract_skills(jd_text)

        category_reports: dict[str, CategoryReport] = {}
        total_jd_skills = 0
        total_matched_skills = 0

        taxonomy_map = self.skill_extractor.taxonomy.get_categories()

        for cat in taxonomy_map.keys():
            req_skills = jd_skills[cat]
            cand_skills = cv_skills[cat]

            # Normalize skills to lowercase for comparison
            req_skills_lower = {skill.lower() for skill in req_skills}
            cand_skills_lower = {skill.lower() for skill in cand_skills}

            # Find matched and missing skills (using lowercase comparison)
            matched_lower = req_skills_lower.intersection(cand_skills_lower)
            missing_lower = req_skills_lower.difference(cand_skills_lower)

            # Map back to original case for display
            matched = {skill for skill in req_skills if skill.lower() in matched_lower}
            missing = {skill for skill in req_skills if skill.lower() in missing_lower}

            total_jd_skills += len(req_skills)
            total_matched_skills += len(matched)

            cat_score = (len(matched) / len(req_skills)) if req_skills else 0.0

            category_reports[cat] = CategoryReport(
                score=cat_score,
                matched=matched,
                missing=missing,
                required_count=len(req_skills)
            )

        overall_skill_score = (total_matched_skills / total_jd_skills) if total_jd_skills > 0 else 0.0
        final_score = (self.semantic_weight * semantic_score) + (self.skill_weight * overall_skill_score)

        # Generate candidate strength profile
        strength_profile = self.strength_analyzer.analyze_profile(cv_text, jd_text)

        return MatchResult(
            final_score=final_score,
            semantic_score=semantic_score,
            skill_score=overall_skill_score,
            category_reports=category_reports,
            strength_profile=strength_profile
        )