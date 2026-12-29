"""Phase 10.1: persistence, preferences, hard constraints, and expanded scheduling."""
from copy import deepcopy
import os

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.scheduling.core import catalog, validate, auto_schedule, candidates
from app.scheduling import store

client=TestClient(app)

@pytest.fixture(autouse=True)
def isolated_preferences(tmp_path,monkeypatch):
    monkeypatch.setenv('DEGREEFORGE_FACULTY_DB', str(tmp_path/'faculty.sqlite3'))

def preference(teacher,revision=0,**overrides):
    values={k:deepcopy(teacher[k]) for k in
            ('preferred_days','preferred_slots','preferred_courses','unavailable','max_weekly_sessions')}
    values.update(overrides)
    values['expected_revision']=revision
    return values

def test_expanded_catalog_and_legacy_ids():
    d=catalog()
    assert len(d['sections'])==48
    assert len({s['course_code'] for s in d['sections']})==24
    assert len(d['teachers'])==18 and len(d['rooms'])==12
    assert sum(s['weekly_sessions'] for s in d['sections'])==96
    assert all('short_name' in s for s in d['sections'])
    section_ids={s['id'] for s in d['sections']}
    assert all(s['section_id'] in section_ids for s in d['seed_assignments'])

def test_auto_produces_96_valid_meetings_and_measures_preference_match():
    c=catalog()
    for preserve in (True,False):
        result=auto_schedule(c['seed_assignments'],preserve=preserve)
        assert result['validation']['complete']
        assert len(result['assignments'])==96
        assert 0<=result['validation']['metrics']['preference_match_percentage']<=100
        assert result['validation']['metrics']['weekly_teaching_hours']==96
        assert all(w['scheduled']<=w['maximum'] for w in result['validation']['teacher_workloads'])

def test_preferences_are_separate_and_persistent():
    teacher=catalog()['teachers'][0]
    values=preference(teacher,preferred_days=['Fri'],preferred_slots=['15:00'],preferred_courses=['CS201'])
    result=client.put('/api/scheduling/preferences/T01',json=values)
    assert result.status_code==200,result.text
    assert result.json()['revision']==1
    assert store.load_preferences()['overrides']['T01']['preferred_days']==['Fri']
    assert catalog()['teachers'][0]['preferred_days']==['Fri']
    assert client.get('/api/scheduling/preferences').json()['revision']==1

def test_preferences_reject_stale_revision():
    teacher=catalog()['teachers'][0]
    assert client.put('/api/scheduling/preferences/T01',json=preference(teacher)).status_code==200
    assert client.put('/api/scheduling/preferences/T01',json=preference(teacher)).status_code==409

def test_preferred_courses_cannot_grant_unqualified_subjects():
    teacher=catalog()['teachers'][0]
    assert client.put('/api/scheduling/preferences/T01',json=preference(teacher,preferred_courses=['AI401'])).status_code==422

def test_reject_invalid_days_times_and_duplicates():
    t=catalog()['teachers'][0]
    for changed in ({'preferred_days':['Sat']},{'preferred_slots':['18:45']},
                    {'unavailable':['Fri:18:45']},{'preferred_days':['Mon','Mon']}):
        assert client.put('/api/scheduling/preferences/T01',json=preference(t,**changed)).status_code==422

def test_unknown_instructor_and_invalid_load():
    t=catalog()['teachers'][0]
    assert client.put('/api/scheduling/preferences/NO_ID',json=preference(t)).status_code==404
    assert client.put('/api/scheduling/preferences/T01',json=preference(t,max_weekly_sessions=0)).status_code==422

def test_hard_unavailability_invalidates_a_prior_meeting():
    c=catalog()
    a=deepcopy(c['seed_assignments'])
    t=c['teachers'][0]
    assert client.put('/api/scheduling/preferences/T01',json=preference(t,unavailable=['Mon:09:00'])).status_code==200
    assert 'teacher_unavailable' in {v['code'] for v in validate(a)['violations']}
    assert not client.post('/api/scheduling/validate',json={'assignments':a}).json()['valid']

def test_soft_preference_mismatch_does_not_invalidate_meeting():
    c=catalog();t=c['teachers'][0]
    assert client.put('/api/scheduling/preferences/T01',json=preference(t,preferred_days=['Fri'],preferred_slots=['15:00'])).status_code==200
    result=validate([c['seed_assignments'][0]])
    assert result['valid'] and result['preferences']['unmatched_meetings']==1

def test_preference_ranking_when_only_one_teacher_qualifies():
    c=deepcopy(catalog());sec=next(s for s in c['sections'] if s['course_code']=='CS201')
    for t in c['teachers']:
        if t['id']!='T01':
            t['qualified_courses']=[x for x in t['qualified_courses'] if x!='CS201']
    t=next(t for t in c['teachers'] if t['id']=='T01')
    t['preferred_days']=['Fri'];t['preferred_slots']=['15:00'];t['preferred_courses']=['CS201']
    t['unavailable']=[]
    suggestion=candidates([],sec['id'],1,limit=1,data=c)[0]
    assert (suggestion['teacher_id'],suggestion['day'],suggestion['slot'])==('T01','Fri','15:00')

def test_preferences_reset():
    t=catalog()['teachers'][0]
    client.put('/api/scheduling/preferences/T01',json=preference(t,preferred_days=['Fri']))
    result=client.delete('/api/scheduling/preferences/T01?expected_revision=1')
    assert result.status_code==200
    assert catalog()['teachers'][0]['preferred_days']==t['preferred_days']
    assert client.delete('/api/scheduling/preferences/T01?expected_revision=1').status_code==409

def test_saved_snapshot_unaffected_by_preference_edit():
    c=catalog()
    snap=client.post('/api/scheduling/versions',json={'name':'Original','assignments':c['seed_assignments']}).json()
    teacher=c['teachers'][0]
    client.put('/api/scheduling/preferences/T01',json=preference(teacher,preferred_days=['Fri']))
    loaded=client.get('/api/scheduling/versions/'+snap['id']).json()
    assert loaded['assignments']==c['seed_assignments']

def test_preference_db_isolated_between_instances(tmp_path,monkeypatch):
    teacher=catalog()['teachers'][0]
    client.put('/api/scheduling/preferences/T01',json=preference(teacher,preferred_days=['Fri']))
    monkeypatch.setenv('DEGREEFORGE_FACULTY_DB',str(tmp_path/'new.sqlite3'))
    assert store.load_preferences()['revision']==0
    assert catalog()['teachers'][0]['preferred_days']==teacher['preferred_days']
