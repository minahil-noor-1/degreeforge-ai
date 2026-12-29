# Phase 12 — Browser acceptance checklist

Run `verify_phase12_windows.bat` first.

- [ ] The sidebar remains **Overview / Planning Studio / Insights & Reports**.
- [ ] Timetable > Print selector offers **Teacher**, **Cohort**, **Room** and one/all resources.
- [ ] A teacher-specific print shows only that instructor's weekly meetings.
- [ ] A cohort-specific print includes subject name/code, section, teacher and room.
- [ ] A room-specific print shows its distinct weekly room assignments.
- [ ] Print a partially assigned draft and verify the large **DRAFT — INCOMPLETE** status text.
- [ ] Print an invalid edited draft and verify the **INVALID — RULE CONFLICTS** status text.
- [ ] Select All in the print resource dropdown and check the multi-page pack.
- [ ] The register initially shows only unassigned meetings, with no more than 16 cards.
- [ ] Search `CS201`, and `Data Structures`, with an optional cohort and section filter.
- [ ] Switch status to Assigned and All; verify results correctly update.
- [ ] Select a meeting in the register; the editor selects that occurrence, and the grid shows its cohort.
- [ ] From Timetable, Ask Copilot; the context indicator appears and can be cleared.
- [ ] Disable the cloud provider or disable LLM use in the agent inspector: the scheduling audit still returns deterministic metrics with no fake tool calls.
- [ ] Ask for a change in the Copilot; it **recommends** but does not change saved timetable allocations.
- [ ] Saved versions and faculty preferences persist across application restart.
- [ ] Recheck `smoke_mcp_windows.bat` and `smoke_memory_windows.bat` separately for their grading evidence.

Issues in the browser's `npm run build` or `Console` should be addressed before submission; TypeScript source parsing alone is not a production build.
