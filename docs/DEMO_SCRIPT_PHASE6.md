# Phase 6 Teacher Demonstration (no API key required)

1. Run `smoke_memory_windows.bat`; capture the four `[PASS]` lines as independent proof. The smoke test uses a temporary SQLite database and actual installed LangGraph, with LLM/MCP/RAG disabled so it proves memory behavior alone.
2. Start `run_windows.bat` and open Memory Studio. Create a **synthetic demo profile** with a 12-credit preference and a goal, e.g. "Balance a part-time job with coursework".
3. Open Copilot via Memory Studio. Select **Multi-agent workflow** and ask **"Generate a semester plan"**. The verified plan uses 12 credit hours by default instead of 18; inspect execution trace for `Memory Store: load_sqlite` and `save_sqlite`.
4. Ask **"What was my last question?"** to demonstrate same-session conversational recall.
5. Back in Memory Studio, click **New independent session**. It must initially have zero messages. Return to Copilot, ask **"What is my preferred credit limit?"** and observe **12 credits** retrieved from the same SQLite profile. Then ask **"Generate a semester plan"** and confirm 12-credit planning again.
6. Return to the original session: its conversation remains intact, and the new session's turns are separate. Restart backend and browser and confirm records remain available.
7. Show `GET /api/memory/status`, `GET /api/memory/profiles/{id}` and `GET /api/memory/profiles/{id}/sessions/{sid}/messages` in Swagger to demonstrate durable storage and session boundaries.
8. Show the separate Knowledge Vault indexing/citations and MCP live probe to explain that RAG, MCP and memory are **distinct** technologies.
9. Optionally delete one session or the demo profile from Memory Studio to show user-controlled erasure; confirm its records disappear.

**Never claim the synthetic curriculum is the instructor's real policy pack.** Existing Phase 5 MCP must still pass its separate live smoke test.
