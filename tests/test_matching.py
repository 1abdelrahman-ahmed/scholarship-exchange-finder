import pytest
from backend.models.schemas import StudentProfile
from backend.services.matching import (
    load_scholarships,
    match_scholarships,
    evaluate_scholarship,
    normalize_gpa
)


def test_scholarship_dataset_loads():
    data = load_scholarships()
    assert len(data) >= 10
    official = [s for s in data if s.get("transparency", {}).get("data_status") == "official"]
    illustrative = [s for s in data if s.get("transparency", {}).get("data_status") == "illustrative"]
    assert len(official) >= 8
    assert len(illustrative) >= 3


def test_normalize_gpa():
    assert normalize_gpa(4.0, 4.0) == 4.0
    assert normalize_gpa(3.0, 4.0) == 3.0
    assert normalize_gpa(4.5, 5.0) == 3.6
    assert normalize_gpa(8.0, 10.0) == 3.2
    assert normalize_gpa(85.0, 100.0) == 3.4
    assert normalize_gpa(None, 4.0) is None


def test_matching_with_complete_profile():
    profile = StudentProfile(
        full_name="Ahmed Hassan",
        nationality="Egyptian",
        academic_status="Graduated",
        current_education_level="Bachelor's",
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=3.8,
        gpa_scale=4.0,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.5,
        preferred_countries=["Germany", "United Kingdom"],
        funding_preference="Fully Funded"
    )

    response = match_scholarships(profile)
    assert response.total_evaluated > 0
    assert response.eligible_count > 0

    # Verify breakdown structure
    first = response.results[0]
    assert first.eligibility_status in ("Eligible", "Potentially Eligible")
    assert "degree_level" in first.criteria_breakdown
    assert "nationality" in first.criteria_breakdown
    assert "gpa" in first.criteria_breakdown
    assert first.criteria_breakdown["gpa"].status == "Match"


def test_matching_handles_missing_gpa():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        target_degree="Master's",
        field_of_study="Public Policy",
        gpa=None,  # Missing GPA!
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.0
    )

    response = match_scholarships(profile)
    # Any scholarship that requires a minimum GPA should mark GPA as "Unknown"
    # and therefore cannot be "Eligible" (must be "Potentially Eligible" or "Not Eligible")
    for r in response.results:
        gpa_item = r.criteria_breakdown.get("gpa")
        if gpa_item and gpa_item.required_value != "None":
            assert gpa_item.status == "Unknown"
            assert r.eligibility_status != "Eligible"
            assert any("GPA" in m for m in r.missing_information)


def test_matching_detects_unmet_gpa():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=2.2,  # Low GPA
        gpa_scale=4.0,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.0
    )

    response = match_scholarships(profile)
    # ETH Zurich requires min_gpa 3.7
    eth = next((r for r in response.results if "ETH Zurich" in r.university), None)
    assert eth is not None
    assert eth.criteria_breakdown["gpa"].status == "No Match"
    assert eth.eligibility_status == "Not Eligible"
    assert any("GPA" in u for u in eth.unmet_criteria)


def test_matching_handles_missing_english_test():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        target_degree="Master's",
        field_of_study="Engineering",
        gpa=3.5,
        gpa_scale=4.0,
        has_english_test=False,  # No English test
        english_test_type=None,
        english_test_score=None
    )

    response = match_scholarships(profile)
    # For scholarships requiring IELTS, english_requirement should be Unknown
    for r in response.results:
        lang_item = r.criteria_breakdown.get("english_requirement")
        if lang_item and lang_item.required_value != "None":
            assert lang_item.status == "Unknown"
            assert r.eligibility_status != "Eligible"


def test_funding_preference_ranking():
    profile_fully = StudentProfile(
        nationality="Egyptian",
        target_degree="Master's",
        funding_preference="Fully Funded"
    )
    profile_partially = StudentProfile(
        nationality="Egyptian",
        target_degree="Master's",
        funding_preference="Partially Funded"
    )

    resp_fully = match_scholarships(profile_fully)
    resp_partially = match_scholarships(profile_partially)

    # Check that funding preference influences preference_score
    demo_partial = next(r for r in resp_fully.results if "Global South Policy" in r.scholarship_name)
    demo_partial_score_in_partial = next(r for r in resp_partially.results if "Global South Policy" in r.scholarship_name)
    assert demo_partial_score_in_partial.preference_score > demo_partial.preference_score
