"""Console entry point: python -m app.evaluation.cli [--agents] [--rag] [--mcp] [--llm]."""
import argparse
import asyncio
import json
from pathlib import Path

from .core import EvaluationOptions, evaluate


def main():
    parser = argparse.ArgumentParser(description='Run DegreeForge integration checks and optionally save JSON evidence.')
    parser.add_argument('--agents', action='store_true', help='Run actual LangGraph (without LLM)')
    parser.add_argument('--rag', action='store_true', help='Query existing Chroma index (no reindex)')
    parser.add_argument('--mcp', action='store_true', help='Launch and invoke actual MCP subprocess')
    parser.add_argument('--llm', action='store_true', help='Send a live request (may consume API quota)')
    parser.add_argument('--provider', choices=('groq', 'openrouter', 'ollama'), default='groq')
    parser.add_argument('--output', type=Path, help='Optional JSON report output path')
    args = parser.parse_args()
    options = EvaluationOptions(verify_agents=args.agents, verify_rag=args.rag,
                                verify_mcp=args.mcp, verify_llm=args.llm, provider=args.provider)
    results = asyncio.run(evaluate(options))
    for check in results['checks']:
        print(f"[{check['status'].upper():7}] {check['label']}: {check['evidence']}")
    print('Summary:', results['summary'])
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(results, indent=2), encoding='utf-8')
        print('Saved:', args.output)
    if results['summary']['fail']:
        raise SystemExit(1)
    if results['summary']['skipped']:
        print('INCOMPLETE: skipped checks are not evidence of successful execution.')


if __name__ == '__main__':
    main()
