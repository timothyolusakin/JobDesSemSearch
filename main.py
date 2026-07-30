import textwrap
from domain.taxonomies import BaseTaxonomy
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
from application.taxonomy_service import TaxonomyApplicationService


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=FutureWarning)

    cv = "Data Scientist experienced in Python, PyTorch, XGBoost, and deploying via FastAPI on Docker."
    jd = "Seeking a Data Scientist proficient in Machine Learning models (Scikit-Learn, XGBoost), Deep Learning with PyTorch, and API deployment using FastAPI."

    # Dynamically fetch taxonomy state from versioned taxonomy service
    taxonomy_service = TaxonomyApplicationService()
    active_taxonomies = taxonomy_service.get_active_taxonomies()
    ds_categories = active_taxonomies.get("Data Science", {})
    ds_taxonomy = BaseTaxonomy(categories=ds_categories)
    
    extractor = SpaCySkillExtractor(taxonomy=ds_taxonomy)
    semantic_matcher = SBERTSemanticMatcher()
    
    matcher = CVJobMatcherService(
        skill_extractor=extractor,
        semantic_matcher=semantic_matcher,
        semantic_weight=0.50
    )
    matcher.strength_analyzer.all_taxonomies = active_taxonomies

    result = matcher.evaluate(cv, jd)

    print("\n" + "=" * 65)
    print("           CV MATCHING & STRENGTH REPORT")
    print("=" * 65)
    print(f"Overall Match:       {result.final_score * 100:.1f}%")
    print(f"Semantic Alignment:  {result.semantic_score * 100:.1f}%")
    print(f"Skill Coverage:      {result.skill_score * 100:.1f}%")

    if result.strength_profile:
        sp = result.strength_profile
        print("\n" + "-" * 65)
        print(f"Primary Archetype: {sp.primary_archetype}")
        print("-" * 65)

        print("\nTop Candidate Strengths:\n")
        max_w = 65
        for idx, st in enumerate(sp.top_strengths, 1):
            title_hdr = f" [{idx}] {st.title} "
            dash_cnt = max(0, max_w - len(title_hdr) - 2)
            print(f"┌──{title_hdr}{'─' * dash_cnt}┐")
            print(f"│ Category:    {st.category}")
            print(f"│ Match Score: {st.similarity_score * 100:.1f}%")
            print("│")
            print("│ CV Evidence:")
            for w_line in textwrap.wrap(f'"{st.cv_evidence}"', width=max_w - 6):
                print(f"│   {w_line}")
            print("│")
            print("│ Matched Job Requirement:")
            for w_line in textwrap.wrap(f'"{st.matched_requirement}"', width=max_w - 6):
                print(f"│   {w_line}")
            print(f"└{'─' * (max_w - 2)}┘\n")

        if sp.value_add_strengths:
            print(f"Value-Add Bonus Skills: {', '.join(sp.value_add_strengths)}")
        print("=" * 65 + "\n")