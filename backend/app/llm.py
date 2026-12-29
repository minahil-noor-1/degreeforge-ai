import httpx
from fastapi import HTTPException

from .config import Settings
from .public_demo import PUBLIC_DEMO
from .schemas import ChatRequest, ChatResponse


SYSTEM_PROMPT = """You are the DegreeForge AI Copilot for the DegreeForge academic planning application.
Be precise, concise, and helpful. You can discuss study planning in general terms.
The app now has a separate deterministic prerequisite checker and semester
planning engine backed by a clearly labeled synthetic curriculum, but you do
NOT have access to those tools, their current output, or the student's actual
record in this chat. Never imply that you invoked the planning engine. You do not have MCP tools, RAG, or persistent memory in this GENERAL CHAT endpoint. The separate LangGraph agent workflow can use local SQLite memories if a profile and session are selected. A separate agent workflow can use the planning engine and RAG. For university-specific
requirements, state that official policies must be verified. Do not invent
courses, grades, citations, or graduation eligibility. If asked about project
capabilities, explain the boundary between the functional planning page, this general chat, and
existing agentic features in other application modes. Any dashboard records shown in the app are synthetic demo
data, not the student's data."""


def _public_error(provider: str, model: str, status: int) -> HTTPException:
    """Keep API error details useful without reflecting provider response bodies/secrets."""
    prefix = f"{provider.title()} API error {status} (model: {model})."
    if status == 404:
        hint = "Model is not available for this key, or endpoint was not found. Check the model ID and current model catalog."
    elif status in (401, 403):
        hint = "Authentication or permissions failed. Check the provider API key and account access."
    elif status == 429:
        hint = "Rate limit reached. Wait for the provider's quota to reset or change provider."
    elif status == 402:
        hint = "Provider requires billing/credits for the selected model. Choose a free model."
    elif status == 400:
        hint = "The provider rejected a request parameter or model. Check model compatibility."
    elif 500 <= status <= 599:
        hint = "Provider service unavailable. Try again or switch providers."
    else:
        hint = "Check the provider configuration and API availability."
    client_status = 429 if status == 429 else 401 if status in (401, 403) else 502
    return HTTPException(status_code=client_status, detail=f"{prefix} {hint}")


async def create_chat_reply(request: ChatRequest, settings: Settings, system_prompt: str | None = None) -> ChatResponse:
    if PUBLIC_DEMO:
        raise HTTPException(403, "Cloud/local LLM calls are disabled in the public demo. Use the agent workflow or cited evidence mode; the downloadable local app supports LLM keys.")
    provider = request.provider or settings.llm_provider
    if provider == "groq":
        if not settings.groq_api_key.strip():
            raise HTTPException(503, "Groq is not configured. Add GROQ_API_KEY to the root .env file and restart the backend.")
        model = settings.groq_model
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.groq_api_key}"}
        timeout = 60.0
    elif provider == "openrouter":
        if not settings.openrouter_api_key.strip():
            raise HTTPException(503, "OpenRouter is not configured. Add OPENROUTER_API_KEY to the root .env file and restart the backend.")
        model = settings.openrouter_model
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.openrouter_api_key}", "X-Title": "DegreeForge AI"}
        timeout = 75.0
    elif provider == "ollama":
        model = settings.ollama_model
        url = settings.ollama_base_url.rstrip("/") + "/chat/completions"
        headers = {}
        timeout = 90.0
    else:
        # Normally prevented by request schema validation.
        raise HTTPException(422, "Unsupported LLM provider")

    messages = [{"role": "system", "content": system_prompt or SYSTEM_PROMPT}]
    messages.extend(turn.model_dump() for turn in request.history[-12:])
    messages.append({"role": "user", "content": request.message.strip()})

    payload = {
        "model": model,
        "messages": messages,
        "max_completion_tokens": 1200,
        "temperature": 0.3,
        "stream": False,
    }
    # GPT-OSS can spend its output budget on reasoning. Keep the budget useful
    # and ask Groq not to return chain-of-thought text in the response.
    if provider == "groq" and model in {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}:
        payload.update({"reasoning_effort": "low", "include_reasoning": False})
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()
    except httpx.HTTPStatusError as exc:
        raise _public_error(provider, model, exc.response.status_code) from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(504, f"{provider.title()} timed out. Retry, or switch models/providers.") from exc
    except (httpx.RequestError, ValueError) as exc:
        raise HTTPException(502, f"Could not reach {provider} or decode its response. Check the connection and model configuration.") from exc

    try:
        reply = (result["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise HTTPException(502, f"{provider.title()} returned an unexpected response format.") from exc
    if not reply:
        raise HTTPException(502, f"{provider.title()} returned no answer text. Try again, or switch the model.")
    # OpenRouter may route 'openrouter/free' to a different specific model each time.
    actual_model = str(result.get("model") or model)
    return ChatResponse(reply=reply, provider=provider, model=actual_model)
