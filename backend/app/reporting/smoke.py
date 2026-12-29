"""Live Phase 11 smoke test with a temporary isolated faculty database.

No Groq, Ollama, Chroma, MCP or personal SQLite data is used.
"""
from __future__ import annotations

import os
import tempfile
from io import BytesIO
from pathlib import Path

from app.reporting.core import build_report
from app.reporting.api import _render_pdf
from app.scheduling import store
from app.scheduling.core import auto_schedule


def main() -> None:
    previous = os.environ.get('DEGREEFORGE_FACULTY_DB')
    try:
        with tempfile.TemporaryDirectory(prefix='degreeforge-report-') as temporary:
            os.environ['DEGREEFORGE_FACULTY_DB'] = str(Path(temporary)/'schedule.sqlite3')
            initial = build_report()
            assert initial['faculty']['scheduled_meetings'] == 5
            assert not initial['faculty']['complete']
            print('[PASS] Honest incomplete starter report (5/96 meetings)')
            generated = auto_schedule([], preserve=False)
            assert generated['validation']['complete']
            store.save_workspace(generated['assignments'], expected_revision=0)
            full = build_report()
            assert full['faculty']['complete']
            assert full['faculty']['scheduled_meetings'] == 96
            assert full['faculty']['hard_violations'] == 0
            assert full['faculty']['occupied_room_slots'] == 96
            assert full['integrity']['can_label_fully_validated']
            print('[PASS] 96/96 meetings, zero hard violations, room usage independently aggregated')
            source = store.save_version('Report test snapshot', generated['assignments'])
            report = build_report(faculty_version=source['id'])
            assert report['faculty']['source']['name'] == 'Report test snapshot'
            print('[PASS] Immutable version selection in reports')
            pdf = _render_pdf(report)
            assert pdf.startswith(b'%PDF-')
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(pdf))
            assert len(reader.pages)>=3
            print(f'[PASS] Generated {len(reader.pages)}-page PDF report from validated saved snapshot')
    finally:
        if previous is None:
            os.environ.pop('DEGREEFORGE_FACULTY_DB', None)
        else:
            os.environ['DEGREEFORGE_FACULTY_DB'] = previous
    print('[PASS] Phase 11 reporting integration smoke test complete')


if __name__ == '__main__':
    main()
