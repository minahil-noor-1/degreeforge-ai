# Potential follow-up improvements — ranked by practical value

This release intentionally prioritizes interface correctness instead of adding more unverified features.

1. **One-click local backup / restore** (high value): export user-created plans, preferences, faculty drafts and non-sensitive configuration with schema-version checks and a restore preview. Avoid backing up API keys or generated Chroma caches by default.
2. **Cross-view context handoff** (high value): from a scheduling conflict or report anomaly, open the exact meeting/teacher/room in Planning Studio, preserving filters and selection.
3. **Editable scenario presets** (medium): save a constrained student degree plan or faculty preference scenario as a reusable preset, not just a frozen snapshot.
4. **Change history with undo/redo** (medium): timestamped local edit actions and reversible mutations, especially useful when rebuilding a 96-meeting timetable.
5. **Scheduling quality benchmark** (medium): compare feasible schedules by teacher preference match, gap hours, and room utilization with the same hard constraints. Report trade-offs, not unjustified “optimal” labels.
6. **Accessibility audit** (required before public use): full keyboard operation, screen-reader labels, contrast sampling, reduced-motion verification and high-density tables on narrow screens.

Do **not** prioritize authentication, multi-user coordination, university SIS integration, notifications or paid services for this local assignment demo.
