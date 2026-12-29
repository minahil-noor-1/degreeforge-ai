"""Read-only faculty catalog, editable drafts, automated suggestions and local snapshots."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from .core import catalog, validate, candidates, auto_schedule
from . import store

router = APIRouter(prefix='/api/scheduling', tags=['Faculty Scheduling — Synthetic'])


class Assignment(BaseModel):
    section_id: str = Field(min_length=1, max_length=40)
    occurrence: int = Field(ge=1, le=10)
    teacher_id: str = Field(min_length=1, max_length=20)
    room_id: str = Field(min_length=1, max_length=20)
    day: str = Field(min_length=3, max_length=10)
    slot: str = Field(min_length=4, max_length=10)


class ScheduleDraft(BaseModel):
    assignments: list[Assignment] = Field(default_factory=list, max_length=300)


class WorkspaceSave(ScheduleDraft):
    expected_revision: int = Field(ge=0)


class VersionSave(ScheduleDraft):
    name: str = Field(min_length=2, max_length=80)


class AutoRequest(ScheduleDraft):
    preserve_existing: bool = True


class SuggestRequest(ScheduleDraft):
    section_id: str
    occurrence: int = Field(ge=1, le=10)
    limit: int = Field(default=6, ge=1, le=15)


def _entries(payload: ScheduleDraft) -> list[dict]:
    return [a.model_dump() for a in payload.assignments]


def _with_validation(record: dict) -> dict:
    return {**record, 'validation': validate(record['assignments'])}


@router.get('/catalog')
def faculty_catalog():
    return catalog()


@router.get('/workspace')
def current_workspace():
    return _with_validation(store.workspace(catalog()['seed_assignments']))


@router.put('/workspace')
def update_workspace(payload: WorkspaceSave):
    try:
        result = store.save_workspace(_entries(payload), payload.expected_revision)
    except store.RevisionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _with_validation(result)


@router.post('/validate')
def check_schedule(payload: ScheduleDraft):
    return validate(_entries(payload))


@router.post('/auto')
def build_schedule(payload: AutoRequest):
    try:
        return auto_schedule(_entries(payload), preserve=payload.preserve_existing)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post('/suggest')
def suggest_meeting(payload: SuggestRequest):
    data = catalog()
    section = next((s for s in data['sections'] if s['id']==payload.section_id), None)
    if section is None or payload.occurrence > section['weekly_sessions']:
        raise HTTPException(status_code=404, detail='Unknown section meeting')
    suggestions = candidates(_entries(payload), payload.section_id, payload.occurrence, payload.limit)
    return {'section_id': payload.section_id, 'occurrence': payload.occurrence,
            'suggestions': suggestions, 'suggestions_are_valid_alternatives': True}


@router.get('/versions')
def version_list():
    return {'versions': [_with_validation(record) for record in store.versions()], 'local_only': True}


@router.post('/versions', status_code=201)
def create_version(payload: VersionSave):
    if len(payload.name.strip()) < 2:
        raise HTTPException(status_code=422, detail='Version name must have at least two non-space characters')
    return _with_validation(store.save_version(payload.name, _entries(payload)))


@router.get('/versions/{version_id}')
def load_version(version_id: str):
    item = store.get_version(version_id)
    if item is None:
        raise HTTPException(status_code=404, detail='Schedule version not found')
    return _with_validation(item)


@router.delete('/versions/{version_id}')
def remove_version(version_id: str):
    if not store.delete_version(version_id):
        raise HTTPException(status_code=404, detail='Schedule version not found')
    return {'deleted': True}


class TeacherPreferences(BaseModel):
    preferred_days: list[str] = Field(default_factory=list, max_length=7)
    preferred_slots: list[str] = Field(default_factory=list, max_length=24)
    preferred_courses: list[str] = Field(default_factory=list, max_length=30)
    unavailable: list[str] = Field(default_factory=list, max_length=80)
    max_weekly_sessions: int = Field(ge=1, le=20)
    expected_revision: int = Field(ge=0)


def _validate_preferences(teacher_id: str, values: TeacherPreferences) -> dict:
    data = catalog()
    teacher = next((t for t in data['teachers'] if t['id'] == teacher_id), None)
    if teacher is None:
        raise HTTPException(status_code=404, detail='Instructor not found')
    checks = [
        ('preferred_days', values.preferred_days, set(data['days'])),
        ('preferred_slots', values.preferred_slots, set(data['slots'])),
        ('preferred_courses', values.preferred_courses, set(teacher['qualified_courses'])),
        ('unavailable', values.unavailable, {f'{day}:{slot}' for day in data['days'] for slot in data['slots']}),
    ]
    for key, items, allowed in checks:
        if len(items) != len(set(items)) or not set(items).issubset(allowed):
            raise HTTPException(status_code=422, detail=f'{key} contains duplicates or unsupported values')
    return values.model_dump(exclude={'expected_revision'})


@router.get('/preferences')
def instructor_preferences():
    result = store.load_preferences()
    return {**result, 'teachers': catalog()['teachers'], 'synthetic': True}


@router.put('/preferences/{teacher_id}')
def update_instructor_preferences(teacher_id: str, payload: TeacherPreferences):
    values = _validate_preferences(teacher_id, payload)
    try:
        result = store.update_preference(teacher_id, values, payload.expected_revision)
    except store.RevisionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    # Return the effective values so the client does not have to guess defaults.
    return {**result, 'teacher': next(t for t in catalog()['teachers'] if t['id'] == teacher_id)}


@router.delete('/preferences/{teacher_id}')
def reset_instructor_preferences(teacher_id: str, expected_revision: int):
    if not any(t['id'] == teacher_id for t in catalog()['teachers']):
        raise HTTPException(status_code=404, detail='Instructor not found')
    try:
        result = store.update_preference(teacher_id, None, expected_revision)
    except store.RevisionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {**result, 'teacher': next(t for t in catalog()['teachers'] if t['id'] == teacher_id)}


class PrintRequest(ScheduleDraft):
    scope: str = 'cohort'
    resource_id: str = 'all'


@router.post('/print/pdf')
def print_timetable(payload: PrintRequest):
    """Render the submitted working draft, never silently substitute the saved workspace."""
    from .printing import printable_pdf
    try:
        content = printable_pdf(_entries(payload), payload.scope, payload.resource_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    resource_slug = ''.join(c for c in payload.resource_id if c.isalnum() or c in ('_', '-'))[:32] or 'all'
    return Response(content=content, media_type='application/pdf', headers={
        'Content-Disposition': f'inline; filename="DegreeForge_{payload.scope}_{resource_slug}_timetable.pdf"',
        'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})
