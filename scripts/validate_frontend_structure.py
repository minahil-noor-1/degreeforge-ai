"""Static source audit for the Phase 8 shell; not a browser or LLM integration test."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / 'frontend' / 'src'

def read(path: str) -> str:
    return (FRONT / path).read_text(encoding='utf-8')


def run() -> None:
    sidebar = read('components/Sidebar.tsx')
    topbar = read('components/Topbar.tsx')
    app = read('App.tsx')
    knowledge = read('pages/Knowledge.tsx')
    studio = read('pages/Studio.tsx')
    insights = read('pages/Insights.tsx')
    assert re.findall(r"\{ id: '(overview|studio|insights)'", sidebar) == ['overview', 'studio', 'insights']
    for destination in ['memory', 'knowledge', 'settings', 'agents', 'evaluation']:
        assert f"page:'{destination}'" in topbar, destination
    assert 'Developed by ' in topbar and 'Minahil Noor' in topbar
    assert app.count('<Copilot compact') == 1
    assert 'Ctrl' in topbar and "e.key.toLowerCase()==='k'" in app
    assert 'setCopilotOpen' in app and 'v8-copilot-panel' in app
    assert 'onAsk(' in knowledge and "setMode('llm')" not in knowledge
    assert '<Planner/>' in studio and '<Dependencies ' in studio
    assert 'fetchBaselinePlan' in insights and 'fetchPlanningCatalog' in insights
    assert 'exportPlan' in insights and 'fetchPlanComparison' in insights
    for f in FRONT.rglob('*.ts*'):
        for ref in re.findall(r"from\s+['\"](\.[^'\"]+)['\"]", f.read_text(encoding='utf-8')):
            loc = f.parent / ref
            assert any(Path(str(loc)+suffix).exists() for suffix in ('','.ts','.tsx','.js','.jsx','/index.ts','/index.tsx')), (f, ref)
    print('[PASS] Phase 8 source navigation and import contract')
    print('[NOTE] Run npm run build and complete docs/QA_PHASE8.md for browser verification')


if __name__ == '__main__':
    run()
