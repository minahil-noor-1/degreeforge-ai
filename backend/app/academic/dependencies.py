"""Read-only, deterministic prerequisite graph for the synthetic curriculum.

Graph edges are prerequisite -> dependent. No LLM, web search, or user-supplied
code is involved. The catalog loader already rejects cycles and missing courses.
"""
from __future__ import annotations

from functools import lru_cache

from .catalog import Catalog, get_catalog


def dependency_graph(catalog: Catalog | None = None) -> dict:
    c = catalog or get_catalog()
    outgoing: dict[str, list[str]] = {code: [] for code in c.courses}
    for course in c.courses.values():
        for requirement in course.prerequisites:
            outgoing[requirement].append(course.code)

    @lru_cache(None)
    def depth(code: str) -> int:
        requirements = c.courses[code].prerequisites
        return 0 if not requirements else 1 + max(depth(item) for item in requirements)

    @lru_cache(None)
    def descendants(code: str) -> frozenset[str]:
        total: set[str] = set()
        for downstream in outgoing[code]:
            total.add(downstream)
            total.update(descendants(downstream))
        return frozenset(total)

    nodes = []
    for code in sorted(c.courses):
        item = c.courses[code]
        nodes.append({
            'code': code, 'name': item.name, 'credits': item.credits,
            'category': item.category, 'offering': item.offering,
            'status': 'completed' if code in c.completed else 'retake' if code in c.failed else 'remaining',
            'prerequisites': list(item.prerequisites), 'unlocks': sorted(outgoing[code]),
            'depth': depth(code), 'downstream_count': len(descendants(code)),
            'downstream_pending_count': sum(x not in c.completed for x in descendants(code)),
        })
    edges = [{'source': requirement, 'target': course.code}
             for course in c.courses.values() for requirement in course.prerequisites]
    edges.sort(key=lambda edge: (edge['source'], edge['target']))
    pending = [n for n in nodes if n['status'] != 'completed']
    return {
        'synthetic': True, 'directed': True, 'nodes': nodes, 'edges': edges,
        'metrics': {
            'total_courses': len(nodes), 'total_dependencies': len(edges),
            'completed_courses': len(nodes)-len(pending), 'remaining_courses': len(pending),
            'retakes': sum(n['status'] == 'retake' for n in nodes),
            'max_prerequisite_depth': max((n['depth'] for n in nodes), default=0),
        },
        'notice': 'Synthetic curriculum. Arrows represent prerequisites, not current course eligibility.',
    }
