"""Reproducible read-only analytics from CURRENT synthetic academic and scheduling data.

No invented historical trends or LLM-generated metrics. The selected snapshot is
revalidated against the CURRENT course catalog and teacher preferences, and all
metrics are computed from that selection on each request.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import mean

from app.academic.catalog import get_catalog, catalog_payload
from app.academic.engine import Options, make_plan
from app.academic.edition import summarize as summarize_edited
from app.academic import versions as academic_versions
from app.scheduling.core import catalog as faculty_catalog, validate as validate_faculty
from app.scheduling import store as faculty_store


class ReportSourceNotFound(ValueError):
    pass


def _academic_data(version_id: str | None) -> tuple[dict, dict, dict]:
    course_catalog = get_catalog()
    catalog = catalog_payload(course_catalog)
    if version_id:
        saved = academic_versions.get(version_id)
        if saved is None:
            raise ReportSourceNotFound('Academic plan version does not exist')
        scenario = saved['scenario']
        opts = Options(scenario['credit_limit'], scenario['start_term'], scenario['horizon'],
                       tuple(scenario.get('unavailable_first_term', [])))
        summary = summarize_edited(course_catalog, opts, saved['semesters'])
        semester_rows = []
        for term in saved['semesters']:
            codes = term['courses']
            semester_rows.append({'term': term['term'], 'semester': f'Semester {term["term"]}',
                'credits': sum(course_catalog.courses[c].credits for c in codes if c in course_catalog.courses),
                'courses': [{'code': c, 'name': course_catalog.courses[c].name,
                             'credits': course_catalog.courses[c].credits,
                             'category': course_catalog.courses[c].category}
                            for c in codes if c in course_catalog.courses]})
        status = summary['label']
        validation = summary['validation']
        source = {'kind': 'saved_version', 'name': saved['name'], 'version_id': version_id,
                  'created_at': saved['created_at']}
    else:
        generated = make_plan(course_catalog, Options())
        semester_rows = generated['semesters']
        validation = generated['validation']
        status = 'Validated complete' if generated['status']=='complete' and validation['valid'] else 'Incomplete baseline'
        source = {'kind': 'computed_baseline', 'name': 'Deterministic baseline', 'version_id': None, 'created_at': None}
    status_counts = Counter(c['status'] for c in catalog['courses'])
    pending = [c for c in catalog['courses'] if c['status'] != 'completed']
    category_counts = defaultdict(lambda: {'credits': 0, 'courses': 0})
    for c in pending:
        category_counts[c['category']]['credits'] += c['credits']
        category_counts[c['category']]['courses'] += 1
    credits_by_term = [{'term': row['term'], 'label': row['semester'], 'credits': row['credits'],
                        'courses': len(row['courses'])} for row in semester_rows]
    remaining = catalog['student']['credits_remaining']
    return {
        'source': source, 'status': status, 'valid': validation['valid'],
        'complete': validation['complete'], 'violations': validation['violations'],
        'unscheduled': validation.get('unscheduled', []),
        'credits_earned': catalog['student']['credits_earned'],
        'credits_required': catalog['student']['credits_required'],
        'credits_remaining': remaining,
        'progress_percentage': round(100 * catalog['student']['credits_earned'] /
                                      max(1, catalog['student']['credits_required']), 1),
        'courses_completed': status_counts['completed'],
        'courses_remaining': len(pending), 'courses_to_retake': status_counts['retake'],
        'last_scheduled_term': max((row['term'] for row in semester_rows if row['courses']), default=None),
        'term_loads': credits_by_term,
        'categories': [{'category': cat, **numbers} for cat, numbers in sorted(category_counts.items())],
        'semester_details': [{'term': row['term'], 'label': row['semester'], 'credits': row['credits'],
                              'courses': [{'code': c['code'], 'name': c['name'], 'credits': c['credits']}
                                          for c in row['courses']]} for row in semester_rows],
    }, catalog, validation


def _faculty_data(version_id: str | None) -> tuple[dict, dict, list[dict]]:
    fc = faculty_catalog()
    if version_id:
        version = faculty_store.get_version(version_id)
        if version is None:
            raise ReportSourceNotFound('Faculty timetable version does not exist')
        assignments = version['assignments']
        source = {'kind': 'saved_version', 'name': version['name'], 'version_id': version_id,
                  'created_at': version['created_at']}
    else:
        workspace = faculty_store.workspace(fc['seed_assignments'])
        assignments = workspace['assignments']
        source = {'kind': 'starter_seed' if workspace['is_seed'] else 'saved_workspace',
                  'name': 'Starter timetable (unsaved)' if workspace['is_seed'] else 'Saved faculty workspace',
                  'version_id': None, 'revision': workspace['revision'],
                  'created_at': workspace['updated_at']}
    audit = validate_faculty(assignments, data=fc)
    teacher_index = {t['id']: t for t in fc['teachers']}
    room_index = {r['id']: r for r in fc['rooms']}
    section_index = {s['id']: s for s in fc['sections']}
    counts = Counter(a['teacher_id'] for a in assignments)
    room_counts = Counter(a['room_id'] for a in assignments)
    violations_by_type = Counter(v['code'] for v in audit['violations'])
    weekday_usage = Counter(a['day'] for a in assignments if a['day'] in fc['days'])
    timeslot_usage = Counter(a['slot'] for a in assignments if a['slot'] in fc['slots'])
    # Each distinct occupied room-day-slot is one occupied cell; report overlaps separately.
    occupied = {(a['room_id'], a['day'], a['slot']) for a in assignments
                if a['room_id'] in room_index and a['day'] in fc['days'] and a['slot'] in fc['slots']}
    available = {(r['id'], day, slot) for r in fc['rooms'] for day in fc['days'] for slot in fc['slots']
                 if f'{day}:{slot}' not in r['unavailable']}
    hours = len(assignments)
    teacher_rows = []
    for teacher in fc['teachers']:
        assigned = [a for a in assignments if a['teacher_id'] == teacher['id']]
        considered = len(assigned)
        match_counts = Counter()
        subject_misses = day_misses = time_misses = 0
        for a in assigned:
            section = section_index.get(a['section_id'])
            if not section: continue
            if teacher['preferred_courses'] and section['course_code'] not in teacher['preferred_courses']:
                subject_misses += 1
            if teacher['preferred_days'] and a['day'] not in teacher['preferred_days']:
                day_misses += 1
            if teacher['preferred_slots'] and a['slot'] not in teacher['preferred_slots']:
                time_misses += 1
            if ((not teacher['preferred_courses'] or section['course_code'] in teacher['preferred_courses'])
                and (not teacher['preferred_days'] or a['day'] in teacher['preferred_days'])
                and (not teacher['preferred_slots'] or a['slot'] in teacher['preferred_slots'])):
                match_counts['matched'] += 1
        configured = bool(teacher['preferred_courses'] or teacher['preferred_days'] or teacher['preferred_slots'])
        teacher_rows.append({
            'id': teacher['id'], 'name': teacher['name'], 'specialization': teacher['specialization'],
            'hours': counts[teacher['id']], 'capacity': teacher['max_weekly_sessions'],
            'utilization_percentage': round(100 * counts[teacher['id']] / max(1, teacher['max_weekly_sessions']), 1),
            'preferred_meetings': match_counts['matched'],
            'preference_match_percentage': round(100 * match_counts['matched'] / considered, 1) if considered else None,
            'has_explicit_preferences': configured,
            'subject_misses': subject_misses, 'day_misses': day_misses, 'time_misses': time_misses,
        })
    room_rows = []
    heatmap = []
    for room in fc['rooms']:
        available_count = len([x for x in available if x[0] == room['id']])
        room_occupied = len([x for x in occupied if x[0] == room['id'] and x in available])
        room_rows.append({'id': room['id'], 'name': room['name'], 'type': room['room_type'],
                          'capacity': room['capacity'], 'meetings': room_counts[room['id']],
                          'occupied_slots': room_occupied, 'available_slots': available_count,
                          'utilization_percentage': round(100 * room_occupied / available_count, 1) if available_count else None})
    for day in fc['days']:
        for slot in fc['slots']:
            total_available = sum((r['id'], day, slot) in available for r in fc['rooms'])
            used = sum((r['id'], day, slot) in occupied and (r['id'], day, slot) in available for r in fc['rooms'])
            heatmap.append({'day': day, 'slot': slot, 'occupied_rooms': used, 'available_rooms': total_available,
                            'utilization_percentage': round(100 * used / total_available, 1) if total_available else None})
    by_cohort = Counter(section_index[a['section_id']]['cohort'] for a in assignments if a['section_id'] in section_index)
    pref_evaluated = sum(x['hours'] for x in teacher_rows if x['has_explicit_preferences'])
    pref_matched = sum(x['preferred_meetings'] for x in teacher_rows if x['has_explicit_preferences'])
    sorted_workloads = sorted(teacher_rows, key=lambda row: (-row['hours'], row['name']))
    return {
        'source': source, 'status': 'Complete and validated' if audit['complete'] else
                  'Incomplete draft' if audit['valid'] else 'Conflicting draft',
        'valid': audit['valid'], 'complete': audit['complete'],
        'total_sections': len(fc['sections']), 'teacher_count': len(fc['teachers']),
        'room_count': len(fc['rooms']), 'scheduled_meetings': audit['metrics']['scheduled_meetings'],
        'required_meetings': audit['metrics']['required_meetings'],
        'unassigned_meetings': len(audit['missing']),
        'hard_violations': len(audit['violations']),
        'weekly_contact_hours': hours,
        'preference_match_percentage': round(100 * pref_matched / pref_evaluated, 1) if pref_evaluated else None,
        'preference_evaluated_meetings': pref_evaluated,
        'room_utilization_percentage': round(100 * len(occupied & available) / len(available), 1) if available else None,
        'total_room_slots': len(available), 'occupied_room_slots': len(occupied & available),
        'workload_average_hours': round(mean([x['hours'] for x in teacher_rows]), 2) if teacher_rows else 0,
        'conflict_types': [{'type': code, 'count': count} for code, count in sorted(violations_by_type.items())],
        'conflicts': audit['violations'],
        'teachers': sorted_workloads, 'rooms': room_rows, 'heatmap': heatmap,
        'daily_meetings': [{'day': day, 'meetings': weekday_usage[day]} for day in fc['days']],
        'slot_meetings': [{'slot': slot, 'meetings': timeslot_usage[slot]} for slot in fc['slots']],
        'cohorts': [{'cohort': cohort, 'meetings': count} for cohort, count in sorted(by_cohort.items())],
    }, fc, assignments


def build_report(*, academic_version: str | None = None, faculty_version: str | None = None) -> dict:
    academic, _, _ = _academic_data(academic_version)
    faculty, _, _ = _faculty_data(faculty_version)
    return {
        'report_id': 'degreeforge-academic-operations',
        'generated_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'synthetic': True,
        'disclaimer': 'Synthetic demonstration data. Not an official university transcript, timetable, or policy.',
        'academic': academic, 'faculty': faculty,
        'integrity': {'academic_source_validated': academic['valid'],
                      'faculty_source_validated': faculty['valid'],
                      'academic_complete': academic['complete'],
                      'faculty_complete': faculty['complete'],
                      'can_label_fully_validated': academic['complete'] and faculty['complete']},
    }
