import asyncio

import pytest
from fastapi import HTTPException

from app.config import Settings
from app.llm import create_chat_reply
from app.schemas import ChatRequest


def test_missing_cloud_key_is_reported_without_network_call():
    settings = Settings(groq_api_key="", llm_provider="groq")
    with pytest.raises(HTTPException) as err:
        asyncio.run(create_chat_reply(ChatRequest(message="Hello"), settings))
    assert err.value.status_code == 503
    assert "GROQ_API_KEY" in str(err.value.detail)


def test_cloud_chat_uses_actual_groq_http_endpoint_with_mocked_network(monkeypatch):
    import httpx

    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"choices": [{"message": {"content": "A real response shape"}}]})

    original_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original_client(transport=httpx.MockTransport(handler), **kwargs))
    response = asyncio.run(create_chat_reply(
        ChatRequest(message="Hi", provider="groq"),
        Settings(groq_api_key="test-only-secret", groq_model="llama-3.3-70b-versatile"),
    ))
    assert response.reply == "A real response shape"
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["auth"] == "Bearer test-only-secret"


def test_local_chat_uses_ollama_openai_compatible_endpoint(monkeypatch):
    import httpx

    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"choices": [{"message": {"content": "Local reply"}}]})

    original_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original_client(transport=httpx.MockTransport(handler), **kwargs))
    response = asyncio.run(create_chat_reply(
        ChatRequest(message="Hi", provider="ollama"),
        Settings(ollama_model="qwen3:4b", ollama_base_url="http://127.0.0.1:11434/v1"),
    ))
    assert response.reply == "Local reply"
    assert seen["url"] == "http://127.0.0.1:11434/v1/chat/completions"


def test_default_groq_model_is_not_retired():
    assert Settings(_env_file=None).groq_model == "openai/gpt-oss-120b"


def test_groq_404_reports_model_and_status_without_leaking_secret(monkeypatch):
    import httpx
    def handler(request):
        return httpx.Response(404, json={"error":{"message":"model_not_found"}})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    with pytest.raises(HTTPException) as err:
        asyncio.run(create_chat_reply(
            ChatRequest(message="test", provider="groq"),
            Settings(groq_api_key="secret-for-tests", groq_model="outdated-model"),
        ))
    assert err.value.status_code == 502
    assert "404" in str(err.value.detail)
    assert "outdated-model" in str(err.value.detail)
    assert "secret-for-tests" not in str(err.value.detail)


def test_openrouter_free_uses_correct_endpoint_with_mocked_network(monkeypatch):
    import httpx
    seen = {}
    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["model"] = __import__("json").loads(request.content)["model"]
        return httpx.Response(200, json={"model": "example/free-model", "choices": [{"message": {"content": "OpenRouter reply"}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    response = asyncio.run(create_chat_reply(
        ChatRequest(message="test", provider="openrouter"),
        Settings(openrouter_api_key="testing-key", openrouter_model="openrouter/free"),
    ))
    assert response.reply == "OpenRouter reply"
    assert response.model == "example/free-model"
    assert seen == {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "auth": "Bearer testing-key",
        "model": "openrouter/free",
    }


def test_missing_openrouter_key_is_reported_without_network_call():
    with pytest.raises(HTTPException) as err:
        asyncio.run(create_chat_reply(
            ChatRequest(message="test", provider="openrouter"),
            Settings(openrouter_api_key=""),
        ))
    assert err.value.status_code == 503
    assert "OPENROUTER_API_KEY" in str(err.value.detail)


def test_gpt_oss_request_uses_low_reasoning_and_more_output_tokens(monkeypatch):
    import httpx, json
    seen = {}
    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Prerequisite means an earlier required course."}}]})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    response = asyncio.run(create_chat_reply(
        ChatRequest(message="What is a prerequisite?", provider="groq"),
        Settings(groq_api_key="test-key", groq_model="openai/gpt-oss-120b"),
    ))
    assert "Prerequisite" in response.reply
    assert seen["reasoning_effort"] == "low"
    assert seen["include_reasoning"] is False
    assert seen["max_completion_tokens"] == 1200
