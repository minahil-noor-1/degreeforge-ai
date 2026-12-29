# Phase 4: Real LangGraph Supervisor and Specialist Tool Workflows

## What exists (and what does not)

Phase 4 introduces a **real StateGraph** from LangGraph. The *Supervisor* is the primary agent and uses the configured LLM to select an allowlisted specialist workflow when `task=auto` and a provider is available. A bounded second LLM request produces a natural-language answer using actual tool results and optional retrieved passages. The five specialists are **tool-backed graph nodes with distinct responsibilities**, not five separately trained or independently prompted LLMs. No false autonomy is implied.

**Not implemented yet:** MCP client/server (Phase 5), cross-session SQLite memory (Phase 6), server-side conversation persistence. Client history is included only within the request. Synthetic academic and policy data are **not official UCP rules**.

## Runtime graph

```mermaid
flowchart TD
 A[User request] --> B[Supervisor: LLM route or explicit / rule fallback]
 B -->|profile| P[Profile Analyst: catalog]
 B -->|planning| Q[Degree Planner: make_plan / validate]
 B -->|replanning| R[Scenario Replanner: compare_plans]
 B -->|risk| X[Academic Risk Analyst]
 B -->|knowledge| K[Knowledge Researcher: Chroma search]
 B -->|general| G[General Assistant]
 Q --> X
 R --> X
 X --> K
 P --> Z[Supervisor: evidence-bounded synthesis]
 K --> Z
 G --> Z
 Z --> F[Answer, warnings, plan, citations, execution trace]
```

Note: the flowchart uses static names; the real code implements conditional edges from Supervisor to exactly one approved branch. Planning and replanning always receive a subsequent risk audit. Academic/risk routes optionally retrieve Chroma evidence; policy questions go directly to Knowledge Researcher. A trace records real node completions.

## Key endpoints and options

- `GET /api/agents/status` — installation, agent roles, persistent memory / MCP status.
- `POST /api/agents/run` — complete one request-scoped LangGraph execution.

Example payload (no API key required for this demonstration):

```json
{
  "message": "What if I can take only 12 credit hours and CS201 is unavailable?",
  "provider": "groq",
  "task": "replanning",
  "scenario": {
    "credit_limit": 12,
    "start_term": 6,
    "horizon": 8,
    "unavailable_first_term": ["CS201"]
  },
  "use_llm": false,
  "retrieve_evidence": false
}
```

Expected: `plan.validation.valid=true`, scenario plan complete in term 11, `comparison.changed_courses` nonempty, trace shows `Supervisor -> Scenario Replanner -> Academic Risk Analyst -> Knowledge Researcher (skipped) -> Supervisor`. This is a *test of deterministic specialist tool execution*, not a model routing demo.

Then set `task="auto"` and `use_llm=true` with a configured Groq/OpenRouter key. In the response, look for `route_mode="llm"`, a `Supervisor / LLM route` event and a `Supervisor / LLM synthesis` event. If the LLM returns invalid routing JSON or provider errors, the system transparently uses its rule fallback and records that event. API quota may allow one but not two requests; the answer will then fall back to verified facts.

## Evidence and prompt design

- `supervisor`: selects one of `profile | planning | replanning | risk | knowledge | general` from a strict allowlist. Does not execute code provided by the model.
- `profile`: reads completed, failed and remaining course information from the synthetic catalog.
- `planning`: calls Python `make_plan`, which uses a bounded beam heuristic and `validate_semesters`.
- `replanning`: calls `compare_plans` against default settings and returns actual changed courses.
- `risk`: follows prerequisite dependencies, checks unallocated and idle-term conditions. It does not assert a *proven* delay simply because a course was failed.
- `knowledge`: calls `RagService.search` on the actual Chroma index and returns original cited excerpts. If Chroma is unavailable or not indexed, it records an explicit warning.
- `synthesize`: provides the configured LLM only bounded, structured tool data and source snippets. Instructs it to use tool facts as authoritative and never invent official policies or source IDs; unknown source identifiers are removed. For unavailable LLMs, returns deterministic facts with trace labels.

The trace contains operational facts (which node ran, which tool was invoked, the route selected, the outcome). It **does not** expose model private reasoning or hidden chain-of-thought.

## Important limitations

- A successful Python unit test does not establish that a cloud key is valid or that live model routing works. Those require a local authenticated request.
- LangGraph itself was unavailable from the authoring environment's package registry; the source imports the official package and must be confirmed with `smoke_agents_windows.bat` after `setup_windows.bat`.
- The Chroma dependency has a separate index and first-download requirement. `index_knowledge_windows.bat` exercises that end-to-end on your system.
- LLM answers may still misstate details. The `plan`, `comparison`, `risks` and citation objects in the API response are the authoritative inspectable tool outputs.
- Planning generates verified *feasible* allocations, not a certificate of globally minimal graduation time.
- If the conversation requires memory in a subsequent session, that is not implemented until Phase 6.

## Source code map

- `backend/app/agents/core.py`: primary Supervisor, role nodes, routing, prompt engineering, graph creation and execution.
- `backend/app/agents/api.py`: public endpoints, input validation and graph status.
- `backend/app/agents/cli.py`: **real installed LangGraph** smoke tests with model and retrieval disabled.
- `frontend/src/pages/Agents.tsx`: run workflows, inspect responses and real trace events.
- `frontend/src/pages/Copilot.tsx`: switch between multi-agent, RAG and general chat, show per-message trace.
- `frontend/src/components/MarkdownText.tsx`: safe Markdown rendering with GitHub-flavored Markdown.
