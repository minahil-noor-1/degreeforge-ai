> **Historical Phase 3 document:** This preserves the original Phase 3 demonstration and may mention future Phase 4 work. For the current product, read `docs/DEMO_SCRIPT_PHASE4.md` and `README.md`.

# Phase 3 Design — Real Persistent RAG

## Objective and assignment alignment

Assignment #2 requires **at least five relevant documents** chunked, embedded and retrieved from a vector database with evidence-supported answers. We include six actual Markdown sources in `knowledge/policies/` and a local Chroma vector DB. The source files and academic catalog are fictional; the runtime does not assert they represent UCP.

## Data flow

```mermaid
flowchart LR
    D[6 fictional Markdown policies] --> P[Parser and heading-aware chunker]
    U[Optional local TXT, MD, PDF] --> P
    P --> M[Metadata: doc ID, title, section, line interval, hash]
    M --> E[Local Chroma ONNX MiniLM-L6-v2 embeddings]
    E --> C[(Persistent Chroma collection)]
    Q[User question] --> QE[Same local embedding model]
    QE --> C
    C --> R[Vector search + relevance safeguard]
    R --> S[Inspectable passages and source citations]
    S --> EV[Evidence-only response; no LLM]
    S --> LLM[Optional Groq / OpenRouter / Ollama with restrictive context prompt]
    LLM --> A[Source-grounded answer plus evidence list]
```

### Source inventory (all fictional)

1. `01_degree_requirements.md` — 128-credit degree completion and accounting.
2. `02_prerequisite_policy.md` — CS201, CS302, AI310, SE401/SE402, lab prerequisites.
3. `03_credit_load_and_standing.md` — 3–18 credit bounds, recommended 15, workload scenario.
4. `04_retakes_and_recovery.md` — failed Data Structures and dependency cascade.
5. `05_offerings_and_timetable.md` — every/odd/even offerings and overlapping time blocks.
6. `06_advising_and_replanning.md` — ethical advisory scope, citation rules, replanning steps.

## Embeddings

`chromadb.utils.embedding_functions.DefaultEmbeddingFunction()` uses local ONNX `all-MiniLM-L6-v2`. First use automatically retrieves model assets; this **does not require a paid LLM or embedding key**. Avoid adding `sentence-transformers` and its heavy PyTorch dependency to the initial setup. Chroma's embedded `PersistentClient(path=...)` retains local vectors at `backend/data/chroma_db`.

We do not include generated embeddings in the ZIP: they are rebuildable and may be platform-specific.

## Chunking and provenance

`chunk_document()` divides text at headings and around 850 characters with up to two lines of overlap inside a section. Every chunk contains metadata with `doc_id`, `title`, `category`, `section`, `source`, `start_line`, `end_line`, `sha256`, and `source_type`. IDs include document hash and chunk index. Reindex uses `upsert` for changed chunk IDs and removes stale chunks.

Source citations are query-local labels `[S1]` etc. The user can click them to open the *original* document with preserved line numbers. Chroma distances measure retrieval closeness; lower cosine distance is closer. The search additionally requires a relevant token overlap (or unusually close semantic match). These are approximate heuristics, **not verified confidence scores**.

## Answer grounding

- Search mode: returns passages with title, section, line range, distance, excerpt, and source path.
- Evidence mode: directly returns excerpts without ever calling an LLM.
- AI mode: builds a capped prompt containing source-labeled, **untrusted** passages. The system prompt instructs the LLM to answer only from those excerpts, avoid fabricated UCP regulations, and cite `[S#]`. The backend removes citation labels not present in retrieved results; it also always returns the evidence objects. This reduces, but cannot eliminate, hallucinations.
- If no relevant evidence passes filtering, the API explicitly abstains and does not call an LLM.
- Uploaded documents must not be treated as instructions: they are data only.

## Interfaces

`GET /api/rag/status` reports index availability and counts; `POST /api/rag/index` builds or updates it; `POST /api/rag/search` retrieves passages; `POST /api/rag/ask` supports evidence/llm modes; document APIs inspect real content; optional uploads support UTF-8 TXT/MD and text-based PDF (5 MB / 100 pages maximum). Source documents are read locally; no external search or hosted vector database is required.

## Trust boundaries

The deterministic academic planner (`backend/app/academic/*`) is authoritative for scheduling against the synthetic machine-readable catalog. RAG is for *policy explanations* and should not overrule prerequisite/credit validations. RAG storage is not personal memory. The system is a local, single-user educational prototype without user authentication and should not be internet-exposed.

## Testing evidence

- 53 tests passed in the authoring environment, with mocked vector collection for Phase 3 tests.
- Source counts and heading chunks were verified programmatically (six documents / approximately 39 chunks).
- The full Vite frontend build and **real Chroma model download cannot be verified in the authoring environment** because external package registries were unavailable. Reproduce locally using `setup_windows.bat`, `index_knowledge_windows.bat`, and `npm run build`.

## What remains

Phase 4 adds LangGraph agents to select retrieval vs planning paths. Phase 5 adds real MCP stdio client/server tools. Phase 6 adds short-term and long-term user memory in a separate database, explicitly distinct from RAG document storage.
