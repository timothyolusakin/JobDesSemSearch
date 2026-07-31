from __future__ import annotations
from domain.models import MatchResult, SkillGapRemediationPlan, LearningResource
from domain.taxonomies import BaseTaxonomy, ITaxonomyRepository
from infrastructure.postgres_taxonomy_repository import PostgresTaxonomyRepository


class LearningPathApplicationService:
    """Application Use Case Service for constructing personalized Skill Gap Remediation Plans."""

    def __init__(self, repository: ITaxonomyRepository | None = None):
        self.repository = repository or PostgresTaxonomyRepository()

    def generate_remediation_plan(
        self,
        match_result: MatchResult,
        selected_taxonomy_name: str
    ) -> SkillGapRemediationPlan:
        """Constructs a personalized Learning Path Remediation Plan for all missing skills in MatchResult."""
        # 1. Collect missing skills from all category reports
        missing_skills_set: set[str] = set()
        for cat_report in match_result.category_reports.values():
            if cat_report.missing:
                missing_skills_set.update(cat_report.missing)

        missing_skills_sorted = sorted(list(missing_skills_set))

        # 2. Fetch latest taxonomy state from versioned repository
        aggregate, _ = self.repository.get_latest_state()
        taxonomy_data = aggregate.get_taxonomy(selected_taxonomy_name) or {}
        taxonomy_instance = BaseTaxonomy(categories=taxonomy_data)
        defined_resources = taxonomy_instance.get_resources()

        # 3. Match resources for missing skills
        recommended_resources: dict[str, list[LearningResource]] = {}
        total_hours = 0.0

        for skill in missing_skills_sorted:
            skill_resources: list[LearningResource] = []
            
            # Case-insensitive lookup in defined resources
            resource_matches = None
            for r_key, r_list in defined_resources.items():
                if r_key.lower() == skill.lower():
                    resource_matches = r_list
                    break

            if resource_matches:
                for r_item in resource_matches:
                    resource_obj = LearningResource(
                        name=r_item.get("name", f"Learn {skill}"),
                        url=r_item.get("url", f"https://www.google.com/search?q={skill}+documentation"),
                        type=r_item.get("type", "Course"),
                        est_hours=float(r_item.get("est_hours", 5.0)),
                        cost=r_item.get("cost", "Free")
                    )
                    skill_resources.append(resource_obj)
                    total_hours += resource_obj.est_hours
            else:
                # Default fallback learning resource for unlisted skills
                fallback_resource = LearningResource(
                    name=f"Official {skill} Documentation & Quickstart Guide",
                    url=f"https://www.google.com/search?q={skill}+official+documentation+tutorial",
                    type="Documentation",
                    est_hours=5.0,
                    cost="Free"
                )
                skill_resources.append(fallback_resource)
                total_hours += fallback_resource.est_hours

            recommended_resources[skill] = skill_resources

        return SkillGapRemediationPlan(
            missing_skills=missing_skills_sorted,
            total_est_hours=round(total_hours, 1),
            recommended_resources=recommended_resources
        )
