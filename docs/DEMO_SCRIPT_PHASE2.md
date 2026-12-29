# Phase 2 — Teacher Demonstration Script

## Preparation

Run `setup_windows.bat` at least once, then `run_windows.bat`. Confirm green backend indicator and visit `/api/health` (should show `phase-2-planning-engine`). If the internet or provider key fails, the **planning engine still works** because it has no LLM dependency.

## Demo 1 — Real verified baseline

Open **Degree Planner**. The comparison starts at 18 CH baseline versus 12 CH scenario, with 8-term horizon. Both report `complete` at Semester 9, 48 credits allocated, 18 remaining courses covered, and independent validation `valid=true`.

Explain: The baseline finishing term is bounded by semester offerings and prerequisite chains; 12 credits does not always mean later graduation.

## Demo 2 — Replanning due to change event (grading-critical)

Click **Prerequisite disruption**. This selects a 12-CH limit and removes `CS201` from Semester 6 offerings. The schedule should now complete in **Semester 11** while the baseline remains at Semester 9.

Show **Impact Analysis**: `CS201`, `CS302`, `SE401`, `SE402` and other dependent or rescheduled courses move. The comparison reveals old and new semester assignments.

In the **Eligibility Inspector**, expand `CS201` (temporarily unavailable) and `CS302` (prerequisite unmet and not offered in term 6). Show human-readable reasons.

## Demo 3 — Honest incomplete results

Choose 3 CH and horizon 4, then click **Recalculate plan**. Status should read **Partial plan**, not Complete. The system lists pending courses, credits left, and reasons. Stress that this does not prove global infeasibility—only that the bounded plan cannot finish within those chosen constraints.

## Demo 4 — Independent API validation

Visit <http://127.0.0.1:8000/docs>, open `POST /api/planning/validate`, select **Try it out** and submit this deliberately invalid plan:

```json
{
  "scenario": {"credit_limit": 18, "start_term": 6, "horizon": 8},
  "semesters": [
    {"term": 6, "courses": ["CS201", "CS302", "CS270", "SE401"]}
  ]
}
```

The result should say `valid=false`, with rule violations including **same-semester prerequisites**, **odd-term offering restrictions** and **timetable conflicts**. Then show a generated valid plan from `GET /api/planning/baseline`.

## Demo 5 — Tests

From a VS Code terminal:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Expect **37 passed** on the provided suite. Minor framework deprecation warnings do not negate passed checks.

## Not yet demonstrated

This is Phase 2 only. Do not imply the presence of a primary LLM supervisor, model-selected tools, RAG documents, actual MCP invocation or cross-session persistence. Those are subsequent requirements to implement before the assignment can be represented as fully complete.
