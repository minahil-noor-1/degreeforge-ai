"""Phase 11: reproducible, non-fabricated reports based on selected source data."""
from copy import deepcopy
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.reporting.core import build_report
from app.reporting.api import _csv_safe
from app.scheduling.core import catalog, auto_schedule
from app.scheduling import store
from app.academic.versions import save as save_academic_plan

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_sources(monkeypatch,tmp_path):
    monkeypatch.setenv('DEGREEFORGE_FACULTY_DB', str(tmp_path/'faculty.sqlite3'))
    monkeypatch.setenv('DEGREEFORGE_PLANS_DB', str(tmp_path/'plans.sqlite3'))


def test_starter_report_admits_incomplete_faculty_schedule():
    r=client.get('/api/reports/overview')
    assert r.status_code == 200
    data=r.json()
    assert data['synthetic'] is True
    assert data['faculty']['source']['kind']=='starter_seed'
    assert data['faculty']['scheduled_meetings']==5
    assert data['faculty']['required_meetings']==96
    assert data['faculty']['valid'] is True
    assert data['faculty']['complete'] is False
    assert data['integrity']['can_label_fully_validated'] is False
    assert data['academic']['credits_earned']==80
    assert data['academic']['credits_required']==128
    assert data['academic']['credits_remaining']==48


def test_full_workspace_counts_are_recomputed_after_persisting():
    result=auto_schedule(catalog()['seed_assignments'])
    assert result['validation']['complete']
    store.save_workspace(result['assignments'], 0)
    data=client.get('/api/reports/overview').json()
    assert data['faculty']['source']['kind']=='saved_workspace'
    assert data['faculty']['source']['revision']==1
    assert data['faculty']['complete']
    assert data['faculty']['scheduled_meetings']==96
    assert data['faculty']['hard_violations']==0
    assert data['integrity']['can_label_fully_validated']
    assert sum(t['hours'] for t in data['faculty']['teachers'])==96
    assert sum(r['meetings'] for r in data['faculty']['rooms'])==96
    assert sum(r['occupied_slots'] for r in data['faculty']['rooms'])==96
    assert data['faculty']['occupied_room_slots']<=data['faculty']['total_room_slots']
    assert 0<=data['faculty']['room_utilization_percentage']<=100
    assert len(data['faculty']['heatmap'])==len(catalog()['days'])*len(catalog()['slots'])


def test_report_snapshot_is_independent_of_new_workspace_edits():
    complete=auto_schedule([],preserve=False)['assignments']
    version=store.save_version('Published timetable', complete)
    store.save_workspace(catalog()['seed_assignments'],0)
    r=client.get('/api/reports/overview',params={'faculty_version':version['id']}).json()
    assert r['faculty']['source']['name']=='Published timetable'
    assert r['faculty']['complete'] is True
    assert client.get('/api/reports/overview').json()['faculty']['complete'] is False


def test_snapshot_validation_detects_conflict_and_does_not_overstate_utilization():
    rows=deepcopy(catalog()['seed_assignments'])
    rows[1]['room_id']=rows[0]['room_id'];rows[1]['day']=rows[0]['day'];rows[1]['slot']=rows[0]['slot']
    store.save_workspace(rows,0)
    data=client.get('/api/reports/overview').json()
    assert data['faculty']['hard_violations']>0
    assert not data['faculty']['valid']
    assert data['faculty']['occupied_room_slots'] <= data['faculty']['scheduled_meetings']
    assert any(c['type']=='room_clash' for c in data['faculty']['conflict_types'])
    assert not data['integrity']['can_label_fully_validated']


def test_report_respects_explicit_teacher_preferences():
    data=catalog()
    teacher=data['teachers'][0]
    from app.scheduling.store import update_preference
    updated={k:deepcopy(teacher[k]) for k in ('preferred_days','preferred_slots','preferred_courses','unavailable','max_weekly_sessions')}
    updated['preferred_days']=['Fri']
    update_preference(teacher['id'],updated,0)
    view=client.get('/api/reports/overview').json()['faculty']
    entry=next(t for t in view['teachers'] if t['id']==teacher['id'])
    assert entry['has_explicit_preferences'] is True
    assert view['preference_evaluated_meetings']>=0
    assert view['preference_match_percentage'] is None or 0<=view['preference_match_percentage']<=100


def test_valid_saved_academic_source_and_invalid_draft_flagged():
    payload={'credit_limit':18,'start_term':6,'horizon':8,'unavailable_first_term':[]}
    saved=save_academic_plan('Empty test draft',payload,[])
    data=client.get('/api/reports/overview',params={'academic_version':saved['id']}).json()
    assert data['academic']['source']['name']=='Empty test draft'
    assert data['academic']['complete'] is False
    assert not data['integrity']['can_label_fully_validated']


def test_unknown_source_returns_404_without_substituting_baseline():
    assert client.get('/api/reports/overview',params={'academic_version':'missing'}).status_code==404
    assert client.get('/api/reports/overview',params={'faculty_version':'missing'}).status_code==404
    assert client.get('/api/reports/export/pdf',params={'faculty_version':'missing'}).status_code==404


def test_csv_exports_have_consistent_sources_and_headers():
    for kind, header in [('faculty','Instructor'),('rooms','Room'),('student','Semester'),('conflicts','Rule')]:
        response=client.get('/api/reports/export/csv',params={'kind':kind})
        assert response.status_code==200
        assert response.content.startswith(b'\xef\xbb\xbf')
        assert header.encode() in response.content[:120]
        assert 'no-store' in response.headers['cache-control']
    assert client.get('/api/reports/export/csv',params={'kind':'bad'}).status_code==422


def test_csv_formula_injection_guard():
    for cell in ('=SUM(A1)', '+cmd', '-12+3', '@user', '\t=HYPERLINK()'):
        assert _csv_safe(cell).startswith("'")
    assert _csv_safe('Data Structures')=='Data Structures'


def test_pdf_export_is_rendered_from_selected_sources():
    from pypdf import PdfReader
    response=client.get('/api/reports/export/pdf')
    assert response.status_code==200
    assert response.content.startswith(b'%PDF-')
    assert response.headers['content-type']=='application/pdf'
    reader=PdfReader(BytesIO(response.content))
    assert len(reader.pages)>=3
    text='\n'.join(p.extract_text() for p in reader.pages)
    assert 'Academic progression' in text
    assert 'Instructor workload' in text
    assert 'Room utilization' in text
    assert 'Minahil Noor' in text
