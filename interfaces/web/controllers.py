from __future__ import annotations
import json
import hashlib
from flask import Blueprint, request, render_template, redirect, url_for, flash
from domain.taxonomies import BaseTaxonomy
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
from application.strength_service import CandidateStrengthAnalyzer
from application.analytics_service import AnalyticsService
from application.taxonomy_service import TaxonomyApplicationService

web_bp = Blueprint("web", __name__, template_folder="templates", static_folder="static")

_semantic_matcher: SBERTSemanticMatcher | None = None
_analytics_service = AnalyticsService()
_taxonomy_service = TaxonomyApplicationService()


def get_semantic_matcher() -> SBERTSemanticMatcher:
    global _semantic_matcher
    if _semantic_matcher is None:
        _semantic_matcher = SBERTSemanticMatcher()
    return _semantic_matcher


def get_matcher(taxonomy_key: str, semantic_weight: float) -> CVJobMatcherService:
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    categories = active_taxonomies.get(taxonomy_key, {})
    taxonomy_instance = BaseTaxonomy(categories=categories)
    extractor = SpaCySkillExtractor(taxonomy=taxonomy_instance)
    
    matcher = CVJobMatcherService(
        skill_extractor=extractor,
        semantic_matcher=get_semantic_matcher(),
        semantic_weight=semantic_weight
    )
    # Inject active taxonomies dictionary into analyzer for dynamic archetype scoring
    matcher.strength_analyzer.all_taxonomies = active_taxonomies
    return matcher


def _get_client_id() -> str:
    """Extract and securely hash client IP address using SHA-256 + salt."""
    if request.headers.get("X-Forwarded-For"):
        raw_ip = request.headers.get("X-Forwarded-For").split(",")[0].strip()
    else:
        raw_ip = request.remote_addr or "unknown_visitor"
    
    salted_ip = f"job_des_sem_search_salt_{raw_ip}".encode("utf-8")
    return hashlib.sha256(salted_ip).hexdigest()


@web_bp.route("/", methods=["GET"])
def index():
    visitor_id = _get_client_id()
    metrics = _analytics_service.log_page_visit(visitor_id)
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    taxonomy_list = list(active_taxonomies.keys())
    default_taxonomy = taxonomy_list[0] if taxonomy_list else "Data Engineering"

    return render_template(
        "index.html",
        taxonomies=taxonomy_list,
        selected_taxonomy=default_taxonomy,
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
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    taxonomy_list = list(active_taxonomies.keys())

    cv_text = request.form.get("cv_text", "").strip()
    jd_text = request.form.get("jd_text", "").strip()
    taxonomy_key = request.form.get("taxonomy", taxonomy_list[0] if taxonomy_list else "")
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
        taxonomies=taxonomy_list,
        selected_taxonomy=taxonomy_key,
        semantic_weight=semantic_weight,
        cv_text=cv_text,
        jd_text=jd_text,
        result=result,
        error_message=error_message,
        metrics=metrics
    )


@web_bp.route("/taxonomies/admin", methods=["GET"])
def taxonomy_admin():
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    history = _taxonomy_service.get_history()
    active_json = json.dumps(active_taxonomies, indent=2)
    return render_template(
        "taxonomy_admin.html",
        active_taxonomies=active_taxonomies,
        active_json=active_json,
        history=history
    )


@web_bp.route("/taxonomies/save", methods=["POST"])
def save_taxonomy():
    tax_name = request.form.get("taxonomy_name", "").strip()
    categories_json_str = request.form.get("categories_json", "").strip()

    try:
        categories_dict = json.loads(categories_json_str)
        if not isinstance(categories_dict, dict):
            raise ValueError("Categories JSON must be an object/dict mapping category names to lists of skills.")

        active_taxonomies = _taxonomy_service.get_active_taxonomies()
        if tax_name in active_taxonomies:
            _taxonomy_service.edit_taxonomy(tax_name, categories_dict, updated_by="admin")
        else:
            _taxonomy_service.create_taxonomy(tax_name, categories_dict, updated_by="admin")

    except Exception as e:
        print(f"Taxonomy Save Error: {e}")

    return redirect(url_for("web.taxonomy_admin"))


@web_bp.route("/taxonomies/rollback", methods=["POST"])
def rollback_taxonomy():
    try:
        target_version = int(request.form.get("version", 1))
        _taxonomy_service.rollback_to_version(target_version, updated_by="admin")
    except Exception as e:
        print(f"Taxonomy Rollback Error: {e}")

    return redirect(url_for("web.taxonomy_admin"))
