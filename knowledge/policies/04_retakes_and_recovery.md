# Synthetic Retakes, Failed Courses and Academic Recovery

**Document ID:** POL-RETAKE-04  
**Category:** Academics  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Fictional material; no claim about any real institution.

## Failed course handling

The academic planning demonstration represents past failed courses in a separate transcript list. A failed course is not treated as completed, so its credit hours do not contribute to the earned total and it cannot satisfy its dependents' prerequisites. The system may schedule a failed course again, labeling it as a **retake**. Completion is assumed only for the purpose of planning subsequent semesters; the tool does not alter an official transcript or predict an exam result.

The example student Ayesha Khan previously failed **Data Structures (`CS201`)**. She had already completed its prerequisite Object-Oriented Programming (`CS102`). Data Structures can therefore be scheduled for retake in an eligible offering semester, subject to the selected workload limit and timetable availability.

## Dependency cascade after a retake delay

A student cannot take **Algorithms (`CS302`)** until **Data Structures (`CS201`)** has been passed in an earlier term. The dependency continues from Algorithms to **Final Year Project I (`SE401`)**, which in turn is necessary before **Final Year Project II (`SE402`)**. A one-semester disruption can have a longer downstream effect when courses are available only in odd or even semesters.

For a realistic what-if demonstration, temporarily exclude `CS201` from the first planning semester. The planner should recalculate actual eligibility and report how the exclusion affects later course allocations. Do not assume the degree will be delayed by exactly one semester; check the actual offering cycle.

## What recovery plans should explain

A useful recovery plan identifies the retake course, the blocked dependent courses, the earliest eligible next steps under the demo calendar, the trade-off between heavier and lighter terms, and any incomplete horizon warnings. The system should provide reasons for shifts, not merely a redesigned timetable.

## What is intentionally not modeled

The demo does not define grade replacement, GPA recalculation, fees for repeating classes, maximum repeat attempts, academic probation, or withdrawal deadlines. These policies vary by university. The assistant should clearly say that they are not specified rather than inventing them.
