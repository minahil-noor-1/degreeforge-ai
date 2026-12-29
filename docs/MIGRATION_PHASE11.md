# DegreeForge AI v0.11 — Phase 11 upgrade and acceptance testing

## What this release changes

Phase 11 replaces the former academic-only Insights screen with a source-backed
reporting workspace, retaining the **three-destination sidebar** and global Copilot.
It adds live faculty workload analytics, teaching preferences, classroom utilization,
hard-conflict reporting, saved-source selectors, CSV downloads, and printable PDF reports.

The existing student planner, faculty scheduling and preferences, LangGraph,
RAG/Chroma, MCP, SQLite memory, and Groq/OpenRouter/Ollama integrations are unchanged.

## Update a Phase 10.1 installation (recommended)

1. Stop both development servers.
2. Back up your existing entire `degreeforge-ai` directory.
3. Extract `DegreeForge_AI_Phase11_Update_Patch.zip` and **merge its `degreeforge-ai` directory** with your existing project, replacing matching source files.
4. Do **not** delete `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/*.sqlite3`, generated Chroma stores or uploaded documents.
5. New backend dependency: from your project root run:

   ```powershell
   .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```

   ReportLab is the only new application dependency; the frontend has **no new npm packages**.
6. Run `verify_phase11_windows.bat`. It executes the regression tests, a live
   local reporting smoke test (using temporary SQLite storage), and the frontend build.
7. Run `run_windows.bat`, then open <http://127.0.0.1:5173>.
8. Navigate to **Insights & Reports**. Choose **Academic Progress**, **Faculty & Preferences**, or **Rooms & Conflicts**.
9. Generate and save a complete timetable from **Planning Studio → Teaching schedule**. Return to Insights and click **Refresh**. The KPI should move from 5/96 (starter dataset) to 96/96 (saved schedule) when your saved dataset is complete.
10. Export PDF and CSV; verify source name and draft/validated status in the download.

## Expected default behavior

The initial synthetic faculty workspace is intentionally **incomplete** (5 of 96
meetings). The default reporting screen must NOT show it as a validated complete
schedule. Use the existing deterministic scheduler to fill the remaining 91 meetings
before considering it complete. The baseline academic student plan may already be complete.

Saved timetable versions and academic-plan versions may be selected at the top of the
report screen. They are recalculated under the **current** instructor preferences and
academic rules, so historical snapshot validity is not assumed.

## The important metrics and definitions

- **Teaching contact hours:** one hour per scheduled weekly meeting.
- **Instructor workload:** assigned contact hours / current maximum allowed hours.
- **Hard violations:** actual rule violations detected by scheduling validation, not
  the number of soft preference misses.
- **Room utilization:** unique occupied room/day/slot cells divided by available
  room/day/slot cells, excluding the rooms' unavailable times. A duplicate overlap
  counts as ONE occupied room-slot; it also appears as a separate conflict.
- **Preference match:** among meetings taught by instructors with configured
  preferred subjects, days, or hours, the proportion matching ALL configured dimensions.
  Teachers without preferences are excluded; those with no lessons have `N/A`.
- **Misses by dimension:** subject, day and hour misses overlap; their sum may exceed
  the count of non-matching meetings.

## Acceptance checklist

- Academic, Faculty and Facilities tabs show metrics from the backend, not placeholders.
- Selecting a named saved timetable changes the report source and, if the data differ, the metrics.
- Faculty workload table is sortable; scores show `Not configured` where appropriate.
- The weekly room heatmap exposes exact `occupied / available` values through title and accessible labels.
- Conflicts are shown whenever validation reports hard-rule violations.
- PDF contains selected sources, integrity status, academic progression, full faculty loads,
  room utilization, and conflict summary.
- CSV is generated from the same chosen source, has source/status columns and protects against formula injection.
- No external LLM or paid API is required to create reports.
- No private `.env`, access key or personal SQLite file is included in the downloaded code archives.

## Local testing commands

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m app.reporting.smoke
cd ..\frontend
npm run build
```

If the Vite frontend fails, send the complete TypeScript build output. Backend
unit tests cannot prove the browser frontend builds successfully.
