"""Read-only MCP inspection endpoints; requests invoke genuine client/server subprocess."""
from fastapi import APIRouter, HTTPException

from .client import MCPUnavailable, MCPToolFailed, is_installed, probe

router = APIRouter(prefix='/api/mcp', tags=['MCP Academic Tools — Phase 5'])


@router.get('/status')
def status():
    return {'sdk_installed': is_installed(), 'transport': 'stdio', 'tools_declared': [
        'check_prerequisites', 'validate_credit_limit', 'get_course_offerings',
        'check_schedule_conflicts', 'validate_semester_plan'],
        'connected': False, 'note': 'The subprocess starts on demand; use POST /probe for a live MCP call.'}


@router.post('/probe')
async def run_probe():
    try:
        return await probe()
    except (MCPUnavailable, MCPToolFailed) as exc:
        raise HTTPException(503, str(exc)) from exc
