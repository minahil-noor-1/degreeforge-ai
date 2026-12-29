"""Phase 7 regression checks: no fake-success statuses, API contracts, CLI evidence."""
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.academic.dependencies import dependency_graph
from app.academic.catalog import get_catalog
from app.evaluation.core import EvaluationOptions, component_status, evaluate


client = TestClient(app)


def test_dependency_graph_is_directed_dag_and_reflects_catalog():
    c = get_catalog()
    result = dependency_graph(c)
    nodes = {n['code']: n for n in result['nodes']}
    assert result['metrics']['total_courses'] == 50
    assert len(result['edges']) == sum(len(x.prerequisites) for x in c.courses.values())
    assert result['metrics']['retakes'] == 1
    assert nodes['CS201']['status'] == 'retake'
    assert nodes['CS302']['depth'] > nodes['CS201']['depth']
    assert nodes['CS201']['downstream_pending_count'] >= 3
    assert ('CS201', 'CS302') in {(x['source'], x['target']) for x in result['edges']}
    for edge in result['edges']:
        assert nodes[edge['target']]['depth'] > nodes[edge['source']]['depth']


def test_graph_api_exposes_validated_nodes_and_edges():
    response = client.get('/api/planning/dependencies')
    assert response.status_code == 200
    assert response.json()['synthetic'] is True
    assert response.json()['metrics']['total_dependencies'] > 5


@pytest.mark.asyncio
async def test_default_verification_checks_are_honest():
    result = await evaluate(EvaluationOptions())
    assert result['summary']['pass'] == 5
    assert result['summary']['skipped'] == 7
    assert result['summary']['fail'] == 0
    assert result['fully_verified'] is False
    assert all(c['status'] == 'skipped' for c in result['checks'] if c['id'] in {'agents', 'rag', 'mcp', 'llm'})
    assert 'API' not in result['checks'][4]['evidence']


def test_verification_routes_and_schema():
    x = client.get('/api/evaluation/components')
    assert x.status_code == 200
    assert 'mcp' in x.json()['installed']
    reply = client.post('/api/evaluation/run', json={})
    assert reply.status_code == 200
    assert reply.json()['summary']['total'] == 12
    assert 'generated_at_utc' in reply.json()


def test_invalid_provider_rejected():
    response = client.post('/api/evaluation/run', json={'provider': 'invented'})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_live_graph_failure_is_not_reported_pass(monkeypatch):
    from app.agents import core
    monkeypatch.setattr(core, 'execute_workflow', AsyncMock(side_effect=RuntimeError('LangGraph is unavailable')))
    result = await evaluate(EvaluationOptions(verify_agents=True))
    check = next(c for c in result['checks'] if c['id']=='agents')
    assert check['status'] == 'fail'
    assert 'LangGraph is unavailable' in check['evidence']


@pytest.mark.asyncio
async def test_live_mcp_failure_is_not_reported_pass(monkeypatch):
    from app.mcp_tools import client as mc
    monkeypatch.setattr(mc, 'probe', AsyncMock(side_effect=RuntimeError('subprocess broken')))
    result = await evaluate(EvaluationOptions(verify_mcp=True))
    check = next(c for c in result['checks'] if c['id']=='mcp')
    assert check['status'] == 'fail'
    assert 'subprocess broken' in check['evidence']


@pytest.mark.asyncio
async def test_live_mcp_success_requires_real_probe_and_audit(monkeypatch):
    from app.mcp_tools import client as mc
    probe = AsyncMock(return_value={'connected':True,'tools':['a','b','c','d','e']})
    audit = AsyncMock(return_value={'connected':True,'calls':[{'result':{'valid':True,'scheduled_credits':48}}]})
    monkeypatch.setattr(mc, 'probe', probe)
    monkeypatch.setattr(mc, 'audit_generated_plan', audit)
    result = await evaluate(EvaluationOptions(verify_mcp=True))
    check = next(c for c in result['checks'] if c['id']=='mcp')
    assert check['status'] == 'pass'
    assert probe.await_count == 1
    assert audit.await_count == 1


@pytest.mark.asyncio
async def test_live_rag_index_not_ready_is_skipped(monkeypatch):
    from app.rag import api as rag
    monkeypatch.setattr(rag.service, 'status', lambda: {'indexed':False,'indexed_documents':0,'chunk_count':0})
    result = await evaluate(EvaluationOptions(verify_rag=True))
    check = next(c for c in result['checks'] if c['id']=='rag')
    assert check['status'] == 'skipped'
    assert 'Build index' in check['next_action']


@pytest.mark.asyncio
async def test_llm_failure_no_secret_exposed(monkeypatch):
    from app import llm
    monkeypatch.setattr(llm, 'create_chat_reply', AsyncMock(side_effect=RuntimeError('request timed out')))
    result = await evaluate(EvaluationOptions(verify_llm=True))
    assert next(c for c in result['checks'] if c['id']=='llm')['status']=='fail'
    assert result['summary']['fail']==1


def test_component_status_does_not_prove_execution():
    status = component_status()
    assert status['catalog_courses'] == 50
    assert 'not prove live' in status['notes']
