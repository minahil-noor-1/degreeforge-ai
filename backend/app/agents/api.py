"""Agent inspector and bounded multi-specialist workflow API."""
from fastapi import APIRouter, Depends
from ..config import get_settings
from .core import AgentRequest, execute_workflow
from ..mcp_tools.client import is_installed
from ..memory_store import MemoryStore

router = APIRouter(prefix="/api/agents", tags=["LangGraph Agent Orchestration — Phase 6"])


@router.get("/status")
def status():
    try:
        import langgraph  # noqa: F401
        installed = True
    except ImportError:
        installed = False
    return {"framework": "LangGraph", "installed": installed, "primary": "Supervisor",
            "specialists": ["Profile Analyst", "Memory Analyst", "Knowledge Researcher", "Degree Planner",
                            "Academic Risk Analyst", "Scenario Replanner", "Faculty Scheduling Analyst"],
            "tool_paths": ["Synthetic academic catalog", "Deterministic validated planning", "Read-only faculty timetable validation", "Persistent policy Chroma search"],
            "short_term_history": "SQLite-backed session turns (only with profile/session selection)",
            "persistent_memory": True, "mcp_connected": False,
            "memory_backend": "SQLite; local single-user demonstration", "mcp_installed": is_installed(), "mcp_transport": "stdio (on demand)"}


@router.post("/run")
async def run(payload: AgentRequest, settings=Depends(get_settings)):
    return await execute_workflow(payload, settings)
