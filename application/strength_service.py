from __future__ import annotations
from domain.models import CandidateStrength, CandidateStrengthProfile
from domain.taxonomies import BaseTaxonomy
from infrastructure.chunker import TextChunker
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher


class CandidateStrengthAnalyzer:
    """Service for analyzing candidate strengths with JD mapping."""

    def __init__(
        self,
        skill_extractor: SpaCySkillExtractor,
        semantic_matcher: SBERTSemanticMatcher,
        chunker: TextChunker | None = None,
        all_taxonomies: dict[str, dict[str, list[str]]] | None = None
    ) -> None:
        self.skill_extractor = skill_extractor
        self.semantic_matcher = semantic_matcher
        self.chunker = chunker or TextChunker()
        self.all_taxonomies = all_taxonomies or {}

    def analyze_profile(self, cv_text: str, jd_text: str) -> CandidateStrengthProfile:
        cv_chunks = self.chunker.chunk_text(cv_text)
        jd_chunks = self.chunker.chunk_text(jd_text)

        if not cv_chunks or not jd_chunks:
            return CandidateStrengthProfile(
                primary_archetype="General Technical Profile",
                top_strengths=[],
                category_dominance={},
                value_add_strengths=[]
            )

        # 1. Compute Pairwise Chunk Similarity Matrix (CV chunks x JD chunks)
        sim_matrix = self.semantic_matcher.compute_chunk_matrix(cv_chunks, jd_chunks)

        # 2. Map CV Chunks to Best-Matched JD Requirement Chunks
        chunk_evals: list[dict] = []
        category_counts: dict[str, int] = {cat: 0 for cat in self.skill_extractor.taxonomy.get_categories()}
        cv_all_skills: set[str] = set()

        for i, cv_chunk in enumerate(cv_chunks):
            cv_skills_by_cat = self.skill_extractor.extract_skills(cv_chunk)
            cv_chunk_skills = {skill for cat_skills in cv_skills_by_cat.values() for skill in cat_skills}
            cv_all_skills.update(cv_chunk_skills)

            # Primary taxonomy category for this CV chunk
            primary_cat = "General Capability"
            for cat, skills in cv_skills_by_cat.items():
                if skills:
                    primary_cat = cat
                    category_counts[cat] = category_counts.get(cat, 0) + len(skills)

            # Find closest matching JD requirement chunk
            row_scores = sim_matrix[i] if i < len(sim_matrix) else []
            if row_scores:
                best_jd_idx = max(range(len(row_scores)), key=lambda j: row_scores[j])
                best_score = row_scores[best_jd_idx]
                matched_jd_req = jd_chunks[best_jd_idx]
            else:
                best_score = 0.0
                matched_jd_req = "General Role Alignment"

            chunk_evals.append({
                "cv_evidence": cv_chunk,
                "matched_requirement": matched_jd_req,
                "category": primary_cat,
                "score": best_score,
                "skills": cv_chunk_skills
            })

        # 3. Sort by highest match score
        sorted_chunks = sorted(chunk_evals, key=lambda x: x["score"], reverse=True)

        top_strengths: list[CandidateStrength] = []
        seen_cv_texts: set[str] = set()

        for item in sorted_chunks:
            cv_text_str = item["cv_evidence"]
            if cv_text_str in seen_cv_texts:
                continue
            seen_cv_texts.add(cv_text_str)

            score = item["score"]
            skills = item["skills"]
            cat = item["category"]
            jd_req = item["matched_requirement"]

            if score > 0.40 or skills:
                title = self._generate_title(skills, cat, jd_req)

                top_strengths.append(
                    CandidateStrength(
                        title=title,
                        category=cat,
                        cv_evidence=cv_text_str,
                        matched_requirement=jd_req,
                        similarity_score=round(score, 4),
                        skills=skills
                    )
                )

            if len(top_strengths) >= 5:
                break

        # 4. Calculate Category Dominance Ratio
        total_skills_extracted = sum(category_counts.values())
        category_dominance: dict[str, float] = {}
        for cat, count in category_counts.items():
            category_dominance[cat] = round(count / total_skills_extracted, 2) if total_skills_extracted > 0 else 0.0

        # 5. Primary Archetype
        primary_archetype = self._determine_archetype(cv_text)

        # 6. Value-Add Skills (in CV but not in JD)
        jd_extracted = self.skill_extractor.extract_skills(jd_text)
        jd_skills_lower = {
            s.lower() for cat_skills in jd_extracted.values() for s in cat_skills
        }
        value_add_skills = [
            skill for skill in sorted(cv_all_skills)
            if skill.lower() not in jd_skills_lower
        ]

        return CandidateStrengthProfile(
            primary_archetype=primary_archetype,
            top_strengths=top_strengths,
            category_dominance=category_dominance,
            value_add_strengths=value_add_skills
        )

    def _generate_title(self, skills: set[str], category: str, jd_req: str) -> str:
        """Create a clear, professional strength title."""
        if skills:
            return f"Proficiency in {', '.join(sorted(skills))}"
        if category != "General Capability":
            return f"Strong Alignment in {category}"
        
        # Fallback to key phrase from JD requirement
        jd_words = [w for w in jd_req.split() if len(w) > 4 and w.lower() not in {"seeking", "proficient", "experienced", "looking"}]
        if len(jd_words) >= 2:
            return f"Alignment on '{' '.join(jd_words[:3])}'"
        return "Core Technical Alignment"

    def _determine_archetype(self, cv_text: str) -> str:
        """Score CV against dynamic taxonomies to identify primary role persona."""
        if not self.all_taxonomies:
            return "Technical Specialist"

        taxonomy_scores: dict[str, int] = {}
        for tax_name, categories in self.all_taxonomies.items():
            instance = BaseTaxonomy(categories=categories)
            extractor = SpaCySkillExtractor(taxonomy=instance)
            cv_skills = extractor.extract_skills(cv_text)
            total_matches = sum(len(skills) for skills in cv_skills.values())
            taxonomy_scores[tax_name] = total_matches

        best_archetype = max(taxonomy_scores, key=taxonomy_scores.get) if taxonomy_scores else "Technical"
        if taxonomy_scores.get(best_archetype, 0) == 0:
            return "Technical Specialist"
        return f"{best_archetype} Specialist"

