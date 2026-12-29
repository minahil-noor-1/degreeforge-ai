"""Load and validate synthetic academic data independently of LLMs."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "academic_demo.json"
DAYS = {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}
OFFERINGS = {"every", "odd", "even"}


@dataclass(frozen=True)
class Meeting:
    day: str
    start: int  # minutes since midnight
    end: int

    def as_dict(self) -> dict:
        return {"day": self.day, "start": clock(self.start), "end": clock(self.end)}


def clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes(value: str) -> int:
    try:
        h, m = (int(x) for x in value.split(":"))
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid clock time: {value}") from exc
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"Invalid clock time: {value}")
    return 60 * h + m


@dataclass(frozen=True)
class Course:
    code: str
    name: str
    credits: int
    prerequisites: tuple[str, ...]
    offering: str
    meetings: tuple[Meeting, ...]
    category: str

    def as_dict(self, *, status: str = "remaining", unlocks: tuple[str, ...] = ()) -> dict:
        return {
            "code": self.code, "name": self.name, "credits": self.credits,
            "prerequisites": list(self.prerequisites), "offering": self.offering,
            "meetings": [m.as_dict() for m in self.meetings],
            "category": self.category, "status": status, "unlocks": list(unlocks),
        }


@dataclass(frozen=True)
class Catalog:
    institution: str
    program: str
    notice: str
    policy: dict
    student: dict
    courses: dict[str, Course]
    completed: frozenset[str]
    failed: frozenset[str]
    pending: tuple[str, ...]
    credits_earned: int
    credits_remaining: int


def _read(raw: dict) -> Catalog:
    courses: dict[str, Course] = {}
    for entry in raw["courses"]:
        code = entry["code"].strip().upper()
        if code in courses:
            raise ValueError(f"Duplicate course: {code}")
        if not isinstance(entry["credits"], int) or not 1 <= entry["credits"] <= 6:
            raise ValueError(f"Invalid credits for {code}")
        if entry["offering"] not in OFFERINGS:
            raise ValueError(f"Invalid offering for {code}")
        meetings = []
        for m in entry["meetings"]:
            start, end = minutes(m["start"]), minutes(m["end"])
            if m["day"] not in DAYS or start >= end:
                raise ValueError(f"Invalid meeting for {code}")
            meetings.append(Meeting(m["day"], start, end))
        courses[code] = Course(
            code=code, name=entry["name"], credits=entry["credits"],
            prerequisites=tuple(entry["prerequisites"]),
            offering=entry["offering"], meetings=tuple(meetings),
            category=entry["category"],
        )
    completed = frozenset(raw["student"]["completed_courses"])
    failed = frozenset(raw["student"]["failed_courses"])
    if len(completed) != len(raw["student"]["completed_courses"]):
        raise ValueError("Duplicate passed course in transcript")
    if len(failed) != len(raw["student"]["failed_courses"]):
        raise ValueError("Duplicate failed course in transcript")
    if completed & failed:
        raise ValueError("A course cannot be both passed and failed")
    if not completed <= courses.keys() or not failed <= courses.keys():
        raise ValueError("Transcript refers to unknown courses")
    for course in courses.values():
        for pre in course.prerequisites:
            if pre not in courses:
                raise ValueError(f"Unknown prerequisite {pre} for {course.code}")
            if pre == course.code:
                raise ValueError(f"Self-prerequisite {course.code}")
        for i, a in enumerate(course.meetings):
            for b in course.meetings[i + 1:]:
                if a.day == b.day and a.start < b.end and b.start < a.end:
                    raise ValueError(f"Internal timetable conflict for {course.code}")
    visit_state: dict[str, int] = {}

    def visit(code: str):
        if visit_state.get(code) == 1:
            raise ValueError(f"Prerequisite cycle at {code}")
        if visit_state.get(code) == 2:
            return
        visit_state[code] = 1
        for p in courses[code].prerequisites:
            visit(p)
        visit_state[code] = 2

    for code in courses:
        visit(code)
    earned = sum(courses[code].credits for code in completed)
    remaining = tuple(code for code in courses if code not in completed)
    rest = sum(courses[code].credits for code in remaining)
    if earned + rest != raw["policy"]["credits_required"]:
        raise ValueError("Required credits != sum of curriculum courses")
    if raw["policy"]["max_credits_per_term"] < max(c.credits for c in courses.values()):
        raise ValueError("Policy credit limit is smaller than a single course")
    return Catalog(
        institution=raw["institution"], program=raw["program"], notice=raw["notice"],
        policy=raw["policy"], student=raw["student"], courses=courses,
        completed=completed, failed=failed, pending=remaining,
        credits_earned=earned, credits_remaining=rest,
    )


@lru_cache(maxsize=1)
def get_catalog() -> Catalog:
    return _read(json.loads(DATA_FILE.read_text(encoding="utf-8")))


def build_catalog(data: dict) -> Catalog:
    """Expose safe fixture validation for unit tests and future data ingestion."""
    return _read(data)


def offered(course: Course, term: int) -> bool:
    return course.offering == "every" or (course.offering == "even" and term % 2 == 0) or (course.offering == "odd" and term % 2 == 1)


def conflict(a: Course, b: Course) -> bool:
    return any(x.day == y.day and x.start < y.end and y.start < x.end for x in a.meetings for y in b.meetings)


def catalog_payload(catalog: Catalog) -> dict:
    unlocks: dict[str, list[str]] = {code: [] for code in catalog.courses}
    for c in catalog.courses.values():
        for p in c.prerequisites:
            unlocks[p].append(c.code)
    return {
        "synthetic": True, "institution": catalog.institution, "program": catalog.program,
        "notice": catalog.notice, "policy": catalog.policy,
        "student": {
            "id": catalog.student["id"], "name": catalog.student["name"],
            "semester": catalog.student["semester"], "cgpa": catalog.student["cgpa"],
            "credits_earned": catalog.credits_earned, "credits_required": catalog.policy["credits_required"],
            "credits_remaining": catalog.credits_remaining, "completed_courses": sorted(catalog.completed),
            "failed_courses": sorted(catalog.failed),
        },
        "courses": [catalog.courses[code].as_dict(
            status="completed" if code in catalog.completed else "retake" if code in catalog.failed else "remaining",
            unlocks=tuple(sorted(unlocks[code]))) for code in catalog.courses],
    }
