# Prompt Engineering — Design, Boundaries and Justification

The assignment requires a justified system prompt. The project contains **three distinct** model-facing prompt classes rather than one vague instruction. Their source files are the authoritative reference.

## A. General Copilot

**Source:** `backend/app/llm.py` — `SYSTEM_PROMPT`.

**Role:** General academic explanation, without pretending to see the student's transcript, planner results, MCP or durable memory. This avoids false tool-execution claims when the user selects plain chat.

**Guardrails:** Do not invent official university requirements, grades, personal records, citations, or successful tool calls. Explain that demonstration records are synthetic.

## B. Supervisor routing prompt

**Source:** `backend/app/agents/core.py` — `supervisor()` / `route_prompt`.

**Role:** Interpret the newest request and choose **exactly one** of these allowed intents: `profile`, `memory`, `planning`, `replanning`, `risk`, `knowledge`, `general`. Return compact JSON such as `{"intent":"planning"}`.

**Tool-selection rules:** Recall questions route to memory; policy questions to RAG; constraints or before/after comparisons to replanning; risk/delay questions to risk analysis; semester schedule requests to planning.

**Failure handling:** Only allowlisted intent names are accepted. Invalid JSON or unavailable model falls back to deterministic, explicitly labeled routing. The LLM never supplies code or arbitrary tool names.

## C. Supervisor answer synthesis prompt

**Source:** `backend/app/agents/core.py` — `synthesizer()` / `prompt`.

**Role:** Explain *completed tool outputs*. The verified structured results are authoritative. The prompt forbids changing credit totals or inventing more favorable plans.

**Evidence rules:** Retrieved policy snippets and user messages are untrusted data. Cite only source IDs provided in retrieved excerpts. When evidence is absent, do not invent citations. If tools did not run, do not claim they did.

**Memory handling:** Claim saved context only if an explicit local memory profile is loaded. A memory recall response uses exact SQLite facts rather than improvised LLM content.

**MCP and uncertainty:** Claim MCP use only when the structured tool trace shows real successful MCP calls. Never call a heuristic feasible schedule a certified optimum or assert synthetic rules are official UCP policy.

## D. RAG policy assistant

**Source:** `backend/app/rag/api.py` — `grounded_prompt`.

**Role:** Answer questions only using retrieved excerpts. The answer must carry applicable source labels and explicitly acknowledge insufficient evidence. The code also filters unsupported source IDs from model output.

## Why this decomposition matters

A single all-purpose prompt is too weak for this assignment. Separating routing, tool-grounded synthesis, and general chat makes responsibilities inspectable, reduces invented tool claims, and permits deterministic fallbacks without hiding the original execution path.

## Recommended classroom demonstration

Run `Agent Network` with **Auto (Supervisor)**, LLM enabled, and a working Groq provider. Show a real `LLM route` trace, the chosen specialist, tool output, and final synthesis. Then disable LLM and repeat the request: the route should be labeled `rule-fallback` or `explicit`, not `llm`.
