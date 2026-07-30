from __future__ import annotations
import hashlib
from flask import Blueprint, request, render_template
from domain.taxonomies import DataEngineering, DataScience, AnalyticsEngineering
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
from application.analytics_service import AnalyticsService

web_bp = Blueprint("web", __name__, template_folder="templates", static_folder="static")

# Shared lazy-initialized infrastructure and application services
_semantic_matcher: SBERTSemanticMatcher | None = None
_taxonomies = {
    "Data Engineering": DataEngineering,
    "Data Science": DataScience,
    "Analytics Engineering": AnalyticsEngineering
}
_analytics_service = AnalyticsService()


def get_semantic_matcher() -> SBERTSemanticMatcher:
    global _semantic_matcher
    if _semantic_matcher is None:
        _semantic_matcher = SBERTSemanticMatcher()
    return _semantic_matcher


def get_matcher(taxonomy_key: str, semantic_weight: float) -> CVJobMatcherService:
    taxonomy_cls = _taxonomies.get(taxonomy_key, DataEngineering)
    taxonomy_instance = taxonomy_cls()
    extractor = SpaCySkillExtractor(taxonomy=taxonomy_instance)
    matcher = CVJobMatcherService(
        skill_extractor=extractor,
        semantic_matcher=get_semantic_matcher(),
        semantic_weight=semantic_weight
    )
    return matcher


def _get_client_id() -> str:
    """Extract and securely hash client IP address using SHA-256 + salt."""
    if request.headers.get("X-Forwarded-For"):
        raw_ip = request.headers.get("X-Forwarded-For").split(",")[0].strip()
    else:
        raw_ip = request.remote_addr or "unknown_visitor"
    
    # Hash IP address to preserve user privacy and prevent plain IP storage
    salted_ip = f"job_des_sem_search_salt_{raw_ip}".encode("utf-8")
    return hashlib.sha256(salted_ip).hexdigest()



@web_bp.route("/", methods=["GET"])
def index():
    visitor_id = _get_client_id()
    metrics = _analytics_service.log_page_visit(visitor_id)
    return render_template(
        "index.html",
        taxonomies=list(_taxonomies.keys()),
        selected_taxonomy="Data Engineering",
        semantic_weight=0.6,
        cv_text="",
        jd_text="",
        result=None,
        metrics=metrics
    )


@web_bp.route("/match", methods=["POST"])
def match():
    visitor_id = _get_client_id()
    _analytics_service.log_page_visit(visitor_id)
    
    cv_text = request.form.get("cv_text", "").strip()
    jd_text = request.form.get("jd_text", "").strip()
    taxonomy_key = request.form.get("taxonomy", "Data Engineering")
    try:
        semantic_weight = float(request.form.get("semantic_weight", 0.6))
    except (ValueError, TypeError):
        semantic_weight = 0.6

    result = None
    error_message = None

    if not cv_text or not jd_text:
        error_message = "Please provide both a CV and a Job Description to perform evaluation."
    else:
        try:
            matcher = get_matcher(taxonomy_key, semantic_weight)
            result = matcher.evaluate(cv_text, jd_text)
            _analytics_service.log_match_evaluation()
        except Exception as e:
            error_message = f"Evaluation Error: {str(e)}"

    metrics = _analytics_service.fetch_metrics()

    return render_template(
        "index.html",
        taxonomies=list(_taxonomies.keys()),
        selected_taxonomy=taxonomy_key,
        semantic_weight=semantic_weight,
        cv_text=cv_text,
        jd_text=jd_text,
        result=result,
        error_message=error_message,
        metrics=metrics
    )
