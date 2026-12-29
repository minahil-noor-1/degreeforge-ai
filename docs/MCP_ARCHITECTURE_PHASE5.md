# Phase 5 — MCP Client/Server Architecture

## What is actually implemented

Phase 5 integrates the official **Model Context Protocol Python SDK v2**. The FastAPI/LangGraph process is a **real MCP client**. For an enabled planning, replanning, or risk workflow, it starts `python -m app.mcp_tools.server` as a separate **stdio subprocess**, negotiates a protocol version, lists actual tools, and sends `tools/call` requests. The MCP server reuses the Phase 2 academic rule engine and returns typed, structured results. Nothing uses an HTTP API as a stand-in for MCP.

```mermaid
flowchart TD
    UI[React Agent Network / AI Copilot] --> API[FastAPI]
    API --> LG[LangGraph Supervisor]
    LG --> Plan[Planning or Replanning specialist]
    Plan --> Risk[Risk specialist]
    Risk --> Audit[MCP Audit Graph Node]
    Audit --> Client[MCP v2 Client]
    Client <-->|JSON-RPC via stdio| Server[MCP v2 Server Subprocess]
    Server --> Engine[Deterministic Academic Rules]
    Audit --> Research[Knowledge Retriever]
    Research --> Synth[Supervisor Synthesis]
    Synth --> UI
```

## Tool catalog

| Tool | Contract / behavior |
|---|---|
| `check_prerequisites(course_code,term)` | Look up course dependency checks, offerings and eligibility |
| `validate_credit_limit(course_codes,max_credits)` | Sum credits and enforce load policy |
| `get_course_offerings(term,eligible_only)` | List courses offered in a requested semester |
| `check_schedule_conflicts(course_codes)` | Check pairwise timetable clashes |
| `validate_semester_plan(semesters,credit_limit,start_term,horizon,unavailable_first_term)` | Independently audit generated plan for prerequisites, offerings, duplicates, load and conflicts |

Every tool is read-only. All university policies, records and courses are **synthetic**. Values are constrained and validated; tool names are allowlisted in the client. The subprocess runs with the backend's own Python executable, and `cwd` is the backend root, so it works after transferring the project.

## Important workflow guarantee

A scenario planner generates an allocation *locally*. If MCP is enabled (default in Agent mode), the `mcp_audit` graph node **must successfully invoke the MCP server** to independently validate the plan and check CS302 prerequisites. The final response contains `mcp_connected=true` only after both calls succeed. If the protocol connection/tool fails or audit disagrees with the local verifier, the server returns a clear HTTP 503. It **never substitutes a normal Python function call and pretends MCP succeeded**.

For `profile`, `knowledge`, and `general` routes without a plan, no MCP audit is performed; results correctly report `mcp_connected=false`. Unchecking the 'Require real MCP' toggle also skips the protocol step, clearly marked in the trace.

## API and evidence fields

- `GET /api/mcp/status` — SDK-installed check and declared tools; `connected=false` is intentional, because no background MCP server is running.
- `POST /api/mcp/probe` — actually starts subprocess and calls `tools/list` plus `check_prerequisites` (CS302).
- `POST /api/agents/run` with `use_mcp=true` — executes real protocol audit in planning/replanning/risk flows.
- Agent result returns `mcp_connected`, `mcp_result.server`, `protocol_version`, `tools` and **two sanitized protocol call records**.

`mcp_connected` is request-specific rather than a persistent status. A successful probe does not imply later sessions or workflow runs succeeded.

## SDK compatibility

Docs used: https://py.sdk.modelcontextprotocol.io/ (official v2 SDK), https://py.sdk.modelcontextprotocol.io/client/transports/ and https://py.sdk.modelcontextprotocol.io/servers/tools/. The v2 SDK requires Python 3.11+. We explicitly require `mcp>=2.0,<3.0`. Old v1 `FastMCP`/`ClientSession` examples do not match this project.

## Boundaries / future phases

- Not all specialist nodes invoke MCP. Only actual audited planning workflows may claim MCP success.
- This does not prove the globally shortest plan: Phase 2 uses bounded beam search with independent validation.
- The MCP server is intentionally local stdio. External hosted MCP authentication and remote servers are out of scope.
- Persistent long-term memory and separate-session retrieval are not implemented until Phase 6.
