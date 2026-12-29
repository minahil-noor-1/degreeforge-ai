"""Local, immutable academic plan snapshots. No user authentication is implied.

RAG policy documents and conversational memory are separate systems. A plan version
stores user-edited *allocations*, not a generated LLM recommendation.
"""
from __future__ import annotations

import json
import os
import sqlite3
from ..public_demo import session_path
import uuid
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / 'data' / 'plan_versions.sqlite3'


def _connect() -> sqlite3.Connection:
    path = session_path('plans.sqlite3', Path(os.getenv('DEGREEFORGE_PLANS_DB', str(DB_PATH))))
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA busy_timeout=10000')
    connection.execute('''CREATE TABLE IF NOT EXISTS plan_versions (
        id TEXT PRIMARY KEY, name TEXT NOT NULL,
        scenario_json TEXT NOT NULL, semesters_json TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''')
    return connection


def _decode(row: sqlite3.Row) -> dict:
    return {'id': row['id'], 'name': row['name'],
            'scenario': json.loads(row['scenario_json']),
            'semesters': json.loads(row['semesters_json']),
            'created_at': row['created_at']}


def save(name: str, scenario: dict, semesters: list[dict]) -> dict:
    item = {'id': str(uuid.uuid4()), 'name': name.strip(),
            'scenario': scenario, 'semesters': semesters,
            'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    with _connect() as con:
        con.execute('INSERT INTO plan_versions VALUES (?,?,?,?,?)', (
            item['id'], item['name'], json.dumps(scenario, sort_keys=True),
            json.dumps(semesters), item['created_at']))
    return item


def all_versions() -> list[dict]:
    with _connect() as con:
        rows = con.execute('SELECT * FROM plan_versions ORDER BY created_at DESC, rowid DESC LIMIT 100').fetchall()
    return [_decode(row) for row in rows]


def get(version_id: str) -> dict | None:
    with _connect() as con:
        row = con.execute('SELECT * FROM plan_versions WHERE id = ?', (version_id,)).fetchone()
    return _decode(row) if row else None


def remove(version_id: str) -> bool:
    with _connect() as con:
        cursor = con.execute('DELETE FROM plan_versions WHERE id = ?', (version_id,))
        return cursor.rowcount > 0
