# Synthetic Semester Offerings and Timetable Rules

**Document ID:** POL-SCHEDULE-05  
**Category:** Schedule  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Demonstration schedule, not an official timetable.

## Course availability

The structured DegreeForge catalog supports three offering patterns: `every` (available in every numbered semester), `odd` (only odd-numbered semesters), and `even` (only even-numbered semesters). Numeric semesters represent sequential planning terms, not actual calendar dates. Courses must be selected only in terms that satisfy their offering pattern.

**Algorithms (`CS302`)**, **Artificial Intelligence (`AI310`)**, **Computer Networks (`CS331`)**, and **Final Year Project II (`SE402`)** are offered in **odd-numbered semesters** in this synthetic dataset. **Operating Systems (`CS270`)**, **Final Year Project I (`SE401`)**, and **Cloud Computing (`CS440`)** are offered in **even-numbered semesters**. Other remaining courses are available every semester unless the structured catalog says otherwise.

## Example offering-delay chain

The sample planning starts in **Semester 6**. If a student retakes Data Structures in Semester 6, Algorithms can next be attempted in Semester 7, an odd-numbered semester, if all other constraints are met. If Data Structures cannot be taken in Semester 6 and is instead completed in Semester 7, the next eligible odd-numbered offering for Algorithms is Semester 9. Since Final Year Project I additionally requires Algorithms and is offered in even semesters, it may move to Semester 10. Final Year Project II is then eligible for a later odd semester, potentially Semester 11.

This is an illustration of the structured rules, not a guaranteed global optimum. Always verify actual generated schedules and independent validation output.

## Time conflicts

Each course can have one or more weekly meeting blocks, with a weekday and a start/end time. Two classes conflict only when they overlap on the **same day**. For example, Monday 09:00–10:30 and Monday 09:30–11:00 conflict; Monday 09:00–10:30 and Tuesday 09:00–10:30 do not. Back-to-back classes where one ends exactly when another begins do not overlap.

The planner must never return a claimed valid semester containing clashing classes. Meeting blocks, offerings and first-term exclusions are read from the machine-readable catalog and current scenario settings.
