# DegreeForge AI — Final System Architecture

**Selected assignment scenario:** Intelligent University Academic Advisor (Scenario #1). One primary Python Supervisor Agent orchestrates six specialized tool-backed nodes. The application is local-first. All course data, student records and university policies are synthetic.

```mermaid
flowchart TB
    U[Student / Teacher] --> UI[React + TypeScript / FastAPI]
    UI --> SUP[Primary Supervisor Agent / LangGraph]
    SUP --> LLM[Groq / OpenRouter / optional Ollama]
    SUP --> PROF[Profile Analyst]
    SUP --> PLAN[Degree Planner]
    SUP --> RISK[Risk Analyst]
    SUP --> REPLAN[Scenario Replanner]
    SUP --> KNOW[Knowledge Researcher]
    SUP --> MEM[Memory Analyst]
    PROF --> CAT[(50-course structured catalog)]
    PLAN --> ENGINE[Deterministic academic planning & validation]
    RISK --> ENGINE
    REPLAN --> ENGINE
    ENGINE --> CAT
    PLAN --> MCPCLIENT[MCP client / stdio]
    REPLAN --> MCPCLIENT
    RISK --> MCPCLIENT
    MCPCLIENT --> MCPSERVER[MCP server / separate process]
    MCPSERVER --> ENGINE
    KNOW --> CHROMA[(Chroma local vector index)]
    CHROMA --> POLICIES[6+ policy files / local embeddings]
    MEM --> SQLITE[(SQLite profiles + conversation turns)]
    SUP --> SQLITE
    UI --> GRAPH[Interactive course dependency graph]
    GRAPH --> CAT
    UI --> VERIFIER[Verification Lab / runtime evidence]
```

## Decision lifecycle

1. **Interpretation:** The Supervisor reads the latest question and, when explicitly selected, a stored memory profile and current session turns. If model-assisted routing is enabled, the LLM chooses one allowlisted intent. Invalid/unavailable model decisions fall back to transparent, rule-based routing.
2. **Tool choice:** The chosen graph route invokes the appropriate deterministic tool or persistent source. The LLM cannot edit prerequisites, academic policy or a timetable.
3. **Evidence retrieval:** RAG retrieves from Chroma; source IDs, document titles and line numbers are returned. Untrusted uploaded documents never become instructions.
4. **Planning & replanning:** The academic engine computes feasible allocations, and the independent validator checks prerequisites, offerings, credit limits, timetable conflicts and schedule completion. Changing a course offering or credit-hour cap triggers an auditable new plan.
5. **MCP audit:** When enabled for a planning-related route, an actual MCP client subprocess session lists tools and calls the independent `validate_semester_plan` and `check_prerequisites` tools. Failed mandatory MCP validation rejects the workflow; it is not relabeled as success.
6. **Synthesis:** The Supervisor composes an evidence-bounded answer using the LLM when allowed, or a deterministic explanation otherwise. Trace metadata reveals which path was used.
7. **Memory:** The SQLite store keeps selected profiles and turns across sessions; general chat remains ephemeral. Chroma is **not** a user memory database.

## Five exposed MCP server tools

- `check_prerequisites`
- `validate_credit_limit`
- `get_course_offerings`
- `check_schedule_conflicts`
- `validate_semester_plan`

All tools are read-only with respect to academic data. A real `tools/list` and `tools/call` exchange is visible via Agent Network and Verification Lab.

## Security and uncertainty boundaries

- Runtime API is localhost-only by default; no multi-user authentication or authorized academic-record integration exists.
- SQL queries are parameterized; API keys are configured in backend `.env`, never displayed in frontend.
- Document uploads are size/format constrained; uploaded content is treated as untrusted.
- MCP, RAG, LLM and agent status are **not** inferred from package installation alone.
- The planner is a bounded heuristic, not a proof of the globally earliest possible graduation.
