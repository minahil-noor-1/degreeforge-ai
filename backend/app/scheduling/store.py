"""Single-workspace SQLite persistence and immutable timetable snapshots.

Local demonstration only: no authentication or concurrent multi-user authorization.
Optimistic revision prevents silent cross-tab overwrites.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
import os
import sqlite3
from ..public_demo import session_path
import uuid
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[2] / 'data' / 'faculty_schedule.sqlite3'


def _connect():
    path = session_path('faculty.sqlite3', Path(os.getenv('DEGREEFORGE_FACULTY_DB', str(DEFAULT_DB))))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA busy_timeout=10000')
    db.execute('''CREATE TABLE IF NOT EXISTS faculty_workspace (
        workspace_id TEXT PRIMARY KEY, revision INTEGER NOT NULL,
        assignments_json TEXT NOT NULL, updated_at TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS faculty_snapshots (
        id TEXT PRIMARY KEY, name TEXT NOT NULL,
        assignments_json TEXT NOT NULL, created_at TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS faculty_preferences (
        workspace_id TEXT PRIMARY KEY, revision INTEGER NOT NULL,
        preferences_json TEXT NOT NULL, updated_at TEXT NOT NULL)''')
    return db


@contextmanager
def _session():
    db = _connect()
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()

def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def workspace(seed: list[dict]) -> dict:
    with _session() as db:
        row = db.execute("SELECT * FROM faculty_workspace WHERE workspace_id='main'").fetchone()
        if row is None:
            return {'assignments': seed, 'revision': 0, 'updated_at': None, 'is_seed': True}
        return {'assignments': json.loads(row['assignments_json']), 'revision': row['revision'],
                'updated_at': row['updated_at'], 'is_seed': False}


class RevisionConflict(Exception):
    pass


def save_workspace(assignments: list[dict], expected_revision: int) -> dict:
    with _session() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("SELECT revision FROM faculty_workspace WHERE workspace_id='main'").fetchone()
        revision = row['revision'] if row else 0
        if revision != expected_revision:
            raise RevisionConflict(f'Schedule changed in another tab (server revision {revision}). Reload the workspace before saving.')
        stamp = _now()
        if row:
            db.execute('UPDATE faculty_workspace SET revision=?, assignments_json=?, updated_at=? WHERE workspace_id=?',
                       (revision + 1, json.dumps(assignments), stamp, 'main'))
        else:
            db.execute('INSERT INTO faculty_workspace VALUES (?,?,?,?)',
                       ('main', revision + 1, json.dumps(assignments), stamp))
    return {'assignments': assignments, 'revision': revision+1, 'updated_at': stamp, 'is_seed': False}


def _version(row: sqlite3.Row) -> dict:
    return {'id': row['id'], 'name': row['name'], 'assignments': json.loads(row['assignments_json']),
            'created_at': row['created_at']}


def save_version(name: str, assignments: list[dict]) -> dict:
    record = {'id': str(uuid.uuid4()), 'name': name.strip(), 'assignments': assignments,
              'created_at': _now()}
    with _session() as db:
        db.execute('INSERT INTO faculty_snapshots VALUES (?,?,?,?)',
                   (record['id'], record['name'], json.dumps(assignments), record['created_at']))
    return record


def versions() -> list[dict]:
    with _session() as db:
        rows = db.execute('SELECT * FROM faculty_snapshots ORDER BY created_at DESC, rowid DESC LIMIT 100').fetchall()
    return [_version(row) for row in rows]


def get_version(version_id: str) -> dict | None:
    with _session() as db:
        row = db.execute('SELECT * FROM faculty_snapshots WHERE id=?', (version_id,)).fetchone()
    return _version(row) if row else None


def delete_version(version_id: str) -> bool:
    with _session() as db:
        return db.execute('DELETE FROM faculty_snapshots WHERE id=?', (version_id,)).rowcount > 0


def load_preferences() -> dict:
    """Persistent instructor overrides, independent of saved timetable versions."""
    with _session() as db:
        row = db.execute("SELECT * FROM faculty_preferences WHERE workspace_id='main'").fetchone()
    if row is None:
        return {'revision': 0, 'overrides': {}, 'updated_at': None}
    return {'revision': row['revision'], 'overrides': json.loads(row['preferences_json']),
            'updated_at': row['updated_at']}


def update_preference(teacher_id: str, values: dict | None, expected_revision: int) -> dict:
    """Atomically update one instructor, with optimistic concurrency protection."""
    with _session() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("SELECT * FROM faculty_preferences WHERE workspace_id='main'").fetchone()
        revision = row['revision'] if row else 0
        if revision != expected_revision:
            raise RevisionConflict(f'Faculty preferences changed in another tab (revision {revision}). Reload before saving.')
        overrides = json.loads(row['preferences_json']) if row else {}
        if values is None:
            overrides.pop(teacher_id, None)
        else:
            overrides[teacher_id] = values
        stamp = _now()
        if row:
            db.execute("UPDATE faculty_preferences SET revision=?, preferences_json=?, updated_at=? WHERE workspace_id='main'",
                       (revision+1, json.dumps(overrides), stamp))
        else:
            db.execute('INSERT INTO faculty_preferences VALUES(?,?,?,?)',
                       ('main', revision+1, json.dumps(overrides), stamp))
    return {'revision': revision+1, 'overrides': overrides, 'updated_at': stamp}
