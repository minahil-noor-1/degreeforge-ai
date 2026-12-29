# Synthetic Semester Credit Load and Academic Standing Guidance

**Document ID:** POL-LOAD-03  
**Category:** Regulations  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Fictional educational material; no real university should rely on it.

## Semester credit limits

The demonstration system's standard maximum course load is **18 credit hours per semester**. Students may voluntarily request a smaller plan, for example 12 credits, to balance part-time work and study. The planning application accepts scenario credit limits between **3 and 18 credit hours**, inclusive. These are demo configuration bounds, not published university regulations.

The planning engine must reject any semester whose sum of registered course credits exceeds the selected limit. A credit-hour restriction applies separately to each semester, not as a single cumulative cap over multiple semesters. At a limit of 12 credits, a proposed term with four 3-credit courses is within the limit, while adding one more 3-credit course would exceed it.

## Workload versus graduation date

Lowering the maximum load does not necessarily postpone graduation. If prerequisites or semester-only offerings already create idle time, students may be able to redistribute courses without changing the final semester. Conversely, a lower limit can extend the plan when it prevents taking enough eligible courses. The application must calculate the result rather than infer it from workload alone.

## Recommended load and academic standing

A **15-credit recommended load** is included in the synthetic catalog for explanatory purposes, but the default planning scenario allows up to 18. The demonstration student's sample CGPA is **3.25**. This toy model does **not** define probation thresholds, scholarship eligibility, attendance requirements, or CGPA-based registration restrictions. Do not invent those rules or use generic academic standing practices as if they were part of this dataset.

## Advisory decisions and caveats

The planner produces feasible allocations under explicit synthetic constraints. It does not model the workload difficulty of individual classes, preferred instructors, student finances, seat availability, or advisor approval. Real students should consult their institution's academic policies for allowable credit loads, retake restrictions, special permissions and degree-audit clearance.
