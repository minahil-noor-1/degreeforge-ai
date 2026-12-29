# DegreeForge AI v0.6 — Memory Architecture

## What actually persists

Phase 6 adds a **real SQLite file** at `backend/data/student_memory.sqlite3` (created when first used). It stores:

- **profiles** — explicit learner display name, preferred maximum term credit load, goal, and notes; durable across sessions and program restarts.
- **sessions** — independent conversation identifiers scoped to one profile.
- **messages** — completed user/assistant exchange pairs for a selected session; recent 12 turns loaded as short-term conversational history.

This is NOT Chroma's policy index. Academic course catalog/policy text belongs to the synthetic planning and RAG knowledge components; saved user preferences belong to SQLite and are not academic rules.

## Agent integration

1. In Memory Studio, user opts into a local profile, and a session is created; localStorage retains only those UUIDs for front-end convenience.
2. Copilot's Multi-agent workflow submits both IDs to `/api/agents/run`.
3. Backend verifies the session belongs to the profile, loads their saved profile and last 12 turns, and ignores user-supplied history for this memory-enabled request.
4. `Supervisor` uses the saved credit limit for scenario planning when the request did not explicitly specify a different limit. Precedence: explicit nondefault UI limit, explicit understood question limit, saved default, standard 18-credit default. A saved preference is not interpreted as a curriculum rule.
5. `Memory Analyst` handles recall such as **"What is my preferred credit limit?"** or **"What was my last question?"**. This is deterministic retrieval of stored records, **not LLM hallucination**.
6. After successful LangGraph execution, the original question and completed response are saved **in a single SQLite transaction**; a failed MCP/LLM/agent execution does not create a half-saved turn.
7. A *new session* has **no previous session messages**, but can still retrieve the durable profile preferences. Returning to an old session restores its own recorded exchange history.

## UI and privacy

Use **Memory Studio** to create/edit a profile, create/select/delete sessions, inspect saved turns, or delete profile and all linked sessions. Local profile/session IDs are stored only as browser pointers. SQLite is in `backend/data/` and excluded by `.gitignore`; never include it in source ZIPs. No authentication, row-level access security or encryption is provided: this is **strictly a local single-user assignment demonstration**, not safe to expose to the internet or store sensitive personal data. Browser localStorage is not a security mechanism.

Only **Multi-agent workflow** responses from Copilot persist automatically. General chat and direct grounded RAG chat are not persisted. Avoid using actual university/student records without authorization.

## Validation

- Run `smoke_memory_windows.bat` to verify **real LangGraph** routing + real SQLite persistence with a temporary database and no API key/MCP requirement.
- Run `smoke_agents_windows.bat` and `smoke_mcp_windows.bat` independently for existing Phase 4 and Phase 5 functionality.
- Run `backend/.venv/Scripts/python.exe -m pytest -q` from `backend` for the full regression suite.
- A fully verified system additionally requires a browser build and the actual Chroma smoke test on your machine.

**SQLite is local durable storage, not cloud synchronization.** Moving the source ZIP to another computer does not move any saved profiles unless you separately copy the SQLite file.
