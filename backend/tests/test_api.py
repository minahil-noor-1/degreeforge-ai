from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app


def no_key_settings():
    return Settings(groq_api_key="", llm_provider="groq")


def setup_module():
    app.dependency_overrides[get_settings] = no_key_settings


def teardown_module():
    app.dependency_overrides.clear()


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_synthetic_dashboard_is_explicit():
    response = client.get("/api/demo/dashboard")
    assert response.status_code == 200
    assert response.json()["demo"] is True
    student = response.json()["student"]
    assert student["credits_required"] - student["credits_earned"] == 48


def test_knowledge_is_not_misrepresented_as_indexed():
    response = client.get("/api/demo/documents")
    assert response.status_code == 200
    assert response.json()["indexed"] is False
    assert len(response.json()["documents"]) == 6


def test_chat_rejects_empty_message():
    response = client.post("/api/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_rejects_unsupported_provider():
    response = client.post("/api/chat", json={"message": "hi", "provider": "fictional"})
    assert response.status_code == 422


def test_provider_status_does_not_leak_api_key():
    response = client.get("/api/providers")
    assert response.status_code == 200
    data = response.json()
    assert len(data["providers"]) == 3
    assert "groq_api_key" not in str(data)
    assert "openrouter_api_key" not in str(data)
    assert "api-key-required" in str(data)
