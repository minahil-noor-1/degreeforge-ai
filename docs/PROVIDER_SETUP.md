# LLM Provider Setup and Privacy

## Default: Groq Cloud

1. Create an account on https://console.groq.com/.
2. Navigate to https://console.groq.com/keys and create an API key.
3. Save the key in `degreeforge-ai/.env` as `GROQ_API_KEY=...`.
4. Keep `LLM_PROVIDER=groq` and `GROQ_MODEL=openai/gpt-oss-120b` unless Groq documentation advises an updated identifier. The earlier `llama-3.3-70b-versatile` model was retired for free accounts in August 2026.
5. Restart FastAPI, select Groq in Copilot, and send a message.

Cloud prompts are sent to Groq's servers. Use only synthetic or authorized student data, and review the provider's policies before any real student deployment. A free tier does not imply unlimited free use. Check https://console.groq.com/docs/rate-limits for current limitations.

## Optional: Ollama

1. Download from https://ollama.com/download.
2. In a terminal run `ollama pull qwen3:4b`.
3. Check with `ollama list`. The exact tag from `OLLAMA_MODEL` must appear.
4. Select Ollama in the UI. The Python backend calls `http://127.0.0.1:11434/v1/chat/completions` by default.

Ollama keeps inference local by default. You will need a model download separately on each new machine, or a deliberate transfer of model files. For easiest portability use Groq.

## Security design

- `.env` is ignored by Git.
- The frontend does not receive provider secrets.
- API errors are summarized without dumping upstream response bodies that might include sensitive details.
- Backend binds to loopback (`127.0.0.1`) in startup scripts.
- This is not a public production service and has no authentication, rate limiting, user isolation or database access controls yet.

## Optional: OpenRouter Cloud

1. Generate a key at https://openrouter.ai/keys.
2. Add `OPENROUTER_API_KEY=...` and `OPENROUTER_MODEL=openrouter/free` to the root `.env`.
3. Restart FastAPI, select **OpenRouter Free**, and send a test message.
4. Free model availability/behavior may change; daily limits apply.

Use Groq as the first provider, OpenRouter as a fallback, and Ollama when local offline operation is necessary.
