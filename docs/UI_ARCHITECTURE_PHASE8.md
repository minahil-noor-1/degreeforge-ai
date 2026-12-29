# Phase 8 — User experience architecture

## Product design decision

Three user-facing destinations replace eight unrelated sidebar entries. These are navigation **groups**, not removed APIs:

1. **Overview** — personalized synthetic baseline, degree progress, roadmap and one quick action into the planner or global Copilot.
2. **Planning Studio** — current deterministic degree-plan/scenario engine and the 50-course prerequisite graph in two views. Context-aware AI drafting opens the same global Copilot drawer.
3. **Insights & Reports** — current backend-derived degree progress, per-term credit allocation, pending credit hours by catalog category, 12-CH comparison, and download of a validated-plan CSV. Failed API requests show errors rather than fabricated values.

The secondary access menu in the top right groups **Profiles & Memory**, **Knowledge Sources**, **Model Settings**, **Agent Inspector** and **Developer Verification**. These remain working routes.

## One conversational surface

`App.tsx` mounts the Copilot component **once**, outside the page switch. Opening and closing the drawer only changes visibility. This preserves the current messages and unsent draft while the user navigates between Overview, Studio and Insights. All other previous chat frontends have been either hidden in secondary diagnostics (Agent Inspector) or converted to evidence-only document exploration (Knowledge Sources).

- `Ctrl+K` / `Cmd+K` toggles the panel. Escape closes it.
- Focus moves to the composer; keyboard Tab is constrained within the open panel; closing restores the previously focused control where possible.
- The backend provider selection and three conversation modes (Agent, Grounded, General) remain intact.
- The currently selected SQLite session still manages saved turns; without a profile, chats are ephemeral and not represented as persistent.
- Context actions fill the draft with a suggested question; they do **not** silently submit or spend tokens.
- Tool traces and citations are available behind expandable details, not imposed on ordinary users.
- The existing Markdown renderer still renders model-generated bold, code and tables.

## Principles and nonclaims

- Synthetic academic numbers are labeled synthetic; the planner is independently validated for constraints but not guaranteed globally optimal.
- No new faculty scheduling, real account authentication, external API integration, room management or PDF reporting is claimed in this release.
- The `Insights` page fetches `GET /api/planning/catalog`, `GET /api/planning/baseline` and `POST /api/planning/compare`. It does not fetch demo trend data or fake teacher workload charts.
- Student names in synthetic records are never used as app account identities.
- The single developer credit in the top navbar reads `Developed by Minahil Noor`.

## Backend impact

None. No backend source edits and no runtime dependency changes are required. All previous CLI verification and unit tests continue to apply.

## Next phases

- **9:** Save/edit/restore degree plans and refine planner visualization/validation.
- **10:** Add a separate deterministic teacher/section/room scheduling engine, persistent assignments, clash detection and suggestions.
- **11:** Introduce interactive faculty/room analytics, timetable exports and consolidated PDF reports based on real saved allocations.
- **12:** Connect the agent Supervisor to scheduling tools, add accessibility audits and complete end-to-end acceptance tests.
