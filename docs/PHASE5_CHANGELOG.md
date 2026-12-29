# Phase 5 Change Log — Academic MCP Tool Integration

## New

- `backend/app/mcp_tools/logic.py`: deterministic read-only tool implementations.
- `backend/app/mcp_tools/server.py`: official MCP Python SDK **v2** server with five decorated tools, started using stdio JSON-RPC.
- `backend/app/mcp_tools/client.py`: MCP v2 client using a separate subprocess, safe allowlisted invocation, typed structured results, and a consistency audit of generated plans.
- `backend/app/mcp_tools/api.py`: inspection endpoints; probe actually invokes the server.
- `backend/app/mcp_tools/cli.py`: end-to-end live subprocess smoke test that exercises every tool.
- `frontend/src/pages/Agents.tsx`: MCP protocol explorer, actual request trace, MCP-required toggle, status and errors.
- `frontend/src/types/index.ts` and `frontend/src/lib/api.ts`: new MCP request and response contracts.
- `smoke_mcp_windows.bat` and `smoke_mcp_unix.sh`: easy-to-run live test launchers.
- `backend/tests/test_mcp.py`: unit, error/fallback, API and optional live-subprocess test coverage.
- Migration, architecture and demonstration documentation.

## Changed

- The LangGraph graph now includes `mcp_audit` after the academic risk node and before policy retrieval.
- `app.main` includes MCP routes, and the project version is updated to 0.5.0.
- `backend/requirements.txt` pins the official `mcp>=2.0,<3.0` SDK. Requires Python 3.11+.
- `AgentRequest.use_mcp` is true by default and can be turned off for troubleshooting; skipping is never described as successful protocol execution.
- Full backend regression suite: **98 passed, 1 skipped** without an installed MCP SDK. The skipped test is meant to execute live on your machine after `setup_windows.bat`.

## Limitations

- **No real MCP process could be run here** because public Python package installation is unavailable in this execution environment. Source integration and simulated unit/API tests passed; local live smoke test is required.
- Cross-session memory is not yet implemented; that is Phase 6.
- Frontend TypeScript/TSX files were syntax-parsed, but full `npm run build` requires the local frontend dependencies.
- The curriculum and regulations are synthetic. Validation of a feasible plan does not mathematically prove global optimality.
