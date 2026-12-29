# DegreeForge AI v0.9 — Phase 9 Upgrade

## Two reported failures and their fixes

1. `TS6133: 'ArrowRight' is declared but its value is never read` originated in `frontend/src/pages/Evaluation.tsx`. The unused import has been removed (strict TypeScript checks remain on).
2. `async def functions are not natively supported` and six `Unknown pytest.mark.asyncio` warnings happened because `pytest-asyncio` was absent from the virtual environment. `backend/requirements.txt` now installs `pytest-asyncio>=1.3,<2.0`. Tests still use their existing `@pytest.mark.asyncio` markers. This is an environment dependency error, not a defect in the evaluation assertions.

## Upgrade an existing Phase 8 workspace

1. Stop Vite and FastAPI, then back up the entire `degreeforge-ai` folder.
2. Extract the **Phase 9 update patch** and merge the inner `degreeforge-ai` contents into your existing folder; replace matching source files. Do **not** delete your existing files or copy an extracted `.env` over your actual `.env`.
3. Keep `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/student_memory.sqlite3`, Chroma storage and user-uploaded documents.
4. The new independent plan-version database (`backend/data/plan_versions.sqlite3`) is created automatically when you save your first plan. It is ignored by Git and excluded from ZIPs.
5. Install the missing test dependency using the existing Python environment:

   ```powershell
   cd 'D:\- Projects\degreeforge-ai'
   .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```

   If all backend requirements are already present, the targeted quicker command is:

   ```powershell
   .\backend\.venv\Scripts\python.exe -m pip install 'pytest-asyncio>=1.3,<2.0'
   ```

6. Build frontend and test backend:

   ```powershell
   cd frontend
   npm run build
   cd ..\backend
   .\.venv\Scripts\python.exe -m pytest -q
   ```

7. From project root, run `run_windows.bat` and open `http://127.0.0.1:5173`.

## New planning workflow

- Go to **Planning Studio → Plan builder**.
- Drag a course to another semester, or use each card's **Move to…** dropdown. Course assignment is deliberately possible even when it creates invalid plans, because the purpose is to show actual constraint errors.
- After each edit, a request to `/api/planning/editor/validate` checks prerequisites in **earlier** terms, course offerings, semester credit capacity, course uniqueness, timetable conflicts and first-term exclusions.
- The **Auto-plan** button calls the existing deterministic bounded-beam planner. It replaces current draft allocations; use **Undo** to restore them.
- Enter a version name and click **Save snapshot**. A plan can be saved as a *working draft* even if invalid; it is explicitly labeled `Invalid draft` or `Valid partial draft`.
- Use **Compare** to compare the current draft to the original baseline or a saved plan. Load restores an editable **copy**, not an automatic modification of the stored snapshot.
- CSV export is deliberately disabled unless the current plan is **both valid and complete**.

## Additional technical notes

- Saved plan versions live in a local, **unauthenticated single-user** SQLite store, distinct from memory profiles and RAG. Do not expose this service publicly or put real student data into it.
- Saved versions are **immutable snapshots**. Changes to the current editor do not change old saved versions.
- The existing semester solver is heuristic and validates feasibility. Neither generated nor manually edited plans prove the globally earliest completion date.
- Teacher assignment / faculty timetable management is not part of Phase 9; it is planned for Phase 10.
- Previous application source, MCP Phase 5.1 fix, RAG and LLM provider options remain in the complete ZIP.
