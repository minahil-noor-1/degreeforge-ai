# DegreeForge v0.13 — Refinement update

This is a **frontend-focused** update of v0.12. It does **not** change faculty scheduling, student planning, SQLite schemas, Chroma collections, MCP integration, or LLM configuration.

## Apply to the existing Windows installation

1. Stop the FastAPI and Vite development servers.
2. Back up the `degreeforge-ai` directory before updating.
3. Extract **DegreeForge_AI_Refinement_Update_Patch.zip**. Copy the contents of its `degreeforge-ai` folder over your existing `degreeforge-ai` folder, replacing matching source files. **Merge, do not delete the existing directory.**
4. Preserve `.env`, `backend/.venv`, `frontend/node_modules`, all SQLite files, Chroma index, and uploaded knowledge files. The patch contains none of those.
5. Start using `run_windows.bat`. No fresh `npm install`, `pip install`, or embedding model download is required if v0.12 already runs correctly.
6. From the project root run `verify_refinement_windows.bat` to repeat the backend regression suite and the **real** frontend TypeScript/Vite build.

If you prefer manual checks:

```powershell
cd frontend
npm run build
cd ..\backend
.\.venv\Scripts\python.exe -m pytest -q
```

## Where controls moved

- Top bar: `?` opens the current page's guide; the sun/moon/monitor button selects Light, Dark, or System; `Ask AI` still opens the global Copilot.
- Top-right workspace menu: Profiles & Memory, Knowledge Sources and Model Settings stay visible. Agent Inspector and Developer Verification are inside **Advanced / Diagnostics** (expand it to access them).
- Planning Studio: four compact tabs are preserved. **Guide** explains whichever plan editor, scenario, dependency or teaching view is selected.
- Teaching Schedule: **Compact / Comfortable** near the weekly grid switches between dense and detailed cards. Compact cards retain full details in their tooltip, and the selected meeting editor remains complete.
- Insights & Reports: the **Guide** changes with the active report view.

## Persistence and privacy

- Theme preference: browser `localStorage` key `degreeforge_theme` (system/light/dark).
- Timetable density: browser `localStorage` key `degreeforge_compact_timetable`.
- Neither setting is transmitted to the backend or any LLM. Browsing in a different profile starts with its own preference.
- The application remains local and single-user; the top-right workspace control is **not** an authenticated account.

## Limitations

Light mode maps an older hard-coded dark stylesheet to a new light palette. It was inspected with browser-rendered representative layouts, and all source files were syntax-checked here; the complete React/Vite browser build and real workflow interaction still need checking on the target Windows machine. Review the QA checklist in both themes before your final demonstration.
