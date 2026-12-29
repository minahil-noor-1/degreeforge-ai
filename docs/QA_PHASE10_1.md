# Phase 10.1 Acceptance Tests

## Backend and data
- [ ] Run `pytest -q`, then `python -m app.scheduling.smoke`.
- [ ] The faculty catalog reports 48 sections, 24 distinct course codes, 18 instructors, 12 rooms and 96 required weekly meetings.
- [ ] Automatic scheduling completes all 96 meetings with zero hard-rule violations.
- [ ] All five preassigned starter meetings survive **Fill open slots**.
- [ ] A teacher's new preferred weekday and time are persisted in SQLite after a backend restart.
- [ ] An unknown subject cannot be selected as a preferred course for an unqualified teacher.
- [ ] Blocking a currently assigned time creates an actual `teacher_unavailable` hard violation.
- [ ] A nonpreferred time is reported as a soft mismatch but does **not** make a schedule invalid.
- [ ] Two browser tabs cannot overwrite different faculty preference versions without a conflict.
- [ ] Old timetable snapshots remain stored after changing teacher preferences.

## Frontend
- [ ] `npm run build` passes.
- [ ] The sidebar still has only three main destinations.
- [ ] Planning Studio → Teaching Schedule displays **Timetable** and **Faculty Preferences**.
- [ ] Timetable event cards show **short name**, code, **section**, **room**, **teacher name**, and **teacher load (scheduled/max hours/week)**.
- [ ] Filtering by cohort, instructor and room works with expanded dataset; the default view is a single cohort to avoid overcrowding.
- [ ] Section register can be searched by code, course name or cohort.
- [ ] Faculty Preferences allows editing preferred days, hours, qualified subjects, unavailable slots, and weekly load.
- [ ] After save, the timetable is revalidated; prefer **Rebuild Schedule** to make changes reflected in allocations.
- [ ] CSV includes course short name, teacher, room and contact-hour information.
- [ ] Previously saved Phase 10 schedules are flagged incomplete, not silently overwritten.

## Existing systems
- [ ] Student Plan Builder, memory, LangGraph, MCP and RAG still pass their respective tests.
- [ ] Global Copilot does not falsely claim to modify faculty preferences or assignments.
