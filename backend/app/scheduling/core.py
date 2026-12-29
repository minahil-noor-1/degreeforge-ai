"""Deterministic timetable scheduling with hard constraints and soft faculty preferences.

An allocation is *feasible* if it obeys hard constraints. A preference match is
not a hard requirement; the greedy scheduler aims for good satisfaction without
claiming global optimization. One meeting occupies one 60-minute teaching hour.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from collections import Counter, defaultdict
from copy import deepcopy

DATA_FILE = Path(__file__).resolve().parents[2] / 'data' / 'faculty_demo.json'

@lru_cache(maxsize=1)
def _source_catalog() -> dict:
    data = json.loads(DATA_FILE.read_text(encoding='utf-8'))
    from app.academic.catalog import get_catalog
    academic = get_catalog()
    courses = academic.courses
    if not all(s['course_code'] in courses for s in data['sections']):
        raise ValueError('Faculty sections reference unknown degree courses')
    names={'CS101':'Programming','CS102':'OOP','CS110':'Discrete Math','MA101':'Calculus I',
           'EN101':'Communication','CS111':'Programming Lab','CS201':'Data Structures',
           'CS220':'Database Systems','CS221':'Database Lab','SE210':'Software Eng.',
           'MA201':'Linear Algebra','CS140':'Web Development','CS270':'Operating Systems',
           'CS271':'OS Lab','AI310':'Artificial Intelligence','CS331':'Computer Networks',
           'CS332':'Networks Lab','CS302':'Algorithms','AI401':'Machine Learning',
           'SE401':'Final Project I','SE402':'Final Project II','CS440':'Cloud Computing',
           'EL401':'Professional Elective','IN401':'Internship Prep'}
    for section in data['sections']:
        section['course_name'] = courses[section['course_code']].name
        section['short_name'] = names.get(section['course_code'], section['course_name'])
    for typ in ('sections', 'teachers', 'rooms'):
        if len({item['id'] for item in data[typ]}) != len(data[typ]):
            raise ValueError(f'Duplicate {typ} identifiers')
    for section in data['sections']:
        if not any(section['course_code'] in t['qualified_courses'] for t in data['teachers']):
            raise ValueError(f'No qualified instructor for {section["course_code"]}')
        if not any(r['room_type']==section['room_type'] and r['capacity']>=section['students'] for r in data['rooms']):
            raise ValueError(f'No eligible classroom for {section["id"]}')
    return data


def catalog() -> dict:
    """Merged preferences are read on every request, not cached across users/tests."""
    data = deepcopy(_source_catalog())
    from .store import load_preferences
    preferences = load_preferences()
    overrides = preferences['overrides']
    for teacher in data['teachers']:
        teacher.update(overrides.get(teacher['id'], {}))
    data['preference_revision'] = preferences['revision']
    return data


def _ids(data):
    return ({s['id']:s for s in data['sections']},
            {t['id']:t for t in data['teachers']},
            {r['id']:r for r in data['rooms']})


def _preferred(teacher:dict, course:str, day:str, slot:str) -> tuple[int, list[str]]:
    mismatches=[]
    if teacher.get('preferred_courses') and course not in teacher['preferred_courses']:
        mismatches.append('subject')
    if teacher.get('preferred_days') and day not in teacher['preferred_days']:
        mismatches.append('day')
    if teacher.get('preferred_slots') and slot not in teacher['preferred_slots']:
        mismatches.append('time')
    return (len(mismatches), mismatches)


def validate(assignments:list[dict], data:dict|None=None)->dict:
    data = data if data is not None else catalog()
    sections, teachers, rooms = _ids(data)
    violations=[]
    seen_keys=set()
    teacher_slots=defaultdict(list);room_slots=defaultdict(list);cohort_slots=defaultdict(list)
    section_teachers=defaultdict(set);teacher_load=Counter();room_load=Counter()
    matched=0;evaluated=0;soft_notes=[];teacher_matched=Counter();teacher_evaluated=Counter()

    def add(code,message,row=None):
        violations.append({'code':code,'message':message,
                           'section_id':(row or {}).get('section_id'),
                           'occurrence':(row or {}).get('occurrence')})

    for a in assignments:
        s=sections.get(a['section_id']);t=teachers.get(a['teacher_id']);r=rooms.get(a['room_id'])
        key=(a['section_id'],a['occurrence'])
        if key in seen_keys:add('duplicate_meeting',f'{key[0]} meeting {key[1]} is allocated more than once.',a)
        else:seen_keys.add(key)
        if not s:add('unknown_section',f'Unknown section {a["section_id"]}.',a)
        elif not 1<=a['occurrence']<=s['weekly_sessions']:
            add('invalid_occurrence',f'{s["id"]}: invalid meeting number.',a)
        if not t:add('unknown_teacher',f'Unknown instructor {a["teacher_id"]}.',a)
        if not r:add('unknown_room',f'Unknown room {a["room_id"]}.',a)
        when=f'{a["day"]}:{a["slot"]}'
        if a['day'] not in data['days'] or a['slot'] not in data['slots']:
            add('invalid_timeslot',f'Invalid day or timeslot: {when}.',a)
        if s and t:
            section_teachers[s['id']].add(t['id'])
            if s['course_code'] not in t['qualified_courses']:
                add('qualification',f'{t["name"]} is not qualified for {s["course_code"]} ({s["id"]}).',a)
            if a['day'] in data['days'] and a['slot'] in data['slots']:
                evaluated+=1;teacher_evaluated[t['id']]+=1
                penalty,reasons=_preferred(t,s['course_code'],a['day'],a['slot'])
                if not penalty:matched+=1;teacher_matched[t['id']]+=1
                elif len(soft_notes)<60:
                    soft_notes.append({'section_id':s['id'],'occurrence':a['occurrence'],
                                       'teacher_id':t['id'],'reasons':reasons})
        if s and r:
            if r['room_type']!=s['room_type']:
                add('room_type',f'{s["id"]} needs a {s["room_type"]} room; {r["id"]} is {r["room_type"]}.',a)
            if r['capacity']<s['students']:
                add('room_capacity',f'{r["id"]} seats {r["capacity"]}, fewer than the {s["students"]} students in {s["id"]}.',a)
        if t:
            teacher_load[t['id']]+=1
            if when in t['unavailable']:add('teacher_unavailable',f'{t["name"]} is unavailable {a["day"]} {a["slot"]}.',a)
            teacher_slots[(t['id'],a['day'],a['slot'])].append(a)
        if r:
            room_load[r['id']]+=1
            if when in r['unavailable']:add('room_unavailable',f'{r["id"]} is unavailable {a["day"]} {a["slot"]}.',a)
            room_slots[(r['id'],a['day'],a['slot'])].append(a)
        if s:cohort_slots[(s['cohort'],a['day'],a['slot'])].append(a)
    for sid,ids in section_teachers.items():
        if len(ids)>1:add('split_teacher',f'{sid} has different instructors across its weekly meetings.')
    for index,code in ((teacher_slots,'teacher_clash'),(room_slots,'room_clash'),(cohort_slots,'cohort_clash')):
        for key,events in index.items():
            if len(events)>1:
                add(code,f'{code.replace("_"," ").title()}: {key[0]} at {key[1]} {key[2]} ({", ".join(e["section_id"] for e in events)}).',events[0])
    for tid,load in teacher_load.items():
        if load>teachers[tid]['max_weekly_sessions']:
            add('teacher_overload',f'{teachers[tid]["name"]} has {load} hours/week; maximum is {teachers[tid]["max_weekly_sessions"]}.')
    missing=[{'section_id':s['id'],'occurrence':n} for s in data['sections']
             for n in range(1,s['weekly_sessions']+1) if (s['id'],n) not in seen_keys]
    workloads=[{'teacher_id':t['id'],'name':t['name'],'scheduled':teacher_load[t['id']],
                'maximum':t['max_weekly_sessions'],
                'percentage':round(100*teacher_load[t['id']]/max(1,t['max_weekly_sessions'])),
                'preferred':teacher_matched[t['id']],
                'preference_percentage':round(100*teacher_matched[t['id']]/teacher_evaluated[t['id']]) if teacher_evaluated[t['id']] else None}
               for t in data['teachers']]
    room_usage=[{'room_id':r['id'],'name':r['name'],'scheduled':room_load[r['id']],
                 'available_slots':len(data['days'])*len(data['slots'])-len(r['unavailable'])}
                for r in data['rooms']]
    return {'valid':not violations,'complete':not violations and not missing,
            'violations':violations,'missing':missing,
            'metrics':{'scheduled_meetings':len(seen_keys),
                       'required_meetings':sum(s['weekly_sessions'] for s in data['sections']),
                       'unassigned_meetings':len(missing),'conflict_count':len(violations),
                       'active_teachers':sum(teacher_load[t['id']]>0 for t in data['teachers']),
                       'rooms_used':sum(room_load[r['id']]>0 for r in data['rooms']),
                       'weekly_teaching_hours':len(assignments),
                       'preference_match_percentage':round(100*matched/evaluated) if evaluated else None},
            'preferences':{'matched_meetings':matched,'evaluated_meetings':evaluated,
                           'unmatched_meetings':evaluated-matched,'notes':soft_notes},
            'teacher_workloads':workloads,'room_usage':room_usage}


def _candidate_eligible(fixed:list[dict],s:dict,t:dict,r:dict,day:str,slot:str,sections:dict)->bool:
    if s['course_code'] not in t['qualified_courses']:return False
    if r['room_type']!=s['room_type'] or r['capacity']<s['students']:return False
    when=f'{day}:{slot}'
    if when in t['unavailable'] or when in r['unavailable']:return False
    if sum(a['teacher_id']==t['id'] for a in fixed)>=t['max_weekly_sessions']:return False
    for a in fixed:
        if a['section_id']==s['id']:
            if a['teacher_id']!=t['id'] or a['day']==day:return False
        if a['day']==day and a['slot']==slot:
            if (a['teacher_id']==t['id'] or a['room_id']==r['id'] or a['section_id']==s['id']
                or (a['section_id'] in sections and sections[a['section_id']]['cohort']==s['cohort'])):
                return False
    return True


def candidates(assignments:list[dict],section_id:str,occurrence:int,limit:int=8,data:dict|None=None)->list[dict]:
    """Suggest valid alternatives for one meeting, preserving all other allocations.

    Preference matching is ranked first, then lower workload and chronological order.
    An unrelated existing conflict is not hidden or labelled resolved.
    """
    data=data if data is not None else catalog()
    sections,teachers,rooms=_ids(data)
    s=sections[section_id]
    if not 1<=occurrence<=s['weekly_sessions']:raise ValueError('Invalid meeting number')
    fixed=[a for a in assignments if not(a['section_id']==section_id and a['occurrence']==occurrence)]
    previous=[a for a in fixed if a['section_id']==section_id]
    teacher_options=([teachers[previous[0]['teacher_id']]] if previous and previous[0]['teacher_id'] in teachers
                     else [t for t in data['teachers'] if s['course_code'] in t['qualified_courses']])
    teacher_load=Counter(a['teacher_id'] for a in fixed)
    room_load=Counter(a['room_id'] for a in fixed)
    choices=[]
    for t in teacher_options:
        for day in data['days']:
            for slot in data['slots']:
                for r in data['rooms']:
                    if not _candidate_eligible(fixed,s,t,r,day,slot,sections):continue
                    a={'section_id':section_id,'occurrence':occurrence,'teacher_id':t['id'],
                       'room_id':r['id'],'day':day,'slot':slot}
                    cost,reasons=_preferred(t,s['course_code'],day,slot)
                    # Maintain section teacher consistency and prefer the teacher's requested subjects,
                    # weekdays and times. Lower load breaks ties for fairness.
                    priority=(cost,teacher_load[t['id']]/t['max_weekly_sessions'],
                              room_load[r['id']],data['days'].index(day),data['slots'].index(slot),r['id'])
                    choices.append((priority,a))
    choices.sort(key=lambda item:item[0])
    return [item[1] for item in choices[:limit]]


def auto_schedule(assignments:list[dict],preserve:bool=True,data:dict|None=None)->dict:
    """Bounded feasible scheduler; preferences are ranked but never guaranteed."""
    data=data if data is not None else catalog()
    fixed=[dict(a) for a in assignments] if preserve else []
    initial=validate(fixed,data)
    if initial['violations']:
        raise ValueError('Existing assignments contain conflicts; resolve them or use Rebuild from scratch.')
    target=sorted(data['sections'],key=lambda s:(len([t for t in data['teachers'] if s['course_code'] in t['qualified_courses']]),
                                                    len([r for r in data['rooms'] if r['room_type']==s['room_type'] and r['capacity']>=s['students']]),
                                                    -s['weekly_sessions'],s['id']))
    current=fixed
    for s in target:
        for n in range(1,s['weekly_sessions']+1):
            if any(a['section_id']==s['id'] and a['occurrence']==n for a in current):continue
            suggestions=candidates(current,s['id'],n,limit=1,data=data)
            if suggestions:current.append(suggestions[0])
    current.sort(key=lambda a:(data['days'].index(a['day']),data['slots'].index(a['slot']),a['section_id'],a['occurrence']))
    result=validate(current,data)
    return {'assignments':current,'validation':result,'method':'deterministic-greedy',
            'preserved_existing':preserve,'optimality_guaranteed':False}
