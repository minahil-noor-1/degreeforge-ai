"""Read-only deterministic MCP tool implementations using Phase 2 academic rules.

All records are synthetic; no live university system is accessed. These functions
are deliberately independent of MCP so correctness can be tested without a server.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any

from ..academic.catalog import get_catalog, conflict, offered
from ..academic.engine import Options, check_options, eligibility, validate_semesters


def _codes(values: list[str], *, max_count: int = 50) -> list[str]:
    if len(values) > max_count:
        raise ValueError(f"Maximum {max_count} course codes per request")
    codes = [v.strip().upper() for v in values]
    c = get_catalog()
    if any(code not in c.courses for code in codes):
        raise ValueError("Unknown course code(s): " + ", ".join(sorted(set(codes) - set(c.courses))))
    if len(codes) != len(set(codes)):
        raise ValueError("Duplicate course code is not allowed")
    return codes


def course_prerequisites(course_code: str, term: int = 6) -> dict[str, Any]:
    c = get_catalog()
    code = course_code.strip().upper()
    if code not in c.courses:
        raise ValueError(f"Unknown course code: {course_code[:40]}")
    if not 1 <= term <= 30:
        raise ValueError("Term must be between 1 and 30")
    crs = c.courses[code]
    missing = [p for p in crs.prerequisites if p not in c.completed]
    return {"course": code, "name": crs.name, "term": term, "prerequisites": list(crs.prerequisites),
            "missing_prerequisites": missing, "prerequisites_met": not bool(missing),
            "offered": offered(crs, term), "eligible": not missing and offered(crs, term),
            "synthetic": True}


def credit_limit(course_codes: list[str], max_credits: int = 18) -> dict[str, Any]:
    c = get_catalog()
    codes = _codes(course_codes)
    if not c.policy['min_credit_limit'] <= max_credits <= c.policy['max_credits_per_term']:
        raise ValueError('Credit limit outside synthetic academic policy')
    total = sum(c.courses[code].credits for code in codes)
    return {"courses": codes, "credits": total, "max_credits": max_credits,
            "within_limit": total <= max_credits, "remaining_capacity": max_credits-total, "synthetic": True}


def course_offerings(term: int, eligible_only: bool = False) -> dict[str, Any]:
    c = get_catalog()
    if not c.policy['initial_term'] <= term <= c.policy['initial_term'] + c.policy['maximum_planning_terms']:
        raise ValueError('Term outside supported synthetic planning range')
    status = {item['code']: item for item in eligibility(c, term)}
    available = [code for code in c.pending if offered(c.courses[code], term)
                 and (not eligible_only or status[code]['eligible'])]
    return {"term": term, "eligible_only": eligible_only, "courses": available,
            "count": len(available), "synthetic": True}


def schedule_conflicts(course_codes: list[str]) -> dict[str, Any]:
    c = get_catalog()
    codes = _codes(course_codes)
    pairs = [{"a": a, "b": b} for a, b in combinations(codes, 2)
             if conflict(c.courses[a], c.courses[b])]
    return {"courses": codes, "conflicts": pairs, "conflict_free": not bool(pairs), "synthetic": True}


def plan_audit(semesters: list[dict], credit_limit: int = 18, start_term: int = 6,
               horizon: int = 8, unavailable_first_term: list[str] | None = None) -> dict[str, Any]:
    c = get_catalog()
    if len(semesters) > 20:
        raise ValueError('Too many semesters')
    excluded = _codes(unavailable_first_term or [], max_count=30)
    options = Options(credit_limit, start_term, horizon, tuple(excluded))
    check_options(c, options)
    cleaned = []
    for term in semesters:
        if not isinstance(term, dict) or not isinstance(term.get('term'), int) or not isinstance(term.get('courses'), list):
            raise ValueError('Each semester needs an integer term and course list')
        codes = _codes(term['courses'], max_count=40)
        cleaned.append({'term': term['term'], 'courses': codes})
    result = validate_semesters(c, options, cleaned)
    return {"audit": result, "valid": result['valid'], "complete": result['complete'],
            "credit_limit": credit_limit, "semesters_checked": len(cleaned), "synthetic": True}
