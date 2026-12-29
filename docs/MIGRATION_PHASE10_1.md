# DegreeForge AI — Phase 10.1: Expanded Faculty Scheduling

This is a **refinement to Phase 10**, not Phase 11. The student planning engine, Copilot, RAG, MCP, and memory remain unchanged.

## Installing over Phase 10

1. Stop the FastAPI and Vite servers. Make a copy of the current project folder.
2. Extract `DegreeForge_AI_Phase10_1_Update_Patch.zip` and merge its `degreeforge-ai` contents into the installed `degreeforge-ai`, replacing source files only.
3. **Keep** your root `.env`, `backend/.venv`, `frontend/node_modules`, all existing SQLite files, Chroma index, and user-uploaded documents. No new dependencies are required.
4. Run `verify_phase10_1_windows.bat` or the commands below from the project root:

   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe -m app.scheduling.smoke
   cd ..\frontend
   npm run build
   ```

5. Start `run_windows.bat`, then go to **Planning Studio → Teaching Schedule**.
6. Choose **Faculty Preferences** to edit a teacher's teaching days, hours, favored qualified subjects, blocked availability, and maximum weekly load. Save.
7. Return to **Timetable**, choose **Rebuild Schedule** to apply preferences to all meetings, or **Fill open slots** to preserve existing valid assignments.
8. Save the workspace and, optionally, an immutable snapshot. Export CSV only after a complete validated schedule is saved.

## What changes in the existing local database?

Nothing is deleted. A new `faculty_preferences` SQLite table is created automatically inside the **existing** `backend/data/faculty_schedule.sqlite3` database. Previously saved timetable assignments, instructor IDs, snapshots, memory and vector index remain.

The synthetic catalog grows from 12 to **48 sections**, from 8 to **18 instructors**, and from 6 to **12 rooms**. It now needs **96 weekly one-hour meetings** instead of 24. An old saved schedule will normally appear **incomplete** until the 72 newly added meeting slots are assigned. This is expected, not data loss. Previously saved snapshots are never modified; their validation status may change under revised hard restrictions.

The eight original instructor IDs, twelve original section IDs and their existing courses/qualifications remain recognizable where possible. Existing meeting records are not silently reassigned.

## Hard vs soft rules

| Setting | Nature | Effect |
|---|---|---|
| Qualified courses | Hard | Cannot assign an unqualified teacher; preference does not grant qualification |
| Blocked availability | Hard | Assignments during blocked times are invalid |
| Maximum teaching hours/week | Hard | Assignments exceeding the maximum are invalid |
| Teacher, room and cohort collisions | Hard | Overlaps are rejected |
| Room type, capacity, unavailable times | Hard | Allocations must fit |
| Preferred days, hours and subjects | Soft | Scheduler ranks matching feasible placements higher; mismatches remain valid and are reported |

`1 weekly meeting = 1 teaching contact hour` in the synthetic dataset. This is **not** the same as a course's university credit hours. The schedule optimizer finds a feasible result; it does not guarantee globally optimal preference satisfaction or fair workload.

A saved preferences revision prevents silent overwrite from another browser tab (HTTP 409). Refresh to inspect the latest settings if this occurs.

## Known limits

- The timetable uses a synthetic dataset, not verified UCP staff or policy information.
- Teacher qualifications are demo-defined and are not themselves editable; preferred subjects may only be selected from qualified courses.
- This is a local single-user prototype, not a production multi-user faculty scheduling service.
- The complete frontend build must be verified on your Windows installation (`npm run build`).
