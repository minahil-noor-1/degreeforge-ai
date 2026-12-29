"""Real MCP v2 stdio server. Never print to stdout (reserved for JSON-RPC)."""
from __future__ import annotations

from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import logic

mcp = MCPServer('DegreeForge Academic Rules',
                instructions='Read-only validation tools for a synthetic university degree curriculum.')


def _checked(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool(structured_output=True)
def check_prerequisites(course_code: str, term: int = 6) -> dict[str, Any]:
    """Verify a course's prerequisites and offering from the synthetic transcript."""
    return _checked(logic.course_prerequisites, course_code, term)


@mcp.tool(structured_output=True)
def validate_credit_limit(course_codes: list[str], max_credits: int = 18) -> dict[str, Any]:
    """Compute semester credits and verify maximum load, without changing records."""
    return _checked(logic.credit_limit, course_codes, max_credits)


@mcp.tool(structured_output=True)
def get_course_offerings(term: int, eligible_only: bool = False) -> dict[str, Any]:
    """List synthetic courses offered in a term, optionally filtered by prerequisites."""
    return _checked(logic.course_offerings, term, eligible_only)


@mcp.tool(structured_output=True)
def check_schedule_conflicts(course_codes: list[str]) -> dict[str, Any]:
    """Check actual timetable overlaps between specified synthetic courses."""
    return _checked(logic.schedule_conflicts, course_codes)


@mcp.tool(structured_output=True)
def validate_semester_plan(semesters: list[dict], credit_limit: int = 18,
                           start_term: int = 6, horizon: int = 8,
                           unavailable_first_term: list[str] | None = None) -> dict[str, Any]:
    """Independently validate all allocations, prerequisites, offerings, timetable and load."""
    return _checked(logic.plan_audit, semesters, credit_limit, start_term, horizon, unavailable_first_term)


if __name__ == '__main__':
    mcp.run(transport='stdio')
