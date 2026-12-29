"""Phase 9: server-owned validation, comparison and durable local plan versions."""
from fastapi.testclient import TestClient
import pytest

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_plan_database(tmp_path, monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_PLANS_DB', str(tmp_path / 'plans.sqlite3'))


def baseline():
    result = client.get('/api/planning/baseline').json()
    return {
        'scenario': result['scenario'],
        'semesters': [{'term': s['term'], 'courses': [c['code'] for c in s['courses']]}
                      for s in result['semesters']],
    }


def test_validate_complete_baseline():
    result = client.post('/api/planning/editor/validate', json=baseline())
    assert result.status_code == 200
    data = result.json()
    assert data['validation']['valid'] and data['validation']['complete']
    assert data['metrics']['scheduled_credits_unique'] == 48
    assert data['label'] == 'Validated complete'


def test_move_prerequisite_into_later_term_shows_failure():
    plan = baseline()
    for semester in plan['semesters']:
        if 'CS201' in semester['courses']:
            semester['courses'].remove('CS201')
    plan['semesters'][-1]['courses'].append('CS201')
    result = client.post('/api/planning/editor/validate', json=plan).json()
    assert not result['validation']['valid']
    assert any('requires earlier completion' in msg for msg in result['validation']['violations'])


def test_rejects_duplicate_allocation():
    plan = baseline()
    code = plan['semesters'][0]['courses'][0]
    plan['semesters'][1]['courses'].append(code)
    data = client.post('/api/planning/editor/validate', json=plan).json()
    assert not data['validation']['valid']
    assert any('duplicate course' in v for v in data['validation']['violations'])


def test_exclude_course_from_first_semester():
    plan = baseline()
    code = plan['semesters'][0]['courses'][0]
    plan['scenario']['unavailable_first_term'] = [code]
    result = client.post('/api/planning/editor/validate', json=plan).json()
    assert not result['validation']['valid']
    assert any('excluded from first-term offerings' in v for v in result['validation']['violations'])


def test_partial_draft_reports_unscheduled():
    plan = baseline()
    first = plan['semesters'][0]['courses'].pop()
    result = client.post('/api/planning/editor/validate', json=plan).json()
    assert first in result['validation']['unscheduled']
    assert not result['validation']['complete']


def test_save_load_list_delete_roundtrip():
    draft = baseline()
    saved = client.post('/api/planning/versions', json={**draft, 'name': 'Balanced plan'})
    assert saved.status_code == 201
    item = saved.json()
    assert item['name'] == 'Balanced plan'
    assert item['validation']['valid']
    ref = item['id']
    assert ref in [x['id'] for x in client.get('/api/planning/versions').json()['versions']]
    loaded = client.get('/api/planning/versions/' + ref).json()
    assert loaded['semesters'] == draft['semesters']
    assert loaded['scenario'] == draft['scenario']
    assert client.delete('/api/planning/versions/' + ref).json()['deleted']
    assert client.get('/api/planning/versions/' + ref).status_code == 404


def test_invalid_version_stays_explicitly_invalid():
    draft = baseline()
    draft['semesters'][0]['courses'].append('CS302')  # unmet prerequisite
    saved = client.post('/api/planning/versions', json={**draft, 'name': 'Work in progress'}).json()
    assert saved['label'] == 'Invalid draft'
    assert not client.get('/api/planning/versions/' + saved['id']).json()['validation']['valid']


def test_compare_reports_course_moves():
    original = baseline()
    changed = baseline()
    moved = changed['semesters'][0]['courses'].pop()
    changed['semesters'][1]['courses'].append(moved)
    result = client.post('/api/planning/editor/compare', json={'baseline': original, 'candidate': changed})
    assert result.status_code == 200
    changes = {c['code']: c for c in result.json()['changed_courses']}
    assert changes[moved]['before_term'] == original['semesters'][0]['term']
    assert changes[moved]['after_term'] == changed['semesters'][1]['term']


def test_rejects_out_of_range_options():
    draft = baseline()
    draft['scenario']['credit_limit'] = 25
    assert client.post('/api/planning/editor/validate', json=draft).status_code == 422


def test_names_cannot_be_empty_or_excessively_long():
    for name in ['', '   ', 'x' * 81]:
        assert client.post('/api/planning/versions', json={**baseline(), 'name': name}).status_code == 422


def test_local_store_persists_between_db_connections():
    draft = baseline()
    saved = client.post('/api/planning/versions', json={**draft, 'name': 'Saved across sessions'}).json()
    from app.academic.versions import get
    assert get(saved['id'])['name'] == 'Saved across sessions'
