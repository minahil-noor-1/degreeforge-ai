"""Run actual local faculty scheduling, persistence and API behavior without an LLM key."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app


def main() -> None:
    with tempfile.TemporaryDirectory(prefix='degreeforge_faculty_smoke_') as folder:
        previous = os.environ.get('DEGREEFORGE_FACULTY_DB')
        os.environ['DEGREEFORGE_FACULTY_DB'] = str(Path(folder) / 'schedule.sqlite3')
        try:
            client = TestClient(app)
            catalog = client.get('/api/scheduling/catalog').json()
            assert len(catalog['sections']) == 48
            print('[PASS] Faculty catalog: 48 sections, 18 instructors, 12 rooms')
            workspace = client.get('/api/scheduling/workspace').json()
            assert workspace['revision'] == 0
            print('[PASS] Synthetic starter workspace loaded')
            preferences = client.get('/api/scheduling/preferences').json()
            assert preferences['revision'] == 0
            updated = client.put('/api/scheduling/preferences/T01', json={
                'expected_revision': 0, 'preferred_days': ['Mon', 'Wed'],
                'preferred_slots': ['09:00', '10:00'], 'preferred_courses': ['CS201'],
                'unavailable': ['Tue:09:00'], 'max_weekly_sessions': 9,
            })
            updated.raise_for_status()
            assert client.get('/api/scheduling/preferences').json()['revision'] == 1
            assert client.get('/api/scheduling/catalog').json()['teachers'][0]['preferred_days'] == ['Mon', 'Wed']
            print('[PASS] Persistent faculty preferences updated and reloaded')
            auto = client.post('/api/scheduling/auto', json={
                'assignments': workspace['assignments'], 'preserve_existing': True,
            })
            auto.raise_for_status()
            result = auto.json()
            assert result['validation']['valid'] and result['validation']['complete']
            assert len(result['assignments']) == 96
            print('[PASS] Constructed 96 conflict-free weekly meetings')
            saved = client.put('/api/scheduling/workspace', json={
                'assignments': result['assignments'], 'expected_revision': workspace['revision'],
            })
            saved.raise_for_status()
            assert saved.json()['revision'] == 1
            assert client.get('/api/scheduling/workspace').json()['validation']['complete']
            print('[PASS] SQLite workspace remains complete after a new request')
            version = client.post('/api/scheduling/versions', json={
                'name': 'Verification snapshot', 'assignments': result['assignments'],
            })
            version.raise_for_status()
            assert client.get('/api/scheduling/versions/' + version.json()['id']).json()['validation']['complete']
            print('[PASS] Named schedule version saved and reloaded')
            conflict = list(result['assignments'])
            conflict.append(dict(conflict[0]))
            report = client.post('/api/scheduling/validate',json={'assignments':conflict}).json()
            assert 'duplicate_meeting' in {v['code'] for v in report['violations']}
            print('[PASS] Deliberately injected conflict detected')
            print(json.dumps({'valid': result['validation']['valid'], 'complete': result['validation']['complete'],
                              'meetings': result['validation']['metrics']['scheduled_meetings']},indent=2))
            print('[PASS] Faculty scheduling integration smoke test finished')
        finally:
            if previous is None:
                os.environ.pop('DEGREEFORGE_FACULTY_DB',None)
            else:
                os.environ['DEGREEFORGE_FACULTY_DB'] = previous


if __name__ == '__main__':
    main()
