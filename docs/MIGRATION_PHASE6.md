# Upgrade Phase 5.1 → Phase 6

1. Stop backend/frontend and back up your current project.
2. Extract `DegreeForge_AI_Phase6_Complete.zip`, merge the included `degreeforge-ai/` files into your current project, and allow source-file replacement.
3. **Preserve** your existing root `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/chroma_db/`, and `knowledge/uploads/`. If you already have an older Phase 6 memory database, preserve `backend/data/student_memory.sqlite3` too.
4. Phase 6 uses Python's built-in sqlite3 library; there are **no new backend Python packages**. Existing Phase 4/5 dependencies remain necessary. Run `setup_windows.bat` if your dependencies have not been installed successfully.
5. Start with `smoke_memory_windows.bat`, then `smoke_mcp_windows.bat`, then `smoke_agents_windows.bat`; only mark each tested after successful `[PASS]` output.
6. Start the app using `run_windows.bat`; open **Memory Studio** and create a demo profile.
7. Existing API keys stay valid; the memory demo works without any API keys.
8. Run `cd backend` then `.\.venv\Scripts\python.exe -m pytest -q`; run `cd frontend` then `npm run build`.

Note: use the corrected Phase 5.1 source as the base. Phase 5 had an MCP structured-content compatibility bug; the Phase 6 package retains the Phase 5.1 fix, but you must still verify the **live** protocol on your Windows environment.
