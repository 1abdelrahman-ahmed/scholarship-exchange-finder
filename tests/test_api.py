import pytest
from fastapi.testclient import TestClient
from backend.main import app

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

