# Phase 5 Teacher Demonstration — Live MCP Proof

**Goal:** Demonstrate a real MCP client, a separately running server, tool discovery, tool execution, and the effect on agent planning. Do not present the synthetic curriculum as official university policy.

### A. Independent protocol test (no LLM required)

Run `smoke_mcp_windows.bat`. Show the printed server identity, negotiated protocol version and tools discovered. The script uses `Client(StdioServerParameters(...))` to spawn the real Python MCP server and sends `tools/list` and `tools/call` requests.

### B. Visual live probe

Open Agent Network → MCP connection inspector → **Probe MCP server and call tool**. Explain that this opens a temporary stdio subprocess; the server does **not** need a separate terminal. Show:
- `check_prerequisites` in tool list;
- `course=CS302` with `missing_prerequisites=[CS201]`;
- the protocol version returned by the installed SDK.

Take a screenshot with the actual response.

### C. Planning agent invokes MCP

Run **Create degree plan**, keep **Require real MCP** checked, switch off LLM and RAG. Verify `mcp_connected=true`, the `MCP Bridge` trace, `validate_semester_plan` result with 48 allocated credits, and prerequisite check. Planning output is independently validated by the server.

### D. Replanning

Switch to **Replan for 12 credits**; tick CS201 first-term exclusion. Show recalculated course allocations and the MCP verification trace. This demonstrates planning, replanning and genuine external-protocol tool use as separate concepts.

### E. Failure mode / honesty

If MCP is unchecked, the same Python planner can run but the output states MCP was not invoked. If the subprocess is unavailable while MCP is required, the backend returns HTTP 503 instead of inventing a successful tool call.

### F. Assessment status

This phase fulfills the *implementation* of the MCP client-server tool interaction. Local proof is required. Persistent user/task memory across separate sessions is still missing; that's Phase 6.
