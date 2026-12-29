# Phase 7 Upgrade — From DegreeForge v0.6 to v0.7

## Required steps (existing Windows installation)

1. Stop the running FastAPI and Vite terminals (Ctrl+C).
2. Back up the current `degreeforge-ai` directory.
3. Extract the Phase 7 complete ZIP, merge the **contents** of its `degreeforge-ai` folder into the current project, and overwrite matching source files. Do **not** delete the current directory first.
4. Preserve your existing root `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/chroma_db`, `backend/data/student_memory.sqlite3`, and any documents in `knowledge/uploads`.
5. Phase 7 adds **no new external Python or npm packages**. If Phase 6 is already installed successfully, you do not need a fresh dependency installation. If dependencies are missing, rerun `setup_windows.bat`.
6. Start `run_windows.bat` and open <http://127.0.0.1:5173>.
7. Open **Course Map**, focus `CS201`, select downstream `CS302` and `SE401`, and verify links from the real catalog.
8. Open **Verification Lab**, select LangGraph, Chroma and MCP if previously installed and indexed, leave live LLM unchecked for the first run, and select **Run selected checks**. Do not treat skipped or failing checks as passes.
9. If the knowledge index is absent, run `index_knowledge_windows.bat` first; this may download the local embedding model once.
10. Run `smoke_mcp_windows.bat`, `smoke_agents_windows.bat` and `smoke_memory_windows.bat` separately if any corresponding integration fails.
11. Run backend tests and frontend production build:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm run build
```

12. Capture real verification evidence and export the Verification Lab report (JSON or Markdown). If you want the command-line report instead:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.evaluation.cli --agents --rag --mcp --output ..\verification_results\DegreeForge_Verification.json
```

**Optional LLM check:** add `--llm --provider groq` to the above command. This makes live provider requests, consumes free-tier quota, and also verifies that the LLM genuinely routed a Supervisor workflow. You need a valid Groq API key in `.env`.

### New endpoints

- `GET /api/planning/dependencies`: graph nodes, edges and downstream impact metrics.
- `GET /api/evaluation/components`: installed-package and curriculum/corpus diagnostics. **Not** runtime proof.
- `POST /api/evaluation/run`: five always-on local checks + seven optional/integration checks with unambiguous pass/fail/skipped status.

### Known limitations

- The academic dataset, degree rules and student are explicitly fictional; do not claim this is official UCP policy.
- The planner is bounded/heuristic and validated for feasibility, **not** certified globally optimal.
- The local memory API is not authenticated and is unsuitable for multi-user public deployment.
- The assessment run does not build a Chroma index automatically. Ingest first.
- The authoring environment did not provide the real MCP/LangGraph/Chroma SDKs for live integration tests or frontend npm modules for a full browser build. These must be verified on the Windows installation.
- The project is intended for local VS Code demonstration; public hosting requires authentication, authorization, security hardening and a separate deployment plan.
