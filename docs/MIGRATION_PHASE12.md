# DegreeForge AI v0.12 — Phase 12 upgrade

This upgrade adds **teacher/cohort/room printing**, an **unassigned-first Assignment Register** with course-name/code search, and a **read-only scheduling specialist** inside the existing global AI Copilot. It does not add new Python or npm dependencies beyond Phase 11.

## Update your current Phase 11 project (recommended)

1. Close both development server windows. Copy the existing `degreeforge-ai` folder as a backup.
2. Extract `DegreeForge_AI_Phase12_Update_Patch.zip` and merge the enclosed `degreeforge-ai` contents into your existing project, allowing matching source files to be replaced.
3. Keep `.env`, `backend/.venv`, `frontend/node_modules`, the Chroma index, uploaded knowledge, `backend/data/*.sqlite3` and saved plan/schedule versions. **Do not delete personal databases.**
4. Run `verify_phase12_windows.bat` from the root, or run each step manually:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m app.scheduling.print_smoke
cd ..\frontend
npm run build
```

5. Start `run_windows.bat`; go to **Planning Studio → Teaching Schedule → Timetable**.

## What to check in the browser

- The Assignment Register initially displays **unassigned meetings only**. It shows a maximum of 16 results at once; **Show 16 more** reveals additional results.
- Find courses using the searchable **Subject (code or name)** field, then refine with **Cohort**, **Section**, and **Status**. Selecting a meeting also switches the visual grid to its cohort.
- Under **Print teaching timetable**, select **Group by** Teacher, Cohort or Room, then select one resource or **All**.
- **Print / Preview** opens a PDF viewer in a new tab; if a browser blocks popups it falls back to a downloaded PDF. Use the viewer's Print button. **PDF** downloads the file directly.
- Printed records use the **current working draft**, including unsaved edits. Every PDF prints a status: COMPLETE—VALIDATED, DRAFT—INCOMPLETE, or INVALID—RULE CONFLICTS. It does not claim the document is official university data.
- In Teaching Schedule click **Ask Copilot**. Agent mode receives a snapshot of the current assignments, produces a read-only audit and proposed valid alternatives, and displays a visible **Faculty timetable draft attached** indicator. The `x` button clears that snapshot before starting unrelated academic questions.
- Existing Knowledge/RAG, semester planning, memory, and MCP features remain available. No standalone agent chat page was added.

## Technical limitations

- PDF requires ReportLab, already listed in Phase 11 requirements; only text-based PDF printing is implemented, not sending a job to a physical printer directly. Printing uses the browser's PDF print dialog.
- The scheduling specialist does **not** automatically save, reserve rooms, or apply suggestions. Human review and manual action in the timetable editor remain required.
- These are **synthetic**, single-user demonstration records. There is no multi-user login or permission control.
- The design validates feasibility; it does not prove global optimality of the timetable.

## New/changed files

- `backend/app/scheduling/printing.py`: printable resource-group PDF generator.
- `backend/app/scheduling/api.py`: `POST /api/scheduling/print/pdf`.
- `backend/app/scheduling/print_smoke.py`: offline real PDF smoke test.
- `backend/app/agents/core.py`: scheduling route, inspected-draft context and read-only specialist.
- `frontend/src/pages/FacultySchedule.tsx`: scoped print controls, searchable unassigned queue, live draft context.
- `frontend/src/pages/Copilot.tsx`, `App.tsx`, `Studio.tsx`: global Copilot context wiring.
- `frontend/src/pages/Agents.tsx`: scheduling specialist inspector.
- `backend/tests/test_phase12.py`: PDF, filtering and agent safety regression checks.

## End-to-end verification requirements

The included automated suite checks backend behavior and PDF text content. A full Vite production build and responsive interaction in Chrome/Edge must be confirmed on your local Windows machine. No API key is needed for the PDF or deterministic scheduling smoke test; a configured LLM is optional for wording of scheduling answers.
