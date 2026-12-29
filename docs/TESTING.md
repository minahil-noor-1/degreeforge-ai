# Verification and Tests — Phase 6

**119 backend tests passed; 1 SDK-dependent live MCP test skipped in the authoring environment.** The new memory tests include fresh SQLite connections, cross-session isolation, profile updates and deletion, session ownership isolation by profile ID (no user authentication), remembered planning preferences, session follow-ups, and no writes on a failed agent request. Mock LangGraph graph wiring tests do **not** replace a live installed LangGraph run.

**Source syntax parsing:** 17 TypeScript/TSX files parsed with TypeScript transpileModule without syntax errors. This is NOT a complete TypeScript typecheck or browser production build.

## Run locally (Windows)

1. `setup_windows.bat` if dependencies are not installed.
2. `smoke_memory_windows.bat` — real installed LangGraph + SQLite; no API key or MCP needed.
3. `smoke_mcp_windows.bat` — separate real Python MCP subprocess; required, not covered by the memory smoke test.
4. `smoke_agents_windows.bat` — LangGraph specialist workflows including MCP requirements.
5. `index_knowledge_windows.bat` — real Chroma ONNX indexing and evidence retrieval.
6. `cd backend` then `.\.venv\Scripts\python.exe -m pytest -q`.
7. `cd frontend` then `npm run build` — strict TS build and Vite production bundle.
8. Open Memory Studio and create a profile. Save a 12-credit preference. In Copilot Multi-agent mode plan a term; open a **new** session and ask for the saved preference; confirm the old chat is not carried to the new session.
9. Optionally use Groq Auto mode and verify that `route_mode=llm` instead of a transparent rule fallback.

**Not verified in this environment:** real installed LangGraph (not available in this container), real installed MCP SDK, downloaded Chroma embedding model, network model authentication, and full frontend npm build. These steps must pass on the student's machine before claiming end-to-end completion.

**Safety:** SQLite local single-user demonstration only. No account authentication or encryption. Policy documents and demo student transcripts are synthetic, not official academic records.
