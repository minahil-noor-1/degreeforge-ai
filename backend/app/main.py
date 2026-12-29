from fastapi import Depends, FastAPI
from .public_demo import PUBLIC_DEMO, DemoMiddleware
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .demo_data import DOCUMENTS
from .academic.api import router as planning_router
from .rag.api import router as rag_router
from .agents.api import router as agents_router
from .mcp_tools.api import router as mcp_router
from .memory_api import router as memory_router
from .evaluation.api import router as evaluation_router
from .scheduling.api import router as scheduling_router
from .reporting.api import router as reporting_router
from .academic.catalog import get_catalog
from .academic.engine import make_plan, Options
from .llm import create_chat_reply
from .schemas import ChatRequest, ChatResponse

app = FastAPI(
    title="DegreeForge AI API",
    description="Academic and faculty planning with source-backed visual reports, LangGraph, MCP, RAG and memory.",
    version="0.13.0",
)

app.add_middleware(DemoMiddleware)
app.include_router(planning_router)
app.include_router(scheduling_router)
app.include_router(reporting_router)
app.include_router(rag_router)
app.include_router(agents_router)
app.include_router(mcp_router)
app.include_router(memory_router)
app.include_router(evaluation_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "DegreeForge AI", "phase": "phase-12-unified-scheduling", "public_demo": PUBLIC_DEMO}


@app.get("/api/providers")
def providers(settings=Depends(get_settings)):
    if PUBLIC_DEMO:
        return {"default_provider": "groq", "public_demo": True, "providers": [{"id": p, "name": p.title(), "model": "Disabled in hosted demo", "configured": False, "status": "offline-demo"} for p in ("groq", "openrouter", "ollama")]}
    return {
        "public_demo": False,
        "default_provider": settings.llm_provider,
        "providers": [
            {"id": "groq", "name": "Groq Cloud", "model": settings.groq_model,
             "configured": bool(settings.groq_api_key.strip()),
             "status": "key-present (not validated)" if settings.groq_api_key.strip() else "api-key-required"},
            {"id": "openrouter", "name": "OpenRouter Cloud", "model": settings.openrouter_model,
             "configured": bool(settings.openrouter_api_key.strip()),
             "status": "key-present (not validated)" if settings.openrouter_api_key.strip() else "api-key-required"},
            {"id": "ollama", "name": "Ollama Local", "model": settings.ollama_model,
             "configured": None,
             "status": "local-service-not-checked"},
        ],
    }


@app.get("/api/demo/dashboard")
def demo_dashboard():
    """Dashboard is now derived from the same validated planning engine as the Planner."""
    c = get_catalog()
    result = make_plan(c, Options())
    roadmap = [{
        "semester": term["semester"], "credits": term["credits"],
        "courses": [{"name": course["name"], "code": course["code"],
                     "credits": course["credits"],
                     "tone": "amber" if course["status"] == "retake" else
                             "violet" if course["category"] == "project" else "blue"}
                    for course in term["courses"]],
    } for term in result["semesters"]]
    return {
        "demo": True,
        "student": {
            "name": c.student["name"], "initials": "".join(n[0] for n in c.student["name"].split()[:2]),
            "program": c.program, "semester": c.student["semester"],
            "credits_earned": c.credits_earned, "credits_required": c.policy["credits_required"],
            "cgpa": c.student["cgpa"], "courses_remaining": len(c.pending),
        },
        "momentum": c.student["momentum"], "roadmap": roadmap,
    }


@app.get("/api/demo/documents")
def demo_documents():
    return {"demo": True, "indexed": False, "documents": DOCUMENTS}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, settings=Depends(get_settings)):
    return await create_chat_reply(payload, settings)


FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=str(FRONTEND_DIST), html=True),
        name="frontend",
    )
