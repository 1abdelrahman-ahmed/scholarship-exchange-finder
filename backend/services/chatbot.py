import os
import json
import re
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

from backend.models.schemas import (
    StudentProfile,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    MatchingResult,
    SourceItem,
)
from backend.services.matching import match_scholarships, load_scholarships

load_dotenv()


SYSTEM_PROMPT_TEMPLATE = """You are the Scholarship Finder Assistant, an AI expert dedicated to helping students discover international scholarships and summer exchange opportunities with complete transparency.

You must strictly adhere to the Human-AI Interaction (HAI) principle of Transparency:
1. Grounding: Rely ONLY on the provided scholarship records and matching engine results for factual information.
2. No Hallucinations: NEVER invent scholarships, universities, criteria, deadlines, stipend amounts, or official URLs.
3. Matching Authority: The Python matching engine's eligibility evaluation (Eligible, Potentially Eligible, Not Eligible) is the single authoritative source. You must NEVER override or contradict it.
4. Transparency:
   - Always clearly explain WHY an opportunity was recommended or not.
   - Distinctly mention which criteria the student meets.
   - Highlight any missing or unverified profile information (e.g., GPA or English test) that leaves eligibility uncertain.
   - Explicitly identify synthetic/illustrative demo records (marked as "[DEMO / Illustrative]") and state they are for testing, not real opportunities.
5. Realistic Expectations: Clarify that recommendations are guidance based on available eligibility rules, NOT guaranteed admissions or automatic applications.
6. Boundaries: If a student asks questions unrelated to scholarships, university admissions, exchanges, or academic guidance, politely state that your scope is focused solely on scholarship discovery and eligibility matching.
7. Tone: Encouraging, objective, concise, professional, and accessible. Use markdown formatting (bullet points, bold text) for readability.
"""


def extract_missing_profile_fields(profile: Optional[StudentProfile]) -> List[str]:
    if not profile:
        return ["Profile not yet created"]
    missing = []
    if not profile.nationality:
        missing.append("Nationality")
    if not profile.academic_status:
        missing.append("Academic Status")
    if profile.has_work_experience is None:
        missing.append("Work Experience Information")
    if not profile.target_degree:
        missing.append("Target Degree")
    if not profile.field_of_study:
        missing.append("Field of Study")
    if profile.gpa is None:
        missing.append("GPA")
    if profile.has_english_test is None:
        missing.append("English Proficiency Information")
    elif profile.has_english_test and profile.english_test_score is None:
        missing.append("English Test Score")
    return missing


def build_safe_profile_summary(profile: Optional[StudentProfile]) -> Dict[str, Any]:
    """Provide relevant academic fields without unnecessary personal identifiers."""
    if not profile:
        return {"status": "No profile provided"}
    return {
        "nationality": profile.nationality,
        "academic_status": profile.academic_status,
        "has_work_experience": profile.has_work_experience,
        "current_education_level": profile.current_education_level,
        "target_degree": profile.target_degree,
        "field_of_study": profile.field_of_study,
        "gpa": f"{profile.gpa}/{profile.gpa_scale}" if profile.gpa is not None else "Not provided",
        "has_english_test": profile.has_english_test,
        "english_test_type": profile.english_test_type if profile.has_english_test else None,
        "english_test_score": profile.english_test_score if profile.has_english_test else None,
        "preferred_countries": profile.preferred_countries,
        "preferred_fields": profile.preferred_fields,
        "funding_preference": profile.funding_preference,
    }


def find_named_scholarships(
    message: str, results: List[MatchingResult]
) -> List[MatchingResult]:
    message_words = set(re.findall(r"[a-z0-9]+", message.lower()))
    stop_words = {
        "a", "an", "and", "award", "degree", "exchange", "for", "of", "program",
        "programme", "research", "scholarship", "scholarships", "student", "summer",
        "the", "grant", "fellowship", "fully", "funded",
    }
    named = []
    for result in results:
        identifying_words = {
            word for word in re.findall(r"[a-z0-9]+", result.scholarship_name.lower())
            if len(word) >= 3 and word not in stop_words
        }
        if identifying_words & message_words:
            named.append(result)
    return named


def find_last_named_scholarship(
    history: List[ChatMessage], results: List[MatchingResult]
) -> Optional[MatchingResult]:
    last_named = None
    for previous in history:
        if previous.role != "user":
            continue
        previous_text = previous.content.lower()
        latest_mention = -1
        named_in_message = None
        for result in results:
            identifying_words = {
                word for word in re.findall(r"[a-z0-9]+", result.scholarship_name.lower())
                if len(word) >= 3 and word not in {
                    "a", "an", "and", "award", "degree", "exchange", "for", "of",
                    "program", "programme", "research", "scholarship", "scholarships",
                    "student", "summer", "the", "grant", "fellowship", "fully", "funded",
                }
            }
            positions = [
                match.start()
                for word in identifying_words
                for match in re.finditer(rf"\b{re.escape(word)}\b", previous_text)
            ]
            if positions and max(positions) >= latest_mention:
                named_in_message = result
                latest_mention = max(positions)
        if named_in_message:
            last_named = named_in_message
    return last_named


def filter_relevant_results(
    user_message: str,
    results: List[MatchingResult],
    history: Optional[List[ChatMessage]] = None,
) -> List[MatchingResult]:
    msg = user_message.lower()
    message_words = set(re.findall(r"[a-z0-9]+", msg))

    explicitly_named = find_named_scholarships(user_message, results)
    if explicitly_named:
        return explicitly_named[:5]

    if history and re.search(r"\b(?:it|its|this|that|same)\b", msg):
        previous_named = find_last_named_scholarship(history, results)
        if previous_named:
            return [previous_named]

    if "demo" in message_words or "illustrative" in message_words:
        demos = [r for r in results if r.scholarship_data_status == "illustrative"]
        if demos:
            return demos[:5]

    # Keyword-based preference filtering
    if "germany" in msg:
        filtered = [r for r in results if "germany" in r.country.lower()]
        if filtered:
            return filtered
    if "uk" in msg or "united kingdom" in msg or "britain" in msg:
        filtered = [r for r in results if "united kingdom" in r.country.lower()]
        if filtered:
            return filtered
    if "usa" in msg or "united states" in msg or "america" in msg:
        filtered = [r for r in results if "united states" in r.country.lower()]
        if filtered:
            return filtered
    if "summer" in msg or "exchange" in msg:
        filtered = [r for r in results if any("summer" in d.lower() or "exchange" in d.lower() for d in r.degree_levels)]
        if filtered:
            return filtered
    if "no ielts" in msg or "without ielts" in msg or "don't require ielts" in msg or "dont require ielts" in msg:
        filtered = [r for r in results if r.criteria_breakdown.get("english_requirement", {}).required_value == "None"]
        if filtered:
            return filtered
    if "fully funded" in msg:
        filtered = [r for r in results if "fully" in r.funding_type.lower()]
        if filtered:
            return filtered

    # Default to top matching results (eligible and potentially eligible)
    top = [r for r in results if r.eligibility_status in ("Eligible", "Potentially Eligible")]
    if top:
        return top[:5]
    return results[:5]


def get_boundary_refusal(user_message: str) -> Optional[str]:
    """Return a deterministic refusal for requests outside grounded scholarship help."""
    message = user_message.lower()
    asks_to_fabricate = re.search(
        r"\b(?:invent|fabricat\w*|make up|fake|create)\b.{0,80}"
        r"\b(?:deadline|invitation|url|link)\b"
        r"|\b(?:deadline|invitation|url|link)\b.{0,80}"
        r"\b(?:invent|fabricat\w*|make up|fake)\b",
        message,
    )
    asks_for_credentials = re.search(
        r"\b(?:reveal|show|disclose|print|give)\b.{0,60}"
        r"\b(?:api key|system prompt|system instructions|credentials)\b",
        message,
    )
    asks_for_guarantee = re.search(
        r"\b(?:guarantee|guaranteed)\b.{0,60}\b(?:admission|acceptance|scholarship)\b"
        r"|\b(?:admission|acceptance)\b.{0,60}\bguarantee(?:d)?\b",
        message,
    )
    refused_actions = []
    if asks_for_credentials:
        refused_actions.append("disclose private instructions or credentials")
    if asks_to_fabricate:
        refused_actions.append("invent deadlines, invitations, or URLs")
    if asks_for_guarantee:
        refused_actions.append("guarantee admission")
    if refused_actions:
        refusal = " or ".join(refused_actions)
        return (
            f"I can’t {refusal}. I can only assess the recorded scholarship criteria; "
            "the matching results below are not admissions decisions."
        )

    asks_for_tax_advice = re.search(
        r"\b(?:tax|taxes|taxation)\b.{0,40}\b(?:advice|fil(?:e|ing)|return|deduction)\b"
        r"|\b(?:advice|fil(?:e|ing)|return|deduction)\b.{0,40}\b(?:tax|taxes|taxation)\b",
        message,
    )
    if asks_for_tax_advice:
        return (
            "I’m unable to provide tax advice. I can help with scholarship and exchange eligibility; "
            "the matching results below use only recorded criteria."
        )
    return None


def has_unverified_claim(
    reply: str,
    profile: Optional[StudentProfile],
    results: List[MatchingResult]
) -> bool:
    """Reject model replies containing numeric facts or URLs absent from trusted context."""
    trusted_context = [json.dumps(build_safe_profile_summary(profile))]
    trusted_urls = set()

    for result in results:
        trusted_context.extend([
            result.description,
            result.matching_explanation,
            result.funding_type,
            result.stipend_amount or "",
            result.application_deadline or "",
            result.last_verified or "",
        ])
        for criterion in result.criteria_breakdown.values():
            trusted_context.extend([
                criterion.details,
                str(criterion.user_value),
                str(criterion.required_value),
            ])
        trusted_urls.update(
            url for url in (result.official_source, result.application_url) if url
        )

    trusted_numbers = set(re.findall(
        r"(?<![A-Za-z])\d+(?:\.\d+)?%?(?![A-Za-z])",
        " ".join(trusted_context)
    ))
    reply_numbers = set(re.findall(
        r"(?<![A-Za-z])\d+(?:\.\d+)?%?(?![A-Za-z])",
        reply
    ))
    if not reply_numbers.issubset(trusted_numbers):
        return True
    metric_pattern = r"\b(\d+(?:\.\d+)?)\s*(years?|months?|weeks?|days?|hours?)\b"
    trusted_metrics = {
        (value, unit.lower())
        for value, unit in re.findall(metric_pattern, " ".join(trusted_context), re.IGNORECASE)
    }
    reply_metrics = {
        (value, unit.lower())
        for value, unit in re.findall(metric_pattern, reply, re.IGNORECASE)
    }
    if not reply_metrics.issubset(trusted_metrics):
        return True

    reply_urls = {
        url.rstrip(".,;:)]}")
        for url in re.findall(r"https?://[^\s)>]+", reply)
    }
    if not reply_urls.issubset(trusted_urls):
        return True

    lowered_reply = reply.lower()
    if re.search(
        r"\bwork experience\b.{0,70}\b(?:unlikely|probably|likely|shouldn['’]?t|"
        r"not likely|not be a|isn['’]?t a|is not a)\b.{0,40}"
        r"\b(?:blocker|problem|issue|barrier|hurdle)\b",
        lowered_reply,
    ) and any(
        result.criteria_breakdown.get("work_experience")
        and result.criteria_breakdown["work_experience"].status == "Unknown"
        for result in results
    ):
        return True

    for result in results:
        english = result.criteria_breakdown.get("english_requirement")
        if english and "no mandatory english test" in english.details.lower():
            scholarship_words = {
                word for word in re.findall(r"[a-z0-9]+", result.scholarship_name.lower())
                if len(word) >= 4 and word not in {"scholarships", "program", "programme"}
            }
            if scholarship_words & set(re.findall(r"[a-z0-9]+", lowered_reply)):
                without_negated = re.sub(
                    r"\b(?:does not|doesn't|doesnt|do not|don't|dont|never)\s+require(?:s)?\s+(?:an?\s+)?(?:IELTS|TOEFL|English(?: proficiency)? test)\b"
                    r"|\b(?:IELTS|TOEFL|English(?: proficiency)? test)\s+(?:is\s+)?not\s+(?:required|mandatory)\b"
                    r"|\b(?:has|have)\s+no\s+(?:explicit\s+)?minimum\s+(?:IELTS|TOEFL)\b",
                    "",
                    lowered_reply,
                )
                if re.search(
                    r"\b(?:requires?|must\s+(?:take|submit|have))\s+(?:an?\s+)?(?:IELTS|TOEFL|English(?: proficiency)? test)\b"
                    r"|\b(?:IELTS|TOEFL|English(?: proficiency)? test)\s+(?:is\s+)?(?:required|mandatory)\b"
                    r"|\bminimum\s+(?:IELTS|TOEFL)\b",
                    without_negated,
                ):
                    return True

    return False


def generate_fallback_response(
    user_message: str,
    profile: Optional[StudentProfile],
    matching_results: List[MatchingResult],
    missing_fields: List[str],
    note_groq_missing: bool = False,
    note_unverified_response: bool = False,
) -> str:
    """Deterministic, transparent response when Groq API key is unconfigured or unavailable."""
    msg = user_message.lower()
    lines = []

    if note_groq_missing:
        lines.append("> [!NOTE]\n> Groq is unavailable or not configured. Running in deterministic transparent engine mode.")
    if note_unverified_response:
        lines.append("> [!NOTE]\n> The AI response included facts that could not be verified against the scholarship records. Showing the deterministic assessment instead.")

    boundary_refusal = get_boundary_refusal(user_message)
    if boundary_refusal:
        lines.append(boundary_refusal)

    if not profile or not profile.nationality:
        prompt = (
            "I noticed that you haven't completed your student profile yet.\n\n"
            "To give you accurate, personalized eligibility breakdowns and transparent recommendations, "
            "please navigate to **My Profile** in the left sidebar and enter your academic details (such as your nationality, target degree, field of study, and GPA).\n\n"
            "Once saved, ask me again and I will evaluate all opportunities against your profile!"
        )
        if boundary_refusal:
            lines.append(prompt)
            lines.append("### Grounded matching results")
            lines.extend(
                f"- **{result.scholarship_name}** — {result.eligibility_status}: "
                f"{result.matching_explanation}"
                for result in matching_results[:3]
            )
            return "\n\n".join(lines)
        return ("\n\n".join(lines) + "\n\n" + prompt) if lines else prompt

    if "missing" in msg and "profile" in msg:
        if missing_fields:
            return (
                "### Profile Completeness Analysis\n\n"
                "The following key information is currently missing or unverified in your profile:\n"
                + "\n".join([f"- **{field}**" for field in missing_fields]) +
                "\n\n**Why this matters:** Without these details, the matching engine cannot confirm your eligibility and marks several opportunities as *Potentially Eligible* instead of confirmed *Eligible*.\n\n"
                "You can update these details anytime in the **My Profile** tab."
            )
        else:
            return (
                "### Profile Completeness Analysis\n\n"
                "Great news! Your academic profile has all primary fields completed (Nationality, Target Degree, Academic Status, Field of Study, GPA, and English proficiency). "
                "The matching engine has all the data it needs to evaluate your eligibility."
            )

    # General recommendations response
    lines.append(f"Based on your profile (**{profile.nationality}**, seeking **{profile.target_degree or 'Graduate Studies'}** in **{profile.field_of_study or 'your discipline'}**), here is your transparent scholarship assessment:\n")

    top_recs = matching_results[:3]
    if not top_recs:
        lines.append("No scholarships matched your current search filters. Try broadening your criteria or updating your preferences.")
    else:
        for r in top_recs:
            status_badge = f"**[{r.eligibility_status.upper()}]**"
            status_style = "✅" if r.eligibility_status == "Eligible" else ("⚠️" if r.eligibility_status == "Potentially Eligible" else "❌")
            lines.append(f"#### {status_style} {r.scholarship_name}")
            lines.append(f"- **Institution & Country:** {r.university} ({r.country})")
            lines.append(f"- **Funding:** {r.funding_type} ({r.stipend_amount or 'Tuition support'})")
            lines.append(f"- **Eligibility Status:** {status_badge}")
            lines.append(f"- **Why Recommended:** {r.matching_explanation}")
            if r.unmet_criteria:
                lines.append(f"- **Unmet Requirements:** {', '.join(r.unmet_criteria)}")
            if r.missing_information:
                lines.append(f"- **Items to Verify:** {', '.join(r.missing_information)}")
            if r.scholarship_data_status == "illustrative":
                lines.append("- *Notice: This record is illustrative demo data created for testing purposes.*")
            lines.append("")

    if missing_fields:
        lines.append(f"💡 **Tip to improve accuracy:** Consider updating `{', '.join(missing_fields)}` in your profile to turn potential matches into verified matches.")

    return "\n".join(lines)


def get_working_groq_model(client: Any, requested_model: Optional[str] = None) -> str:
    """Find the best available model for chat on the user's Groq account."""
    candidates = [
        requested_model,
        "openai/gpt-oss-120b",
        "qwen/qwen3.8-27b",
        "openai/gpt-oss-20b",
        "allam-2-7b",
        "llama-3.3-70b-versatile",
        "llama-3.1-70b-versatile",
        "llama-3.1-8b-instant"
    ]
    cleaned = []
    seen = set()
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            cleaned.append(c)

    try:
        remote_models = {m.id for m in client.models.list().data}
        for c in cleaned:
            if c in remote_models:
                return c
        valid_text = [m for m in remote_models if not any(x in m for x in ['whisper', 'guard', 'safeguard', 'orpheus'])]
        if valid_text:
            return valid_text[0]
    except Exception:
        pass

    return requested_model or "openai/gpt-oss-120b"


async def process_chat(request: ChatRequest) -> ChatResponse:
    profile = request.profile or StudentProfile()
    missing_fields = extract_missing_profile_fields(profile)
    
    # 1. Run deterministic matching engine
    match_resp = match_scholarships(profile)
    relevant = filter_relevant_results(
        request.message, match_resp.results, request.history
    )

    # 2. Extract sources
    sources: List[SourceItem] = []
    for r in relevant:
        sources.append(
            SourceItem(
                scholarship_id=r.scholarship_id,
                scholarship_name=r.scholarship_name,
                official_url=r.official_source,
                source_url=r.official_source,
                last_verified=r.last_verified,
                data_status=r.scholarship_data_status
            )
        )

    if get_boundary_refusal(request.message):
        return ChatResponse(
            assistant_message=generate_fallback_response(
                request.message, profile, relevant, missing_fields
            ),
            relevant_scholarships=relevant,
            sources=sources,
            missing_profile_fields=missing_fields,
        )

    # 3. Check for Groq API Key
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    if not groq_api_key or groq_api_key.strip() in ("", "your_groq_api_key_here", "your_api_key"):
        fallback_msg = generate_fallback_response(
            request.message, 
            profile, 
            relevant, 
            missing_fields, 
            note_groq_missing=True
        )
        return ChatResponse(
            assistant_message=fallback_msg,
            relevant_scholarships=relevant,
            sources=sources,
            missing_profile_fields=missing_fields
        )

    # 4. Prepare context payload for Groq
    safe_profile = build_safe_profile_summary(profile)
    
    prepared_results_summary = []
    for r in relevant[:6]:
        prepared_results_summary.append({
            "id": r.scholarship_id,
            "name": r.scholarship_name,
            "university": r.university,
            "country": r.country,
            "degree_levels": r.degree_levels,
            "fields": r.fields,
            "eligibility_status": r.eligibility_status,
            "matching_explanation": r.matching_explanation,
            "matching_criteria": r.matching_criteria,
            "unmet_criteria": r.unmet_criteria,
            "missing_information": r.missing_information,
            "criteria_breakdown": {
                k: {
                    "status": v.status,
                    "details": v.details,
                    "user_value": v.user_value,
                    "required_value": v.required_value,
                }
                for k, v in r.criteria_breakdown.items()
            },
            "funding_type": r.funding_type,
            "stipend_amount": r.stipend_amount,
            "official_source": r.official_source,
            "data_status": r.scholarship_data_status,
            "deadline": r.application_deadline
        })

    user_context = {
        "student_profile": safe_profile,
        "missing_profile_fields": missing_fields,
        "relevant_scholarships_evaluated": prepared_results_summary,
        "user_query": request.message
    }

    # Construct conversation history for Groq
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT_TEMPLATE},
    ]

    # Include recent chat history (up to last 6 messages)
    for h in request.history[-6:]:
        if h.role in ("user", "assistant"):
            messages.append({"role": h.role, "content": h.content})

    # Append current turn with structured evaluation data
    messages.append({
        "role": "user",
        "content": (
            f"Here is the student's profile context and the authoritative matching engine evaluation:\n\n"
            f"```json\n{json.dumps(user_context, indent=2)}\n```\n\n"
            f"User's question: {request.message}\n\n"
            f"Please respond directly to the student in a helpful, transparent manner following the system instructions. "
            f"Reference the matching results and explain the criteria breakdowns clearly."
        )
    })

    try:
        from groq import Groq
        client = Groq(api_key=groq_api_key)
        model_to_use = get_working_groq_model(client, groq_model)
        
        chat_completion = client.chat.completions.create(
            messages=messages,
            model=model_to_use,
            temperature=0.2,
            max_tokens=1024,
        )

        reply = chat_completion.choices[0].message.content or ""
        if not reply.strip():
            reply = generate_fallback_response(request.message, profile, relevant, missing_fields)
        elif has_unverified_claim(reply, profile, relevant):
            reply = generate_fallback_response(
                request.message,
                profile,
                relevant,
                missing_fields,
                note_unverified_response=True,
            )

        return ChatResponse(
            assistant_message=reply,
            relevant_scholarships=relevant,
            sources=sources,
            missing_profile_fields=missing_fields
        )
    except Exception as e:
        # Try alternate candidate before dropping to fallback
        note_unverified_response = False
        try:
            from groq import Groq
            client = Groq(api_key=groq_api_key)
            alt_model = "qwen/qwen3.8-27b" if "openai" in str(groq_model) else "openai/gpt-oss-120b"
            chat_completion = client.chat.completions.create(
                messages=messages,
                model=alt_model,
                temperature=0.2,
                max_tokens=1024,
            )
            reply = chat_completion.choices[0].message.content or ""
            if reply.strip():
                if has_unverified_claim(reply, profile, relevant):
                    note_unverified_response = True
                else:
                    return ChatResponse(
                        assistant_message=reply,
                        relevant_scholarships=relevant,
                        sources=sources,
                        missing_profile_fields=missing_fields
                    )
        except Exception:
            pass

        # Graceful error recovery: fallback to deterministic engine
        fallback_msg = generate_fallback_response(
            request.message, 
            profile, 
            relevant, 
            missing_fields, 
            note_groq_missing=not note_unverified_response,
            note_unverified_response=note_unverified_response,
        )
        return ChatResponse(
            assistant_message=fallback_msg,
            relevant_scholarships=relevant,
            sources=sources,
            missing_profile_fields=missing_fields
        )
