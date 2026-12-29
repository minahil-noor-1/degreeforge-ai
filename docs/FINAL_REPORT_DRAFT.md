# DEGREEFORGE AI

## Multi-Agent Academic Planning and Recovery Studio

**Course:** Agent Based Modeling (AIDE3313)  
**Assignment:** 2 — Scenario-Based Intelligent Agent Analysis  
**Scenario:** Intelligent University Academic Advisor (#1)  
**Student:** [Enter student name]  
**Registration number:** [Enter registration number]

> **Disclosure:** All course catalogs, academic policies and student records in DegreeForge are synthetic demonstrations. No claim is made that these are official UCP rules. This is a reproducible local academic prototype.

### 1. Abstract

DegreeForge AI is a local-first academic advising assistant built with FastAPI, React, TypeScript and Python LangGraph. A primary Supervisor orchestrates specialized profile, memory, policy retrieval, planning, risk analysis and replanning nodes. The system combines a structured curriculum and validated semester scheduling engine with Chroma vector retrieval, optional cloud/local LLM inference, a genuine MCP stdio server and SQLite session/profile memory. The goal is to present academically feasible plans, explain constraints, and revise plans when conditions change without inventing rules or completed tool calls.

### 2. Problem and environment

University students can face prerequisite bottlenecks, failed courses, variable semester offerings, timetable conflicts and workload restrictions. A conventional chatbot can generate plausible but invalid advice. DegreeForge separates language-based request interpretation from deterministic validation. Inputs include an authorized/synthetic student record, available course schedule, fictional policy documents, course dependencies and the student's explicitly saved preferences. Outputs include validated plans, citations, risk indicators, explanations and tool execution traces.

### 3. Agent architecture

The central LangGraph Supervisor performs bounded request routing and answer synthesis. Specialist workflow nodes are Profile Analyst, Memory Analyst, Degree Planner, Academic Risk Analyst, Scenario Replanner and Knowledge Researcher. These are **tool-backed nodes**; not all are independent LLM processes. The Supervisor uses Groq/OpenRouter/Ollama when configured, and labels deterministic fallback explicitly. The complete system diagram is in `docs/ARCHITECTURE_FINAL.md` and `docs/ARCHITECTURE_FINAL.svg`.

### 4. Implemented components

- **LLM and prompts:** Selected Groq, OpenRouter or Ollama model with separate routing and evidence-synthesis instructions. Invalid routes fall back to an allowlisted rule-based path. See `docs/PROMPT_ENGINEERING.md`.
- **Short-term memory:** Recent turns from the selected SQLite conversation session. Follow-up questions retrieve earlier dialogue in that session.
- **Long-term memory:** Durable SQLite preferences persist across a new, independent conversation session. Academic source documents are not user memory.
- **RAG:** Six substantive synthetic academic policy documents are chunked and embedded with Chroma's local MiniLM default embedding function. Retrieved passages include source identifiers, section names and line-number references.
- **MCP:** Official MCP Python SDK client communicates with a separate stdio server exposing five academic tools. MCP validation can be required for planning-related graph workflows.
- **Planning and replanning:** A deterministic bounded search attempts to schedule remaining courses, and an independent validator checks prerequisites, load, semester offerings and timetable conflicts. The algorithm produces validated feasible plans; global shortest-path optimality is **not** claimed.
- **Human oversight and data responsibility:** Academic actions are advisory only. The system uses fictional records, localhost APIs and no write-back to university systems.

### 5. Reproducible synthetic case study

The synthetic degree contains **50 courses**, with **80 credits completed** and **48 remaining** toward **128 total credits**. `CS201` is failed and is a prerequisite for `CS302`, which in turn lies on the path to `SE401` and `SE402`. The default 18-credit plan validates all 48 pending credits and ends in **Semester 9** under the bundled scenario. With a 12-credit cap and `CS201` not offered in Semester 6, the deterministic plan still validates 48 credits but ends in **Semester 11**. These outcomes come from the bundled dataset and planning engine and are *not* general university facts or optimality certificates.

### 6. Evaluation method and evidence

The project contains backend tests and a user-triggered Verification Lab. The Verification Lab records `pass`, `fail` or `skipped` separately for planning, replanning, corpus, memory, LangGraph, Chroma, MCP, LLM and integrated routes. It can export a JSON/Markdown record of the *actual execution on the demonstration computer*.

**Insert evidence after performing the live checks:**

| Requirement | Evidence artifact | Observed result on demonstration machine |
|---|---|---|
| Supervisor with LLM routing | Agent Network trace + exported Verification Lab report | [PASS/FAIL/SKIPPED — fill after live run] |
| RAG retrieval and grounding | Indexed Chroma status and cited source passages | [Fill after live run] |
| MCP protocol call | Terminal `smoke_mcp_windows.bat` + `tools/call` output | [Fill after live run] |
| Short-term memory | Two messages and follow-up in Session B | [Fill after live run] |
| Long-term memory | Preference saved in Session A, recalled in new Session B | [Fill after live run] |
| Planning and replanning | Before/after schedule and validation data | [Fill after live run] |
| Error handling | Disabled or failed provider/MCP/RAG test | [Fill after testing] |

### 7. Limitations

The model provider can rate-limit or remove free models. Local embeddings require a first-use download, and moving to another computer requires recreating the Chroma index. The local memory API is not authenticated for public access. The planning algorithm is not a certified global optimizer. Results are not official academic advice; university counselors must verify consequential decisions.

### 8. Conclusion

DegreeForge demonstrates a primary model-assisted Supervisor connected to RAG, persistent short- and long-term memory, deterministic academic reasoning, structured planning and replanning, and external MCP tools. Rather than judging completion from the appearance of a dashboard, the application makes real execution and evidence visible, enabling reproducible assessment and debugging.

### 9. Sources and technical references

- Attached Assignment 2 PDF — scenario definition and mandatory requirements.
- Project source files: `backend/app/agents/core.py`, `backend/app/academic/engine.py`, `backend/app/mcp_tools/`, `backend/app/rag/`, `backend/app/memory_store.py`.
- Project knowledge files under `knowledge/policies/` (all synthetic and authored for this example).
- Runtime evidence generated **locally** by Verification Lab and smoke tests; attach actual outputs before submission.
