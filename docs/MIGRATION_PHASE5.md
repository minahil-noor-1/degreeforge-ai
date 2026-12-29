# Phase 5 — Upgrade and installation guide (Windows)

## Update an existing Phase 4 installation

1. Close your FastAPI and React/Vite terminal windows (`Ctrl+C`).
2. Back up `degreeforge-ai` to a separate folder.
3. Extract the Phase 5 ZIP. Merge the extracted `degreeforge-ai` **source files** into your existing project; overwrite matching source code.
4. **Preserve the existing** `.env`, `backend/.venv`, `frontend/node_modules`, `backend/data/chroma_db`, and `knowledge/uploads`. The ZIP intentionally contains none of your API keys or generated databases.
5. From the project root, **run `setup_windows.bat` again**. This installs the official `mcp>=2,<3` package alongside existing LangGraph, Chroma and frontend packages.
6. **Run `smoke_mcp_windows.bat`**. This launches a separate real MCP server subprocess, performs the v2 protocol handshake, discovers tools and calls all five tools. This should finish with `[PASS] Real stdio MCP client-server interaction complete`.
7. Run `smoke_agents_windows.bat` to confirm LangGraph still functions. (If necessary use `index_knowledge_windows.bat` to create the Chroma index.)
8. Start with `run_windows.bat`. Visit http://127.0.0.1:5173 and select **Agent Network**.
9. Click **Probe MCP server and call tool**. Verify the protocol version, five discovered tool names, and CS302 prerequisite response.
10. Run **Create degree plan** with `Require real MCP stdio plan validation` checked. You can switch **LLM OFF** and **RAG OFF** so no API key and no vector database are required. The execution log must contain `MCP Bridge` with `tools/list`, `validate_semester_plan` and `check_prerequisites`.
11. Run **Replan for 12 credits** with CS201 unavailable, then inspect the MCP results and shifted courses.
12. Run `run_tests_windows.bat` and `cd frontend && npm run build` for local verification.

## Fresh install

Install Python 3.11/3.12, Node.js 22.12+/24 LTS, VS Code. Extract the ZIP and open the inner `degreeforge-ai` folder. Run `setup_windows.bat`, `smoke_mcp_windows.bat`, then `run_windows.bat`. Add a Groq or OpenRouter key in `.env` only when you want the LLM; MCP and deterministic scheduling need no paid services.

## Endpoints

- `http://127.0.0.1:5173` frontend.
- `http://127.0.0.1:8000/docs` Swagger/OpenAPI.
- `GET /api/mcp/status` (status only; does not open a connection).
- `POST /api/mcp/probe` (real protocol call).
- `POST /api/agents/run` (LangGraph and MCP audit for relevant routes).

## Troubleshooting

**`MCP Python SDK v2 is missing`** — The backend virtual environment was not updated. Rerun `setup_windows.bat` from the correct extracted project root. Check `backend\.venv\Scripts\python.exe -m pip show mcp`.

**`Could not start or negotiate the MCP subprocess`** — Check that `backend/app/mcp_tools/server.py` exists and that the project is started from the provided launch script. Run `smoke_mcp_windows.bat` and share the *first* traceback. Avoid manually running the MCP server in the same terminal: stdio is designed to be launched by the client.

**`MCP validation was required but did not complete`** — The agent refuses to label a normal Python-only result as a successful MCP run. Use the smoke test to identify SDK or tool errors. You can temporarily uncheck MCP to isolate the planner, but that workflow will not satisfy the assignment's MCP demonstration.

**Copilot chat works but MCP is not invoked** — Plain LLM chat, Knowledge-only routes and general questions do not generate a plan to audit. Select *Create degree plan*, *Risk*, or *Replan*, or use the **Probe MCP** button.

**Cloud API error (Groq 404/429)** — Unrelated to MCP. Disable LLM for the MCP verification. Later verify model access, quotas, provider key, and default model separately.

**Old 'MCP is planned' label still appears** — Restart frontend and browser; verify you actually replaced `frontend/src/pages/Agents.tsx` and `frontend/src/pages/Copilot.tsx`.

**Permissions or antivirus blocks child process** — Make sure the venv Python executable is allowed to launch subprocesses; do not disable security controls globally.

## Reporting criteria

A passing unit test alone is **not proof of MCP**. Obtain a local `[PASS]` from `smoke_mcp_windows.bat`, an actual Agent Network probe result, and a screenshot showing `MCP Bridge` execution events and `mcp_connected=true` in a planning run. These provide reproducible proof of client-server tool invocation.
