# DegreeForge AI — Quick user guide

DegreeForge is a local, synthetic academic planning demonstration. Its strongest design principle is **show the calculated result, then provide an AI explanation only when useful**.

## Main navigation

| Destination | What to do there | Start with |
|---|---|---|
| Overview | Inspect synthetic academic credits, progress and upcoming planning pathway. | Explore degree plan |
| Planning Studio | Edit and validate student plans, model what-if scenarios, inspect prerequisite chains, assign faculty and rooms. | Plan Builder or Teaching Schedule |
| Insights & Reports | View academic, faculty and room analytics from selected saved sources; export CSV or PDF. | Choose relevant data sources |

The global Copilot opens from the navbar or `Ctrl+K`. It has Agent, Grounded, and General modes. It does not silently save timetable changes.

## In-app help

Select the `?` icon in the navbar or press `F1` to open the guide. `Guide` beside Planning Studio and Insights sections gives more specific instructions and limitations for the currently active view. The panel can be dismissed with `Esc` or the close button. Help is local text, not an LLM call.

## Appearance

The adjacent appearance icon offers **Light**, **Dark**, and **System**. The existing dark appearance remains the default until you choose otherwise. Your selection persists in your browser. System follows `prefers-color-scheme`, including later operating-system changes. Settings and saved academic data are not affected.

## Teaching timetable tips

1. Visit Planning Studio → Teaching Schedule → Faculty Preferences to set blocked slots, workload limits and preferred subjects/days/hours.
2. Switch to Timetable, use Fill open slots, and inspect constraint results.
3. Filter the grid by cohort, teacher or room. Use Compact if a grid has numerous events; choose a card to see the full meeting editor.
4. Use Assignment Register (unassigned first) to find pending meetings with subject, cohort, section and status filters.
5. Save the workspace. Use the Print controls for a teacher, cohort, room or all-resource PDF pack. Drafts remain marked incomplete/invalid when appropriate.

**Hard rules:** qualification, unavailable slots, teacher workload, room type/capacity, and clashes. **Soft objectives:** preferred subjects, days and hours. A conflict-free timetable is not guaranteed globally optimal.

## Technical utilities

The top-right workspace menu groups everyday local functions (memory, knowledge, model choice) and a collapsed Advanced / Diagnostics section (Agent Inspector and Developer Verification). Run technical checks only when you need evidence of live tool invocation. Do not confuse unit-test passes with real MCP/RAG/LLM runtime proof.
