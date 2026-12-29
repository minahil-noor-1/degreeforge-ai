"""Evidence-driven integration checks. Never label an unexecuted integration 'PASS'.

Cheap planning, corpus and SQLite checks are always run. Live LangGraph,
Chroma retrieval, MCP stdio and paid/quota-limited provider calls require
explicit opt-in. The runner does not mutate the user's memory or rebuild RAG.
"""
from __future__ import annotations

from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Literal

from pydantic import BaseModel

from ..academic.catalog import get_catalog
from ..academic.dependencies import dependency_graph
from ..academic.engine import Options, compare_plans, make_plan
from ..config import Settings
from ..memory_store import MemoryStore
from ..rag.core import discover_documents


class EvaluationOptions(BaseModel):
    verify_agents: bool = False
    verify_rag: bool = False
    verify_mcp: bool = False
    verify_llm: bool = False
    provider: Literal['groq', 'openrouter', 'ollama'] = 'groq'


def item(check_id: str, label: str, status: str, evidence: str, action: str = '') -> dict:
    return {'id': check_id, 'label': label, 'status': status,
            'evidence': str(evidence)[:550], 'next_action': action}


def _error(exc: Exception) -> str:
    """Avoid reflecting common provider key formats in downloadable reports."""
    from fastapi import HTTPException
    detail = str(exc.detail) if isinstance(exc, HTTPException) else f'{type(exc).__name__}: {exc}'
    detail = re.sub(r'(?i)(?:gsk_|sk-or-v1-|sk-)[A-Za-z0-9_-]{8,}', '[REDACTED_KEY]', detail)
    detail = re.sub(r'(?i)Bearer\s+[^\s,;]+', 'Bearer [REDACTED]', detail)
    return detail[:300]


def component_status() -> dict:
    c = get_catalog()
    policies = discover_documents()
    return {
        'synthetic': True, 'catalog_courses': len(c.courses),
        'policy_documents': sum(d.source_type == 'synthetic_policy' for d in policies),
        'installed': {mod: find_spec(mod) is not None for mod in ('langgraph', 'mcp', 'chromadb')},
        'notes': ('Package installed does not prove live protocol or model execution. '
                  'Use the evaluation suite and read each check status.'),
    }


async def evaluate(options: EvaluationOptions, settings: Settings | None = None) -> dict:
    checks = []
    c = get_catalog()
    baseline = None
    try:
        graph = dependency_graph(c)
        assert graph['metrics']['total_courses'] == len(c.courses)
        assert len(graph['edges']) == sum(len(x.prerequisites) for x in c.courses.values())
        assert c.credits_earned + c.credits_remaining == c.policy['credits_required']
        checks.append(item('curriculum', 'Curriculum integrity', 'pass',
                           f'{len(c.courses)} validated courses; {len(graph["edges"])} prerequisite edges; '
                           f'{c.credits_earned}+{c.credits_remaining}={c.policy["credits_required"]} credits.'))
    except Exception as exc:
        checks.append(item('curriculum', 'Curriculum integrity', 'fail', _error(exc)))

    try:
        baseline = make_plan(c, Options())
        assert baseline['status'] == 'complete'
        assert baseline['validation']['valid'] and baseline['validation']['complete']
        assert baseline['validation']['scheduled_credits'] == c.credits_remaining
        checks.append(item('planning', 'Deterministic degree planning', 'pass',
                           f'Validated {baseline["validation"]["scheduled_credits"]} remaining credits; '
                           f'last term S{baseline["metrics"]["last_term"]}; complete allocation.'))
    except Exception as exc:
        checks.append(item('planning', 'Deterministic degree planning', 'fail', _error(exc)))

    try:
        comparison = compare_plans(c, Options(), Options(12, 6, 8, ('CS201',)))
        revised = comparison['scenario']
        assert revised['validation']['valid'] and revised['validation']['complete']
        assert revised['status'] == 'complete'
        assert comparison['comparison']['changed_courses']
        checks.append(item('replanning', 'Changed-constraint replanning', 'pass',
                           f'Revised 12-credit scenario with CS201 unavailable in S6 validated; '
                           f'{len(comparison["comparison"]["changed_courses"])} course allocations changed; '
                           f'last term S{revised["metrics"]["last_term"]}.'))
    except Exception as exc:
        checks.append(item('replanning', 'Changed-constraint replanning', 'fail', _error(exc)))

    try:
        documents = [d for d in discover_documents() if d.source_type == 'synthetic_policy']
        assert len(documents) >= 5 and all(len(d.text.strip()) >= 400 for d in documents)
        checks.append(item('rag_corpus', 'Knowledge corpus', 'pass',
                           f'{len(documents)} substantive synthetic policy documents available for indexing.'))
    except Exception as exc:
        checks.append(item('rag_corpus', 'Knowledge corpus', 'fail', _error(exc)))

    try:
        with TemporaryDirectory(prefix='degreeforge_evaluation_') as directory:
            path = Path(directory) / 'verification.sqlite3'
            first = MemoryStore(path)
            profile = first.create_profile('Synthetic audit learner', 12, 'Manage workload')
            session_a = first.create_session(profile['id'], 'A')
            first.append_exchange(profile['id'], session_a['id'], 'What is the plan?', 'Use 12 credits.')
            fresh = MemoryStore(path)
            session_b = fresh.create_session(profile['id'], 'B')
            assert fresh.get_profile(profile['id'])['preferred_credit_limit'] == 12
            assert len(fresh.get_messages(profile['id'], session_a['id'])) == 2
            assert fresh.get_messages(profile['id'], session_b['id']) == []
            checks.append(item('memory', 'SQLite session and long-term memory', 'pass',
                               'Fresh SQLite connection recovered 12-credit preference and 2 turns in Session A; '
                               'new Session B had no inherited conversation turns. Temporary database deleted.'))
    except Exception as exc:
        checks.append(item('memory', 'SQLite session and long-term memory', 'fail', _error(exc)))

    if options.verify_agents:
        try:
            from ..agents.core import AgentRequest, execute_workflow
            response = await execute_workflow(
                AgentRequest(message='Generate a feasible academic plan', task='planning',
                             use_llm=False, retrieve_evidence=False, use_mcp=False),
                settings or Settings())
            assert response['plan']['validation']['valid']
            assert response['trace'] and response['intent'] == 'planning'
            checks.append(item('agents', 'Live LangGraph planning workflow', 'pass',
                               f'Executed {len(response["trace"])} trace events; validated '
                               f'{response["plan"]["metrics"]["scheduled_credits"]} credits; '
                               f'route_mode={response["route_mode"]}. No LLM/MCP requested.'))
        except Exception as exc:
            checks.append(item('agents', 'Live LangGraph planning workflow', 'fail', _error(exc),
                               'Install LangGraph and run smoke_agents_windows.bat.'))
    else:
        checks.append(item('agents', 'Live LangGraph planning workflow', 'skipped',
                           'Not executed; select the agent verification checkbox to run a real graph.'))

    if options.verify_rag:
        try:
            from ..rag.api import service
            index = service.status()
            if not index['indexed'] or index['indexed_documents'] < 5:
                checks.append(item('rag', 'Live Chroma semantic retrieval', 'skipped',
                                   f'Index incomplete: {index["indexed_documents"]} indexed documents, '
                                   f'{index["chunk_count"]} chunks.',
                                   'Go to Knowledge Vault and click Build index.'))
            else:
                result = service.search('What prerequisite must be completed before Algorithms CS302?', top_k=4)
                hits = result['results']
                assert hits and all(h['citation'] and h['doc_id'] and h['excerpt'] for h in hits)
                checks.append(item('rag', 'Live Chroma semantic retrieval', 'pass',
                                   f'{index["indexed_documents"]} documents indexed; '
                                   f'{len(hits)} retrieved, source-labeled passages.'))
        except Exception as exc:
            checks.append(item('rag', 'Live Chroma semantic retrieval', 'fail', _error(exc),
                               'Verify Chroma installation and index using index_knowledge_windows.bat.'))
    else:
        checks.append(item('rag', 'Live Chroma semantic retrieval', 'skipped',
                           'Not executed; check the box to query the real locally indexed vector store.'))

    if options.verify_mcp:
        try:
            from ..mcp_tools.client import audit_generated_plan, probe
            evidence = await probe()
            assert evidence['connected'] and len(evidence['tools']) >= 5
            assert baseline is not None
            audited = await audit_generated_plan(baseline, Options())
            assert audited['connected'] and audited['calls'][0]['result']['valid']
            checks.append(item('mcp', 'Live MCP stdio tool calls', 'pass',
                               f'Connected via stdio, listed {len(evidence["tools"])} tools; '
                               'invoked check_prerequisites and independently validated '
                               f'{audited["calls"][0]["result"]["scheduled_credits"]} planned credits.'))
        except Exception as exc:
            checks.append(item('mcp', 'Live MCP stdio tool calls', 'fail', _error(exc),
                               'Run smoke_mcp_windows.bat and check the full traceback.'))
    else:
        checks.append(item('mcp', 'Live MCP stdio tool calls', 'skipped',
                           'Not executed; checking SDK installation alone is not proof of MCP communication.'))

    if options.verify_llm:
        try:
            from ..llm import create_chat_reply
            from ..schemas import ChatRequest
            response = await create_chat_reply(
                ChatRequest(message='In one sentence, define a university course prerequisite.',
                            provider=options.provider), settings or Settings())
            assert response.reply.strip()
            checks.append(item('llm', 'Live LLM API response', 'pass',
                               f'{response.provider} responded using model {response.model}; '
                               f'{len(response.reply)} characters returned. Answer is not automatically fact-verified.'))
        except Exception as exc:
            checks.append(item('llm', 'Live LLM API response', 'fail', _error(exc),
                               'Check API key, model availability, provider quota or Ollama service.'))
    else:
        checks.append(item('llm', 'Live LLM API response', 'skipped',
                           'Not executed. Enabling this check uses an API request or local model invocation.'))

    # Mandatory assignment proof is not complete merely because individual
    # packages and APIs work: verify real orchestration crossing each boundary.
    checked = {check['id']: check['status'] for check in checks}

    if options.verify_agents and options.verify_mcp and checked['agents'] == 'pass' and checked['mcp'] == 'pass':
        try:
            from ..agents.core import AgentRequest, execute_workflow
            end_to_end = await execute_workflow(
                AgentRequest(message='Generate an audited semester plan', task='planning',
                             use_llm=False, retrieve_evidence=False, use_mcp=True),
                settings or Settings())
            assert end_to_end['mcp_connected'] and end_to_end['plan']['validation']['valid']
            assert end_to_end['mcp_result'] and len(end_to_end['mcp_result']['calls']) >= 2
            checks.append(item('agent_mcp', 'Supervisor → live MCP audit', 'pass',
                               f'LangGraph completed with {len(end_to_end["mcp_result"]["calls"])} '
                               'actual stdio MCP tool calls and valid academic allocation.'))
        except Exception as exc:
            checks.append(item('agent_mcp', 'Supervisor → live MCP audit', 'fail', _error(exc)))
    else:
        checks.append(item('agent_mcp', 'Supervisor → live MCP audit', 'skipped',
                           'Requires both Agent and MCP checks to pass in this run.'))

    if options.verify_agents and options.verify_rag and checked['agents'] == 'pass' and checked['rag'] == 'pass':
        try:
            from ..agents.core import AgentRequest, execute_workflow
            end_to_end = await execute_workflow(
                AgentRequest(message='Explain the prerequisite chain from CS201 to Final Year Project II',
                             task='knowledge', use_llm=False, retrieve_evidence=True, use_mcp=False),
                settings or Settings())
            assert end_to_end['citations'] and end_to_end['grounded']
            checks.append(item('agent_rag', 'Supervisor → live RAG evidence', 'pass',
                               f'{len(end_to_end["citations"])} source-cited passages retrieved through LangGraph.'))
        except Exception as exc:
            checks.append(item('agent_rag', 'Supervisor → live RAG evidence', 'fail', _error(exc)))
    else:
        checks.append(item('agent_rag', 'Supervisor → live RAG evidence', 'skipped',
                           'Requires both Agent and Chroma retrieval checks to pass in this run.'))

    if options.verify_agents and options.verify_llm and checked['agents'] == 'pass' and checked['llm'] == 'pass':
        try:
            from ..agents.core import AgentRequest, execute_workflow
            response = await execute_workflow(
                AgentRequest(message='Generate a validated semester plan for the demo student',
                             task='auto', provider=options.provider,
                             use_llm=True, retrieve_evidence=False, use_mcp=False),
                settings or Settings())
            assert response['route_mode'] == 'llm' and response['llm_calls'] >= 1
            assert response['plan'] and response['plan']['validation']['valid']
            checks.append(item('agent_llm', 'Supervisor → live LLM routing', 'pass',
                               f'{response["llm_calls"]} real LLM call(s) with model-based intent '
                               f'"{response["intent"]}" and a validated planning result.'))
        except Exception as exc:
            checks.append(item('agent_llm', 'Supervisor → live LLM routing', 'fail', _error(exc),
                               'Check provider model accessibility, LLM routing JSON and free-tier limits.'))
    else:
        checks.append(item('agent_llm', 'Supervisor → live LLM routing', 'skipped',
                           'Requires both Agent and live LLM checks to pass. This calls the provider again.'))

    summary = {key: sum(c['status'] == key for c in checks) for key in ('pass', 'fail', 'skipped')}
    summary['total'] = len(checks)
    return {
        'project': 'DegreeForge AI', 'phase': 7, 'synthetic': True,
        'generated_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'options': options.model_dump(), 'checks': checks, 'summary': summary,
        'fully_verified': summary['fail'] == 0 and summary['skipped'] == 0,
        'note': ('This is a runtime verification summary, not independent certification. '
                 'Skipped checks are not passes. The policies and academic records are synthetic.'),
    }
