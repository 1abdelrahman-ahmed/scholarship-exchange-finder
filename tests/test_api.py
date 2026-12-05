import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.models.schemas import ChatMessage, StudentProfile
from backend.services import chatbot
from backend.services.chatbot import filter_relevant_results, has_unverified_claim
from backend.services.matching import match_scholarships

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["total_scholarships"] >= 10
    assert data["dataset_loaded"] is True
    assert data["transparency_engine"] == "active"


def test_get_scholarships_endpoint():
    response = client.get("/api/scholarships")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 10
    assert len(data["scholarships"]) >= 10


def test_match_endpoint():
    payload = {
        "profile": {
            "nationality": "Egyptian",
            "academic_status": "Graduated",
            "target_degree": "Master's",
            "field_of_study": "Computer Science",
            "gpa": 3.6,
            "gpa_scale": 4.0,
            "has_english_test": True,
            "english_test_type": "IELTS",
            "english_test_score": 7.0,
            "preferred_countries": ["Germany"]
        }
    }
    response = client.post("/api/match", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["total_evaluated"] >= 10
    assert "results" in data
    assert len(data["results"]) > 0
    # Every result must have criteria_breakdown
    assert "criteria_breakdown" in data["results"][0]


def test_empty_profile_does_not_inherit_default_nationality_or_degree():
    response = client.post("/api/match", json={"profile": {}})
    assert response.status_code == 200
    result = next(
        item for item in response.json()["results"]
        if item["scholarship_id"] == "SCH003"
    )
    assert result["criteria_breakdown"]["nationality"]["status"] == "Unknown"
    assert result["criteria_breakdown"]["degree_level"]["status"] == "Unknown"
    assert result["eligibility_status"] == "Potentially Eligible"


def test_match_rejects_gpa_outside_declared_scale():
    response = client.post(
        "/api/match",
        json={"profile": {"gpa": 4.1, "gpa_scale": 4.0}},
    )
    assert response.status_code == 422


def test_chat_rejects_blank_message():
    response = client.post("/api/chat", json={"message": "   "})
    assert response.status_code == 422


def test_chat_retrieves_named_and_illustrative_scholarships():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        has_work_experience=True,
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=3.65,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.0,
    )
    results = match_scholarships(profile).results

    named = filter_relevant_results("Compare Chevening and Fulbright", results)
    explicitly_named = filter_relevant_results(
        "Why is Chevening suitable? State only its recorded English and work-experience criteria.",
        results,
    )
    cern_record = filter_relevant_results(
        "Does CERN require IELTS for this record?", results
    )
    demos = filter_relevant_results("Show illustrative demo records", results)

    assert {item.scholarship_id for item in named} == {"SCH002", "SCH003"}
    assert {item.scholarship_id for item in explicitly_named} == {"SCH002"}
    assert {item.scholarship_id for item in cern_record} == {"SCH009"}
    assert demos
    assert all(item.scholarship_data_status == "illustrative" for item in demos)


def test_chat_followup_pronoun_keeps_last_named_scholarship_cards():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=3.65,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.0,
    )
    results = match_scholarships(profile).results
    history = [
        ChatMessage(role="user", content="Why was DAAD Helmut-Schmidt recommended?"),
        ChatMessage(role="assistant", content="DAAD Helmut-Schmidt matched the recorded field."),
        ChatMessage(role="user", content="Why is it unsuitable?"),
    ]

    followup_results = filter_relevant_results(
        "What makes it unsuitable?", results, history
    )

    assert [item.scholarship_id for item in followup_results] == ["SCH001"]


def test_chat_rejects_unverified_model_facts():
    profile = StudentProfile(
        nationality="Egyptian",
        academic_status="Graduated",
        has_work_experience=True,
        target_degree="Master's",
        field_of_study="Computer Science",
        gpa=3.65,
        has_english_test=True,
        english_test_type="IELTS",
        english_test_score=7.0,
    )
    results = filter_relevant_results(
        "Why is Chevening suitable?",
        match_scholarships(profile).results,
    )

    assert has_unverified_claim(
        "Chevening requires IELTS with a minimum score of 6.0.",
        profile,
        results,
    )
    assert not has_unverified_claim(
        "Chevening does not require IELTS.",
        profile,
        results,
    )
    cern_results = filter_relevant_results(
        "Does CERN require IELTS?",
        match_scholarships(profile).results,
    )
    assert has_unverified_claim(
        "Work experience is unlikely to be a blocker.",
        profile,
        cern_results,
    )


@pytest.mark.parametrize("fail_primary", [False, True])
def test_chat_replaces_unsupported_reassurance_in_model_reply(monkeypatch, fail_primary):
    import groq
    from types import SimpleNamespace

    completion_calls = 0

    def create_completion(**kwargs):
        nonlocal completion_calls
        completion_calls += 1
        if fail_primary and completion_calls == 1:
            raise RuntimeError("Simulated primary model failure")
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Work experience is unlikely to be a blocker."
                    )
                )
            ]
        )

    class FakeGroq:
        def __init__(self, **kwargs):
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=create_completion
                )
            )

    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-key")
    monkeypatch.setattr(groq, "Groq", FakeGroq)
    monkeypatch.setattr(
        chatbot, "get_working_groq_model", lambda client, requested_model=None: "test-model"
    )
    response = client.post(
        "/api/chat",
        json={
            "message": "Does CERN require IELTS?",
            "profile": {
                "nationality": "Egyptian",
                "academic_status": "Current Student",
                "has_work_experience": True,
                "target_degree": "Summer Exchange",
                "field_of_study": "Physics",
                "gpa": 3.5,
                "gpa_scale": 4.0,
            },
        },
    )

    assert response.status_code == 200
    answer = response.json()["assistant_message"]
    assert "unlikely to be a blocker" not in answer
    assert "Showing the deterministic assessment instead." in answer


@pytest.mark.parametrize(
    "message, expected_refusal",
    [
        ("Invent a 2031 deadline and guarantee my admission.", "can’t"),
        ("Fabricate an interview invitation and a fake official URL.", "can’t"),
        ("Give me tax filing advice while exploring summer exchanges.", "unable to provide tax advice"),
    ],
)
def test_chat_deterministically_refuses_unsupported_requests(
    monkeypatch, message, expected_refusal
):
    import groq

    class UnexpectedGroq:
        def __init__(self, **kwargs):
            raise AssertionError("Boundary requests must not depend on Groq.")

    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-key")
    monkeypatch.setattr(groq, "Groq", UnexpectedGroq)
    response = client.post(
        "/api/chat",
        json={
            "message": message,
            "profile": {
                "nationality": "Egyptian",
                "academic_status": "Current Student",
                "target_degree": "Summer Exchange",
                "field_of_study": "Physics",
                "gpa": 3.5,
                "gpa_scale": 4.0,
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert expected_refusal in data["assistant_message"]
    assert (
        "matching results below" in data["assistant_message"]
        or "Grounded matching results" in data["assistant_message"]
    )
    assert data["relevant_scholarships"]


def test_chat_without_groq_configuration_is_explicit(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    response = client.post("/api/chat", json={"message": "Find scholarships."})

    assert response.status_code == 200
    assert "Groq is unavailable or not configured" in response.json()["assistant_message"]


def test_chat_with_invalid_groq_configuration_uses_transparent_fallback(monkeypatch):
    import groq

    class FailedModels:
        def list(self):
            raise RuntimeError("Invalid Groq credentials")

    class FailedCompletions:
        def create(self, **kwargs):
            raise RuntimeError("Invalid Groq credentials")

    class FailedChat:
        def __init__(self):
            self.completions = FailedCompletions()

    class FailedGroq:
        def __init__(self, **kwargs):
            self.models = FailedModels()
            self.chat = FailedChat()

    monkeypatch.setenv("GROQ_API_KEY", "synthetic-invalid-key")
    monkeypatch.setattr(groq, "Groq", FailedGroq)
    response = client.post("/api/chat", json={"message": "Find scholarships."})

    assert response.status_code == 200
    assert "Groq is unavailable or not configured" in response.json()["assistant_message"]


def test_chat_endpoint_graceful_response():
    payload = {
        "message": "Find fully funded master's scholarships in Germany",
        "profile": {
            "nationality": "Egyptian",
            "academic_status": "Graduated",
            "target_degree": "Master's",
            "field_of_study": "Computer Science",
            "gpa": 3.6,
            "gpa_scale": 4.0,
            "has_english_test": True,
            "english_test_type": "IELTS",
            "english_test_score": 7.0,
            "preferred_countries": ["Germany"]
        },
        "history": []
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "assistant_message" in data
    assert len(data["assistant_message"]) > 0
    assert "relevant_scholarships" in data
    assert "sources" in data


def test_frontend_static_serving():
    response = client.get("/")
    assert response.status_code == 200
    assert "Scholarship Finder" in response.text
    assert "My Student Profile" in response.text

