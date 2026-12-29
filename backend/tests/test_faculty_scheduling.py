"""Phase 10: coverage of actual scheduling constraints and durable local editing."""
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scheduling.core import auto_schedule, catalog, candidates, validate

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch, tmp_path):
    monkeypatch.setenv('DEGREEFORGE_FACULTY_DB', str(tmp_path / 'faculty.sqlite3'))


def seed():
    return deepcopy(catalog()['seed_assignments'])


def complete():
    result = auto_schedule(seed())
    assert result['validation']['complete']
    return result['assignments']


def types_of(items):
    return {item['code'] for item in validate(items)['violations']}


def test_catalog_reuses_real_degree_course_names():
    c = client.get('/api/scheduling/catalog')
    assert c.status_code == 200
    assert c.json()['synthetic'] is True
    assert len(c.json()['sections']) == 48
    assert len(c.json()['teachers']) == 18
    assert len(c.json()['rooms']) == 12
    assert any(s['course_name'] == 'Data Structures' for s in c.json()['sections'])


def test_seed_is_consistent_but_incomplete():
    r = validate(seed())
    assert r['valid'] and not r['complete']
    assert r['metrics']['scheduled_meetings'] == 5
    assert r['metrics']['required_meetings'] == 96
    assert len(r['missing']) == 91


def test_auto_preserves_existing_and_completes():
    start = seed()
    result = auto_schedule(start)
    assert result['validation']['complete']
    assert result['method'] == 'deterministic-greedy'
    assert not result['optimality_guaranteed']
    assert all(item in result['assignments'] for item in start)


def test_auto_from_empty_draft_completes():
    assert auto_schedule([], preserve=False)['validation']['complete']


def test_unknown_section():
    rows = seed(); rows[0]['section_id'] = 'MISSING'
    assert 'unknown_section' in types_of(rows)


def test_unknown_teacher_and_room():
    rows = seed();rows[0]['teacher_id']='X';rows[1]['room_id']='NOPE'
    assert {'unknown_teacher','unknown_room'} <= types_of(rows)


def test_duplicate_meeting_rejected():
    rows=seed();rows.append(deepcopy(rows[0]))
    assert 'duplicate_meeting' in types_of(rows)


def test_teacher_qualification_enforced():
    rows=seed();rows[0]['teacher_id']='T03'
    assert 'qualification' in types_of(rows)


def test_teacher_conflict():
    rows=seed();rows[2]['day']='Mon';rows[2]['slot']='10:00' # same T02 as CS220-A
    assert 'teacher_clash' in types_of(rows)


def test_room_conflict():
    rows=seed();rows[3]['room_id']='L101' # concurrent with CS201-A Mon 09
    assert 'room_clash' in types_of(rows)


def test_cohort_conflict():
    rows=seed();rows[1]['day']='Mon';rows[1]['slot']='09:00' # CS201-A and CS220-A cohort S3-A
    assert 'cohort_clash' in types_of(rows)


def test_room_capacity_and_type():
    rows=seed();rows[0]['room_id']='L103' # seats 38 exactly -> valid
    assert 'room_capacity' not in types_of(rows)
    rows[0]['room_id']='LAB2' # 28 seats and wrong type
    assert {'room_capacity','room_type'} <= types_of(rows)


def test_teacher_unavailability():
    rows=seed();rows[0]['day']='Tue';rows[0]['slot']='09:00'
    assert 'teacher_unavailable' in types_of(rows)


def test_room_unavailability():
    rows=seed();rows[1]['day']='Thu';rows[1]['slot']='13:00'
    assert 'room_unavailable' in types_of(rows)


def test_instructor_load_limit():
    rows=complete()
    # T01 already has 4 meetings. Reassign three unrelated rows to T01; intentional invalid qualification.
    found=0
    for a in rows:
        if a['teacher_id']!='T01':
            a['teacher_id']='T01';found+=1
            if found==7: break
    assert 'teacher_overload' in types_of(rows)


def test_same_section_must_use_one_teacher():
    rows=complete()
    for a in rows:
        if a['section_id']=='CS201-A' and a['occurrence']==2:
            a['teacher_id']='T07'
    assert 'split_teacher' in types_of(rows)


def test_valid_suggestions_really_pass_validation():
    rows=seed()
    suggestions=candidates(rows,'CS201-A',2,limit=5)
    assert len(suggestions)==5
    for suggestion in suggestions:
        assert validate(rows+[suggestion])['valid']


def test_invalid_fixed_assignments_block_preserve_mode():
    rows=seed();rows.append(deepcopy(rows[0]))
    with pytest.raises(ValueError):auto_schedule(rows,preserve=True)
    assert auto_schedule(rows,preserve=False)['validation']['complete']


def test_api_validate_and_auto():
    r=client.post('/api/scheduling/auto',json={'assignments':seed()})
    assert r.status_code==200 and r.json()['validation']['complete']
    check=client.post('/api/scheduling/validate',json={'assignments':r.json()['assignments']})
    assert check.status_code==200 and check.json()['complete']
    conflict=seed();conflict.append(deepcopy(conflict[0]))
    assert client.post('/api/scheduling/auto',json={'assignments':conflict}).status_code==422


def test_api_suggest_and_validation_of_input():
    r=client.post('/api/scheduling/suggest',json={'assignments':seed(),'section_id':'CS201-A','occurrence':2})
    assert r.status_code==200 and len(r.json()['suggestions'])>0
    assert client.post('/api/scheduling/suggest',json={'assignments':[],'section_id':'MISSING','occurrence':1}).status_code==404
    assert client.post('/api/scheduling/validate',json={'assignments':[{'section_id':'S','occurrence':0,'teacher_id':'T01','room_id':'L101','day':'Mon','slot':'09:00'}]}).status_code==422


def test_workspace_persists_and_prevents_stale_writes():
    first=client.get('/api/scheduling/workspace').json()
    assert first['is_seed'] and first['revision']==0
    saved=client.put('/api/scheduling/workspace',json={'assignments':seed(),'expected_revision':0})
    assert saved.status_code==200 and saved.json()['revision']==1
    assert client.get('/api/scheduling/workspace').json()['assignments']==seed()
    assert client.put('/api/scheduling/workspace',json={'assignments':[],'expected_revision':0}).status_code==409
    assert client.put('/api/scheduling/workspace',json={'assignments':[],'expected_revision':1}).json()['revision']==2


def test_saved_version_roundtrip_and_snapshot_immutable():
    baseline=seed()
    created=client.post('/api/scheduling/versions',json={'name':'Autumn timetable','assignments':baseline})
    assert created.status_code==201
    version=created.json();vid=version['id']
    assert version['validation']['valid']
    assert client.get('/api/scheduling/versions/'+vid).json()['assignments']==baseline
    assert vid in [v['id'] for v in client.get('/api/scheduling/versions').json()['versions']]
    client.put('/api/scheduling/workspace',json={'assignments':[],'expected_revision':0})
    assert client.get('/api/scheduling/versions/'+vid).json()['assignments']==baseline
    assert client.delete('/api/scheduling/versions/'+vid).json()['deleted']
    assert client.get('/api/scheduling/versions/'+vid).status_code==404


def test_reject_blank_snapshot_name():
    assert client.post('/api/scheduling/versions',json={'name':'  ','assignments':[]}).status_code==422


def test_suggestion_repairs_a_real_teacher_collision():
    rows = seed()
    rows[2]['day']='Mon';rows[2]['slot']='10:00'  # T02 is already teaching CS220-A
    assert 'teacher_clash' in types_of(rows)
    choices = candidates(rows,'CS221-A',1,limit=6)
    assert choices
    repaired = [a for a in rows if not (a['section_id']=='CS221-A' and a['occurrence']==1)] + [choices[0]]
    assert validate(repaired)['valid']
