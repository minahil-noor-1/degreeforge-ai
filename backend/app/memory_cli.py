"""Real SQLite + real LangGraph Phase 6 smoke test; no LLM key or MCP required."""
import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .agents.core import AgentRequest, execute_workflow
from .config import Settings
from .memory_store import MemoryStore


async def run():
    with TemporaryDirectory(prefix='degreeforge_memory_') as tmp:
        os.environ['DEGREEFORGE_MEMORY_DB'] = str(Path(tmp) / 'smoke_memory.sqlite3')
        store = MemoryStore()
        p = store.create_profile('Test Learner', 12, 'Graduate with manageable workload')
        first = store.create_session(p['id'], 'Session A')
        base = dict(memory_profile_id=p['id'], use_llm=False,
                    retrieve_evidence=False, use_mcp=False)
        req = AgentRequest(message='Generate a semester plan', task='planning',
                           memory_session_id=first['id'], **base)
        outcome = await execute_workflow(req, Settings(_env_file=None))
        assert outcome['persistent_memory'] is True
        assert outcome['plan']['validation']['valid']
        assert outcome['plan']['scenario']['credit_limit'] == 12
        print('[PASS] Session A: saved 12-credit preference drives verified planning')
        second = MemoryStore(store.path)
        assert len(second.get_messages(p['id'], first['id'])) == 2
        print('[PASS] SQLite survived fresh connection; chat history contains 2 turns')
        new_session = second.create_session(p['id'], 'Session B')
        assert second.get_messages(p['id'], new_session['id']) == []
        new_request = AgentRequest(message='What is my preferred credit limit?',
                                   task='memory', memory_session_id=new_session['id'],**base)
        answer = await execute_workflow(new_request, Settings(_env_file=None))
        assert '12 credits' in answer['answer']
        assert len(second.get_messages(p['id'],new_session['id'])) == 2
        print('[PASS] NEW session: long-term credit preference retrieved; prior chat isolated')
        follow = AgentRequest(message='What was my last question?',task='memory',
                              memory_session_id=new_session['id'],**base)
        recalled = await execute_workflow(follow,Settings(_env_file=None))
        assert 'What is my preferred credit limit?' in recalled['answer']
        print('[PASS] Short-term follow-up remembered within second session')
        print('[PASS] Phase 6 real LangGraph + durable SQLite smoke test complete')


if __name__ == '__main__':
    try:
        asyncio.run(run())
    except Exception as exc:
        print(f'[FAIL] Memory smoke test: {type(exc).__name__}: {exc}')
        raise
