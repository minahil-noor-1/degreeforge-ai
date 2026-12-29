# DegreeForge v0.13 — Acceptance checklist

## Build and regression

- [ ] `npm run build` succeeds in `frontend` with no unused import/type errors.
- [ ] `pytest -q` succeeds in `backend` (the SDK-dependent skip is tracked separately).
- [ ] `smoke_print_windows.bat` and any previously verified MCP/RAG/memory tests still work when rerun.

## Appearance

- [ ] On Overview, switch among Light, Dark and System and check page content, navigation, badges and buttons remain legible.
- [ ] In Planning Studio, inspect Plan Builder, Scenario Lab, Dependencies, and Teaching Schedule **in both light and dark modes**.
- [ ] In Teaching Schedule, inspect filters, meeting cards, the editor, warnings, saved versions and the print bar in both themes.
- [ ] In Insights & Reports, inspect charts, table headers, occupancy heatmaps and export controls in both themes.
- [ ] In Knowledge Sources, Memory, Agent Inspector and Developer Verification, inspect controls and data tables in both themes.
- [ ] Refresh the browser: the chosen preference survives. Selecting System follows changes in OS appearance.
- [ ] Check at 1440px, 1024px, 768px and 390px viewport widths. No essential actions are inaccessible.

## Information architecture and help

- [ ] Sidebar has only Overview, Planning Studio and Insights & Reports.
- [ ] Copilot can still be opened from the navbar (`Ctrl+K`) and retains its draft while navigating.
- [ ] Top-right workspace menu groups the Advanced / Diagnostics section and still opens the agent and verification screens.
- [ ] The navbar `?` opens help for the active page; `Esc` closes the guide and restores focus.
- [ ] Planning Studio's Guide changes with active tab, and Insights' Guide changes with report category.
- [ ] No Phase X or Coming Soon user-interface placeholders appear. Synthetic data disclaimers and unverified statuses **must** remain visible.

## Scheduling and reports

- [ ] Comfortable timetable cards show short course name, code/section, teacher, room and load.
- [ ] Compact reduces cell height but retains complete details in the tooltip and meeting editor; it persists after refresh.
- [ ] Assignment Register starts with unassigned meetings and subject/cohort/section/status filters still work.
- [ ] A teacher-, cohort- and room-specific timetable PDF remains accurate.
- [ ] Current and saved academic/faculty report sources still produce correct charts and export status.
- [ ] The Copilot scheduling specialist is read-only; it never silently mutates the saved schedule.

## Honest limitations

- [ ] Locally generated records remain labelled **synthetic**.
- [ ] No fake login, real-account badge, official-university policy or optimality claim is displayed.
- [ ] API/offline errors, invalid plans, and incomplete schedules remain clearly distinguishable.
