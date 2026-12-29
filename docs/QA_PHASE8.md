# Phase 8 — Manual UI acceptance checklist

This is a **manual checklist** for a running Vite browser; automated Python tests do not validate rendering or keyboard interaction.

## Navigation

- [ ] Sidebar contains **exactly three** main destinations: Overview, Planning Studio, Insights & Reports.
- [ ] Planning Studio toggles between a real semester planner and the course graph; planning/scenario requests continue to reach FastAPI.
- [ ] The top-right account/workspace menu opens and closes (outside click and Escape). From it, check Profiles & Memory, Knowledge Sources, Model Settings, Agent Inspector and Developer Verification.
- [ ] Old account card with the synthetic student name no longer exists in the sidebar. Top navbar shows **Developed by Minahil Noor** on desktop.
- [ ] Mobile hamburger opens and closes the sidebar and page selection closes it.

## Global Copilot

- [ ] Ask AI in the top header, sidebar suggestion, Overview shortcut and Studio/Insights quick actions all open **the same** Copilot drawer.
- [ ] `Ctrl+K` toggles the drawer; Escape and backdrop click close it. Tab/Shift+Tab cycle inside while open.
- [ ] Enter a draft, close the drawer, navigate, reopen; the unsent draft persists.
- [ ] Send a live Agent/General/Grounded prompt with a configured provider; check the result and any citations/trace. Do **not** report this item passed without a real authenticated provider request.
- [ ] With an explicit Memory Studio profile and session, verify saved turns are visible after reopening. New sessions retain saved preferences but isolate turn history.
- [ ] Knowledge Sources provides semantic search/evidence and uses the global Copilot for LLM explanations, not its own separate chat window.

## Insights & Reports

- [ ] With the backend running, verify 80/128 synthetic credits and 48 remaining from the live catalog (if the bundled demo data is unchanged).
- [ ] Verify bar chart semester loads against Planning Studio's validated baseline; inspect tooltip values.
- [ ] Credit-category workload totals add up to 48 remaining credits under the current bundled catalog.
- [ ] Compare 18 CH and 12 CH plan summaries; the page must not automatically claim that a smaller limit increases the graduation semester.
- [ ] Export plan CSV and inspect term/course rows. This is not a PDF report or a guarantee of optimality.
- [ ] Stop the backend and refresh: Insights must show an error/unavailable state, not invent live values.

## Regression

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm run build
```

Then run `smoke_mcp_windows.bat`, `smoke_agents_windows.bat`, `smoke_memory_windows.bat` and the opt-in Verification Lab checks for actual MCP/RAG/LLM integration evidence. Never mark SDK-dependent skipped tests as successful live executions.

## Browser-width checks

- Desktop ~1440px: full header and 3-entry sidebar.
- Tablet ~900px: no overlapping header, chart columns collapse.
- Mobile ~390px: hamburger, full-width Copilot drawer, scrollable planning cards and no horizontal page clipping.
