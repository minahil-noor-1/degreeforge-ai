"""Real LangGraph smoke test — requires installed langgraph, but no LLM key."""
from __future__ import annotations
import asyncio
import sys
from .core import AgentRequest, AgentScenario, execute_workflow
from ..config import get_settings


async def main():
    from langgraph.graph import StateGraph  # noqa: F401; prove real package is installed
    settings = get_settings()
    cases = [
        AgentRequest(message='Generate a validated degree plan', task='planning', use_llm=False, retrieve_evidence=False),
        AgentRequest(message='Compare the plan if CS201 is unavailable in first term',
                     task='replanning', use_llm=False, retrieve_evidence=False,
                     scenario=AgentScenario(credit_limit=12, unavailable_first_term=['CS201'])),
        AgentRequest(message='Analyze academic risks of failed Data Structures',
                     task='risk', use_llm=False, retrieve_evidence=False),
        AgentRequest(message='Read the synthetic student credit record',
                     task='profile', use_llm=False, retrieve_evidence=False),
    ]
    for case in cases:
        result = await execute_workflow(case, settings)
        assert result['route_mode'] == 'explicit'
        assert result['llm_calls'] == 0
        assert result['trace'] and result['trace'][-1]['action'] == 'finalize'
        if result['plan']:
            assert result['plan']['validation']['valid']
        print(f"[PASS] {result['intent']}: " + ' -> '.join(t['agent'] for t in result['trace']))
    print('[PASS] Real LangGraph graph executed four specialist workflows without any API key.')
    print('NEXT: Start the app and test Auto routing with a valid Groq/OpenRouter key;')
    print('then inspect the returned LLM route trace. Separate policy indexing is still required.')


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
        print('[FAIL] Agent smoke test:', file=sys.stderr)
        for leaf in _leaf_errors(exc):
            print(f'  {type(leaf).__name__}: {leaf}', file=sys.stderr)
        raise SystemExit(1) from exc
