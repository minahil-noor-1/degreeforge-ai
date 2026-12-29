# Phase 1.1: Provider Troubleshooting

## Groq 404: root cause and fix

Groq decommissioned `llama-3.3-70b-versatile` for free/developer tiers on August 16, 2026.
If your **existing** `.env` still has the old value, edit it directly:

```dotenv
GROQ_MODEL=openai/gpt-oss-120b
```

`.env.example` is only a template. Running setup again **will not overwrite** an existing `.env`.
Restart the backend to clear cached settings. The UI's green Backend Connected indicator
only tests FastAPI; it does NOT mean Groq credentials or model are validated.

The exact model IDs for a Groq API key can be checked from the **PowerShell** terminal
after activating the backend venv and with the API key loaded:

```powershell
cd backend
.\.venv\Scripts\python.exe -c "from app.config import Settings; import httpx; s=Settings(); r=httpx.get('https://api.groq.com/openai/v1/models',headers={'Authorization':'Bearer '+s.groq_api_key},timeout=15); print('HTTP', r.status_code); print([x['id'] for x in r.json().get('data',[])]) if r.is_success else print(r.text[:400])"
```

Do not paste your API key or the contents of `.env` into chats or screenshots.

## Optional OpenRouter

1. Create a key at https://openrouter.ai/keys .
2. Add `OPENROUTER_API_KEY=...` to `.env`.
3. Leave `OPENROUTER_MODEL=openrouter/free` (a free router). It chooses models dynamically.
4. Restart backend. Select OpenRouter Free from Copilot's model selector.

The `:free` variants and `openrouter/free` are subject to strict caps and variable
availability; zero-priced API access is not unlimited. For repeatable tool calling,
prefer pinning an explicitly validated, tool-capable model in later phases.

## HTTP error interpretations

- 400: incompatible request parameter or invalid model payload.
- 401/403: key or permission problem.
- 404: missing/retired model or incorrect route.
- 429: rate limit; not a key-format issue.
- 500+: provider outage.

Errors include the provider, HTTP status, and model name, but do not expose provider
response bodies or secrets. Automated tests mock external HTTP; they cannot verify
that your particular online key is authorized.
