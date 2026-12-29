# DegreeForge AI — Implementation Roadmap

## Objective

Build an academic planning and recovery studio with **one primary Python Supervisor Agent** coordinating five specialized agents. The assignment requires the primary agent, real LLM tool selection, memory, RAG, MCP, evidence use, and demonstrations. Multi-agent orchestration is an added design choice, not a substitute for those requirements.

## Phase 1 — Foundation (implemented)

- React 19 + Vite 7 + TypeScript, Tailwind v4 prepared and custom responsive UI.
- Python FastAPI backend and typed contracts.
- Groq online inference (default), optional Ollama local fallback.
- Six navigable application screens, meaningful interactive preview controls.
- Real server-side LLM chat endpoint; session context sent in chat requests.
- Safe .env file pattern, Windows/Unix launch scripts, basic backend tests.
- Synthetic academic data **explicitly labeled** throughout.

**Exit test:** UI loads, backend health is green, a chat prompt returns a genuine provider response after key setup, all backend tests pass.

## Phase 2 — Academic dataset and deterministic planning engine (implemented)

- Structured student profile, degree/course catalog, prerequisite DAG, term offerings and university-like **synthetic policies**.
- Real eligibility, prerequisite, timetable conflict and credit-hour checks.
- Term allocation heuristic respecting hard constraints; return honest partial status without claiming proof of infeasibility.
- Real scenario comparison for changed credit cap or temporary unavailability of a failed prerequisite course.
- Replaced planner preview with independently validated backend outputs, interactive evidence inspector and 37 backend tests.

**Exit test achieved:** Broken prerequisites, conflicts and over-limit schedules are rejected with explicit reasons. Demo is labeled synthetic; global optimality is not claimed.

## Phase 3 — Knowledge-based RAG (implemented in source; live Windows smoke test required)

- Six substantive fictional policy Markdown documents (not placeholders).
- Heading-aware chunking with source line metadata and local ONNX MiniLM embeddings through Chroma.
- Persistent vector storage with idempotent reindexing and stale-chunk removal.
- Semantic retrieval with a relevance safeguard, citation cards, original source preview, evidence-only answers, and opt-in grounded cloud/local LLM answers.
- Local Markdown/TXT/text-based PDF uploads, index update, and source deletion for uploads.
- CLI smoke test (`index_knowledge_windows.bat`); Phase 3 vector-store unit tests use a fake collection due to offline authoring package restrictions.

**Exit check:** Run the real Chroma ONNX smoke test on the user's computer to confirm persistence and end-to-end embedding search, then try a grounded LLM answer with a configured provider.

## Phase 4 — Agent orchestration (implemented in source; live LangGraph smoke test required)

- LangGraph Supervisor Agent delegates to Profile, Knowledge, Planning, Risk, and Replanning agents.
- State/decision routing, real tool selection, structured responses and trace logging.
- Agent constraints and prompt rules enforce citations and uncertainty.
- Real agent execution inspector replacing Phase 1 static diagram.

**Exit test:** Run `smoke_agents_windows.bat` for real LangGraph specialist workflow execution, then use Auto mode + a valid provider to verify actual model-based routing and synthesis. Logs distinguish rule/explicit fallback from LLM decisions.

## Phase 5 — MCP server/client (implemented in source; live verification required)

- Build Python MCP academic-rules server using official MCP SDK, launched by the app.
- Tools: check_prerequisites, validate_credit_limit, get_course_offerings, check_schedule_conflicts, **validate_semester_plan**.
- Connect client through genuine MCP stdio session (not ordinary HTTP).
- Log tool inputs and real outputs in a user-verifiable inspector.

**Exit test:** Run `smoke_mcp_windows.bat` on an environment with `mcp>=2,<3` installed; capture an actual tool invocation and response. API and code are implemented, but offline source tests alone do not establish successful local protocol execution.

## Phase 6 — Session and persistent memory (implemented in source; live local verification required)

- Session conversational history stored per session; inspect follow-up context.
- Persistent student/task preferences in SQLite, with explicit write and read.
- New-session memory verification, separate from Chroma knowledge storage.
- Privacy controls and safe synthetic data for demos.

**Exit test:** `smoke_memory_windows.bat` runs real installed LangGraph + SQLite; a new session retrieves a saved 12-credit preference and changes the planner while old conversation turns remain isolated. Backend unit/integration tests also exercise this behavior with an offline graph substitute.

## Phase 7 — Final UI and runtime evaluation (implemented in source; live SDK verification still required)

- Interactive, keyboard-accessible custom SVG prerequisite graph derived from the structured 50-course DAG (no new npm library needed).
- Real runtime Verification Lab: 12 pass/fail/skipped checks, including actual Supervisor→MCP, Supervisor→RAG and Supervisor→LLM integration when explicitly selected.
- Exportable JSON/Markdown test evidence; safe temporary SQLite test database.
- Final architecture diagram (.svg + .png), detailed test runbook, prompt justification, reproducible demonstration, and editable report draft.
- 130 backend tests passed, 1 SDK-dependent test skipped in the offline authoring environment. Live Windows integration and `npm run build` must be checked by the user.

**Exit test:** Run selected live integrations from Verification Lab, capture real results, check TypeScript/Vite build on Windows, and attach evidence instead of marking unexecuted tests as successful.

## Final demonstration acceptance checklist

- [ ] User request correctly routed by a **primary Python agent + LLM**
- [ ] Tool selection is a real model/agent decision
- [ ] In-session follow-up refers to earlier dialogue
- [ ] A **new session** retrieves persistent task/user memory
- [ ] Five or more **real** document resources ingested and embedded
- [ ] Vector retrieval returns source passages with citations
- [ ] MCP Python client calls a working server and displays its response
- [ ] Real plan responds to changes and detects impossible constraints
- [ ] System prompt is documented with failure/uncertainty rules
- [ ] Tests, errors, and reproducible run instructions available

**Reminder:** An attractive frontend is additional value. The requirements above are grading-critical.

## Phase 8 — Unified application shell and global AI (implemented in source)

- Reorganized eight sidebar destinations into Overview, Planning Studio, and Insights & Reports.
- Placed Knowledge Sources, Profiles & Memory, Model Settings, Agent Inspector and Developer Verification in the top-right workspace menu.
- Centralized AI discussion in one persistent Copilot drawer, retaining LLM providers, RAG, the Supervisor and SQLite session integration.
- Added a new API-derived academic insights page with term load, remaining credit mix, scenario sensitivity and verified-plan CSV export.
- Updated visible developer attribution to Minahil Noor and removed fictional account identity from the sidebar.
- Preserved the Phase 5.1 MCP fix and existing backend APIs. Frontend production build and manual browser verification remain required on Windows.

## Planned Phase 9 — Editable and saved degree plans

Implement editable semester allocations, validation on each change, and versioned saved plans. Do not claim plan editing is already available.

## Planned Phase 10 — Faculty and resource scheduling

Design a separate scheduling model (teachers, sections, rooms, timeslots, availability, workload). Provide constraint checking, persistent assignments and clear clash explanations before agent assistance.

## Planned Phase 11 — Visual operational reporting

Use actual saved course schedules and teacher assignments to calculate utilization and load; add timetable exports and PDF reports. Never populate charts with fabricated administrative metrics.

## Planned Phase 12 — Cross-feature automation and QA

Integrate the Supervisor with the scheduling engine through validated tools, refine accessibility, and test the entire set of workflows.
