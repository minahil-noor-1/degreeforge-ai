"""Offline, no-API-key Phase 12 acceptance test for scheduling PDFs and read-only audit."""
from __future__ import annotations

import sys
from io import BytesIO

from pypdf import PdfReader

from app.scheduling.core import catalog, auto_schedule
from app.scheduling.printing import timetable_groups, printable_pdf
from app.agents.core import AgentRequest, SchedulingContext, scheduling_agent


def main():
    data = catalog()
    plan = auto_schedule(data['seed_assignments'], preserve=True, data=data)
    assert plan['validation']['complete']
    rows = plan['assignments']
    print(f"[PASS] Complete validated timetable: {len(rows)} meetings")
    for scope in ('teacher','cohort','room'):
        groups = timetable_groups(rows, scope, data=data)
        for group in groups:
            pdf = printable_pdf(rows, scope, group['id'])
            reader = PdfReader(BytesIO(pdf))
            assert len(reader.pages) == 1
            assert group['name'] in reader.pages[0].extract_text()
        print(f"[PASS] {scope}: {len(groups)} individual print-ready PDFs")
    req = AgentRequest(message='Review teacher timetable conflicts', task='scheduling',
                       scheduling_context=SchedulingContext(assignments=rows), use_llm=False,
                       retrieve_evidence=False, use_mcp=False)
    result = scheduling_agent({'request':req, 'trace':[]})
    assert result['scheduling']['complete']
    assert result['scheduling']['auto_applied_changes'] is False
    print('[PASS] Read-only scheduling analyst audited current draft without changes')
    print('[PASS] Phase 12 smoke test complete')

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'[FAIL] Phase 12: {type(exc).__name__}: {exc}',file=sys.stderr)
        raise
