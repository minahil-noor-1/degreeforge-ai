"""Fast, dependency-free source consistency checks (not a substitute for npm run build)."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]
src=root/'frontend/src'
read=lambda name:(src/name).read_text(encoding='utf-8')

checks={
    'React loads both appearance stylesheets': "import './theme-light.css'" in read('main.tsx') and "import './ux.css'" in read('main.tsx'),
    'Light theme rules are scoped': 'html[data-theme="light"]' in read('theme-light.css') and len(read('theme-light.css'))>50000,
    'Dark/light/system choices are present': all(k in read('lib/theme.ts') for k in ("value:'dark'", "value:'light'", "value:'system'")),
    'Appearance persists locally': 'degreeforge_theme' in read('lib/theme.ts'),
    'Top bar contains theme and help controls': 'Change appearance' in read('components/Topbar.tsx') and 'Help with this page' in read('components/Topbar.tsx'),
    'Guide covers all core workbenches': all(k in read('components/HelpPanel.tsx') for k in ('builder:{','scenario:{','faculty:{','knowledge:{','memory:{','evaluation:{')),
    'Sidebar keeps three destinations': all(k in read('components/Sidebar.tsx') for k in ("id: 'overview'", "id: 'studio'", "id: 'insights'")),
    'Agent and verification utilities remain accessible': 'utilities.slice(3)' in read('components/Topbar.tsx'),
    'Global Copilot is preserved': '<Copilot compact ' in read('App.tsx'),
    'Timetable compact mode is reversible': 'compactGrid?' in read('pages/FacultySchedule.tsx') and 'toggleGrid' in read('pages/FacultySchedule.tsx'),
    'Previously unused meetingKeys binding removed': 'const meetingKeys=' not in read('pages/FacultySchedule.tsx'),
}
for label,ok in checks.items():
    print(f"[{'PASS' if ok else 'FAIL'}] {label}")
if not all(checks.values()):raise SystemExit(1)
print('[PASS] UI refinement source structure checked. Full browser build still required.')
