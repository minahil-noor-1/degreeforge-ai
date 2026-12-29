"""Public deterministic planning endpoints. No LLM or agent tool execution occurs here."""
from __future__ import annotations
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .catalog import catalog_payload, get_catalog
from .dependencies import dependency_graph
from .engine import Options, check_options, compare_plans, eligibility, make_plan, validate_semesters

router = APIRouter(prefix="/api/planning", tags=["Academic Planning — Phase 2"])


class PlanningOptions(BaseModel):
    credit_limit: int = Field(default=18, ge=1, le=30)
    start_term: int = Field(default=6, ge=1, le=30)
    horizon: int = Field(default=8, ge=1, le=20)
    unavailable_first_term: list[str] = Field(default_factory=list, max_length=50)

    def to_options(self) -> Options:
        if len(self.unavailable_first_term) != len(set(self.unavailable_first_term)):
            raise HTTPException(status_code=422, detail="First-term exclusions must be unique")
        options = Options(self.credit_limit, self.start_term, self.horizon, tuple(self.unavailable_first_term))
        try:
            check_options(get_catalog(), options)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return options


class SemesterSubmission(BaseModel):
    term: int = Field(ge=1, le=30)
    courses: list[str] = Field(default_factory=list, max_length=50)


class ValidationRequest(BaseModel):
    scenario: PlanningOptions = Field(default_factory=PlanningOptions)
    semesters: list[SemesterSubmission] = Field(default_factory=list, max_length=20)


@router.get("/catalog")
def catalog():
    return catalog_payload(get_catalog())


@router.get("/baseline")
def baseline():
    return make_plan(get_catalog(), Options())


@router.get("/eligibility")
def course_eligibility(term: Annotated[int, Query(ge=6, le=12)] = 6):
    c = get_catalog()
    records = eligibility(c, term)
    return {"term": term, "synthetic": True, "eligible_count": sum(r["eligible"] for r in records),
            "blocked_count": sum(not r["eligible"] for r in records), "courses": records}


@router.post("/plan")
def generate_plan(payload: PlanningOptions):
    return make_plan(get_catalog(), payload.to_options())


@router.post("/compare")
def compare(payload: PlanningOptions):
    options = payload.to_options()
    c = get_catalog()
    result = compare_plans(c, Options(), options)
    result["eligibility"] = eligibility(c, options.start_term, unavailable=set(options.unavailable_first_term))
    return result


@router.post("/validate")
def validate(payload: ValidationRequest):
    o = payload.scenario.to_options()
    return validate_semesters(get_catalog(), o, [s.model_dump() for s in payload.semesters])


@router.get("/course/{course_code}")
def course_detail(course_code: str):
    c = get_catalog()
    code = course_code.strip().upper()
    if code not in c.courses:
        raise HTTPException(status_code=404, detail=f"Unknown course: {course_code}")
    course = c.courses[code]
    unlocks = [other.code for other in c.courses.values() if code in other.prerequisites]
    return course.as_dict(status="completed" if code in c.completed else "retake" if code in c.failed else "remaining",
                          unlocks=tuple(unlocks))


@router.get("/dependencies")
def dependencies():
    """Prerequisite graph (prerequisite -> dependent) for the frontend."""
    return dependency_graph(get_catalog())


# Phase 9 — manually editable, server-validated schedules and immutable local versions.
from . import versions as plan_versions  # noqa: E402
from .edition import compare as compare_edited, summarize  # noqa: E402


class EditorDraft(BaseModel):
    scenario: PlanningOptions = Field(default_factory=PlanningOptions)
    semesters: list[SemesterSubmission] = Field(default_factory=list, max_length=20)

    def parsed(self) -> dict:
        return {'options': self.scenario.to_options(),
                'semesters': [s.model_dump() for s in self.semesters]}


class SavePlanRequest(EditorDraft):
    name: str = Field(min_length=2, max_length=80)


class DraftComparisonRequest(BaseModel):
    baseline: EditorDraft
    candidate: EditorDraft


def _view_saved(item: dict) -> dict:
    opts = PlanningOptions.model_validate(item['scenario']).to_options()
    summary = summarize(get_catalog(), opts, item['semesters'])
    return {**item, **summary}


@router.post('/editor/validate')
def validate_edited_plan(payload: EditorDraft):
    draft = payload.parsed()
    return summarize(get_catalog(), draft['options'], draft['semesters'])


@router.post('/editor/compare')
def compare_edited_plans(payload: DraftComparisonRequest):
    return compare_edited(get_catalog(), payload.baseline.parsed(), payload.candidate.parsed())


@router.get('/versions')
def list_saved_plans():
    return {'versions': [_view_saved(item) for item in plan_versions.all_versions()],
            'local_only': True}


@router.post('/versions', status_code=201)
def save_plan_version(payload: SavePlanRequest):
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Version name cannot be blank")
    draft = payload.parsed()
    # Persisting invalid drafts is permitted, but they remain explicitly invalid.
    summary = summarize(get_catalog(), draft['options'], draft['semesters'])
    item = plan_versions.save(payload.name, payload.scenario.model_dump(), draft['semesters'])
    return {**item, **summary}


@router.get('/versions/{version_id}')
def retrieve_plan_version(version_id: str):
    item = plan_versions.get(version_id)
    if item is None:
        raise HTTPException(status_code=404, detail='Saved plan not found')
    return _view_saved(item)


@router.delete('/versions/{version_id}')
def delete_plan_version(version_id: str):
    if not plan_versions.remove(version_id):
        raise HTTPException(status_code=404, detail='Saved plan not found')
    return {'deleted': True}
