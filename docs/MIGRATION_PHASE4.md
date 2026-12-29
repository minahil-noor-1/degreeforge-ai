# Migrating existing Phase 3 project to Phase 4

1. Stop both VS Code/Windows terminal servers.
2. Back up the `degreeforge-ai` project root.
3. Extract the **full Phase 4 ZIP**, then copy the *contents* of its `degreeforge-ai` directory over the existing project's matching source files.
4. Do not delete the old root `.env`; your Groq and OpenRouter keys stay there. Do not replace `backend/.venv`, `frontend/node_modules`, or `backend/data/chroma_db` / `knowledge/uploads` unless you specifically intend to reset local data.
5. Re-run **`setup_windows.bat`**. This time it adds Python `langgraph` plus frontend `react-markdown` and `remark-gfm`.
6. Run **`smoke_agents_windows.bat`**. This exercises real LangGraph without requiring an LLM provider or Chroma indexing. Confirm `[PASS]` results.
7. Run **`index_knowledge_windows.bat`** only if your Phase 3 index is not ready or you have updated policies.
8. Run **`run_windows.bat`** and open `http://127.0.0.1:5173`.
9. Go to **Agent Network**, run the *Create degree plan* example with LLM unchecked. Verify the route/trace, numeric metrics, and `validation.valid`.
10. Run the **Replan for 12 credits** example, check **Exclude CS201**, run again, and compare results.
11. Enable a configured cloud LLM to see genuine model routing + synthesis. The LLM consumes provider quota; `openrouter/free` can use a different model between calls.
12. Check Knowledge Vault's AI answer and Copilot: `**double asterisks**` should now be **rendered as bold**, not displayed literally. Headings, lists, code spans, fenced blocks and GitHub-flavored tables are also rendered.

### When changing computers

Copy **source code only**, not `.venv` and `node_modules`; they are installed per computer. Add `.env` privately. If you copy the existing vector index, beware of Python/Chroma version compatibility; rebuilding the local synthetic corpus is safer. Chroma's MiniLM embedding model can be downloaded once per new device.

### Troubleshooting

- **LangGraph unavailable (503)** → rerun `setup_windows.bat`, inspect the first pip error. The Python version should normally be 3.11/3.12.
- **Markdown text still shows `**`** → ensure `npm install` completed and refresh/restart the frontend; verify the code imported `MarkdownText`.
- **Policy retrieval unavailable** → run `index_knowledge_windows.bat`, check six policies indexed; LLM provider configuration cannot fix a missing Chroma index.
- **Groq 401/404/429** → confirm `.env` key and `GROQ_MODEL`, restart backend and review `docs/PROVIDER_TROUBLESHOOTING.md`.
- **No LLM execution in trace** → route explicit or LLM toggle off, missing API key, or provider failure. Select `Auto (Supervisor)`, turn on LLM and use a valid key; inspect `route_mode`.
