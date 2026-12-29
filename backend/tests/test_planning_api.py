from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_catalog_get_and_student_counts():
    r = client.get('/api/planning/catalog')
    assert r.status_code == 200
    data = r.json()
    assert data['synthetic'] is True
    assert data['student']['credits_earned'] == 80
    assert data['student']['credits_remaining'] == 48
    assert data['student']['credits_required'] == 128
    assert len(data['courses']) == 50
    assert 'synthetic' in data['notice'].lower() or 'invented' in data['notice'].lower()


def test_baseline_and_dynamic_dashboard_agree():
    base = client.get('/api/planning/baseline').json()
    dashboard = client.get('/api/demo/dashboard').json()
    assert base['validation']['valid']
    assert dashboard['student']['courses_remaining'] == 18
    assert sum(s['credits'] for s in dashboard['roadmap']) == base['metrics']['scheduled_credits'] == 48
    assert len(dashboard['roadmap']) == len(base['semesters'])


def test_compare_returns_shift_details_and_real_eligibility():
    r = client.post('/api/planning/compare', json={'credit_limit': 12, 'unavailable_first_term': ['CS201']})
    assert r.status_code == 200
    data = r.json()
    assert data['comparison']['last_term_difference'] == 2
    assert data['comparison']['both_complete'] is True
    assert {c['code'] for c in data['comparison']['changed_courses']} >= {'CS201', 'CS302', 'SE401', 'SE402'}
    assert not next(c for c in data['eligibility'] if c['code'] == 'CS201')['eligible']


def test_validate_endpoint_accepts_real_plan():
    baseline = client.get('/api/planning/baseline').json()
    terms = [{'term': t['term'], 'courses': [c['code'] for c in t['courses']]} for t in baseline['semesters']]
    verdict = client.post('/api/planning/validate', json={'semesters': terms})
    assert verdict.status_code == 200
    assert verdict.json()['valid'] and verdict.json()['complete']


def test_verifier_rejects_invalid_direct_user_plan():
    r = client.post('/api/planning/validate', json={'semesters': [{'term': 6, 'courses': ['CS302']}]})
    assert r.status_code == 200
    assert not r.json()['valid']
    assert any('requires earlier completion' in x for x in r.json()['violations'])


def test_policy_rejects_unsupported_credit_limit():
    r = client.post('/api/planning/plan', json={'credit_limit': 19})
    assert r.status_code == 422
    assert 'between' in str(r.json()['detail'])


def test_policy_rejects_unknown_exclusion_and_repeated_exclusion():
    for excluded in [['MISSING'], ['CS201', 'CS201'], ['CS101']]:
        r = client.post('/api/planning/compare', json={'unavailable_first_term': excluded})
        assert r.status_code == 422


def test_policy_rejects_too_large_horizon():
    assert client.post('/api/planning/compare', json={'horizon': 11}).status_code == 422


def test_eligibility_and_course_detail():
    r = client.get('/api/planning/eligibility?term=6')
    assert r.status_code == 200
    data = r.json()
    assert data['blocked_count'] + data['eligible_count'] == 18
    assert client.get('/api/planning/course/CS201').json()['status'] == 'retake'
    assert client.get('/api/planning/course/not-a-course').status_code == 404


def test_health_phase_reports_phase2():
    assert client.get('/api/health').json()['phase'] == 'phase-12-unified-scheduling'
