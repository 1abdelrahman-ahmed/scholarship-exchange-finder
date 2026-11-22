import json
import os
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from backend.models.schemas import (
    StudentProfile,
    CriterionDetail,
    MatchingResult,
    MatchResponse,
)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "scholarships.json"


def load_scholarships(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    target_path = path or DATA_PATH
    if not target_path.exists():
        return []
    with open(target_path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_gpa(gpa: Optional[float], scale: Optional[float]) -> Optional[float]:
    """Normalize any GPA to a 0.0 - 4.0 standardized float."""
    if gpa is None:
        return None
    scale = scale or 4.0
    if scale <= 0:
        return None
    # Normalize to 4.0 scale
    normalized = (float(gpa) / float(scale)) * 4.0
    return round(normalized, 3)


def check_degree_match(
    student_target: Optional[str], 
    scholarship_degrees: Optional[List[str]]
) -> Tuple[str, str]:
    if not student_target or not student_target.strip():
        return "Unknown", "Target degree not specified in student profile."
    if scholarship_degrees is None:
        return "Unknown", "Scholarship degree requirements are not specified."
    
    st = student_target.lower().strip()
    sch_degrees_lower = [d.lower() for d in scholarship_degrees]

    # Map student input degrees to standard keys
    if "master" in st:
        if any("master" in d for d in sch_degrees_lower):
            return "Match", f"Target degree ({student_target}) matches scholarship levels ({', '.join(scholarship_degrees)})."
        return "No Match", f"Target degree ({student_target}) does not match scholarship levels ({', '.join(scholarship_degrees)})."

    if "bachelor" in st or "undergrad" in st:
        if any("bachelor" in d or "undergrad" in d for d in sch_degrees_lower):
            return "Match", f"Target degree ({student_target}) matches scholarship levels ({', '.join(scholarship_degrees)})."
        return "No Match", f"Target degree ({student_target}) does not match scholarship levels ({', '.join(scholarship_degrees)})."

    if "phd" in st or "doctorate" in st:
        if any("phd" in d or "doctor" in d for d in sch_degrees_lower):
            return "Match", f"Target degree ({student_target}) matches scholarship levels ({', '.join(scholarship_degrees)})."
        return "No Match", f"Target degree ({student_target}) does not match scholarship levels ({', '.join(scholarship_degrees)})."

    if "summer" in st or "exchange" in st:
        if any("summer" in d or "exchange" in d for d in sch_degrees_lower):
            return "Match", f"Target degree ({student_target}) matches exchange levels ({', '.join(scholarship_degrees)})."
        return "No Match", f"Target program ({student_target}) does not offer summer exchange."

    # Direct substring check
    if any(st in d or d in st for d in sch_degrees_lower):
        return "Match", f"Target degree ({student_target}) is accepted."

    return "No Match", f"Target degree ({student_target}) is not among accepted levels ({', '.join(scholarship_degrees)})."


def check_nationality_match(
    student_nationality: Optional[str],
    allowed_nationalities: Optional[List[str]]
) -> Tuple[str, str]:
    if not student_nationality or not student_nationality.strip():
        return "Unknown", "Nationality not specified in profile. Citizenship requirement cannot be verified."
    if allowed_nationalities is None:
        return "Unknown", "Scholarship nationality requirements are not specified."

    sn = student_nationality.strip().lower()
    allowed_lower = [n.lower() for n in allowed_nationalities]

    if "all" in allowed_lower or "any" in allowed_lower or "global" in allowed_lower:
        return "Match", f"Open to all nationalities, including {student_nationality}."

    # Egyptian citizenship checks
    is_egyptian = "egypt" in sn or "egyptian" in sn
    if is_egyptian:
        if any("egypt" in a for a in allowed_lower) or any("developing" in a for a in allowed_lower) or any("arab" in a for a in allowed_lower) or any("african" in a for a in allowed_lower) or any("middle east" in a for a in allowed_lower):
            return "Match", f"Egyptian citizenship is explicitly eligible under program guidelines."

    for a in allowed_lower:
        if sn in a or a in sn:
            return "Match", f"Nationality ({student_nationality}) is eligible ({', '.join(allowed_nationalities)})."

    return "No Match", f"Nationality ({student_nationality}) is not listed among eligible countries ({', '.join(allowed_nationalities)})."


def check_academic_status_match(
    student_status: Optional[str],
    allowed_statuses: Optional[List[str]]
) -> Tuple[str, str]:
    if not student_status or not student_status.strip():
        return "Unknown", "Academic status not specified in profile."
    if allowed_statuses is None:
        return "Unknown", "Scholarship academic status requirements are not specified."

    ss = student_status.strip().lower()
    allowed_lower = [s.lower() for s in allowed_statuses]

    if "current" in ss:
        if any("current" in a or "enrolled" in a or "undergraduate" in a for a in allowed_lower):
            return "Match", f"Current student status matches requirements."
        return "No Match", f"Program requires {', '.join(allowed_statuses)}, but profile indicates currently enrolled student."

    if "final" in ss:
        if any("final" in a or "current" in a or "graduated" in a for a in allowed_lower):
            return "Match", f"Final year student status matches requirements."
        return "No Match", f"Program requires {', '.join(allowed_statuses)}."

    if "graduated" in ss or "alumni" in ss or "completed" in ss:
        if any("graduated" in a or "bachelor" in a or "degree holder" in a for a in allowed_lower):
            return "Match", f"Graduated status matches requirements."
        return "No Match", f"Program is intended for currently enrolled students, not graduates."

    return "Unknown", f"Academic status '{student_status}' requires manual verification against {', '.join(allowed_statuses)}."


def check_field_match(
    student_field: Optional[str],
    preferred_fields: List[str],
    scholarship_fields: Optional[List[str]]
) -> Tuple[str, str]:
    if scholarship_fields is None:
        return "Unknown", "Scholarship field requirements are not specified."
    sch_fields_lower = [f.lower() for f in scholarship_fields]
    if "all fields" in sch_fields_lower or "any" in sch_fields_lower:
        return "Match", "Scholarship is open to all academic disciplines."

    # Candidate fields to test
    candidates = []
    if student_field and student_field.strip():
        candidates.append(student_field.strip().lower())
    for pf in preferred_fields:
        if pf and pf.strip():
            candidates.append(pf.strip().lower())

    if not candidates:
        return "Unknown", f"No field of study specified in profile. Scholarship specifies: {', '.join(scholarship_fields)}."

    # Synonym mapping
    stem_keywords = ["computer", "software", "data", "ai", "artificial intelligence", "tech", "information", "cyber", "it", "informatics"]
    eng_keywords = ["engineering", "electrical", "mechanical", "civil", "chemical", "aerospace"]
    policy_keywords = ["policy", "political", "governance", "international relations", "public administration", "social science"]

    for cand in candidates:
        for sch_f in sch_fields_lower:
            if cand in sch_f or sch_f in cand:
                return "Match", f"Field '{cand.title()}' matches program discipline ({sch_f.title()})."
            # STEM checks
            candidate_is_stem = any(
                k in cand.split() if len(k) <= 2 else k in cand
                for k in stem_keywords
            )
            scholarship_is_stem = any(
                k in sch_f.split() if len(k) <= 2 else k in sch_f
                for k in stem_keywords + ["stem"]
            )
            if candidate_is_stem and scholarship_is_stem:
                return "Match", f"Field '{cand.title()}' aligns with program computing/STEM discipline ({sch_f.title()})."
            # Engineering checks
            if any(k in cand for k in eng_keywords) and ("engineering" in sch_f or "stem" in sch_f):
                return "Match", f"Engineering field '{cand.title()}' matches program requirements ({sch_f.title()})."
            # Policy checks
            if any(k in cand for k in policy_keywords) and any(k in sch_f for k in policy_keywords):
                return "Match", f"Policy/Social science field '{cand.title()}' matches program focus ({sch_f.title()})."

    return "No Match", f"Profile field(s) do not match scholarship disciplines ({', '.join(scholarship_fields)})."


def check_gpa_match(
    student_gpa: Optional[float],
    student_scale: Optional[float],
    min_gpa: Optional[float],
    gpa_scale: Optional[float]
) -> Tuple[str, str]:
    if min_gpa is None:
        return "Unknown", "The scholarship's minimum GPA requirement is not specified or verified."

    if student_gpa is None:
        return "Unknown", f"GPA not provided in student profile. Minimum required is {min_gpa} (scale {gpa_scale or 4.0})."

    user_norm = normalize_gpa(student_gpa, student_scale or 4.0)
    req_norm = normalize_gpa(min_gpa, gpa_scale or 4.0)

    if user_norm is None or req_norm is None:
        return "Unknown", "Unable to compute normalized GPA comparison."

    if user_norm >= req_norm:
        return "Match", f"Student GPA ({student_gpa}/{student_scale or 4.0} ≈ {user_norm}/4.0) meets or exceeds requirement of {min_gpa} (≈ {req_norm}/4.0)."
    else:
        return "No Match", f"Student GPA ({student_gpa}/{student_scale or 4.0} ≈ {user_norm}/4.0) is below the minimum required GPA of {min_gpa} (≈ {req_norm}/4.0)."


def check_age_match(
    student_age: Optional[int],
    max_age: Optional[int]
) -> Tuple[str, str]:
    if max_age is None:
        return "Match", "No maximum age restriction specified."

    if student_age is None:
        return "Unknown", f"Age not provided in profile. Program specifies maximum age of {max_age}."

    if student_age <= max_age:
        return "Match", f"Student age ({student_age}) meets the age threshold (max {max_age})."
    else:
        return "No Match", f"Student age ({student_age}) exceeds the maximum eligible age of {max_age}."


def check_language_match(
    has_test: Optional[bool],
    test_type: Optional[str],
    test_score: Optional[float],
    ielts_required: Optional[bool],
    ielts_min: Optional[float],
    toefl_min: Optional[float]
) -> Tuple[str, str]:
    if ielts_required is None:
        return "Unknown", "The scholarship's English proficiency test requirement is not specified or verified."

    if ielts_required is False:
        return "Match", "No mandatory English test certificate requirement explicitly stated."

    if has_test is False or has_test is None:
        req_desc = []
        if ielts_min:
            req_desc.append(f"IELTS {ielts_min}")
        if toefl_min:
            req_desc.append(f"TOEFL {toefl_min}")
        req_str = " / ".join(req_desc) if req_desc else "English proficiency certificate"
        return "Unknown", f"Official test required ({req_str}), but no test score is recorded in student profile."

    tt = (test_type or "").upper()

    if "IELTS" in tt:
        if test_score is None:
            return "Unknown", f"IELTS test noted, but score is not provided (minimum: {ielts_min or 'required'})."
        if ielts_min is None:
            return "Unknown", "The scholarship's minimum IELTS score is not specified or verified."
        if test_score >= ielts_min:
            return "Match", f"IELTS score ({test_score}) meets or exceeds requirement of {ielts_min}."
        return "No Match", f"IELTS score ({test_score}) is below the minimum required of {ielts_min}."

    if "TOEFL" in tt:
        if test_score is None:
            return "Unknown", f"TOEFL test noted, but score is not provided (minimum: {toefl_min or 'required'})."
        if toefl_min is None:
            return "Unknown", "The scholarship's minimum TOEFL score is not specified or verified."
        if test_score >= toefl_min:
            return "Match", f"TOEFL score ({test_score}) meets or exceeds requirement of {toefl_min}."
        return "No Match", f"TOEFL score ({test_score}) is below the minimum required of {toefl_min}."

    # Other test types like Duolingo
    return "Unknown", f"Submitted test '{test_type}' requires official university equivalence verification."


def check_work_experience_match(
    has_work_experience: Optional[bool],
    required: Optional[bool]
) -> Tuple[str, str]:
    if required is None:
        return "Unknown", "The scholarship's work experience requirement is not specified or verified."
    if required is False:
        return "Match", "No work experience requirement is specified."
    if has_work_experience is None:
        return "Unknown", "Work experience information is missing from the student profile."
    if has_work_experience:
        return "Match", "Student reports work experience, meeting the recorded requirement."
    return "No Match", "The scholarship requires work experience, which the student does not report."


def evaluate_scholarship(
    sch: Dict[str, Any],
    profile: StudentProfile
) -> MatchingResult:
    elig = sch.get("eligibility", {})
    lang = sch.get("language", {})
    fund = sch.get("funding", {})
    trans = sch.get("transparency", {})
    app_info = sch.get("application", {})

    breakdown: Dict[str, CriterionDetail] = {}

    # 1. Target Degree
    deg_status, deg_detail = check_degree_match(profile.target_degree, sch.get("degree_levels"))
    breakdown["degree_level"] = CriterionDetail(
        status=deg_status,
        details=deg_detail,
        user_value=profile.target_degree,
        required_value=sch.get("degree_levels")
    )

    # 2. Nationality
    nat_status, nat_detail = check_nationality_match(profile.nationality, elig.get("nationalities"))
    breakdown["nationality"] = CriterionDetail(
        status=nat_status,
        details=nat_detail,
        user_value=profile.nationality,
        required_value=elig.get("nationalities")
    )

    # 3. Academic Status
    status_status, status_detail = check_academic_status_match(profile.academic_status, elig.get("academic_status"))
    breakdown["academic_status"] = CriterionDetail(
        status=status_status,
        details=status_detail,
        user_value=profile.academic_status,
        required_value=elig.get("academic_status")
    )

    # 4. Field of Study
    field_status, field_detail = check_field_match(
        profile.field_of_study, 
        profile.preferred_fields, 
        sch.get("fields")
    )
    breakdown["field_of_study"] = CriterionDetail(
        status=field_status,
        details=field_detail,
        user_value=profile.field_of_study or profile.preferred_fields,
        required_value=sch.get("fields")
    )

    # 5. GPA
    gpa_status, gpa_detail = check_gpa_match(
        profile.gpa,
        profile.gpa_scale,
        elig.get("min_gpa"),
        elig.get("gpa_scale")
    )
    breakdown["gpa"] = CriterionDetail(
        status=gpa_status,
        details=gpa_detail,
        user_value=f"{profile.gpa}/{profile.gpa_scale}" if profile.gpa is not None else None,
        required_value=(
            f"{elig.get('min_gpa')}/{elig.get('gpa_scale')}"
            if elig.get("min_gpa") is not None
            else "Not specified"
        )
    )

    work_status, work_detail = check_work_experience_match(
        profile.has_work_experience,
        elig.get("requires_work_experience")
    )
    breakdown["work_experience"] = CriterionDetail(
        status=work_status,
        details=work_detail,
        user_value=profile.has_work_experience,
        required_value=elig.get("requires_work_experience")
    )

    # 6. English Requirement
    lang_status, lang_detail = check_language_match(
        profile.has_english_test,
        profile.english_test_type,
        profile.english_test_score,
        lang.get("ielts_required"),
        lang.get("ielts_min_score"),
        lang.get("toefl_min_score")
    )
    breakdown["english_requirement"] = CriterionDetail(
        status=lang_status,
        details=lang_detail,
        user_value=f"{profile.english_test_type} {profile.english_test_score}" if profile.has_english_test else "No test",
        required_value=(
            f"IELTS {lang.get('ielts_min_score')} / TOEFL {lang.get('toefl_min_score')}"
            if lang.get("ielts_required") is True
            else "None" if lang.get("ielts_required") is False
            else "Unknown"
        )
    )

    # 7. Age (when applicable)
    if elig.get("max_age") is not None:
        age_status, age_detail = check_age_match(profile.age, elig.get("max_age"))
        breakdown["age"] = CriterionDetail(
            status=age_status,
            details=age_detail,
            user_value=profile.age,
            required_value=f"Max {elig.get('max_age')}"
        )

    # Categorize Criteria
    matching_criteria = []
    unmet_criteria = []
    missing_info = []

    for name, item in breakdown.items():
        label = name.replace("_", " ").title()
        if item.status == "Match":
            matching_criteria.append(f"{label}: {item.details}")
        elif item.status == "No Match":
            unmet_criteria.append(f"{label}: {item.details}")
        else:
            missing_info.append(f"{label}: {item.details}")

    # Determine Overall Eligibility Status
    # Rule: If any confirmed mandatory requirement is "No Match" -> Not Eligible
    # Rule: Else if any mandatory requirement is "Unknown" -> Potentially Eligible
    # Rule: Else all confirmed Match -> Eligible
    if len(unmet_criteria) > 0:
        overall_status = "Not Eligible"
    elif len(missing_info) > 0:
        overall_status = "Potentially Eligible"
    else:
        overall_status = "Eligible"

    # Deterministic Preference / Ranking Score (0 to 100)
    # Strictly documented: This is an alignment and preference ranking score, NOT admission probability.
    score = 0.0
    if overall_status == "Eligible":
        score += 50.0
    elif overall_status == "Potentially Eligible":
        score += 30.0
    else:
        score += 5.0

    # Country preference match
    sch_country = sch.get("country", "")
    if profile.preferred_countries:
        for pc in profile.preferred_countries:
            if pc.lower() in sch_country.lower():
                score += 20.0
                break

    # Funding preference alignment
    sch_fund_type = fund.get("type", "")
    if profile.funding_preference == "Fully Funded":
        if "fully" in sch_fund_type.lower():
            score += 15.0
        else:
            score += 3.0
    elif profile.funding_preference == "Partially Funded":
        if "partially" in sch_fund_type.lower():
            score += 15.0
        else:
            score += 10.0
    else:
        score += 10.0

    # Field match bonus
    if breakdown["field_of_study"].status == "Match":
        score += 10.0

    # Verified official data status bonus
    if trans.get("data_status") == "official":
        score += 5.0

    score = min(round(score, 1), 100.0)

    # Build human-readable matching explanation
    exp_parts = []
    exp_parts.append(f"Eligibility Status: {overall_status}.")
    if matching_criteria:
        exp_parts.append(f"Satisfied {len(matching_criteria)} criteria ({', '.join([c.split(':')[0] for c in matching_criteria])}).")
    if unmet_criteria:
        exp_parts.append(f"Unmet criteria: {'; '.join(unmet_criteria)}.")
    if missing_info:
        exp_parts.append(f"Information requiring verification: {'; '.join(missing_info)}.")

    matching_explanation = " ".join(exp_parts)

    return MatchingResult(
        scholarship_id=sch["id"],
        scholarship_name=sch["name"],
        university=sch["university"],
        country=sch["country"],
        degree_levels=sch.get("degree_levels", []),
        fields=sch.get("fields", []),
        eligibility_status=overall_status,
        matching_criteria=matching_criteria,
        unmet_criteria=unmet_criteria,
        missing_information=missing_info,
        matching_explanation=matching_explanation,
        criteria_breakdown=breakdown,
        scholarship_data_status=trans.get("data_status", "official"),
        official_source=sch.get("application", {}).get("official_url") or trans.get("source_url"),
        last_verified=trans.get("last_verified"),
        preference_score=score,
        funding_type=fund.get("type", "Unknown"),
        stipend_amount=fund.get("stipend_amount"),
        description=sch.get("description", ""),
        application_deadline=app_info.get("deadline"),
        application_url=app_info.get("application_url")
    )


def match_scholarships(
    profile: StudentProfile,
    scholarships: Optional[List[Dict[str, Any]]] = None,
    country_filter: Optional[str] = None,
    funding_filter: Optional[str] = None,
    degree_filter: Optional[str] = None,
    query: Optional[str] = None
) -> MatchResponse:
    dataset = scholarships if scholarships is not None else load_scholarships()
    results: List[MatchingResult] = []

    for sch in dataset:
        # Optional filters
        if country_filter and country_filter.lower() != "all":
            if country_filter.lower() not in sch.get("country", "").lower():
                continue

        if funding_filter and funding_filter.lower() != "any":
            sch_funding = sch.get("funding", {}).get("type", "").lower()
            if funding_filter.lower() not in sch_funding:
                continue

        if degree_filter and degree_filter.lower() != "all":
            sch_degrees = [d.lower() for d in sch.get("degree_levels", [])]
            if not any(degree_filter.lower() in d for d in sch_degrees):
                continue

        if query and query.strip():
            q = query.lower().strip()
            haystack = (
                sch.get("name", "") + " " +
                sch.get("university", "") + " " +
                sch.get("country", "") + " " +
                sch.get("description", "") + " " +
                " ".join(sch.get("fields", []))
            ).lower()
            if q not in haystack:
                continue

        eval_result = evaluate_scholarship(sch, profile)
        results.append(eval_result)

    # Sort results: First by eligibility priority (Eligible > Potentially Eligible > Not Eligible), then by preference score descending
    status_order = {"Eligible": 0, "Potentially Eligible": 1, "Not Eligible": 2}
    results.sort(key=lambda r: (status_order.get(r.eligibility_status, 3), -r.preference_score))

    eligible_count = sum(1 for r in results if r.eligibility_status == "Eligible")
    potentially_eligible_count = sum(1 for r in results if r.eligibility_status == "Potentially Eligible")
    not_eligible_count = sum(1 for r in results if r.eligibility_status == "Not Eligible")

    return MatchResponse(
        total_evaluated=len(results),
        eligible_count=eligible_count,
        potentially_eligible_count=potentially_eligible_count,
        not_eligible_count=not_eligible_count,
        results=results
    )
