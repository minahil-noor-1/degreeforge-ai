"""Tests for real synthetic planning, honest partial outcomes and independent verification."""
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.academic.catalog import build_catalog, conflict, get_catalog
from app.academic.engine import Options, eligibility, make_plan, validate_semesters
from app.main import app

client = TestClient(app)
CATALOG = get_catalog()


def flatten(plan):
    return [(term["term"], course["code"]) for term in plan["semesters"] for course in term["courses"]]


def test_catalog_integrity_and_earned_credits():
    assert len(CATALOG.courses) == 50
    assert len(CATALOG.completed) == 32
    assert len(CATALOG.pending) == 18
    assert CATALOG.credits_earned == 80
    assert CATALOG.credits_remaining == 48
    assert CATALOG.credits_earned + CATALOG.credits_remaining == CATALOG.policy["credits_required"] == 128
    assert "CS201" in CATALOG.failed
    assert "CS201" not in CATALOG.completed


def test_original_plan_feasible_and_completes_every_required_course():
    plan = make_plan(CATALOG, Options())
    assert plan["status"] == "complete"
    assert plan["metrics"]["scheduled_credits"] == 48
    assert plan["validation"]["valid"] is True
    assert plan["validation"]["complete"] is True
    assert {code for _, code in flatten(plan)} == set(CATALOG.pending)
    assert len(flatten(plan)) == len(set(flatten(plan)))
    assert all(term["credits"] <= 18 for term in plan["semesters"])
    assert plan["metrics"]["last_term"] == 9


def test_lower_credit_limit_is_enforced_without_invented_delay():
    plan = make_plan(CATALOG, Options(credit_limit=12))
    assert plan["status"] == "complete"
    assert plan["validation"]["valid"] is True
    assert plan["metrics"]["scheduled_credits"] == 48
    assert all(term["credits"] <= 12 for term in plan["semesters"])
    # Important: a lower load need not prolong the plan when prerequisites already bottleneck it.
    assert plan["metrics"]["last_term"] == 9


def test_replanning_after_critical_course_becomes_unavailable():
    base = make_plan(CATALOG)
    updated = make_plan(CATALOG, Options(credit_limit=12, unavailable_first_term=("CS201",)))
    courses = {code: term for term, code in flatten(updated)}
    assert updated["status"] == "complete"
    assert courses["CS201"] > 6
    assert courses["CS302"] > courses["CS201"]
    assert courses["AI310"] > courses["CS201"]
    assert courses["SE402"] > courses["SE401"]
    assert updated["metrics"]["last_term"] > base["metrics"]["last_term"]
    assert updated["validation"]["valid"]


def test_short_horizon_returns_explicit_partial_not_false_infeasibility():
    plan = make_plan(CATALOG, Options(credit_limit=3, horizon=4))
    assert plan["status"] == "partial"
    assert plan["validation"]["valid"] is True
    assert plan["validation"]["complete"] is False
    assert plan["metrics"]["unscheduled_credits"] > 0
    assert len(plan["unscheduled"]) > 0
    assert all(course["reason"] for course in plan["unscheduled"])


def test_failed_course_does_not_satisfy_prerequisite():
    records = {r["code"]: r for r in eligibility(CATALOG, 6)}
    assert records["CS201"]["eligible"]
    assert not records["CS302"]["eligible"]
    assert records["CS302"]["unmet_prerequisites"] == ["CS201"]
    assert not records["AI310"]["eligible"]
    assert records["AI310"]["unmet_prerequisites"] == ["CS201"]


def test_offering_and_scenario_exclusions_are_separate_reasons():
    term6 = {r["code"]: r for r in eligibility(CATALOG, 6, unavailable={"CS201"})}
    assert not term6["CS201"]["eligible"]
    assert any("unavailable" in reason for reason in term6["CS201"]["reasons"])
    assert not term6["CS302"]["offered"]
    assert term6["CS302"]["unmet_prerequisites"] == ["CS201"]


def test_independent_verifier_rejects_same_term_prerequisites_and_conflicts():
    submission = [{"term": 6, "courses": ["CS201", "CS302", "CS270", "SE401"]}]
    result = validate_semesters(CATALOG, Options(), submission)
    assert not result["valid"]
    assert any("requires earlier completion" in msg for msg in result["violations"])
    assert any("not offered" in msg for msg in result["violations"])
    assert any("timetable clash" in msg for msg in result["violations"])


def test_verifier_rejects_duplicates_both_within_and_between_terms():
    result = validate_semesters(CATALOG, Options(), [
        {"term": 6, "courses": ["CS201", "CS201"]},
        {"term": 7, "courses": ["CS201"]},
    ])
    assert not result["valid"]
    assert len([x for x in result["violations"] if "duplicate course CS201" in x]) >= 2


def test_verifier_rejects_credit_limit_and_unavailable_course():
    result = validate_semesters(CATALOG, Options(credit_limit=3, unavailable_first_term=("CS201",)), [
        {"term": 6, "courses": ["CS201", "CS220"]},
    ])
    assert not result["valid"]
    assert any("exceed limit" in s for s in result["violations"])
    assert any("excluded" in s for s in result["violations"])


def test_verifier_rejects_nonconsecutive_term_numbers():
    result = validate_semesters(CATALOG, Options(), [{"term": 7, "courses": []}])
    assert not result["valid"]
    assert any("expected semester 6" in s for s in result["violations"])


def test_timetable_edge_overlap_semantics():
    a = CATALOG.courses["CS270"]
    b = CATALOG.courses["SE401"]
    assert conflict(a, b)
    assert not conflict(CATALOG.courses["CS201"], CATALOG.courses["CS270"])


def test_invalid_cycle_in_curriculum_is_rejected():
    original = json.loads((Path(__file__).resolve().parents[1] / "data" / "academic_demo.json").read_text())
    corrupted = copy.deepcopy(original)
    for course in corrupted["courses"]:
        if course["code"] == "CS201":
            course["prerequisites"] = ["CS302"]
            break
    with pytest.raises(ValueError, match="Prerequisite cycle"):
        build_catalog(corrupted)
