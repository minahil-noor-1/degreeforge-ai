"""Agent-node unit and mocked graph integration tests.

These tests do not claim a live LangGraph or Chroma installation: both must
be verified on the user's machine using the Phase 4 smoke-test script.
"""
import asyncio
import inspect
import json
import sys
from types import ModuleType

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.agents import core
from app.config import Settings
from app.main import app


def request(text="Generate a semester plan", **kw):
    return core.AgentRequest(message=text, **({'use_llm':False, 'retrieve_evidence':False, 'use_mcp':False} | kw))


def base_state(**kw):
    req = kw.pop('request', request())
    return dict(request=req, settings=Settings(_env_file=None), trace=[], warnings=[],
                options=req.scenario.options(), intent='planning', llm_calls=0,
                llm_failed=False, **kw)


def test_rules_route_and_allowlist():
    assert core._fallback_route('What if I reduce credits to 12?') == 'replanning'
    assert core._fallback_route('What is the prerequisite for CS302?') == 'knowledge'
    assert core._fallback_route('What is my CGPA in this record?') == 'profile'
    assert core._fallback_route('Tell me about academic risks') == 'risk'
    assert core._fallback_route('Schedule courses for my graduation plan') == 'planning'
    assert core._fallback_route('Tell a joke') == 'general'
    assert core._intent_from_llm('{"intent":"planning"}') == 'planning'
    assert core._intent_from_llm('```json\n{"intent":"knowledge"}\n```') == 'knowledge'
    assert core._intent_from_llm('{"intent":"shell"}') is None
    assert core._intent_from_llm('send secrets') is None


def test_scenario_rejects_invalid_constraints():
    with pytest.raises(ValidationError):
        core.AgentScenario(credit_limit=1)
    with pytest.raises(ValidationError):
        core.AgentScenario(unavailable_first_term=['NOT_REAL'])
    with pytest.raises(ValidationError):
        core.AgentScenario(unavailable_first_term=['CS201', 'CS201'])


def test_supervisor_rules_no_model_call():
    result = asyncio.run(core.supervisor(base_state(request=request('What if I reduce to 12 credits?'))))
    assert result['intent'] == 'replanning'
    assert result['route_mode'] == 'rule-fallback'
    assert result['options'].credit_limit == 12
    assert result['llm_calls'] == 0


def test_supervisor_explicit_route_without_model():
    result = asyncio.run(core.supervisor(base_state(request=request('Do something', task='risk'))))
    assert result['intent'] == 'risk'
    assert result['route_mode'] == 'explicit'


def test_llm_supervisor_can_route(monkeypatch):
    async def fake_llm(payload, settings, system_prompt=None):
        return type('Reply', (), {'reply':'{"intent":"knowledge"}', 'provider':'groq', 'model':'fake'})()
    monkeypatch.setattr(core, 'create_chat_reply', fake_llm)
    req = core.AgentRequest(message='What is the academic policy?', use_llm=True)
    st = base_state(request=req)
    st['settings'] = Settings(_env_file=None, groq_api_key='mocked')
    out = asyncio.run(core.supervisor(st))
    assert out['intent'] == 'knowledge' and out['route_mode'] == 'llm'
    assert out['llm_calls'] == 1


def test_supervisor_llm_failure_fallback(monkeypatch):
    async def bad(payload, settings, system_prompt=None):
        raise HTTPException(429, 'quota')
    monkeypatch.setattr(core, 'create_chat_reply', bad)
    req = core.AgentRequest(message='What is the maximum credit load?', use_llm=True)
    st = base_state(request=req)
    st['settings'] = Settings(_env_file=None, groq_api_key='test')
    out = asyncio.run(core.supervisor(st))
    assert out['intent'] == 'knowledge' and out['llm_failed']
    assert out['route_mode'] == 'rule-fallback'


def test_specialists_use_real_catalog_and_validate():
    st = base_state()
    plan = core.planning_agent(st)
    assert plan['plan']['validation']['valid']
    assert plan['plan']['metrics']['scheduled_credits'] == 48
    st.update(plan)
    risk = core.risk_agent(st)
    assert risk['risk']['count'] >= 1
    assert 'CS201' in risk['risk']['risks'][0]['title']
    profile = core.profile_agent(st)
    assert profile['profile']['earned_credits'] == 80
    assert profile['profile']['remaining_credits'] == 48


def test_replanner_compares_restricted_scenarios():
    req = request('Replan with CS201 unavailable', scenario=core.AgentScenario(
        credit_limit=12, unavailable_first_term=['CS201']))
    output = core.replanning_agent(base_state(request=req))
    assert output['comparison']['baseline']['status'] == 'complete'
    assert output['plan']['validation']['valid']
    assert output['plan']['metrics']['last_term'] == 11
    assert output['comparison']['comparison']['changed_courses']


def test_knowledge_node_preserves_unavailable_status(monkeypatch):
    def fail(*args, **kwargs):
        raise HTTPException(409, 'not indexed')
    monkeypatch.setattr(core.rag_service, 'search', fail)
    st = base_state(request=request('Tell me prerequisite policy', retrieve_evidence=True))
    st['intent'] = 'knowledge'
    out = core.knowledge_agent(st)
    assert out['evidence'] == []
    assert 'index' in out['evidence_note'].lower()
    assert out['trace'][-1]['status'] == 'unavailable'


def test_knowledge_node_exposes_real_source_citations_when_available(monkeypatch):
    def fake_search(query, top_k=4):
        return {'results':[{'citation':'[S1]', 'title':'Policy', 'excerpt':'CS201 must be passed before CS302'}]}
    monkeypatch.setattr(core.rag_service, 'search', fake_search)
    st = base_state(request=request('Why does CS201 matter?', retrieve_evidence=True))
    st['intent'] = 'knowledge'
    out = core.knowledge_agent(st)
    assert len(out['evidence']) == 1 and out['evidence'][0]['citation'] == '[S1]'


def test_deterministic_synthesis_is_honestly_labeled():
    st = base_state()
    st['plan'] = core.planning_agent(st)['plan']
    out = asyncio.run(core.synthesizer(st))
    assert '48 credits' in out['reply']
    assert 'not a proof of optimality' in out['reply']
    assert out['provider'] is None
    assert out['llm_calls'] == 0


def test_llm_synthesis_removes_unknown_citation(monkeypatch):
    async def fake_llm(payload, settings, system_prompt=None):
        return type('Reply', (), {'reply':'CS302 needs CS201 [S99]. Valid [S1]', 'provider':'groq', 'model':'mock'})()
    monkeypatch.setattr(core, 'create_chat_reply', fake_llm)
    req = core.AgentRequest(message='Explain prerequisite', use_llm=True)
    st = base_state(request=req)
    st['settings'] = Settings(_env_file=None, groq_api_key='mock')
    st['intent'] = 'knowledge'
    st['evidence'] = [{'citation':'[S1]', 'title':'Real source', 'excerpt':'CS201 is required', 'id':'x'}]
    out = asyncio.run(core.synthesizer(st))
    assert '[S99]' not in out['reply']
    assert '[S1]' in out['reply']
    assert out['llm_calls'] == 1


class FakeGraph:
    """Offline graph substitute checks workflow wiring, not LangGraph itself."""
    def __init__(self, schema):
        self.nodes = {}
        self.edges = {}
        self.branches = {}

    def add_node(self, name, callback):
        self.nodes[name] = callback

    def add_edge(self, source, dest):
        self.edges[source] = dest

    def add_conditional_edges(self, source, fn, path_map):
        self.branches[source] = (fn, path_map)

    def compile(self):
        return self

    async def ainvoke(self, initial):
        state = dict(initial)
        at = '__start__'
        for _ in range(12):
            at = self.edges[at]
            node = self.nodes[at]
            patch = node(state)
            if inspect.isawaitable(patch):
                patch = await patch
            state.update(patch)
            if at in self.branches:
                fn, path_map = self.branches[at]
                at = path_map[fn(state)]
                node = self.nodes[at]
                patch = node(state)
                if inspect.isawaitable(patch):
                    patch = await patch
                state.update(patch)
            if self.edges.get(at) == '__end__':
                return state
        raise RuntimeError('unbounded graph')


def test_graph_wiring_offline_using_mock(monkeypatch):
    pkg = ModuleType('langgraph')
    graphmod = ModuleType('langgraph.graph')
    graphmod.START = '__start__'
    graphmod.END = '__end__'
    graphmod.StateGraph = FakeGraph
    monkeypatch.setitem(sys.modules, 'langgraph', pkg)
    monkeypatch.setitem(sys.modules, 'langgraph.graph', graphmod)
    graph = core.build_graph()
    assert 'supervisor' in graph.nodes
    assert 'risk' in graph.nodes and 'knowledge' in graph.nodes
    assert graph.edges['planning'] == 'risk'
    assert graph.edges['risk'] == 'mcp_audit'
    assert graph.edges['mcp_audit'] == 'knowledge'


def test_status_and_invalid_request_from_api():
    client = TestClient(app)
    status = client.get('/api/agents/status').json()
    assert status['primary'] == 'Supervisor'
    assert not status['mcp_connected'] and status['persistent_memory']
    bad = client.post('/api/agents/run', json={'message':'Planning', 'scenario':{'credit_limit':2}})
    assert bad.status_code == 422


def test_api_run_with_mocked_graph(monkeypatch):
    async def fake_execution(payload, settings):
        assert payload.task == 'planning'
        return {'answer':'Synthetic verified plan', 'intent':'planning', 'trace':[{'agent':'Degree Planner','action':'make_plan','status':'completed','detail':'valid'}]}
    from app.agents import api
    monkeypatch.setattr(api, 'execute_workflow', fake_execution)
    client = TestClient(app)
    res = client.post('/api/agents/run', json={'message':'Plan my semester', 'task':'planning'})
    assert res.status_code == 200 and res.json()['intent'] == 'planning'


def test_mocked_full_workflow_has_actual_specialist_steps(monkeypatch):
    graphmod = ModuleType('langgraph.graph')
    graphmod.START = '__start__'
    graphmod.END = '__end__'
    graphmod.StateGraph = FakeGraph
    monkeypatch.setitem(sys.modules, 'langgraph', ModuleType('langgraph'))
    monkeypatch.setitem(sys.modules, 'langgraph.graph', graphmod)
    outcome = asyncio.run(core.execute_workflow(
        request('Generate a validated semester plan', task='planning'),
        Settings(_env_file=None)))
    agents = [entry['agent'] for entry in outcome['trace']]
    assert agents == ['Supervisor', 'Degree Planner', 'Academic Risk Analyst', 'MCP Bridge', 'Knowledge Researcher', 'Supervisor']
    assert outcome['plan']['validation']['valid']
    assert outcome['llm_calls'] == 0
    assert outcome['mcp_connected'] is False
    assert outcome['persistent_memory'] is False


def test_mocked_full_replan_validates_and_compares(monkeypatch):
    graphmod = ModuleType('langgraph.graph')
    graphmod.START, graphmod.END, graphmod.StateGraph = '__start__', '__end__', FakeGraph
    monkeypatch.setitem(sys.modules, 'langgraph', ModuleType('langgraph'))
    monkeypatch.setitem(sys.modules, 'langgraph.graph', graphmod)
    req = request('Compare when CS201 cannot run in first term', task='replanning',
                  scenario=core.AgentScenario(credit_limit=12, unavailable_first_term=['CS201']))
    result = asyncio.run(core.execute_workflow(req, Settings(_env_file=None)))
    assert result['intent'] == 'replanning'
    assert result['comparison']['comparison']['changed_courses']
    assert result['plan']['validation']['valid']
    assert result['plan']['metrics']['last_term'] == 11


def test_question_can_safely_extract_known_exclusion_and_credit_limit():
    req = request('What if CS201 is unavailable and I can take only 12 credits?')
    o = core._options_from_question(req)
    assert o.credit_limit == 12
    assert o.unavailable_first_term == ('CS201',)
    assert core._options_from_question(request('Exclude BAD999 this term')).unavailable_first_term == ()


def test_knowledge_abstains_without_evidence_even_with_api_key(monkeypatch):
    async def llm_should_not_run(*args, **kwargs):
        raise AssertionError('No knowledge model call when no source evidence')
    monkeypatch.setattr(core, 'create_chat_reply', llm_should_not_run)
    req = core.AgentRequest(message='What do the rules say about an unknown course?', use_llm=True)
    st = base_state(request=req)
    st['intent'] = 'knowledge'
    st['settings'] = Settings(_env_file=None, groq_api_key='mock')
    result = asyncio.run(core.synthesizer(st))
    assert 'No relevant indexed policy evidence' in result['reply']
    assert result['llm_calls'] == 0


def test_earned_credits_are_not_misread_as_credit_limit():
    assert core._options_from_question(request('I have already earned 80 credits.')).credit_limit == 18
    assert core._options_from_question(request('I have only 48 credits remaining.')).credit_limit == 18
    assert core._options_from_question(request('I can only take 12 credit hours.')).credit_limit == 12
    with pytest.raises(HTTPException) as error:
        core._options_from_question(request('Reduce my load to 2 credits.'))
    assert error.value.status_code == 422
