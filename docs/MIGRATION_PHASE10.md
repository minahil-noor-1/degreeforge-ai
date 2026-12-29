# Phase 10 — Upgrade Guide

## Scope

Adds a **Teaching Schedule** tab inside the existing three-destination application. It extends, rather than replaces, degree planning. Academic planning, RAG, LangGraph, the MCP tool server, Groq/OpenRouter/Ollama, and local memory remain unchanged. Faculty scheduling is a **new, separate deterministic engine** and is not yet a LangGraph specialist tool (that integration is deferred until Phase 12).

### New functions

- Twelve **fictional** sections using course codes/titles from the same 50-course curriculum, eight fictional instructors, six rooms, five weekdays, and six one-hour timeslots.
- Validation of instructor qualifications and unavailability, maximum weekly meetings, section instructor consistency, classroom type/capacity/availability, and **teacher, room and cohort clashes**.
- Assign and modify meetings through the timetable editor. The server returns reasons when an allocation is invalid.
- Automatic **feasible** scheduling (not globally optimal), either retaining all valid existing meetings or rebuilding from scratch.
- Local, revision-guarded SQLite workspace saving; immutable named snapshots; export only when saved and fully validated.
- Clear summary metrics, instructor workload bars, unassigned section counts, and clickable conflict details.
- Fixes the earlier `DragEvent<HTMLDivElement>` vs `<section>` TS2345 build error by using `DragEvent<HTMLElement>`; explicitly configures `pytest-asyncio` fixture loop scope.

## Upgrade from Phase 9

1. **Stop** FastAPI and Vite. Make a complete backup of `degreeforge-ai`.
2. Extract `DegreeForge_AI_Phase10_Update_Patch.zip`; merge its inner `degreeforge-ai` folder with your current project, replacing matching source files.
3. **Preserve** your private `.env`, `backend/.venv`, `frontend/node_modules`, all `backend/data/*.sqlite3` files, your Chroma index, and uploaded knowledge files.
4. No additional npm or Python dependencies are required. `pytest-asyncio` is retained from Phase 9. If it was not installed, run `backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt` from the project root.
5. Run `smoke_faculty_windows.bat` (no API key, LangGraph, Chroma or MCP connection needed).
6. Run `verify_phase10_windows.bat` to execute the Python suite, real faculty smoke test, and **your local** production frontend build.
7. Start `run_windows.bat`. Open **Planning Studio → Teaching schedule** and select **Fill open slots**. Check the results; save the workspace; export CSV only once complete and saved.

## Demonstration

1. Initial screen: 5 valid meetings and 19 unassigned meetings.
2. Click **Fill open slots** and verify that 24 of 24 meetings are scheduled with zero conflicts.
3. Click **Save workspace**. Use **Export CSV**; observe all instructors, rooms and session times.
4. Click a populated timetable meeting, set its room and time to an already occupied room/time; click **Update meeting**. The conflict inspector should report a clash.
5. Click **Find valid alternatives** and choose a suggested assignment to fix the selected meeting.
6. Save a named **snapshot**, edit a course meeting, and load the snapshot again. A snapshot is a working-copy restore, not a publication to university systems.
7. Demonstrate stale-save protection with two browser tabs: save in Tab A, then attempt to save an older revision from Tab B. The API returns HTTP 409 rather than silently replacing Tab A's work.

## Troubleshooting

- `npm run build` complains about TS2345 at `PlanBuilder.tsx`: the old file was not replaced; `receiveDrop` must use `DragEvent<HTMLElement>`.
- The pytest fixture-loop warning persists: confirm `backend/pytest.ini` exists and has `asyncio_default_fixture_loop_scope = function`.
- An auto-schedule returns HTTP 422: manually preserved meetings have conflicts. Fix the conflict or choose **Rebuild schedule**.
- A saved workspace returns HTTP 409: another tab/window saved a newer revision; reload to avoid overwriting it.
- Full frontend production build **must** be verified locally. Do not confuse TSX syntax parsing with the actual Vite build.

## Data and security

All faculty assignments are fictitious. Local SQLite storage is unencrypted and not suitable for real student/employee information, production hosting, or multi-user university deployment. The teaching schedule is one-hour fixed slots, not a comprehensive ERP timetable or a proven optimal constraint solver.
