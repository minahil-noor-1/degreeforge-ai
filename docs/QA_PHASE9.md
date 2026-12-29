# Phase 9 — acceptance checklist

## Automated checks

- [ ] `backend\.venv\Scripts\python.exe -m pip show pytest-asyncio` shows the package installed.
- [ ] `cd backend; .\.venv\Scripts\python.exe -m pytest -q` passes all tests; the optional MCP live test may skip where the SDK is unavailable.
- [ ] `cd frontend; npm run build` completes without TS6133 or other TypeScript errors.

## Browser functional tests

1. Open Planning Studio and select **Plan builder**. Expect all 18 pending courses from the synthetic curriculum on the canvas, and the same 48 remaining credits.
2. Move `CS201` to a semester after `CS302`. Expect a prerequisite-order violation; **CSV export must be disabled**.
3. Use Undo; expect original allocation restored and server validation updated.
4. Change the max load to 12 credits without regenerating. Expect over-limit warnings where appropriate.
5. Press Auto-plan; expect a regenerated 12-credit plan that is checked again by the server.
6. Move a course to Unassigned. Expect `Valid partial draft` (or an `Invalid draft` if a dependency is broken) and a missing-course count.
7. Save two snapshots with different names. Refresh the browser, and confirm that both remain in the local plan library.
8. Load a saved snapshot; edit the working copy. Reload the saved snapshot to demonstrate that the stored version is immutable.
9. Compare the current plan with baseline or saved snapshot; expect changed courses with previous/new semesters.
10. With a validated complete plan, export CSV and check that it contains real allocations.
11. Test the global Copilot and existing RAG, MCP, and Memory Studio screens for regressions.
12. Repeat using a narrow browser window; the planning canvas should collapse from four columns to three, two, then one.

## Evidence and honesty

A passed Python unit test cannot prove a running browser page or a real MCP/LLM call. Capture screenshots of the working Plan Builder, live validation errors, saved version list and actual CSV. Use Verification Lab and the dedicated smoke scripts for MCP, RAG, LangGraph and live LLM evidence.
