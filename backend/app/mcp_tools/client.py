"""Real subprocess MCP client; no HTTP substitute, no fake tool results.

The child is launched using sys.executable so the backend venv is reused on
Windows and Linux, with cwd fixed to the backend source directory.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[2]
TOOL_ALLOWLIST = frozenset({'check_prerequisites', 'validate_credit_limit',
                            'get_course_offerings', 'check_schedule_conflicts',
                            'validate_semester_plan'})


class MCPUnavailable(RuntimeError):
    pass


class MCPToolFailed(RuntimeError):
    pass


def is_installed() -> bool:
    try:
        import mcp  # noqa: F401
        return True
    except ImportError:
        return False


class AcademicMCPClient:
    """One subprocess and one MCP session, reused across calls in a workflow."""

    def __init__(self):
        self._client = None
        self._tools = []
        self.protocol_version = None
        self.server_name = None

    async def __aenter__(self):
        try:
            from mcp import Client, StdioServerParameters
        except ImportError as exc:
            raise MCPUnavailable('MCP Python SDK v2 is missing. Rerun setup_windows.bat.') from exc
        params = StdioServerParameters(
            command=sys.executable,
            args=['-m', 'app.mcp_tools.server'],
            cwd=str(BACKEND_ROOT),
        )
        try:
            self._client = Client(params, read_timeout_seconds=30)
            await self._client.__aenter__()
            listing = await self._client.list_tools()
            self._tools = [t.name for t in listing.tools]
            self.protocol_version = str(self._client.protocol_version)
            identity = self._client.server_info
            self.server_name = getattr(identity, 'name', None) or 'DegreeForge Academic Rules'
            if not TOOL_ALLOWLIST.issubset(self._tools):
                raise MCPUnavailable('MCP server missing required academic tools')
            return self
        except Exception as exc:
            if self._client is not None:
                await self._client.__aexit__(None, None, None)
                self._client = None
            raise MCPUnavailable(f'Could not start or negotiate the MCP subprocess: {type(exc).__name__}') from exc

    async def __aexit__(self, typ, value, traceback):
        # Never forward a tool/application exception into the MCP transport's
        # AnyIO TaskGroup. That turns the useful original exception into a
        # nested ExceptionGroup during stdio cleanup on Windows.
        if self._client is not None:
            try:
                await self._client.__aexit__(None, None, None)
            finally:
                self._client = None

    @property
    def tools(self) -> list[str]:
        return list(self._tools)

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name not in TOOL_ALLOWLIST:
            raise ValueError(f'Blocked MCP tool name: {name}')
        if self._client is None:
            raise MCPUnavailable('MCP client session is not connected')
        try:
            result = await self._client.call_tool(name, arguments)
        except Exception as exc:
            raise MCPUnavailable(f'MCP protocol call failed for {name}: {type(exc).__name__}') from exc
        if result.is_error:
            pieces = [block.text[:200] for block in result.content if getattr(block, 'type', '') == 'text']
            raise MCPToolFailed(f'{name}: {" ".join(pieces)[:250] or "server reported tool error"}')
        # MCP supports two output channels: structured_content for programs,
        # and text ContentBlocks for language models. Some SDK/server versions
        # return valid JSON only in text content even for a dict-valued tool.
        # Accept that *actual protocol result* only if it parses as JSON and
        # matches this tool's expected schema; never synthesize a success.
        data = result.structured_content
        if data is None:
            texts = [block.text for block in result.content
                     if getattr(block, 'type', None) == 'text']
            if len(texts) != 1:
                raise MCPToolFailed(f'{name}: no structured output and expected exactly one JSON text block')
            try:
                data = json.loads(texts[0])
            except (json.JSONDecodeError, TypeError) as exc:
                raise MCPToolFailed(f'{name}: returned text is not valid JSON') from exc

        if isinstance(data, dict) and set(data) == {'result'} and isinstance(data['result'], dict):
            data = data['result']
        if not isinstance(data, dict):
            raise MCPToolFailed(f'{name}: expected a JSON object from the MCP tool')

        required_fields = {
            'check_prerequisites': {'course', 'eligible', 'missing_prerequisites'},
            'validate_credit_limit': {'credits', 'within_limit', 'max_credits'},
            'get_course_offerings': {'term', 'courses', 'count'},
            'check_schedule_conflicts': {'conflicts', 'conflict_free'},
            'validate_semester_plan': {'valid', 'complete', 'audit'},
        }
        missing = required_fields[name] - set(data)
        if missing:
            raise MCPToolFailed(f'{name}: missing expected output field(s): {", ".join(sorted(missing))}')
        return data


async def probe() -> dict[str, Any]:
    async with AcademicMCPClient() as session:
        result = await session.call('check_prerequisites', {'course_code': 'CS302', 'term': 7})
        return {'connected': True, 'transport': 'stdio', 'server': session.server_name,
                'protocol_version': session.protocol_version, 'tools': session.tools,
                'probe_tool': 'check_prerequisites', 'probe_result': result}


async def audit_generated_plan(plan: dict, options) -> dict[str, Any]:
    """MCP validation is compulsory for an enabled audit; fail closed on disagreement."""
    semesters = [{'term': s['term'], 'courses': [c['code'] for c in s['courses']]}
                 for s in plan['semesters']]
    async with AcademicMCPClient() as session:
        response = await session.call('validate_semester_plan', {
            'semesters': semesters, 'credit_limit': options.credit_limit,
            'start_term': options.start_term, 'horizon': options.horizon,
            'unavailable_first_term': list(options.unavailable_first_term),
        })
        if not response.get('valid') or not response.get('audit', {}).get('valid'):
            raise MCPToolFailed('Independent MCP semester-plan audit rejected an allocation')
        if response['audit']['scheduled_credits'] != plan['validation']['scheduled_credits']:
            raise MCPToolFailed('MCP credit total disagrees with local validation')
        # Demonstrate a second protocol call for a real prerequisite check.
        prerequisite = await session.call('check_prerequisites', {'course_code': 'CS302', 'term': options.start_term})
        return {
            'connected': True, 'transport': 'stdio', 'server': session.server_name,
            'protocol_version': session.protocol_version, 'tools': session.tools,
            'calls': [
                {'tool': 'validate_semester_plan',
                 'arguments': {'semesters_count': len(semesters), 'credit_limit': options.credit_limit},
                 'result': {'valid': response['valid'], 'scheduled_credits': response['audit']['scheduled_credits'],
                            'complete': response['complete']}},
                {'tool': 'check_prerequisites', 'arguments': {'course_code': 'CS302', 'term': options.start_term},
                 'result': {'eligible': prerequisite['eligible'],
                            'missing_prerequisites': prerequisite['missing_prerequisites']}},
            ],
        }
