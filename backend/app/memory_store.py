"""Local, explicit-consent student preference and per-session conversation store.

This SQLite database is deliberately separate from the RAG/Chroma corpus.
No account authentication: for a single-user local demonstration, not deployment.
"""
from __future__ import annotations

import os
import sqlite3
from .public_demo import session_path
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

DEFAULT_DB = Path(__file__).resolve().parents[1] / 'data' / 'student_memory.sqlite3'


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


class MemoryStore:
    def __init__(self, path: str | Path | None = None):
        self.path = (Path(path) if path is not None else session_path('memory.sqlite3', Path(os.environ.get('DEGREEFORGE_MEMORY_DB') or DEFAULT_DB))).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(str(self.path), timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=10000')
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize(self):
        with self.connection() as con:
            con.execute('PRAGMA journal_mode=WAL')
            con.executescript('''
                CREATE TABLE IF NOT EXISTS profiles(
                  id TEXT PRIMARY KEY,
                  display_name TEXT NOT NULL,
                  preferred_credit_limit INTEGER,
                  study_goal TEXT NOT NULL DEFAULT '',
                  study_notes TEXT NOT NULL DEFAULT '',
                  created_at TEXT NOT NULL,
                  updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions(
                  id TEXT PRIMARY KEY,
                  profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                  title TEXT NOT NULL,
                  created_at TEXT NOT NULL,
                  updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS sessions_by_profile ON sessions(profile_id, updated_at);
                CREATE TABLE IF NOT EXISTS messages(
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                  role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                  content TEXT NOT NULL,
                  created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS messages_by_session ON messages(session_id, id);
            ''')

    @staticmethod
    def _public_profile(row):
        return dict(row) if row else None

    def create_profile(self, display_name='Demo learner', preferred_credit_limit=None, study_goal='', study_notes=''):
        profile_id, now = str(uuid4()), _now()
        with self.connection() as con:
            con.execute('INSERT INTO profiles VALUES (?,?,?,?,?,?,?)',
                        (profile_id, display_name, preferred_credit_limit, study_goal, study_notes, now, now))
        return self.get_profile(profile_id)

    def get_profile(self, profile_id):
        with self.connection() as con:
            row = con.execute('SELECT * FROM profiles WHERE id=?', (profile_id,)).fetchone()
        if row is None:
            raise HTTPException(404, 'Memory profile not found in this local workspace.')
        return dict(row)

    def update_profile(self, profile_id, fields: dict):
        allowed = {'display_name', 'preferred_credit_limit', 'study_goal', 'study_notes'}
        fields = {k: v for k,v in fields.items() if k in allowed}
        if not fields:
            return self.get_profile(profile_id)
        self.get_profile(profile_id)
        fields['updated_at'] = _now()
        with self.connection() as con:
            keys = ','.join(f'{key}=?' for key in fields)
            con.execute(f'UPDATE profiles SET {keys} WHERE id=?', [*fields.values(), profile_id])
        return self.get_profile(profile_id)

    def delete_profile(self, profile_id):
        with self.connection() as con:
            cur = con.execute('DELETE FROM profiles WHERE id=?', (profile_id,))
            if not cur.rowcount:
                raise HTTPException(404, 'Profile not found.')
        return {'deleted': True, 'profile_id': profile_id}

    def create_session(self, profile_id, title='New conversation'):
        self.get_profile(profile_id)
        session_id, now = str(uuid4()), _now()
        with self.connection() as con:
            con.execute('INSERT INTO sessions VALUES (?,?,?,?,?)', (session_id, profile_id, title, now, now))
        return self.get_session(profile_id, session_id)

    def get_session(self, profile_id, session_id):
        with self.connection() as con:
            row = con.execute('SELECT * FROM sessions WHERE id=? AND profile_id=?', (session_id, profile_id)).fetchone()
        if row is None:
            raise HTTPException(404, 'Session not found for this profile.')
        return dict(row)

    def list_sessions(self, profile_id):
        self.get_profile(profile_id)
        with self.connection() as con:
            rows = con.execute('SELECT * FROM sessions WHERE profile_id=? ORDER BY updated_at DESC, created_at DESC',
                               (profile_id,)).fetchall()
        return [dict(row) for row in rows]

    def get_messages(self, profile_id, session_id, limit=100):
        self.get_session(profile_id, session_id)
        with self.connection() as con:
            rows = con.execute('SELECT id, role, content, created_at FROM '
                               '(SELECT * FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?) '
                               'ORDER BY id ASC', (session_id, limit)).fetchall()
        return [dict(row) for row in rows]

    def append_exchange(self, profile_id, session_id, question, answer):
        # Atomic two-turn transaction: never show a user message without its completed response.
        self.get_session(profile_id, session_id)
        now = _now()
        with self.connection() as con:
            con.executemany('INSERT INTO messages(session_id,role,content,created_at) VALUES (?,?,?,?)',
                            [(session_id,'user',question,now), (session_id,'assistant',answer,now)])
            con.execute('UPDATE sessions SET updated_at=? WHERE id=? AND profile_id=?', (now,session_id,profile_id))
            row = con.execute('SELECT COUNT(*) FROM messages WHERE session_id=?',(session_id,)).fetchone()
            if row[0] == 2:
                con.execute('UPDATE sessions SET title=? WHERE id=?', (question[:70], session_id))
        return {'stored': True, 'turns_saved': 2}

    def delete_session(self, profile_id, session_id):
        self.get_session(profile_id, session_id)
        with self.connection() as con:
            con.execute('DELETE FROM sessions WHERE id=? AND profile_id=?', (session_id, profile_id))
        return {'deleted': True, 'session_id': session_id}

    def stats(self, profile_id):
        self.get_profile(profile_id)
        with self.connection() as con:
            result = con.execute('''SELECT COUNT(DISTINCT s.id), COUNT(m.id) FROM sessions s
                         LEFT JOIN messages m ON m.session_id=s.id WHERE s.profile_id=?''', (profile_id,)).fetchone()
        return {'sessions': result[0], 'messages': result[1], 'storage': 'SQLite (local only)',
                'data_type': 'Profile preferences and conversation turns; separate from Chroma knowledge documents'}
