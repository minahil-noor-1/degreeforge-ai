# Phase 4 demonstration guide

## Preparation

1. Merge the complete ZIP on top of Phase 3 while keeping `.env`, `.venv`, `node_modules`, and any generated Chroma index.
2. Run `setup_windows.bat` again. It installs **LangGraph, react-markdown and remark-gfm** as Phase 4 additions.
3. Run `smoke_agents_windows.bat`. Four real LangGraph executions should print `[PASS]`; none consume LLM tokens or need a RAG index.
4. Run `index_knowledge_windows.bat` if you have not built the knowledge index before.
5. Configure one cloud API key in `.env` if you want to demonstrate actual model-based routing (optional for deterministic tool runs).
6. Run `run_windows.bat` and open **Agent Network**.

## Presentation sequence

1. **Agent Network / smoke test:** Show the functioning graph status. Select *Create degree plan*. Route `planning`, uncheck LLM and retrieval, Execute. Read the **Degree Planner -> Risk Analyst** execution trace and the validated `plan` output.
2. **Replanning:** Select *Replan for 12 credits*, select the option to exclude CS201 from first-term offerings, route `replanning`, Execute. Show the baseline vs revised term differences and actual validation.
3. **Knowledge:** Index the Knowledge Vault, select *Explain CS302 policy*, route `knowledge`, enable RAG. Read `[S1]` citations and click source documents in Knowledge Vault. Explain that similarity is not calibrated probability.
4. **Live LLM Supervisor:** With a configured Groq key select route `Auto (Supervisor)`, check LLM, ask a policy or scheduling question. Inspect a real `Supervisor / LLM route` event and `Supervisor / LLM synthesis` event; if API quota/error occurs, show the honest fallback rather than claiming a model decision happened.
5. **Copilot modes:** Toggle Multi-agent workflow vs Grounded RAG chat vs General chat and show that they are distinct operations. Show formatted `**bold**`, headings, code, bullet lists, and citations (previously plain text).
6. **Honesty:** Explain clearly that the five specialist roles are graph nodes invoking actual Python tools. A single Supervisor LLM selects approved workflows. A real MCP protocol server and persistent user memory remain for Phases 5/6.

## API verification

Swagger UI: `http://127.0.0.1:8000/docs` — `GET /api/agents/status`, `POST /api/agents/run`.

Backend tests: `cd backend` then `.\.venv\Scripts\python.exe -m pytest -q`.

Frontend build: `cd frontend` then `npm run build`.

If any test or build fails, collect the **first error and file/line**; avoid patching unrelated packages blindly.
