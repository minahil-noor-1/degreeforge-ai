# Phase 7 Evaluation Methodology

## Purpose

Do not confuse **implementation**, **unit test pass**, **package availability**, and **successful live integration**. They are different levels of evidence. The Verification Lab records actual outcomes of local runtime checks. It does not fabricate a green status for disabled or missing external components.

## Verification matrix (12 checks)

| ID | Requirement | What is actually tested | Runs automatically? |
|---|---|---|---|
| curriculum | Correct structured data | 50-course DAG + 80+48=128 synthetic credits | Yes |
| planning | Planning correctness | Validates all 48 credits and full semester schedule | Yes |
| replanning | Change response | Valid 12-credit scenario and unavailable CS201; moves courses | Yes |
| rag_corpus | Source documents | Six substantive local synthetic policies | Yes |
| memory | Short/long-term persistence | Temporary SQLite DB, fresh connection, new session isolation | Yes |
| agents | Actual agent execution | Runs LangGraph planning task, validates trace and course allocation | Opt-in |
| rag | Actual retrieval | Queries existing persistent Chroma index and verifies citations | Opt-in |
| mcp | True MCP protocol | Starts stdio server, tools/list, tools/call and independent plan audit | Opt-in |
| llm | Provider connectivity | Submits one real Groq/OpenRouter/Ollama request | Opt-in; may use quota |
| agent_mcp | Combined graph/tool | Runs LangGraph with MCP audit **enabled** | Opt-in, requires agents + mcp pass |
| agent_rag | Combined graph/knowledge | Runs Knowledge Researcher through LangGraph, checks citations | Opt-in, requires agents + rag pass |
| agent_llm | Real Supervisor LLM decision | Runs auto-routed agent workflow, requires `route_mode=llm`, plan validation | Opt-in, requires agents + llm pass; may use additional quota |

### Semantics

- `pass` — this check completed and asserted the specified observable result.
- `fail` — an attempted check failed. The returned evidence describes the error; there is **no fake fallback success**.
- `skipped` — this check was not attempted, or its prerequisite (e.g. indexed Chroma) was missing. It is **not** a pass.
- `fully_verified` — true only when **all 12 checks** are `pass`. This is still runtime testing, not an external audit or a guarantee of academic policy correctness.

## Execution settings

The evaluator does not store new conversations in the user's memory database. Instead it creates and removes a temporary SQLite database for the memory check. It does not mutate the curriculum or auto-build a Chroma index. MCP connects to a temporary on-demand stdio server. Live LLM tests explicitly require selecting a provider and enabling API calls.

### Suggested test order

1. Run default suite (`python -m app.evaluation.cli`) without optional SDKs or API keys.
2. Index the six documents in Knowledge Vault, then run with `--rag`.
3. Run with `--agents`, then `--mcp` (and both together).
4. With a working API key, run `--llm --provider groq` (and all other options together).
5. Save JSON/Markdown report and screenshots of **actual** MCP/Agent/RAG traces.

### Negative test examples

- Force a 3-credit limit and a deliberately short planning horizon; system should return valid **partial** scheduling, not false completion.
- Exclude `CS201` in the next term; inspect why subsequent courses are shifted.
- Disconnect the internet; cloud LLM calls should fail clearly while deterministic planning still works.
- Clear/omit the Chroma index; evidence-grounded Q&A should indicate insufficient evidence, not invented citations.
- Do not select a memory profile/session; the general chat must not claim knowledge of stored user history.

### Reproducibility

The source ZIP excludes `.env`, installed packages, Chroma binary index and SQLite user memory. Bring your `.env` key separately. On a new computer, run `setup_windows.bat`, create the Chroma index, and rerun the live integration checks. A green test on one system does not transfer automatically to another.
