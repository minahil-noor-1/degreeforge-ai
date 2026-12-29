# Phase 10 Acceptance Checklist

## Backend

- [ ] `python -m pytest -q` passes all tests; SDK-dependent tests show any skips explicitly.
- [ ] `smoke_faculty_windows.bat` successfully runs the real FastAPI/SQLite engine.
- [ ] `GET /api/scheduling/catalog` shows 12 sections, 8 instructors, 6 rooms.
- [ ] `POST /api/scheduling/auto` returns a validated, complete 24-meeting schedule.
- [ ] `POST /api/scheduling/validate` rejects duplicate meetings, qualification violations, room capacity/type mismatches, and overlapping times.
- [ ] `PUT /api/scheduling/workspace` persists changes and rejects a stale revision with HTTP 409.
- [ ] `GET /api/scheduling/versions` lists snapshots; save/load/delete work without altering immutable snapshots.

## Frontend

- [ ] `npm run build` succeeds (not merely TSX syntax parsing).
- [ ] Exactly three **primary sidebar** destinations remain, with Teaching Schedule as a **Planning Studio tab**.
- [ ] Default grid shows only synthetic instructor/room allocations; no invented university names or claims of official data.
- [ ] Filtering by cohort, instructor and room updates the timetable cards.
- [ ] Clicking a meeting opens the correct editor; assigning/updating/removing reflects immediately in the grid.
- [ ] Invalid assignment displays a specific server-reported reason; valid suggestions repair that meeting.
- [ ] “Fill open slots” respects existing valid assignments; “Rebuild schedule” asks for confirmation.
- [ ] Save workspace persists after refresh; version snapshots remain unchanged until deleted.
- [ ] CSV cannot be exported when incomplete, invalid or unsaved.
- [ ] On a narrow screen, the weekly timetable scrolls horizontally rather than shrinking cells into illegibility.

## Regression

- [ ] Degree Plan Builder still supports drag/drop, prerequisites, edit validation, versions and exports.
- [ ] Global Copilot retains Groq/OpenRouter/Ollama routing; it does not falsely claim to modify the faculty schedule.
- [ ] MCP, LangGraph, Chroma and memory integration run as before; verify separately using existing smoke scripts.
- [ ] Top-right developer attribution still says **Minahil Noor**, with utility tools accessible from the workspace menu.

**Note:** This additional faculty scheduling capability is a demonstrable extension of the original academic advising assignment, not a replacement for its mandatory LLM, RAG, MCP and memory evidence.
