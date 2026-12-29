"""Validation, reporting and comparison for manually edited semester schedules."""
from __future__ import annotations

from .catalog import Catalog
from .engine import Options, validate_semesters


def summarize(catalog: Catalog, options: Options, semesters: list[dict]) -> dict:
    audit = validate_semesters(catalog, options, semesters)
    allocations = {code: s['term'] for s in semesters for code in s['courses']
                   if code in catalog.pending}
    credits = sum(catalog.courses[code].credits for code in set(allocations))
    last_term = max(allocations.values(), default=None)
    return {
        'validation': audit,
        'metrics': {
            'scheduled_credits_unique': credits,
            'scheduled_courses_unique': len(allocations),
            'remaining_courses': len(audit['unscheduled']),
            'last_scheduled_term': last_term,
        },
        'allocations': allocations,
        'label': 'Validated complete' if audit['complete'] else 'Valid partial draft' if audit['valid'] else 'Invalid draft',
        'synthetic': True,
    }


def compare(catalog: Catalog, baseline: dict, candidate: dict) -> dict:
    before = summarize(catalog, baseline['options'], baseline['semesters'])
    after = summarize(catalog, candidate['options'], candidate['semesters'])
    changed = []
    for code in catalog.pending:
        old, new = before['allocations'].get(code), after['allocations'].get(code)
        if old != new:
            changed.append({
                'code': code, 'name': catalog.courses[code].name,
                'before_term': old, 'after_term': new,
                'shift': new - old if old is not None and new is not None else None,
            })
    return {
        'baseline': before,
        'candidate': after,
        'changed_courses': changed,
        'comparison_is_valid': before['validation']['valid'] and after['validation']['valid'],
        'both_complete': before['validation']['complete'] and after['validation']['complete'],
        'note': 'Semester shifts are descriptive, not evidence of globally optimal graduation timing.',
    }
