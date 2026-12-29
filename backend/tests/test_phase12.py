"""Phase 12: real timetable printing and bounded read-only scheduling specialist."""
import asyncio
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app
from app.scheduling.core import catalog, auto_schedule
from app.scheduling.printing import printable_pdf, timetable_groups
from app.agents.core import AgentRequest, SchedulingContext, scheduling_agent, _fallback_route, _verified_summary
from app.config import Settings

client = TestClient(app)

@pytest.fixture(scope='module')
def complete():
    data = catalog()
    plan = auto_schedule(data['seed_assignments'], True, data)
    assert plan['validation']['complete']
    return data, plan['assignments']


def test_print_teacher_cohort_room_filters(complete):
    data, rows = complete
    for scope in ('teacher','cohort','room'):
        groups = timetable_groups(rows, scope, data=data)
        assert groups
        chosen = groups[0]
        selected = timetable_groups(rows, scope, chosen['id'], data)
        assert len(selected) == 1 and selected[0]['id'] == chosen['id']
        assert sum(x['meetings'] for x in groups) == len(rows)
        response = client.post('/api/scheduling/print/pdf', json={
            'assignments': rows, 'scope': scope, 'resource_id': chosen['id']
        })
        assert response.status_code == 200
        assert response.headers['content-type'].startswith('application/pdf')
        pdf = PdfReader(BytesIO(response.content))
        assert len(pdf.pages) == 1
        text = pdf.pages[0].extract_text()
        assert chosen['name'] in text
        assert 'COMPLETE' in text
        assert 'Submitted' in text
        assert 'Minahil Noor' in text


def test_print_all_creates_one_page_per_resource(complete):
    _, rows = complete
    for scope in ('teacher', 'cohort', 'room'):
        expected = len(timetable_groups(rows, scope))
        reader = PdfReader(BytesIO(printable_pdf(rows, scope)))
        assert len(reader.pages) == expected


def test_print_unsaved_incomplete_is_clearly_labelled(complete):
    _, rows = complete
    response = client.post('/api/scheduling/print/pdf', json={
        'scope':'teacher', 'resource_id':'all', 'assignments':rows[:2],
    })
    assert response.status_code == 200
    text = PdfReader(BytesIO(response.content)).pages[0].extract_text()
    assert 'DRAFT' in text and 'INCOMPLETE' in text


def test_print_rejects_invalid_scope_and_unknown_ids():
    for scope, resource in [('hacker', 'all'), ('teacher', '../../secret'), ('room', 'R00000')]:
        response = client.post('/api/scheduling/print/pdf', json={
            'assignments': [], 'scope':scope, 'resource_id':resource,
        })
        assert response.status_code == 422


def test_faculty_agent_works_from_unsaved_browser_draft(complete):
    data, rows = complete
    focus = rows[0]
    request = AgentRequest(message='Audit the faculty timetable', task='scheduling',
                           scheduling_context=SchedulingContext(assignments=rows,
                               selected_section_id=focus['section_id'],
                               selected_occurrence=focus['occurrence']), use_llm=False,
                           retrieve_evidence=False, use_mcp=False)
    state = {'request':request,'settings':Settings(_env_file=None),'trace':[],
             'intent':'scheduling','warnings':[]}
    result = scheduling_agent(state)
    audit = result['scheduling']
    assert audit['complete'] and audit['valid']
    assert audit['metrics']['scheduled_meetings'] == 96
    assert audit['source'].startswith('submitted browser')
    assert audit['auto_applied_changes'] is False
    assert 'No timetable changes were made' in _verified_summary({**state,**result})
    assert isinstance(audit['candidate_alternatives'],list)
    assert _fallback_route('Show teacher workload and room clashes') == 'scheduling'


def test_faculty_agent_reports_invalid_draft_as_invalid_not_approved(complete):
    _, rows = complete
    bad = [dict(m) for m in rows]
    bad[1]['day'], bad[1]['slot'], bad[1]['teacher_id'] = bad[0]['day'], bad[0]['slot'], bad[0]['teacher_id']
    req = AgentRequest(message='Inspect clashes',task='scheduling',
        scheduling_context=SchedulingContext(assignments=bad), use_llm=False)
    result = scheduling_agent({'request':req,'trace':[]})
    assert result['scheduling']['status']=='invalid draft'
    assert result['scheduling']['metrics']['conflict_count'] > 0
    assert not result['scheduling']['auto_applied_changes']


def test_scheduling_context_rejects_malformed_payload():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        SchedulingContext(assignments=[{'section_id':'CS101-A'}]*301)


def test_print_does_not_mutate_saved_workspace(complete):
    from app.scheduling import store
    before = store.workspace(catalog()['seed_assignments'])
    _, rows = complete
    assert printable_pdf(rows, 'teacher', 'all').startswith(b'%PDF')
    after = store.workspace(catalog()['seed_assignments'])
    assert before == after


def test_supervisor_api_returns_scheduling_audit_without_writes(monkeypatch, complete):
    """Exercise request/response boundary through the same graph node functions.

    Uses an isolated graph substitute because LangGraph isn't installable in this
    build container. Real runtime must be verified on the user's computer.
    """
    from app.agents import core as agent_core
    _, rows = complete
    class Graph:
        async def ainvoke(self, state):
            state.update(await agent_core.supervisor(state))
            state.update(agent_core.scheduling_agent(state))
            state.update(await agent_core.synthesizer(state))
            return state
    monkeypatch.setattr(agent_core, 'build_graph', lambda: Graph())
    response = client.post('/api/agents/run', json={
        'message': 'Please audit this faculty schedule',
        'task': 'auto', 'provider':'groq', 'use_llm':False,
        'retrieve_evidence':False, 'use_mcp':False,
        'scheduling_context':{'assignments':rows,
                              'selected_section_id':rows[0]['section_id'],
                              'selected_occurrence':rows[0]['occurrence']}
    })
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['intent']=='scheduling'
    assert result['scheduling']['complete'] is True
    assert result['scheduling']['auto_applied_changes'] is False
    assert result['llm_calls'] == 0
    assert result['mcp_connected'] is False
    assert 'No timetable changes were made' in result['answer']
