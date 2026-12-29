# Phase 11 — Reporting architecture

```text
 React Insights & Reports
   ├── Academic Progress | Faculty & Preferences | Rooms & Conflicts
   ├── Source selector: baseline or saved academic plan
   ├── Source selector: faculty workspace or saved timetable
   └── PDF / CSV exports
                 │  GET /api/reports/overview
                 │  GET /api/reports/export/pdf
                 │  GET /api/reports/export/csv?kind=...
                 ▼
 FastAPI reporting router (read-only)
                 │
   ┌─────────────┴───────────────┐
   ▼                             ▼
 Academic plan / immutable      Faculty workspace / immutable
 academic snapshot              faculty timetable snapshot
   │                             │
   ▼                             ▼
 Revalidate academic rules      Revalidate current timetable
   │                             │
   └─────────────┬───────────────┘
                 ▼
        Current-source analytics
                 ▼
       JSON / PDF (ReportLab) / CSV
```

All calculations are deterministic Python functions. AI explanations are handled
by the global Copilot separately, and do not determine report totals.

The PDF uses ReportLab (local and free) and embeds source identity, validation
status and the `Synthetic` warning. CSV values are escaped to avoid formula
execution when opened in spreadsheet software. No premium scheduling libraries
or online chart services are required. The frontend's chart and heatmap components
are lightweight native React/CSS graphics.

### Security and data provenance

- Designed for a **local, single-user synthetic demonstration**.
- Do not expose the backend publicly without authentication, authorization,
  resource limits and proper profile isolation.
- Saved versions preserve assignments; they are **revalidated** using current
  availability rules at reporting time.
- Only the selected source can be labelled fully validated, and only when both
  the academic plan and faculty schedule are complete with no hard violations.
- Conflict counts are rule-violation counts, not distinct timetable collisions.
- Missing or unknown version identifiers return HTTP 404 rather than silently
  replacing the requested source with a baseline.
- The default initial faculty schedule is deliberately incomplete, and its
  source is explicitly labelled an unsaved starter dataset.
