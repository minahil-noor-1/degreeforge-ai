# Synthetic BS Software Engineering — Degree Requirements

**Document ID:** POL-DEGREE-01  
**Category:** Graduation  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Fictional educational material. Not a policy of UCP or any real institution.

## Overview

The demonstration Bachelor of Science in Software Engineering curriculum requires **128 credit hours**. The structured course catalog is the authoritative machine-readable record for the degree planner. This document explains that synthetic policy in readable language, but the planner's actual prerequisite, timetable and credit computations must be validated against `backend/data/academic_demo.json`.

## Credit accounting

A course contributes credits toward the degree only when its status is **completed/passed**. Failed and in-progress courses do not add to the student's earned credit total. A previously failed course may be registered again if it is in the remaining catalog; when passed, its credit hours are then counted once. Repeating a course does not award its credits twice. The degree totals in the demo are 128 required credits, 80 earned credits, and 48 remaining credits at the start of the sample planning scenario.

The sample transcript is for the fictional student Ayesha Khan, starting planning in Semester 6. The numerical record is a demonstration fixture and should not be interpreted as personal information about a real student.

## Degree completion

A proposed plan is academically complete only when every currently required remaining catalog course is allocated in a valid semester, all prerequisites have been met in an earlier semester, the offered-semester restrictions are respected, and no timetable or credit-load rules are violated. A plan may be feasible without being guaranteed optimal. The planner reports complete, partial, or blocked status depending on whether it can allocate all remaining courses within the requested planning horizon.

The app does not certify real-world graduation eligibility, transcript authenticity, tuition clearance, program accreditation or university authorization. Academic advisors must verify official degree requirements before consequential enrollment decisions.

## Important distinction

The RAG system retrieves *textual policy explanations*. The planning engine evaluates *structured catalog constraints*. When the two disagree, do not silently invent a compromise: alert the user and direct them to verify the structured dataset. Fictional policy text never overrides a real university's regulations.
