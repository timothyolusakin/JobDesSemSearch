"""
Interactive CLI for CV-Job Description Matching

This tool allows you to interactively match CVs against job descriptions
using different taxonomies and see detailed skill matching results.
"""
from __future__ import annotations
import os
import sys
import textwrap
from domain.taxonomies import BaseTaxonomy
from infrastructure.extractor import SpaCySkillExtractor
from infrastructure.semantic import SBERTSemanticMatcher
from application.matcher_service import CVJobMatcherService
from application.taxonomy_service import TaxonomyApplicationService
from utils.text_cleaner import TextCleaner

_taxonomy_service = TaxonomyApplicationService()


def clear_screen():
    """Clear the terminal screen"""
    os.system('clear' if os.name == 'posix' else 'cls')


def print_header(title: str):
    """Print a formatted header"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")


def print_section(title: str):
    """Print a formatted section title"""
    print(f"\n{'─' * 80}")
    print(f"  {title}")
    print(f"{'─' * 80}\n")


def get_taxonomy_choice() -> tuple[str, BaseTaxonomy]:
    """Get taxonomy selection from user dynamically from taxonomy service."""
    active_taxonomies = _taxonomy_service.get_active_taxonomies()
    tax_names = list(active_taxonomies.keys())
    
    while True:
        print_section("Available Taxonomies")
        tax_map: dict[str, str] = {}
        for idx, name in enumerate(tax_names, 1):
            key = str(idx)
            tax_map[key] = name
            categories = active_taxonomies[name]
            print(f"  [{key}] {name}")
            print(f"      Categories: {', '.join(categories.keys())}\n")

        choice = input("  Enter your choice from the above numbers: ").strip()
        
        if choice in tax_map:
            selected_name = tax_map[choice]
            categories = active_taxonomies[selected_name]
            taxonomy_instance = BaseTaxonomy(categories=categories)
            print(f"\n  ✓ Selected: {selected_name}\n")
            return selected_name, taxonomy_instance
        else:
            print(f"  ✗ Invalid choice. Please enter a valid number (1 to {len(tax_names)}).\n")



def display_taxonomy_categories(taxonomy: BaseTaxonomy):
    """Display categories and skills in the selected taxonomy"""
    categories = taxonomy.get_categories()
    print_section("Taxonomy Categories & Skills")
    for category, skills in categories.items():
        # Normalize skills to lowercase
        normalized_skills = sorted([skill.lower() for skill in skills])
        print(f"  {category}:")
        print(f"    {', '.join(normalized_skills)}\n")


def get_cv_text() -> str:
    """Get CV text from user"""
    print_section("Enter Candidate CV")
    print("  Paste the candidate's CV or resume below.")
    print("  (Tips: Include their skills, experience, education, etc.)")
    print("  When done, press Enter twice to submit:\n")
    
    lines = []
    empty_line_count = 0
    
    while True:
        try:
            line = input()
            if line == "":
                empty_line_count += 1
                if empty_line_count == 2:
                    break
                lines.append(line)
            else:
                empty_line_count = 0
                lines.append(line)
        except EOFError:
            break
    
    cv_text = "\n".join(lines).strip()
    if not cv_text:
        print("  ✗ CV text cannot be empty.\n")
        return get_cv_text()
    
    return cv_text.lower()


def get_job_description() -> str:
    """Get job description from user"""
    print_section("Enter Job Description")
    print("  Paste the job description below.")
    print("  (This represents the ideal candidate profile you're looking for)")
    print("  (Include required skills, experience, qualifications, etc.)")
    print("  When done, press Enter twice to submit:\n")
    
    lines = []
    empty_line_count = 0
    
    while True:
        try:
            line = input()
            if line == "":
                empty_line_count += 1
                if empty_line_count == 2:
                    break
                lines.append(line)
            else:
                empty_line_count = 0
                lines.append(line)
        except EOFError:
            break
    
    jd_text = "\n".join(lines).strip()
    if not jd_text:
        print("  ✗ Job description cannot be empty.\n")
        return get_job_description()
    
    return jd_text.lower()


def get_semantic_weight() -> float:
    """Get semantic weight preference from user"""
    print_section("Matching Weights")
    print("  How much weight should semantic similarity have?")
    print("  (vs skill-based matching)")
    print("  Range: 0.0 (all skill-based) to 1.0 (all semantic)\n")
    
    while True:
        try:
            weight_str = input("  Enter semantic weight (default 0.5): ").strip()
            if weight_str == "":
                return 0.5
            
            weight = float(weight_str)
            if 0.0 <= weight <= 1.0:
                skill_weight = 1.0 - weight
                print(f"\n  ✓ Semantic: {weight*100:.0f}% | Skill-based: {skill_weight*100:.0f}%\n")
                return weight
            else:
                print("  ✗ Please enter a value between 0.0 and 1.0\n")
        except ValueError:
            print("  ✗ Invalid input. Please enter a number between 0.0 and 1.0\n")


def display_results(result, taxonomy_name: str):
    """Display matching results"""
    print_section(f"Matching Results ({taxonomy_name} Taxonomy)")
    
    print(f"  Overall Match Score:   {result.final_score * 100:6.1f}%")
    print(f"  Semantic Alignment:    {result.semantic_score * 100:6.1f}%")
    print(f"  Skill Coverage:        {result.skill_score * 100:6.1f}%\n")
    
    print_section("Category Breakdown")
    
    for category, report in result.category_reports.items():
        print(f"  {category}: {report.score * 100:.1f}%")

        if report.required_count == 0:
            print("    ℹ No required skills found in the job description for this category")
            print("    ✓ Matched Skills: None")
            print("    ✗ Missing Skills: None")
            print()
            continue
        
        if report.matched:
            # Normalize matched skills to lowercase
            matched_normalized = sorted([skill.lower() for skill in report.matched])
            print(f"    ✓ Matched Skills: {', '.join(matched_normalized)}")
        else:
            print(f"    ✓ Matched Skills: None")
        
        if report.missing:
            # Normalize missing skills to lowercase
            missing_normalized = sorted([skill.lower() for skill in report.missing])
            print(f"    ✗ Missing Skills: {', '.join(missing_normalized)}")
        else:
            print(f"    ✗ Missing Skills: None")
        
        print()

    if result.strength_profile:
        sp = result.strength_profile
        print_section("Candidate Strength & Archetype Profile")
        print(f"  Primary Role Archetype: {sp.primary_archetype}\n")

        print("  Top Demonstrated Strengths:\n")
        max_w = 76
        for idx, st in enumerate(sp.top_strengths, 1):
            title_header = f"  [{idx}] {st.title} "
            dash_len = max(0, max_w - len(title_header) - 2)
            print(f"  ┌──{title_header}{'─' * dash_len}┐")
            print(f"  │ Category:       {st.category}")
            print(f"  │ Match Score:    {st.similarity_score * 100:.1f}%")
            print("  │")
            print("  │ CV Evidence:")
            for wrapped_line in textwrap.wrap(f'"{st.cv_evidence}"', width=max_w - 8):
                print(f"  │   {wrapped_line}")
            print("  │")
            print("  │ Matched Job Requirement:")
            for wrapped_line in textwrap.wrap(f'"{st.matched_requirement}"', width=max_w - 8):
                print(f"  │   {wrapped_line}")
            print(f"  └{'─' * (max_w - 2)}┘\n")

        if sp.value_add_strengths:
            print(f"  Value-Add Bonus Skills (Exceeding JD Requirements):")
            print(f"    • {', '.join(sp.value_add_strengths)}\n")






def run_match(cv_text: str, jd_text: str, taxonomy_name: str, semantic_weight: float):
    """Run the matching process"""
    print("\n  Processing match...\n")
    
    try:
        # Clean texts
        cleaned_cv = TextCleaner.clean_for_semantic(cv_text)
        cleaned_jd = TextCleaner.clean_for_semantic(jd_text)
        
        # Initialize taxonomy dynamically
        active_taxonomies = _taxonomy_service.get_active_taxonomies()
        categories = active_taxonomies.get(taxonomy_name, {})
        taxonomy_instance = BaseTaxonomy(categories=categories)
        
        # Initialize matcher
        extractor = SpaCySkillExtractor(taxonomy=taxonomy_instance)
        semantic_matcher = SBERTSemanticMatcher()
        matcher = CVJobMatcherService(
            skill_extractor=extractor,
            semantic_matcher=semantic_matcher,
            semantic_weight=semantic_weight
        )
        matcher.strength_analyzer.all_taxonomies = active_taxonomies

        
        # Run matching
        result = matcher.evaluate(cleaned_cv, cleaned_jd)
        
        # Display results
        display_results(result, taxonomy_name)
        
    except Exception as e:
        print(f"  ✗ Error during matching: {str(e)}\n")
        return False
    
    return True


def ask_continue() -> bool:
    """Ask if user wants to continue"""
    print_section("Next Steps")
    choice = input("  Would you like to match another CV? (y/n): ").strip().lower()
    return choice in ['y', 'yes']


def main():
    """Main CLI application"""
    clear_screen()
    print_header("CV-Job Description Matcher (Interactive CLI)")
    
    print("  This tool matches CVs against job descriptions using:")
    print("  • Semantic similarity analysis")
    print("  • Skill-based matching")
    print("  • Multiple domain taxonomies\n")
    
    while True:
        try:
            # Get taxonomy choice
            taxonomy_name, taxonomy = get_taxonomy_choice()
            
            # Display taxonomy info
            display_taxonomy_categories(taxonomy)
            
            # Get CV
            cv_text = get_cv_text()
            
            # Get Job Description
            jd_text = get_job_description()
            
            # Get semantic weight
            semantic_weight = get_semantic_weight()
            
            # Run matching
            success = run_match(cv_text, jd_text, taxonomy_name, semantic_weight)
            
            if not success:
                if not ask_continue():
                    break
                clear_screen()
                continue
            
            # Ask to continue
            if not ask_continue():
                print("\n" + "=" * 80)
                print("  Thank you for using CV-Job Description Matcher!")
                print("=" * 80 + "\n")
                break
            
            clear_screen()
            
        except KeyboardInterrupt:
            print("\n\n" + "=" * 80)
            print("  Application terminated by user.")
            print("=" * 80 + "\n")
            sys.exit(0)
        except Exception as e:
            print(f"\n✗ Unexpected error: {str(e)}\n")
            if not ask_continue():
                break
            clear_screen()


if __name__ == "__main__":
    main()
