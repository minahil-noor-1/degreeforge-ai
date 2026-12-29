# DegreeForge AI — Phase 8 upgrade guide

Phase 8 changes the **React navigation and interface**, not the academic, RAG, MCP, SQLite or LLM backend. It includes every Phase 7 file and retains the Phase 5.1 MCP compatibility fix.

## If you already have Phase 7 installed (Windows)

1. Stop the backend and frontend development servers.
2. Back up the project folder, particularly `.env`, `backend/data/`, `knowledge/uploads/`, and any local edits.
3. Extract `DegreeForge_AI_Phase8_Update_Patch.zip` to a temporary location. Merge its inner `degreeforge-ai` files into your current `degreeforge-ai` directory; overwrite matching **source** files.
4. **Do not delete or replace** `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/chroma_db`, `backend/data/student_memory.sqlite3`, or `knowledge/uploads/`.
5. No new npm or Python dependencies were introduced. If the old installation is healthy, you should not need `setup_windows.bat` again.
6. Start `run_windows.bat` and open `http://127.0.0.1:5173`.
7. Open the browser and do a hard refresh (`Ctrl+Shift+R`) once, if stale Vite output remains.
8. Complete the smoke checklist in `docs/QA_PHASE8.md`.

## Fresh installation

Extract the **full** Phase 8 ZIP and follow `README.md`: `setup_windows.bat`, configure the private `.env`, run `run_windows.bat`, initialize the RAG vector index if needed. Groq and OpenRouter are online options; Ollama is optional.

## Navigation migration

| Previous page | Where it is now |
|---|---|
| Overview | Overview |
| Degree Planner | Planning Studio → Semester planner |
| Course Map | Planning Studio → Course dependencies |
| AI Copilot | Global **Ask AI** in header or `Ctrl+K` (persistent drawer) |
| Agent Network | Top-right workspace menu → Agent Inspector |
| Knowledge Vault | Top-right workspace menu → Knowledge Sources |
| Memory Studio | Top-right workspace menu → Profiles & Memory |
| Verification Lab | Top-right workspace menu → Developer Verification |
| Settings | Top-right workspace menu → Model Settings |
| New Insights & Reports | Sidebar → Insights & Reports |

The workspace icon is **not** login; it is an access menu for local tools. The application remains a single-user, unauthenticated demonstration. The sole developer credit in the product shell is `Developed by Minahil Noor` in the top navbar. No previous student's name is presented as an account identity.

## Data preservation and limitations

- Saved profiles and sessions remain in the existing SQLite database. Changing the frontend does not migrate or erase them.
- The Chroma policy index remains in its existing directory.
- The source explorer still exposes full cited passages; AI answer generation is centralized in the global Copilot.
- The new Insights page exports a CSV of the **currently validated baseline plan**. It does not invent historical metrics or claim global optimization. Formal PDF/print and faculty scheduling are future work.
- The six underlying specialist nodes and MCP audit are unchanged and remain accessible in Agent Inspector / Developer Verification.
- Successful backend unit tests do not replace the live MCP, LangGraph, Chroma and LLM checks on your local installation.
