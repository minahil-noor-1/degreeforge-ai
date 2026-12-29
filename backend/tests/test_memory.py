"""Phase 6: real tempfile SQLite integration plus isolated graph orchestration tests."""
import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException

from app.main import app
from app.memory_store import MemoryStore
from app.config import Settings
from app.agents import core


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path / 'memory' / 'isolated.sqlite3')


def test_profile_survives_fresh_database_connection(store):
    p = store.create_profile('Learner', 12, 'Graduate on time', 'Prefer evening study')
    second = MemoryStore(store.path)
    loaded = second.get_profile(p['id'])
    assert loaded['preferred_credit_limit'] == 12
    assert loaded['study_goal'] == 'Graduate on time'
    assert loaded['study_notes'] == 'Prefer evening study'


def test_sessions_isolated_but_long_term_preferences_shared(store):
    p = store.create_profile('Learner', 12, 'Graduate quickly')
    a = store.create_session(p['id'], 'First')
    store.append_exchange(p['id'], a['id'], 'Remember that I prefer mornings', 'Noted')
    b = store.create_session(p['id'], 'Fresh session')
    second = MemoryStore(store.path)
    assert len(second.get_messages(p['id'], a['id'])) == 2
    assert second.get_messages(p['id'], b['id']) == []
    assert second.get_profile(p['id'])['preferred_credit_limit'] == 12
    assert second.stats(p['id'])['messages'] == 2


def test_session_rejects_different_profile(store):
    p = store.create_profile('A')
    other = store.create_profile('B')
    session = store.create_session(p['id'])
    with pytest.raises(HTTPException) as exc:
        store.get_messages(other['id'], session['id'])
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException):
        store.append_exchange(other['id'], session['id'], 'bad', 'bad')


def test_deleting_profile_cascades_sessions(store):
    p = store.create_profile('A')
    s = store.create_session(p['id'])
    store.append_exchange(p['id'], s['id'], 'Q', 'A')
    store.delete_profile(p['id'])
    with pytest.raises(HTTPException):
        store.get_profile(p['id'])
    with store.connection() as con:
        assert con.execute('SELECT COUNT(*) FROM sessions').fetchone()[0] == 0
        assert con.execute('SELECT COUNT(*) FROM messages').fetchone()[0] == 0


def test_delete_session_keeps_profile(store):
    p = store.create_profile('A', 9)
    s = store.create_session(p['id'])
    store.append_exchange(p['id'],s['id'],'Hello','Hi')
    store.delete_session(p['id'], s['id'])
    assert store.get_profile(p['id'])['preferred_credit_limit'] == 9
    assert store.list_sessions(p['id']) == []


def test_profile_update_partial_and_clear_preference(store):
    p = store.create_profile('A', 12)
    updated = store.update_profile(p['id'], {'study_goal':'New goal'})
    assert updated['preferred_credit_limit'] == 12
    cleared = store.update_profile(p['id'], {'preferred_credit_limit':None})
    assert cleared['preferred_credit_limit'] is None


def test_memory_api_roundtrip_with_real_sqlite(tmp_path, monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_MEMORY_DB',str(tmp_path/'api.sqlite3'))
    client=TestClient(app)
    status = client.get('/api/memory/status').json()
    assert status['enabled'] and not status['authentication']
    p = client.post('/api/memory/profiles',json={'display_name':'Test Learner','preferred_credit_limit':12,'study_goal':'Balance coursework'}).json()
    assert p['id'] and p['preferred_credit_limit']==12
    s = client.post(f"/api/memory/profiles/{p['id']}/sessions",json={'title':'Demo'}).json()
    assert s['profile_id']==p['id']
    assert client.get(f"/api/memory/profiles/{p['id']}/sessions/{s['id']}/messages").json()['messages']==[]
    assert client.patch(f"/api/memory/profiles/{p['id']}",json={'study_goal':'Finish strong'}).json()['study_goal']=='Finish strong'
    assert client.get(f"/api/memory/profiles/{p['id']}/stats").json()['sessions']==1
    assert client.delete(f"/api/memory/profiles/{p['id']}/sessions/{s['id']}").status_code==200
    assert client.delete(f"/api/memory/profiles/{p['id']}").status_code==200
    assert client.get(f"/api/memory/profiles/{p['id']}").status_code==404


def test_invalid_memory_fields_are_rejected(tmp_path,monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_MEMORY_DB',str(tmp_path/'bad.sqlite3'))
    client=TestClient(app)
    assert client.post('/api/memory/profiles',json={'display_name':'X','preferred_credit_limit':40}).status_code==422
    assert client.post('/api/agents/run',json={'message':'What is my goal?', 'memory_profile_id':'foo'}).status_code==422


def test_memory_routing_and_saved_credit_precedence(store):
    req=core.AgentRequest(message='What is my preferred credit limit?',use_llm=False)
    assert core._fallback_route(req.message)=='memory'
    a=core.AgentRequest(message='Create a semester plan',use_llm=False)
    assert core._options_from_question(a,saved_credit_limit=12).credit_limit==12
    b=core.AgentRequest(message='Replan and reduce to 9 credits',use_llm=False)
    assert core._options_from_question(b,saved_credit_limit=12).credit_limit==9
    c=core.AgentRequest(message='Create a semester plan', use_llm=False, scenario=core.AgentScenario(credit_limit=15))
    assert core._options_from_question(c,saved_credit_limit=12).credit_limit==15


def test_memory_node_recall_current_session_only(store):
    p=store.create_profile('A', 12, 'Graduate')
    s=store.create_session(p['id'])
    store.append_exchange(p['id'],s['id'],'What did I ask?','Your earlier question')
    profile=store.get_profile(p['id'])
    history=store.get_messages(p['id'],s['id'])
    out=core.memory_agent({'saved_memory':profile, 'short_term_history':history,'trace':[]})
    assert out['profile']['last_user_message']=='What did I ask?'
    out_state={'intent':'memory','profile':out['profile'],'saved_memory':profile,'short_term_history':history}
    assert '12 credits' in core._verified_summary(out_state)
    assert 'What did I ask?' in core._verified_summary(out_state)


def test_session_turns_not_written_on_agent_failure(tmp_path, monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_MEMORY_DB',str(tmp_path/'fail.sqlite3'))
    store=MemoryStore()
    p=store.create_profile('Learner',12)
    session=store.create_session(p['id'])
    async def fail(self, _):
        raise HTTPException(503,'MCP failed')
    class BadGraph:
        ainvoke=fail
    monkeypatch.setattr(core,'build_graph',lambda:BadGraph())
    req=core.AgentRequest(message='Plan my semester',use_llm=False,use_mcp=False,
                          memory_profile_id=p['id'],memory_session_id=session['id'])
    with pytest.raises(HTTPException):
        asyncio.run(core.execute_workflow(req,Settings(_env_file=None)))
    assert store.get_messages(p['id'],session['id'])==[]


def test_full_agent_memory_across_new_session(tmp_path, monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_MEMORY_DB',str(tmp_path/'workflow.sqlite3'))
    from test_agents import FakeGraph
    from types import ModuleType
    import sys
    graphmod=ModuleType('langgraph.graph')
    graphmod.START,graphmod.END,graphmod.StateGraph='__start__','__end__',FakeGraph
    monkeypatch.setitem(sys.modules,'langgraph',ModuleType('langgraph'))
    monkeypatch.setitem(sys.modules,'langgraph.graph',graphmod)
    store=MemoryStore()
    profile=store.create_profile('Example',12,'Avoid overload')
    one=store.create_session(profile['id'],'First')
    common={'use_llm':False,'use_mcp':False,'retrieve_evidence':False,'memory_profile_id':profile['id']}
    result=asyncio.run(core.execute_workflow(core.AgentRequest(
        message='Generate semester plan',task='planning',memory_session_id=one['id'],**common),Settings(_env_file=None)))
    assert result['persistent_memory']
    assert result['plan']['scenario']['credit_limit']==12
    assert len(store.get_messages(profile['id'],one['id']))==2
    # Another session has no prior turns but uses saved long-term preferences.
    second=store.create_session(profile['id'],'Second')
    answer=asyncio.run(core.execute_workflow(core.AgentRequest(
        message='What is my preferred credit limit?',task='memory',memory_session_id=second['id'],**common),Settings(_env_file=None)))
    assert answer['intent']=='memory'
    assert '12 credits' in answer['answer']
    assert answer['llm_calls']==0
    assert len(store.get_messages(profile['id'],second['id']))==2
    assert len(store.get_messages(profile['id'],one['id']))==2
    followup=asyncio.run(core.execute_workflow(core.AgentRequest(
        message='What was my last question?',task='memory',memory_session_id=second['id'],**common),Settings(_env_file=None)))
    assert 'What is my preferred credit limit?' in followup['answer']
