# MCP Phase 5.1 repair — Windows structured response compatibility

## The observed failure

`MCPToolFailed: validate_semester_plan: server did not return structured data` was the root cause shown in the Windows LangGraph smoke-test traceback. The MCP SDK/transport then wrapped that error in an `ExceptionGroup` during async cleanup.

## Source changes

- `backend/app/mcp_tools/server.py`: `structured_output=True` and `dict[str, Any]` return annotations for the five academic tools. This requires the MCP SDK to produce an output schema or fail early instead of silently delivering only text.
- `backend/app/mcp_tools/client.py`: prefers `structured_content`, accepts *actual protocol JSON* in text content only when present, validates expected tool fields, preserves `is_error` and failure behavior, and avoids forwarding the application exception into the SDK task group during exit.
- `backend/app/mcp_tools/cli.py` and `backend/app/agents/cli.py`: print concise leaf errors from nested exception groups.
- `backend/tests/test_mcp.py`: regression tests for structured responses, text-only JSON, malformed outputs, MCP errors, and safe cleanup.

## Apply without losing data

Stop FastAPI first. Copy the four changed Python files from this patch (or merge the full package), retaining the `.env`, Chroma database, installed environments and user uploads. No dependency reinstall is needed for this source-only patch.

From the project root:

```powershell
.\smoke_mcp_windows.bat
.\smoke_agents_windows.bat
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Expected live MCP smoke-test ending: `[PASS] Real stdio MCP client-server interaction complete`. These are live checks and must be run against the actual installed MCP SDK on your machine. The source-only regression tests are not proof of a live MCP session.

If the tests still fail, run:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.mcp_tools.cli
.\.venv\Scripts\python.exe -m pip show mcp
```

Report the first leaf error printed after `[FAIL]` and your installed MCP version; do not paste API keys.
