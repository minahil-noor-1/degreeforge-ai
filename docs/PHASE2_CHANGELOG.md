# Phase 1.1 → Phase 2: Change Log

## Preserved

- React/Vite/TypeScript application navigation, visual system, Overview, Knowledge Vault, Agent Network, Copilot and Settings.
- FastAPI application, provider configuration and server-side `.env` handling.
- Groq's configured `openai/gpt-oss-120b` model, OpenRouter `openrouter/free`, optional Ollama local model.
- Provider error mapping and original mocked provider regression tests.

## Added

- `backend/data/academic_demo.json` — fully synthetic course inventory and policy fixture (50 courses, 128 total credits).
- `backend/app/academic/catalog.py` — data validation, prerequisite DAG integrity, offerings and meeting-clash primitives.
- `backend/app/academic/engine.py` — deterministic planning, validated allocations, eligibility, human-readable unscheduled reasons and scenario change comparison.
- `backend/app/academic/api.py` — typed `/api/planning/*` endpoints and an independent validation route.
- New interactive `frontend/src/pages/Planner.tsx` connected to the Python planner.
- Planning-specific frontend type contracts, typed fetch calls and CSS workbench UI.
- `run_tests_windows.bat`, `run_tests_unix.sh`, new model and presentation documentation.
- Comprehensive backend unit and API tests; **37 passing** checks in the authoring environment.

## Changed

- `/api/demo/dashboard` derives from the same rule-validated baseline; no hardcoded 92/134 credit discrepancy.
- Overview's offline fallback agrees numerically with the new synthetic curriculum and is explicitly labelled when not API-confirmed.
- App version, footer and architecture descriptions reflect Phase 2, not planned Phase 1 functionality.
- Copilot system prompt states that **the planning engine exists but Copilot cannot invoke it**.

## Deferred intentionally

- RAG vector indexing and real documents — Phase 3.
- Supervisor + specialist LLM tool selection — Phase 4.
- Actual MCP client and server tool calls — Phase 5.
- Persistent user memory across separate sessions — Phase 6.
- Certified optimal planning, real university rules, human approval, identity and authentication — not claimed in Phase 2.
