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


def test_empty_profile_does_not_assume_nationality_or_degree():
    response = match_scholarships(StudentProfile())
    fulbright = next(r for r in response.results if r.scholarship_id == "SCH003")

    assert fulbright.criteria_breakdown["nationality"].status == "Unknown"
    assert fulbright.criteria_breakdown["degree_level"].status == "Unknown"
    assert fulbright.eligibility_status == "Potentially Eligible"


def test_work_experience_requirement_is_evaluated():
    scholarship = next(s for s in load_scholarships() if s["id"] == "SCH002")
    base_profile = {
        "nationality": "Egyptian",
        "academic_status": "Graduated",
        "target_degree": "Master's",
        "field_of_study": "Computer Science",
        "gpa": 3.6,
        "has_english_test": True,
        "english_test_type": "IELTS",
        "english_test_score": 7.0,
    }

    missing = evaluate_scholarship(scholarship, StudentProfile(**base_profile))
    no_experience = evaluate_scholarship(
        scholarship,
        StudentProfile(**base_profile, has_work_experience=False),
    )
    has_experience = evaluate_scholarship(
        scholarship,
        StudentProfile(**base_profile, has_work_experience=True),
    )

    assert missing.criteria_breakdown["work_experience"].status == "Unknown"
    assert missing.eligibility_status == "Potentially Eligible"
    assert no_experience.criteria_breakdown["work_experience"].status == "No Match"
    assert no_experience.eligibility_status == "Not Eligible"
    assert has_experience.criteria_breakdown["work_experience"].status == "Match"
    assert has_experience.eligibility_status == "Eligible"


def test_unknown_requirements_are_not_treated_as_matches():
    scholarship = next(s for s in load_scholarships() if s["id"] == "SCH011")
    scholarship["eligibility"]["nationalities"] = None
    scholarship["eligibility"]["min_gpa"] = None
    scholarship["language"]["ielts_required"] = None
    scholarship["eligibility"]["requires_work_experience"] = None
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=4.0,
        has_work_experience=True,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=9.0,
        age=23,
    )

    result = evaluate_scholarship(scholarship, profile)

    assert result.criteria_breakdown["nationality"].status == "Unknown"
    assert result.criteria_breakdown["gpa"].status == "Unknown"
    assert result.criteria_breakdown["english_requirement"].status == "Unknown"
    assert result.criteria_breakdown["work_experience"].status == "Unknown"
    assert result.eligibility_status == "Potentially Eligible"


def test_global_eligibility_is_explicit_and_unlisted_nationality_is_not():
    from backend.services.matching import check_nationality_match

    assert check_nationality_match("Atlantian", ["All"])[0] == "Match"
    assert check_nationality_match("Atlantian", ["Egyptian"])[0] == "No Match"


def test_restricted_summer_demo_contrasts_with_global_cern_record():
    scholarships = load_scholarships()
    restricted = next(s for s in scholarships if s["id"] == "SCH015")
    profile = StudentProfile(
        nationality="Japanese",
        academic_status="Current Student",
        target_degree="Summer Exchange",
        field_of_study="Physics",
    )

    restricted_result = evaluate_scholarship(restricted, profile)
    cern_result = evaluate_scholarship(
        next(s for s in scholarships if s["id"] == "SCH009"),
        profile,
    )

    assert restricted["name"].startswith("[DEMO / Illustrative]")
    assert restricted["transparency"]["data_status"] == "illustrative"
    assert restricted["eligibility"]["nationalities"] == ["Egyptian", "German"]
    assert restricted["application"]["deadline"] is None
    assert restricted["application"]["application_url"] is None
    assert restricted["application"]["official_url"] is None
    assert restricted["transparency"]["source_url"] is None
    assert restricted["transparency"]["last_verified"] is None
    assert restricted_result.criteria_breakdown["nationality"].status == "No Match"
    assert cern_result.criteria_breakdown["nationality"].status == "Match"


def test_computer_science_does_not_match_social_sciences_by_keyword_overlap():
    response = evaluate_scholarship(
        next(s for s in load_scholarships() if s["id"] == "SCH001"),
        StudentProfile(
            nationality="Egyptian",
            academic_status="Graduated",
            target_degree="Master's",
            field_of_study="Computer Science",
            gpa=3.8,
            has_work_experience=False,
            has_english_test=True,
            english_test_type="IELTS",
            english_test_score=7.5,
        ),
    )

    assert response.criteria_breakdown["field_of_study"].status == "No Match"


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
