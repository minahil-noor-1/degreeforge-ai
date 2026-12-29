"""Deterministic semester planner with independent validation.

Schedules are validated against rules, but search uses a bounded beam heuristic;
completion in the fewest possible semesters is NOT mathematically certified.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations

from .catalog import Catalog, conflict, offered


@dataclass(frozen=True)
class Options:
    credit_limit: int = 18
    start_term: int = 6
    horizon: int = 8
    unavailable_first_term: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {"credit_limit": self.credit_limit, "start_term": self.start_term,
                "horizon": self.horizon, "unavailable_first_term": list(self.unavailable_first_term)}


def check_options(catalog: Catalog, o: Options) -> None:
    p = catalog.policy
    if not p["min_credit_limit"] <= o.credit_limit <= p["max_credits_per_term"]:
        raise ValueError(f"Credit limit must be between {p['min_credit_limit']} and {p['max_credits_per_term']}")
    if not p["initial_term"] <= o.start_term <= p["initial_term"] + 6:
        raise ValueError("Start term outside supported synthetic demonstration")
    if not 1 <= o.horizon <= p["maximum_planning_terms"]:
        raise ValueError(f"Planning horizon must be 1 to {p['maximum_planning_terms']} terms")
    unknown = set(o.unavailable_first_term) - set(catalog.pending)
    if unknown:
        raise ValueError(f"Unknown/already completed course exclusions: {', '.join(sorted(unknown))}")


def _importance(catalog: Catalog) -> dict[str, float]:
    children: dict[str, list[str]] = {c: [] for c in catalog.pending}
    for code in catalog.pending:
        for p in catalog.courses[code].prerequisites:
            if p in children:
                children[p].append(code)

    @lru_cache(None)
    def depth(code: str) -> int:
        return 1 + max((depth(c) for c in children[code]), default=0)

    @lru_cache(None)
    def descendants(code: str) -> frozenset[str]:
        return frozenset(c for child in children[code] for c in ({child} | set(descendants(child))))

    return {code: (12 * depth(code) + 4 * len(descendants(code)) +
                   2 * catalog.courses[code].credits +
                   (4 if catalog.courses[code].offering != "every" else 0))
            for code in catalog.pending}


def eligibility(catalog: Catalog, term: int, completed: set[str] | frozenset[str] | None = None,
                unavailable: set[str] | frozenset[str] = frozenset()) -> list[dict]:
    passed = set(catalog.completed if completed is None else completed)
    result = []
    for code in catalog.pending:
        if code in passed:
            continue
        c = catalog.courses[code]
        unmet = [p for p in c.prerequisites if p not in passed]
        is_offered = offered(c, term)
        unavailable_now = code in unavailable
        reasons = []
        if unmet:
            reasons.append("Requires completed prerequisite(s): " + ", ".join(unmet))
        if not is_offered:
            reasons.append(f"Only offered in {c.offering}-numbered semesters")
        if unavailable_now:
            reasons.append("Temporarily unavailable for this semester (scenario restriction)")
        result.append({"code": code, "name": c.name, "credits": c.credits,
                       "status": "retake" if code in catalog.failed else "remaining",
                       "offered": is_offered, "eligible": not reasons, "unmet_prerequisites": unmet,
                       "reasons": reasons or ["Eligible subject to timetable and semester load"],
                       "unlocks": [other for other in catalog.pending if code in catalog.courses[other].prerequisites]})
    return result


def validate_semesters(catalog: Catalog, o: Options, semesters: list[dict]) -> dict:
    """Independent verifier: checks all submitted allocations in chronological order."""
    check_options(catalog, o)
    violations: list[str] = []
    completed = set(catalog.completed)
    scheduled: set[str] = set()
    expected_term = o.start_term
    for index, semester in enumerate(semesters):
        term = semester.get("term")
        if term != expected_term:
            violations.append(f"Term {index + 1}: expected semester {expected_term}, received {term}")
        if index >= o.horizon:
            violations.append(f"Term {term}: exceeds the permitted planning horizon")
        codes = semester.get("courses", [])
        if not isinstance(codes, list):
            violations.append(f"Term {term}: courses must be a list")
            codes = []
        objects = []
        within_term: set[str] = set()
        for code in codes:
            if code not in catalog.courses:
                violations.append(f"Term {term}: unknown course {code}")
                continue
            if code in scheduled or code in within_term:
                violations.append(f"Term {term}: duplicate course {code}")
            within_term.add(code)
            if code in catalog.completed:
                violations.append(f"Term {term}: already completed course {code}")
            course = catalog.courses[code]
            objects.append(course)
            missing = [p for p in course.prerequisites if p not in completed]
            if missing:
                violations.append(f"Term {term}: {code} requires earlier completion of {', '.join(missing)}")
            if not offered(course, term):
                violations.append(f"Term {term}: {code} is not offered")
            if index == 0 and code in o.unavailable_first_term:
                violations.append(f"Term {term}: {code} was excluded from first-term offerings")
        credits = sum(c.credits for c in objects)
        if credits > o.credit_limit:
            violations.append(f"Term {term}: {credits} credit hours exceed limit {o.credit_limit}")
        for a, b in combinations(objects, 2):
            if a.code != b.code and conflict(a, b):
                violations.append(f"Term {term}: timetable clash between {a.code} and {b.code}")
        completed.update(c.code for c in objects)
        scheduled.update(c.code for c in objects)
        expected_term += 1
    missing = [c for c in catalog.pending if c not in scheduled]
    return {
        "valid": not violations, "violations": violations,
        "complete": not missing and not violations, "unscheduled": missing,
        "scheduled_courses": len(scheduled),
        "scheduled_credits": sum(catalog.courses[c].credits for c in scheduled if c in catalog.courses and c not in catalog.completed),
    }


def _choices(catalog: Catalog, elig: list[str], limit: int, importance: dict[str, float], cap: int = 12) -> list[tuple[str, ...]]:
    """Enumerate compatible subsets then return strongest distinct candidates."""
    eligible = sorted(elig, key=lambda code: (-importance[code], code))
    if not eligible:
        return [()]
    # Pairwise conflict matrix is precomputed once for this term/state.
    clashing = {code: {other for other in eligible if other != code and conflict(catalog.courses[code], catalog.courses[other])} for code in eligible}
    found: list[tuple[float, tuple[str, ...], int]] = []

    def explore(i: int, selected: tuple[str, ...], selected_set: frozenset[str], credits: int):
        if i == len(eligible):
            if selected:
                # Scarce offerings and dependency depth are already included in importance.
                score = (sum(importance[c] for c in selected) + credits * 2 + len(selected))
                found.append((score, selected, credits))
            return
        code = eligible[i]
        course = catalog.courses[code]
        if credits + course.credits <= limit and not (selected_set & clashing[code]):
            explore(i + 1, selected + (code,), selected_set | {code}, credits + course.credits)
        explore(i + 1, selected, selected_set, credits)

    explore(0, (), frozenset(), 0)
    found.sort(key=lambda x: (-x[0], -x[2], x[1]))
    return [item[1] for item in found[:cap]] or [()]


def _plain_why_not(catalog: Catalog, options: Options, code: str, done: set[str]) -> str:
    c = catalog.courses[code]
    missing = [p for p in c.prerequisites if p not in done]
    if missing:
        return "Prerequisite(s) not completed within the chosen horizon: " + ", ".join(missing)
    if c.credits > options.credit_limit:
        return f"Course requires {c.credits} credits, above the {options.credit_limit}-credit limit"
    if not any(offered(c, t) and not (t == options.start_term and code in options.unavailable_first_term)
               for t in range(options.start_term, options.start_term + options.horizon)):
        return "No offering within the chosen planning horizon"
    return "Not allocated within this planning horizon; increase the horizon or adjust constraints"


def make_plan(catalog: Catalog, options: Options = Options()) -> dict:
    check_options(catalog, options)
    importance = _importance(catalog)
    n = len(catalog.pending)
    index_of = {code: i for i, code in enumerate(catalog.pending)}
    all_mask = (1 << n) - 1
    # State: (completed_remaining_mask, term_history, weighted_progress_score)
    beam: list[tuple[int, tuple[tuple[int, tuple[str, ...]], ...], float]] = [(0, (), 0.0)]
    best_complete: tuple[int, tuple[tuple[int, tuple[str, ...]], ...], float] | None = None

    for term in range(options.start_term, options.start_term + options.horizon):
        successors: dict[int, tuple[int, tuple[tuple[int, tuple[str, ...]], ...], float]] = {}
        for mask, history, score in beam:
            done = set(catalog.completed) | {code for code, pos in index_of.items() if mask & (1 << pos)}
            usable = [code for code in catalog.pending if code not in done
                      and all(p in done for p in catalog.courses[code].prerequisites)
                      and offered(catalog.courses[code], term)
                      and not (term == options.start_term and code in options.unavailable_first_term)
                      and catalog.courses[code].credits <= options.credit_limit]
            for group in _choices(catalog, usable, options.credit_limit, importance):
                bits = sum(1 << index_of[c] for c in group)
                new_mask = mask | bits
                term_score = sum(importance[c] for c in group)
                # Earlier completion is preferred; tie breaks remain deterministic.
                new_score = score + term_score * (options.start_term + options.horizon - term + 1)
                candidate = (new_mask, history + ((term, group),), new_score)
                previous = successors.get(new_mask)
                if previous is None or candidate[2] > previous[2]:
                    successors[new_mask] = candidate
        if not successors:
            break
        if all_mask in successors:
            best_complete = successors[all_mask]
            break
        beam = sorted(successors.values(), key=lambda s: (
            -s[0].bit_count(), -sum(importance[c] for c in catalog.pending if s[0] & (1 << index_of[c])), -s[2], s[0]
        ))[:48]

    if best_complete is not None:
        chosen = best_complete
    elif beam:
        chosen = min(beam, key=lambda s: (
            -s[0].bit_count(), -sum(catalog.courses[c].credits for c in catalog.pending if s[0] & (1 << index_of[c])), -s[2], s[0]
        ))
    else:
        chosen = (0, (), 0.0)
    history = chosen[1]
    raw = [{"term": term, "courses": list(codes)} for term, codes in history]
    audit = validate_semesters(catalog, options, raw)
    if not audit["valid"]:
        raise RuntimeError("Internal planning verification failed: " + "; ".join(audit["violations"]))
    terms = []
    for term, codes in history:
        courses = [catalog.courses[c].as_dict(
            status="retake" if c in catalog.failed else "remaining") for c in codes]
        terms.append({"term": term, "semester": f"Semester {term}",
                      "credits": sum(c["credits"] for c in courses),
                      "courses": courses, "idle": not bool(courses)})
    final_done = set(catalog.completed) | {c for s in raw for c in s["courses"]}
    unscheduled = [{"code": code, "name": catalog.courses[code].name,
                    "credits": catalog.courses[code].credits,
                    "reason": _plain_why_not(catalog, options, code, final_done)}
                   for code in audit["unscheduled"]]
    return {
        "synthetic": True, "status": "complete" if audit["complete"] else "partial" if audit["scheduled_courses"] else "blocked",
        "search_method": "Deterministic bounded beam-search heuristic; feasible, not guaranteed globally optimal",
        "scenario": options.as_dict(), "semesters": terms,
        "metrics": {
            "terms_used": len(terms), "last_term": terms[-1]["term"] if terms else None,
            "scheduled_courses": audit["scheduled_courses"],
            "scheduled_credits": audit["scheduled_credits"],
            "unscheduled_courses": len(audit["unscheduled"]),
            "unscheduled_credits": catalog.credits_remaining - audit["scheduled_credits"],
            "degree_credits_after_plan": catalog.credits_earned + audit["scheduled_credits"],
        },
        "validation": audit, "unscheduled": unscheduled,
        "warnings": [
            "Synthetic university and student; not official UCP regulations or a real timetable.",
            "Verified against the supplied synthetic rules, but earliest graduation is not proven globally optimal.",
        ],
    }


def compare_plans(catalog: Catalog, baseline: Options, scenario: Options) -> dict:
    base = make_plan(catalog, baseline)
    revised = make_plan(catalog, scenario)
    base_term = {c["code"]: s["term"] for s in base["semesters"] for c in s["courses"]}
    new_term = {c["code"]: s["term"] for s in revised["semesters"] for c in s["courses"]}
    changes = []
    for code in catalog.pending:
        old, new = base_term.get(code), new_term.get(code)
        if old != new:
            changes.append({"code": code, "name": catalog.courses[code].name,
                            "baseline_term": old, "scenario_term": new,
                            "shift": new - old if old is not None and new is not None else None})
    return {
        "synthetic": True, "baseline": base, "scenario": revised,
        "comparison": {
            "term_count_difference": revised["metrics"]["terms_used"] - base["metrics"]["terms_used"],
            "last_term_difference": (
                revised["metrics"]["last_term"] - base["metrics"]["last_term"]
                if revised["metrics"]["last_term"] is not None and base["metrics"]["last_term"] is not None else None),
            "changed_courses": changes,
            "reduced_scheduled_credits": base["metrics"]["scheduled_credits"] - revised["metrics"]["scheduled_credits"],
            "both_complete": base["status"] == revised["status"] == "complete",
        },
    }
