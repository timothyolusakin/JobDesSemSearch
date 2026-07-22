from __future__ import annotations
from domain.taxonomies import DataScience
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
#from utils.text_cleaner import  TextCleaner


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=FutureWarning)
    cv = "Data Scientist experienced in Python, PyTorch, XGBoost, and deploying via FastAPI on Docker."
    jd = "Seeking a Data Scientist proficient in Machine Learning models (Scikit-Learn, XGBoost), Deep Learning with PyTorch, and API deployment using FastAPI."

    # Explicitly use the DataScience domain taxonomy
    ds_taxonomy = DataScience()
    
    extractor = SpaCySkillExtractor(taxonomy=ds_taxonomy)
    semantic_matcher = SBERTSemanticMatcher()
    
    matcher = CVJobMatcherService(
        skill_extractor=extractor,
        semantic_matcher=semantic_matcher,
        semantic_weight=0.50
    )

    result = matcher.evaluate(cv, jd)

    print(f"Overall Match: {result.final_score * 100:.1f}%")
    print(f"Semantic Alignment: {result.semantic_score * 100:.1f}%")
    print(f"Skill Coverage: {result.skill_score * 100:.1f}%")