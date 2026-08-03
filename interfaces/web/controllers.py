from __future__ import annotations
import json
import hashlib
import time
from flask import Blueprint, request, render_template, redirect, url_for, flash
from domain.taxonomies import BaseTaxonomy
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
from application.strength_service import CandidateStrengthAnalyzer
from application.analytics_service import AnalyticsService
from application.taxonomy_service import TaxonomyApplicationService

from application.learning_path_service import LearningPathApplicationService
from utils.validation import InputValidator

web_bp = Blueprint("web", __name__, template_folder="templates", static_folder="static")

_semantic_matcher: SBERTSemanticMatcher | None = None
_analytics_service = AnalyticsService()
_taxonomy_service = TaxonomyApplicationService()
_learning_path_service = LearningPathApplicationService()


def get_semantic_matcher() -> SBERTSemanticMatcher:
    global _semantic_matcher
    if _semantic_matcher is None:
        _semantic_matcher = SBERTSemanticMatcher()
    return _semantic_matcher


def get_matcher(taxonomy_key: str, semantic_weight: float) -> CVJobMatcherService:
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    taxonomy_data = active_taxonomies.get(taxonomy_key, {})
    taxonomy_instance = BaseTaxonomy(categories=taxonomy_data)
    extractor = SpaCySkillExtractor(taxonomy=taxonomy_instance)
    
    matcher = CVJobMatcherService(
        skill_extractor=extractor,
        semantic_matcher=get_semantic_matcher(),
        semantic_weight=semantic_weight
    )
    # Inject active taxonomies dictionary into archetype scoring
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
    _analytics_service.log_page_visit(visitor_id)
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
        remediation_plan=None,
        warnings=[]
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
    remediation_plan = None
    error_message = None
    warnings = []

    try:
        matcher = get_matcher(taxonomy_key, semantic_weight)
    except Exception as e:
        matcher = None
        error_message = f"Initialization Error: {str(e)}"

    if not error_message:
        is_valid, val_err, warnings = InputValidator.validate_all(
            cv_text, jd_text, taxonomy_key, matcher
        )
        if not is_valid:
            error_message = val_err
        else:
            try:
                start_time = time.time()
                result = matcher.evaluate(cv_text, jd_text)
                remediation_plan = _learning_path_service.generate_remediation_plan(result, taxonomy_key)
                elapsed_time = time.time() - start_time
                
                # Extract missing skills for analytics logging
                missing_skills = []
                if remediation_plan and remediation_plan.missing_skills:
                    missing_skills = list(remediation_plan.missing_skills)
                
                _analytics_service.log_match_evaluation(
                    score=result.final_score,
                    latency_sec=elapsed_time,
                    cv_char_count=len(cv_text),
                    jd_char_count=len(jd_text),
                    missing_skills=missing_skills,
                    job_category=taxonomy_key
                )
            except Exception as e:
                error_message = f"Evaluation Error: {str(e)}"

    return render_template(
        "index.html",
        taxonomies=taxonomy_list,
        selected_taxonomy=taxonomy_key,
        semantic_weight=semantic_weight,
        cv_text=cv_text,
        jd_text=jd_text,
        result=result,
        remediation_plan=remediation_plan,
        error_message=error_message,
        warnings=warnings
    )



@web_bp.route("/taxonomies/admin", methods=["GET"])
def taxonomy_admin():
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    history = _taxonomy_service.get_history()
    
    selected_tax_name = request.args.get("selected_tax", "").strip()
    if not selected_tax_name or selected_tax_name not in active_taxonomies:
        selected_tax_name = list(active_taxonomies.keys())[0] if active_taxonomies else "Data Engineering"
    
    selected_tax_data = active_taxonomies.get(selected_tax_name, {})
    
    # Separate categories and resources for clean editing
    taxonomy_obj = BaseTaxonomy(categories=selected_tax_data)
    categories_dict = taxonomy_obj.get_categories()
    resources_dict = taxonomy_obj.get_resources()

    categories_json = json.dumps(categories_dict, indent=2)

    # Collect all skills defined in this taxonomy for resource mapping dropdown
    all_skills = sorted(list({s for cat_skills in categories_dict.values() for s in cat_skills}))

    selected_skill = request.args.get("selected_skill", "").strip()
    if not selected_skill or selected_skill not in all_skills:
        selected_skill = all_skills[0] if all_skills else ""

    skill_resources = resources_dict.get(selected_skill, [])
    skill_resources_json = json.dumps(skill_resources, indent=2)

    return render_template(
        "taxonomy_admin.html",
        active_taxonomies=active_taxonomies,
        selected_tax_name=selected_tax_name,
        categories_json=categories_json,
        all_skills=all_skills,
        selected_skill=selected_skill,
        skill_resources_json=skill_resources_json,
        history=history
    )


@web_bp.route("/taxonomies/save-categories", methods=["POST"])
def save_categories():
    tax_name = request.form.get("taxonomy_name", "").strip()
    categories_json_str = request.form.get("categories_json", "").strip()

    try:
        new_categories = json.loads(categories_json_str)
        if not isinstance(new_categories, dict):
            raise ValueError("Categories JSON must be an object mapping category names to skill lists.")

        active_taxonomies = _taxonomy_service.get_active_taxonomies()
        existing_tax_data = active_taxonomies.get(tax_name, {})
        taxonomy_obj = BaseTaxonomy(categories=existing_tax_data)
        existing_resources = taxonomy_obj.get_resources()

        combined_payload = {
            "categories": new_categories,
            "resources": existing_resources
        }

        if tax_name in active_taxonomies:
            _taxonomy_service.edit_taxonomy(tax_name, combined_payload, updated_by="admin")
        else:
            _taxonomy_service.create_taxonomy(tax_name, combined_payload, updated_by="admin")

    except Exception as e:
        print(f"Categories Save Error: {e}")

    return redirect(url_for("web.taxonomy_admin", selected_tax=tax_name))


@web_bp.route("/taxonomies/save-resources", methods=["POST"])
def save_resources():
    tax_name = request.form.get("taxonomy_name", "").strip()
    skill_name = request.form.get("skill_name", "").strip()
    resources_json_str = request.form.get("resources_json", "").strip()

    try:
        new_resources_list = json.loads(resources_json_str)
        if not isinstance(new_resources_list, list):
            raise ValueError("Resources JSON must be a list of resource objects.")

        active_taxonomies = _taxonomy_service.get_active_taxonomies()
        existing_tax_data = active_taxonomies.get(tax_name, {})
        taxonomy_obj = BaseTaxonomy(categories=existing_tax_data)
        
        categories_dict = taxonomy_obj.get_categories()
        resources_dict = dict(taxonomy_obj.get_resources())
        
        resources_dict[skill_name] = new_resources_list

        combined_payload = {
            "categories": categories_dict,
            "resources": resources_dict
        }

        _taxonomy_service.edit_taxonomy(tax_name, combined_payload, updated_by="admin")

    except Exception as e:
        print(f"Resources Save Error: {e}")

    return redirect(url_for("web.taxonomy_admin", selected_tax=tax_name, selected_skill=skill_name))



@web_bp.route("/taxonomies/rollback", methods=["POST"])
def rollback_taxonomy():
    try:
        target_version = int(request.form.get("version", 1))
        _taxonomy_service.rollback_to_version(target_version, updated_by="admin")
    except Exception as e:
        print(f"Taxonomy Rollback Error: {e}")

    return redirect(url_for("web.taxonomy_admin"))


@web_bp.route("/admin/metrics", methods=["GET"])
def metrics_dashboard():
    metrics = _analytics_service.fetch_metrics()
    return render_template("metrics_dashboard.html", metrics=metrics)
