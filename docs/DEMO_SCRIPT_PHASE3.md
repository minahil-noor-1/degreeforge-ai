> **Historical Phase 3 document:** This preserves the original Phase 3 demonstration and may mention future Phase 4 work. For the current product, read `docs/DEMO_SCRIPT_PHASE4.md` and `README.md`.

# Teacher Demonstration — Phase 3 (4–6 minutes)

**Before the demonstration:** Run `setup_windows.bat`, `index_knowledge_windows.bat`, and `run_windows.bat`. Ensure Chroma's first-time ONNX embedding model assets downloaded successfully. Do not present the isolated fake-Chroma unit tests as live model integration.

## 1. Prove six real source documents exist

Open **Knowledge Vault**. Show the six real policy documents, title/categories, per-document chunk counts, and **Read source** preview with line numbers. Show the `knowledge/policies/` files in VS Code. Explain that they are deliberately fictional to avoid fabricated university regulations.

## 2. Demonstrate indexing and persistence

Press **Update knowledge index** and show the number of unchanged chunks. Quit/restart the backend and show the index still has embedded chunks. It should not re-download/re-embed the unchanged documents. Show the folder `backend/data/chroma_db` as persistent storage.

## 3. Semantic search with citations

Set **Search** and ask:

> What are the prerequisites for Algorithms CS302?

Observe retrieved results with `[S1]`, document title, section, line numbers, and distance. Click a hit to open the original document and verify that `CS302` requires passed `CS201` in a *previous* semester.

## 4. Evidence-only answer without API key

Set **Evidence** and ask:

> Why can a failed Data Structures course delay Final Year Project II?

Show the direct source excerpts. Explain that this mode **does not call Groq or any other LLM**. The syllabus knowledge comes from local Chroma retrieval.

## 5. LLM synthesis (if cloud key is available)

Set **AI answer** and choose Groq in Settings or Copilot. Ask:

> What is the academic recovery pathway from Data Structures CS201 to Final Year Project II SE402?

Show the response and cite cards. Open source excerpts and compare for correctness. Explain that **only this synthesis step calls the LLM**; the embeddings and retrieval remain local.

If a 404/401/429 occurs, verify the Groq model/key/quota and retry with Evidence mode. Do not claim this step succeeded if no live provider answer appears.

## 6. Test abstention

Ask:

> What is the confirmed minimum CGPA for academic probation at UCP?

The documents do not supply an official UCP probation rule. The correct outcome is an explicit limitation, **not** a fabricated university requirement. Some retrieved passages may mention that probation thresholds are *not defined*; explain this distinction.

## 7. Connect with Phase 2 planning

Open Degree Planner. Change from 18 to 12 credits or exclude CS201 in the first semester. Explain that the Python engine, not the RAG system, computes and validates schedules. The policy text and vector search explain constraints; they do not silently replace the structured rules.

## 8. Show tests and remaining assignment work

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Expected **53 passed** in the included suite. Demonstrate actual Chroma separately with `index_knowledge_windows.bat`. Explicitly state that LangGraph agents, MCP and long-term memory are not yet implemented.
