"""Phase 5 tests.

Unit tests verify tool behavior and MCP bridge fail-closed behavior. The SDK
subprocess smoke test remains mandatory for proving live protocol operation.
"""
import asyncio
from dataclasses import dataclass
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.academic.catalog import get_catalog
from app.academic.engine import Options, make_plan
from app.agents import core
from app.main import app
from app.mcp_tools import client, logic


def test_prerequisites_unmet_cs302():
    x = logic.course_prerequisites('cs302', term=7)
    assert x['course'] == 'CS302' and not x['prerequisites_met']
    assert 'CS201' in x['missing_prerequisites']
    assert x['synthetic']


def test_prerequisites_completed_course():
    c = get_catalog()
    code = sorted(c.completed)[0]
    result = logic.course_prerequisites(code)
    assert result['missing_prerequisites'] == []


@pytest.mark.parametrize('code,term', [('BAD999', 7), ('CS201', 0), ('CS201', 50)])
def test_prerequisites_reject_bad_values(code, term):
    with pytest.raises(ValueError):
        logic.course_prerequisites(code, term)


def test_credit_limit_valid_and_exceeded():
    c = get_catalog()
    codes = sorted(c.pending)[:3]
    res = logic.credit_limit(codes, 18)
    assert res['credits'] == sum(c.courses[x].credits for x in codes)
    assert res['within_limit']
    # A longer list creates load violation but still returns a structured result.
    many = sorted(c.pending)[:8]
    exceeded = logic.credit_limit(many, 12)
    assert not exceeded['within_limit'] and exceeded['remaining_capacity'] < 0


@pytest.mark.parametrize('codes,limit', [(['CS201','CS201'],18), (['BAD999'],18), (['CS201'],2), (['CS201'],31)])
def test_credit_limit_invalid_inputs_rejected(codes, limit):
    with pytest.raises(ValueError):
        logic.credit_limit(codes, limit)


def test_offerings_for_term_and_eligibility():
    c = get_catalog()
    result = logic.course_offerings(6)
    assert result['count'] > 0
    assert all(code in c.pending for code in result['courses'])
    only_eligible = logic.course_offerings(6, True)
    assert set(only_eligible['courses']).issubset(result['courses'])


def test_offerings_reject_bad_term():
    with pytest.raises(ValueError):
        logic.course_offerings(2)


def test_schedule_conflicts_format():
    c = get_catalog()
    res = logic.schedule_conflicts(sorted(c.pending)[:4])
    assert isinstance(res['conflicts'], list)
    assert res['conflict_free'] == (not res['conflicts'])


def test_schedule_conflicts_reject_duplicates():
    with pytest.raises(ValueError):
        logic.schedule_conflicts(['CS201','CS201'])


def test_mcp_plan_audit_accepts_real_plan():
    p = make_plan(get_catalog(), Options())
    original = [{'term': t['term'], 'courses': [c['code'] for c in t['courses']]} for t in p['semesters']]
    result = logic.plan_audit(original)
    assert result['valid'] and result['complete']
    assert result['audit']['scheduled_credits'] == 48


def test_mcp_plan_audit_rejects_too_much_load():
    p = make_plan(get_catalog(), Options())
    original = [{'term': t['term'], 'courses': [c['code'] for c in t['courses']]} for t in p['semesters']]
    result = logic.plan_audit(original, credit_limit=6)
    assert not result['valid']
    assert any('exceed' in v for v in result['audit']['violations'])


def test_mcp_plan_audit_rejects_wrong_prerequisite_order():
    p = make_plan(get_catalog(), Options())
    original = [{'term': t['term'], 'courses': [c['code'] for c in t['courses']]} for t in p['semesters']]
    target = next(s for s in original if 'CS201' in s['courses'])
    target['courses'].remove('CS201')
    other = next(s for s in original if 'CS302' in s['courses'])
    other['courses'].append('CS201')
    result = logic.plan_audit(original)
    assert not result['valid']
    assert any('requires earlier completion' in x for x in result['audit']['violations'])


def test_tool_allowlist_rejects_arbitrary_name():
    session = client.AcademicMCPClient()
    with pytest.raises(ValueError):
        asyncio.run(session.call('delete_files', {}))


def test_protocol_client_dependency_failure_if_unavailable(monkeypatch):
    # This intentionally asserts that a missing server cannot become a fake success.
    async def impossible_audit(plan, options):
        raise client.MCPUnavailable('no server')
    monkeypatch.setattr(core, 'audit_generated_plan', impossible_audit)
    req = core.AgentRequest(message='Plan my courses', use_llm=False, use_mcp=True)
    options = req.scenario.options()
    state = {'request': req, 'plan': make_plan(get_catalog(), options), 'options': options, 'trace': []}
    with pytest.raises(HTTPException) as exc:
        asyncio.run(core.mcp_auditor(state))
    assert exc.value.status_code == 503


def test_mcp_auditor_success_records_actual_call_metadata(monkeypatch):
    async def dummy_audit(plan, options):
        return {'transport':'stdio', 'server':'test-server', 'protocol_version':'2026-07-28',
                'tools':['check_prerequisites', 'validate_semester_plan'],
                'calls':[{'tool':'validate_semester_plan', 'result':{'valid':True, 'scheduled_credits':48}},
                         {'tool':'check_prerequisites', 'result':{'missing_prerequisites':['CS201']}}]}
    monkeypatch.setattr(core, 'audit_generated_plan', dummy_audit)
    req = core.AgentRequest(message='Plan my courses', use_llm=False, use_mcp=True)
    options = req.scenario.options()
    state = {'request': req, 'plan': make_plan(get_catalog(), options), 'options': options, 'trace': []}
    result = asyncio.run(core.mcp_auditor(state))
    assert result['mcp_connected'] and len(result['mcp_result']['calls']) == 2
    assert [event['action'] for event in result['trace']][1] == 'tools/call → validate_semester_plan'


def test_mcp_auditor_disabled_accurately_labeled():
    req = core.AgentRequest(message='Plan', use_mcp=False)
    state = {'request': req, 'options': req.scenario.options(), 'trace': []}
    result = asyncio.run(core.mcp_auditor(state))
    assert not result['mcp_connected'] and result['trace'][0]['status'] == 'skipped'


def test_mcp_api_status_does_not_pretend_connected():
    tc = TestClient(app)
    res = tc.get('/api/mcp/status')
    assert res.status_code == 200
    assert res.json()['connected'] is False
    assert 'validate_semester_plan' in res.json()['tools_declared']


def test_mcp_api_probe_error_is_transparent(monkeypatch):
    from app.mcp_tools import api
    async def unavailable():
        raise client.MCPUnavailable('SDK/server is missing')
    monkeypatch.setattr(api, 'probe', unavailable)
    tc = TestClient(app)
    res = tc.post('/api/mcp/probe')
    assert res.status_code == 503 and 'missing' in res.json()['detail']


def test_mcp_api_probe_success(monkeypatch):
    from app.mcp_tools import api
    async def good():
        return {'connected':True,'transport':'stdio','tools':['check_prerequisites']}
    monkeypatch.setattr(api, 'probe', good)
    tc = TestClient(app)
    res = tc.post('/api/mcp/probe')
    assert res.status_code == 200 and res.json()['connected']


def test_real_mcp_subprocess_if_sdk_available():
    """Run an actual stdio MCP client/server test when the external SDK is installed.

    Absence of the SDK is a SKIP, not evidence that this integration works.
    """
    import importlib.util
    if importlib.util.find_spec('mcp') is None:
        pytest.skip('Official MCP v2 SDK not installed in current environment')
    evidence = asyncio.run(client.probe())
    assert evidence['transport'] == 'stdio'
    assert evidence['connected'] and 'validate_semester_plan' in evidence['tools']
    assert evidence['probe_result']['course'] == 'CS302'


# MCP v2 result-format regression tests (mocked I/O, real parser).
def _simulated_mcp_call(result, name='validate_semester_plan'):
    from types import SimpleNamespace

    class StubTransport:
        async def call_tool(self, tool_name, args):
            assert tool_name == name
            return result

    bridge = client.AcademicMCPClient()
    bridge._client = StubTransport()
    return asyncio.run(bridge.call(name, {'semesters': []}))


def test_mcp_accepts_structured_response():
    from types import SimpleNamespace
    payload = {'valid': True, 'complete': True, 'audit': {'valid': True}}
    fake = SimpleNamespace(is_error=False, structured_content=payload, content=[])
    assert _simulated_mcp_call(fake) == payload


def test_mcp_accepts_json_text_fallback_when_structured_is_missing():
    from types import SimpleNamespace
    import json
    payload = {'valid': True, 'complete': True, 'audit': {'valid': True}}
    fake = SimpleNamespace(is_error=False, structured_content=None,
                           content=[SimpleNamespace(type='text', text=json.dumps(payload))])
    assert _simulated_mcp_call(fake) == payload


def test_mcp_accepts_wrapped_result_json_text():
    from types import SimpleNamespace
    import json
    payload = {'valid': True, 'complete': True, 'audit': {'valid': True}}
    fake = SimpleNamespace(is_error=False, structured_content=None,
                           content=[SimpleNamespace(type='text', text=json.dumps({'result': payload}))])
    assert _simulated_mcp_call(fake) == payload


@pytest.mark.parametrize('text', ['invalid JSON', '[]', '{}', '{"valid":true}'])
def test_mcp_rejects_malformed_or_incomplete_text_results(text):
    from types import SimpleNamespace
    fake = SimpleNamespace(is_error=False, structured_content=None,
                           content=[SimpleNamespace(type='text', text=text)])
    with pytest.raises(client.MCPToolFailed):
        _simulated_mcp_call(fake)


def test_mcp_rejects_error_flag_even_with_valid_json():
    from types import SimpleNamespace
    fake = SimpleNamespace(is_error=True, structured_content=None,
                           content=[SimpleNamespace(type='text', text='Tool validation failed')])
    with pytest.raises(client.MCPToolFailed, match='Tool validation failed'):
        _simulated_mcp_call(fake)


def test_mcp_cleanup_does_not_forward_application_exception_to_taskgroup():
    class StubTransport:
        def __init__(self):
            self.exit_arguments = None
        async def __aexit__(self, *args):
            self.exit_arguments = args

    bridge = client.AcademicMCPClient()
    transport = StubTransport()
    bridge._client = transport
    async def check():
        original = ValueError('original tool error')
        await bridge.__aexit__(ValueError, original, original.__traceback__)
    asyncio.run(check())
    assert transport.exit_arguments == (None, None, None)
    assert bridge._client is None
