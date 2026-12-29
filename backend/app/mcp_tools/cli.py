"""Live end-to-end MCP stdio smoke test. Requires the actual installed MCP v2 SDK."""
from __future__ import annotations
import asyncio
import json
import sys

from ..academic.catalog import get_catalog
from ..academic.engine import Options, make_plan
from .client import AcademicMCPClient, audit_generated_plan, probe


async def main():
    info = await probe()
    assert info['connected'] and info['transport'] == 'stdio'
    assert len(info['tools']) == 5
    assert info['probe_result']['course'] == 'CS302'
    assert 'CS201' in info['probe_result']['missing_prerequisites']
    print('[PASS] subprocess connection, MCP negotiation and tools/list')
    print('[PASS] tools/call check_prerequisites — CS302 blocked by CS201')

    async with AcademicMCPClient() as connection:
        credit = await connection.call('validate_credit_limit', {'course_codes':['CS201'], 'max_credits':18})
        assert credit['within_limit'] and credit['credits'] == get_catalog().courses['CS201'].credits
        print('[PASS] tools/call validate_credit_limit')
        offered = await connection.call('get_course_offerings', {'term':6, 'eligible_only':False})
        assert offered['count'] > 0 and offered['term'] == 6
        print('[PASS] tools/call get_course_offerings')
        clashes = await connection.call('check_schedule_conflicts', {'course_codes':['CS201']})
        assert clashes['conflict_free'] and not clashes['conflicts']
        print('[PASS] tools/call check_schedule_conflicts')

    baseline = make_plan(get_catalog(), Options())
    audit = await audit_generated_plan(baseline, Options())
    assert audit['connected'] and audit['calls'][0]['result']['valid']
    assert audit['calls'][0]['result']['scheduled_credits'] == 48
    print('[PASS] tools/call validate_semester_plan — verified 48 credits')
    print('[PASS] Real stdio MCP client-server interaction complete')
    print(json.dumps({'server': info['server'], 'protocol_version': info['protocol_version'],
                      'tools': info['tools'], 'audit': audit['calls']}, indent=2))


def _leaf_errors(exc: BaseException):
    if isinstance(exc, BaseExceptionGroup):
        for child in exc.exceptions:
            yield from _leaf_errors(child)
    else:
        yield exc


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception as exc:
        print('[FAIL] MCP smoke test:', file=sys.stderr)
        for leaf in _leaf_errors(exc):
            print(f'  {type(leaf).__name__}: {leaf}', file=sys.stderr)
        raise SystemExit(1) from exc
