# Phase 7 Teacher Demonstration Script (Local Windows)

**Scenario:** Intelligent University Academic Advisor (allowed Scenario #1). Everything is fictional; the synthetic curriculum requires 128 credits, including a retake of Data Structures (`CS201`). One primary LangGraph Supervisor routes to specialist tool nodes.

## Preparation before class

1. Start VS Code, open the project and run `run_windows.bat`.
2. Verify both frontend (<http://127.0.0.1:5173>) and backend (<http://127.0.0.1:8000/docs>) respond.
3. Ensure six synthetic policy sources are indexed in Knowledge Vault (run `index_knowledge_windows.bat` if needed).
4. Have a Groq key configured if you plan to demonstrate real LLM routing. **Do not put the key on-screen.**
5. Run `smoke_mcp_windows.bat` and make sure it actually passes on the same computer. Also run agent/memory smoke tests. If a check fails, resolve it first; do not use a cached fake result.
6. Open Verification Lab and run the runtime checks; export the Markdown/JSON evidence report.

## Live flow (recommended order)

**1. Architecture & task selection (one agent + LLM).** Open Agent Network. Choose *Auto*, enable LLM and run: "Create a degree plan that respects my prerequisites." Point to `route_mode=llm`, the actual provider/model and the tool activity. A route marked `explicit` or `rule-fallback` does **not** demonstrate an LLM-driven decision.

**2. Structured knowledge and RAG.** Open Knowledge Vault. Ask: "Why can failing CS201 delay Final Year Project II?" Show `[S1]` citation cards, source text, line numbers and grounded answer. Explain the vector index, embedding model and six source files. Differentiate retrieved data from generated text.

**3. Genuine MCP.** Open Agent Network and click *Probe MCP server and call tool*. Show `tools/list`, discovered tools, protocol version and `tools/call/check_prerequisites`. Then execute *Create degree plan* with **Require real MCP validation** checked, and show the `validate_semester_plan` protocol audit. A package import or ordinary Python function is not sufficient.

**4. Short-term and long-term memory.** Open Memory Studio. Create an *explicit synthetic profile* with max 12 credit hours and goal "manageable workload". Create Session A and ask for a semester plan. Start a new Session B: ask "What is my preferred maximum credit limit?" — the 12-credit preference should be recovered without Session A turns. Then ask "What was my last question?" to demonstrate per-session history.

**5. Planning and replanning.** Open Degree Planner: first run baseline with 18 credits. Compare to 12 credits with `CS201` unavailable in Semester 6. Show before/after completion (synthetic baseline S9, revised S11 with current dataset) and the affected courses. Open **Course Map** and trace `CS201 → CS302 → SE401 → SE402`.

**6. Evidence and limitations.** Open Verification Lab. Run the live checks and export a report. Explain any failing or skipped checks, the heuristic planning limitation, synthetic policies, local-only security assumptions, and human review before consequential decisions.

## Screenshots needed for submission

- [ ] Overview and project name
- [ ] Agent Network showing actual LLM route and tool trace
- [ ] RAG documents, retrieved passages and citations
- [ ] MCP `tools/list` + `tools/call` with response, and real smoke-test terminal success
- [ ] SQLite Session A and independent Session B memory evidence
- [ ] Planner before/after with validated credits and changed courses
- [ ] Course Map dependency chain and inspector
- [ ] Verification Lab report with successful live checks (or honestly documented failures)

## Common failure responses

- **Provider 401/404/429:** verify key, model ID and free-tier quotas; do not claim LLM routing passed.
- **RAG no index:** reindex policies; do not fabricate retrieved citations.
- **MCP `ExceptionGroup` or structured data error:** verify the included Phase 5.1 compatibility fix is present; run `smoke_mcp_windows.bat` and keep the underlying exception traceback.
- **SQLite profile missing:** create/select profile in Memory Studio; general chat does not use this memory.

## Due-date caution

The assignment document lists **November 6, 2026** as its due date. Verify any institutional submission rules directly with the instructor.
