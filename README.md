> **Phase 5 public hosting:** See [DEPLOY_RENDER.md](DEPLOY_RENDER.md) for the free Render Docker demo, temporary visitor workspaces and offline capabilities. For the original local Windows workflow, follow the instructions below.

# DegreeForge AI | ABM Assignment 2

Academic AI coursework by Minahil Noor. This repository candidate is prepared from the submitted application source archive. The full original documentation follows below.

## Reproduce locally (Windows)

1. Install the Python and Node.js versions required in the original README.
2. Run `setup_windows.bat` in the project root.
3. Run `run_windows.bat`. Consult the original README for ports, optional API settings and verification.
4. Never commit a populated `.env` or private runtime records. No API credential is bundled.

Obsolete temporary tunnel launcher and URL files were omitted. Use the local launch instructions instead.

Review coursework sharing permissions, collaborator credits, datasets, and documentation before making the repository public. No new open-source license has been granted. This snapshot has not been redeployed or re-experimented as part of portfolio preparation.

---

# DegreeForge AI

**Local Academic Planning, Faculty Scheduling & AI Intelligence Workspace**  
**Developed by Minahil Noor**  
**Version:** v0.13 (Windows-focused source distribution)

DegreeForge AI is a local, single-workspace application for student degree planning, prerequisite analysis, faculty/room timetable scheduling, saved plans, reporting, and optional AI assistance. It uses a **React + TypeScript (Vite) frontend** and a **Python FastAPI backend**, with LangGraph, an MCP subprocess, Chroma RAG, and local SQLite storage.

The bundled university, student, faculty, policy and timetable records are **synthetic demonstration data**, not official university records. The system produces rule-validated feasible schedules, not mathematically proven globally optimal schedules.

> **No login, account, cloud database, Docker, or paid hosting is required for local use.** An internet connection is required for the initial dependency downloads, the first RAG embedding-model download, and cloud-based LLM calls.

## 1. Prerequisites

Install these on the **Windows 10/11** computer where you want to run the project:

| Software | Recommended version | Required? | Purpose |
| --- | --- | --- | --- |
| **Python** | **3.12** recommended (3.11 also suitable) | Yes | Runs FastAPI, planning, scheduling, LangGraph and MCP |
| **Node.js + npm** | Node.js **22.12+** or **24 LTS** | Yes | Installs and runs the React/Vite frontend |
| **Visual Studio Code** | Current stable release | No, but recommended | Convenient editing and terminal access |
| Internet connection | For first installation | Yes during setup | Downloads Python/npm packages; Chroma downloads its local embedding model when indexing |
| **Groq** or **OpenRouter** API key | Free-tier key, subject to provider limits | Optional | Enables live cloud AI chat, LLM routing and grounded synthesis |
| **Ollama** | Compatible local installation and downloaded model | Optional | Alternative to cloud LLMs |

Official installation websites: [Python](https://www.python.org/downloads/), [Node.js](https://nodejs.org/), [VS Code](https://code.visualstudio.com/).

**Check software after installation:** Open PowerShell and run:

```powershell
python --version
node --version
npm --version
```

If Python is managed by the Windows Python launcher, `py --version` and `py -0p` are also useful. If several Python versions are installed, the supplied `setup_windows.bat` uses `py -3` and may choose the newest Python 3 version. Python 3.12 is the preferred choice for a new environment; you can select it explicitly with `py -3.12 -m venv backend\.venv` **before** running setup.

## 2. Required project files

The top-level project should look similar to:

```text
 degreeforge-ai/
 ├── backend/
 │   ├── app/                         # FastAPI, planning, scheduling, RAG, agents, MCP
 │   ├── data/
 │   │   ├── academic_demo.json       # REQUIRED synthetic student/curriculum data
 │   │   └── faculty_demo.json        # REQUIRED synthetic teaching/rooms data
 │   ├── requirements.txt            # REQUIRED Python packages
 │   ├── pytest.ini                  # Test configuration
 │   └── tests/                      # Automated checks
 ├── frontend/
 │   ├── src/                        # REQUIRED React/TypeScript UI
 │   ├── public/                     # Frontend assets
 │   ├── package.json                # REQUIRED frontend packages and commands
 │   ├── index.html
 │   ├── vite.config.ts
 │   └── tsconfig*.json
 ├── knowledge/
 │   └── policies/                   # Six bundled academic policy .md files
 ├── docs/                            # Reference and assignment documentation (optional at runtime)
 ├── scripts/                         # Developer/source checks (optional at runtime)
 ├── .env.example                     # Safe template for local configuration
 ├── .gitignore
 ├── README.md
 ├── setup_windows.bat                # FIRST-TIME SETUP
 └── run_windows.bat                  # START THE APP
```

**Do not delete the files inside the required folders just because they are not visible in Windows Explorer's top-level view.** In particular, the two JSON data files and the six `knowledge/policies/*.md` files are needed for the bundled demonstrations.

### Files you can safely omit from a clean source distribution

- `.pytest_cache/`, `__pycache__/`, `verification_results/`: generated test artifacts.
- `backend/.venv/` and `frontend/node_modules/`: dependencies regenerated by setup; do not move an existing Python virtual environment to a different Windows machine.
- `frontend/dist/`: generated by `npm run build`; not required to run the local development server.
- Older `smoke_*.bat`, `verify_phase*.bat`, and all `*_unix.sh` scripts: **not required to launch** the application. Their absence only removes convenient testing/Unix launch shortcuts.
- `START_HERE.txt`: optional if this README is included.

The `docs/` and `scripts/` folders are useful to retain, especially when presenting or modifying the project, but the normal launch scripts do not require them.

### Private or persistent data: keep separate

- `.env` may contain **private API keys**. Never publish it or send it to classmates. Provide `.env.example` instead.
- Generated `backend/data/*.sqlite3` databases hold saved plans, faculty preferences, and memory. They are **not needed for a clean installation**, but preserve them if you want to retain existing work.
- `backend/data/chroma_db/` is the generated local RAG index. You can rebuild it on a new computer.
- `knowledge/uploads/` may contain personal uploaded documents. Exclude them from a public source ZIP unless explicitly authorized.

## 3. First-time installation (recommended)

1. Extract the project ZIP. Ensure `degreeforge-ai` is the folder containing `setup_windows.bat` and `run_windows.bat`.
2. Open this folder in VS Code (**File → Open Folder**), or open it using File Explorer.
3. Double-click **`setup_windows.bat`** and let it finish. It will:
   - create `backend/.venv` if missing;
   - install packages listed in `backend/requirements.txt`;
   - install frontend npm dependencies inside `frontend/node_modules`;
   - copy `.env.example` to `.env` if `.env` does not already exist.
4. Look for **`[SUCCESS] All setup steps completed.`** If installation fails, review the **first actual error** rather than the last line.
5. Edit the root `.env` only if you want live LLM features (see below).
6. Double-click **`run_windows.bat`**.
7. Keep the two command windows (backend and frontend) open, then open [http://127.0.0.1:5173](http://127.0.0.1:5173).

The backend API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and its health check at [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health).

**Normal daily use:** After the first successful installation, run **`run_windows.bat`**. You do **not** need to repeat setup every time.

**Stopping the application:** Press `Ctrl+C` in each server window, or close both windows. The application will not be running when these servers are closed.

## 4. Optional: Enable cloud AI (Groq / OpenRouter)

The main planning and scheduling features work **without an API key**. A key is needed for live model-generated answers and LLM-based Supervisor decisions.

Open the root `.env` file and enter your own key. Example:

```dotenv
LLM_PROVIDER=groq
GROQ_API_KEY=YOUR_GROQ_API_KEY
GROQ_MODEL=openai/gpt-oss-120b

# Optional second provider:
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free

# Optional local provider (requires Ollama running):
OLLAMA_MODEL=qwen3:4b
OLLAMA_BASE_URL=http://127.0.0.1:11434/v1
APP_ENV=development
```

Generate a key at [Groq Console](https://console.groq.com/keys) or [OpenRouter](https://openrouter.ai/keys). Model access, free-tier quotas, and available model identifiers can change; verify them in the provider's dashboard if an API call fails. Restart the **backend server** after editing `.env`.

**Do not paste API keys into frontend source code, commit them to Git, or distribute your `.env` file.**

## 5. Initialize the knowledge database (RAG)

This step is required to demonstrate semantic retrieval and evidence-grounded answers, but not for ordinary degree planning and faculty scheduling.

1. Start the application.
2. Open the **top-right workspace menu → Knowledge Sources**.
3. Choose **Build index now** to index the six bundled synthetic policy documents.
4. Wait for the first download of the local embedding model to finish. Later uses can reuse the stored index.
5. Search for a question such as **“What prerequisite does Algorithms CS302 require?”** and inspect the cited document lines.

If you deleted the older indexing batch file, use these PowerShell commands instead:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.rag.cli --smoke
```

This tests actual Chroma retrieval and source citations. Internet is needed the first time the embedding model is downloaded.

## 6. Using DegreeForge AI

- **Overview:** degree progress, credit totals, academic risks, and quick entry points.
- **Planning Studio → Plan Builder:** edit semester course placements, validate academic rules, save versions, and compare plans.
- **Planning Studio → Scenario Lab:** test changes to credit limits and course availability.
- **Planning Studio → Dependencies:** explore prerequisite relationships.
- **Planning Studio → Teaching Schedule:** allocate teachers and rooms, generate/validate schedules, configure faculty preferences, filter assignments, and print teacher/cohort/room timetables.
- **Insights & Reports:** academic progress charts, faculty workloads, preference metrics, room utilization, CSV and PDF reports.
- **Ask AI / Copilot:** general LLM chat, document-grounded answers, or agent workflows; cloud mode needs a configured API key.
- **Top-right workspace menu:** knowledge, local profiles/memory, provider settings, agent inspector and developer verification.
- **Appearance & Help:** Light/Dark/System mode and context-specific usage instructions.

For a useful faculty reporting demonstration, first open **Teaching Schedule**, use **Fill open slots** to schedule the synthetic 96 weekly meetings, validate, and **Save workspace**. Then review Insights & Reports.

## 7. Tests and verification (no old batch files needed)

Open **PowerShell** in the project root. To run backend regression tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

To verify the frontend build:

```powershell
cd ..\frontend
npm run build
```

To test the real MCP and LangGraph integrations **without needing the older smoke batch files**:

```powershell
cd ..\backend
.\.venv\Scripts\python.exe -m app.mcp_tools.cli
.\.venv\Scripts\python.exe -m app.agents.cli
.\.venv\Scripts\python.exe -m app.memory_cli
```

For the real RAG index/retrieval test:

```powershell
.\.venv\Scripts\python.exe -m app.rag.cli --smoke
```

For the live cloud LLM, use the application's **Developer Verification** screen with a correctly configured key. **Passing unit tests alone does not prove that the live external service is working.**

## 8. Transfer the project to another computer

**Clean installation (recommended when sharing):** Copy the source folders and files listed in Section 2, **excluding** `.env`, `backend/.venv`, `frontend/node_modules`, `.pytest_cache`, generated databases, and personal uploads. On the new Windows computer, install Python and Node.js, run `setup_windows.bat`, configure a new `.env` if needed, and run `run_windows.bat`. Rebuild the RAG index if that functionality is needed.

**Preserve existing work:** Back up the SQLite files in `backend/data/` and any authorized uploads before moving the project. Restore the saved databases only when the application is stopped. Avoid copying an active/open database. Regenerate the Chroma index if portability or model compatibility causes problems.

**For GitHub:** Publish only the safe source. Retain `.gitignore`; check `git status` before committing to ensure `.env`, API keys, databases, caches, and uploads are not included. Consider keeping `frontend/package-lock.json` generated by npm for reproducible installations.

## 9. Troubleshooting

| Symptom | What to check |
| --- | --- |
| `python` / `py` not recognized | Install Python, reopen PowerShell, verify PATH and launcher |
| `node` / `npm` not recognized | Install Node.js, reopen PowerShell |
| Setup succeeds for Python but fails for npm | Ensure internet access; rerun setup; check the first npm error |
| `backend/.venv` missing on a new PC | Run `setup_windows.bat`; do not reuse a virtual environment copied from another PC |
| `Frontend dependencies are missing` | Run `setup_windows.bat` to install `frontend/node_modules` |
| Browser shows a blank page | Check the Vite terminal for errors and run `npm run build` from `frontend` |
| **Backend disconnected** | Check the FastAPI terminal and open `http://127.0.0.1:8000/api/health` |
| Port `5173` / `8000` already in use | Close an old running copy of the app before restarting |
| Groq/OpenRouter errors | Confirm the key and model in `.env`, internet connection, account quotas, and backend logs |
| RAG shows no sources | Build the index; ensure `knowledge/policies/` exists and contains the six documents |
| Saved schedules disappeared on another PC | SQLite databases are local; copy them separately if you want to retain prior work |
| Frontend fails a strict TypeScript check | Run `npm run build` and fix the **first** TypeScript error; do not disable strict type checking |

## 10. Important boundaries

- This is a **local, single-workspace demo**, without authentication or separate accounts.
- The bundled data is fictional. Do not treat generated academic guidance as official institutional rules.
- **Avoid exposing the raw backend publicly** without additional protection: a remote visitor could operate locally writable features.
- MCP, RAG, LLM routing and saved memory are distinct integrations. Verify each independently when demonstrating the assignment.
- Printing and AI recommendations do not replace human approval for academic or scheduling decisions.
- No subscription is required for normal local operation, but third-party AI services may impose changing usage limits.

---

**Developer:** Minahil Noor  
**Project:** DegreeForge AI — Local Academic Intelligence Workspace
