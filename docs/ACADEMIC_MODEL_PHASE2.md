# Synthetic Academic Model — Implementation and Validation Notes

## Source of truth

`backend/data/academic_demo.json` contains all synthetic rules and records. It intentionally refers to **Fictional Northbridge University**, not UCP. It is an original fixture for testing software behavior; it is not evidence about real credit-load policy, course prerequisites or timetable availability.

- 50 curriculum courses total; 32 passed for 80 credits; 18 not completed for 48 credits.
- Total degree requirement: **128 credits** (all catalog course credits sum to 128).
- Initial planning term: **Semester 6**.
- Failed course: **CS201 Data Structures**, not counted toward passed credit hours. Must be scheduled again.
- Current CGPA and S1–S4 performance are synthetic presentation data, not inferred from a transcript.
- Per-semester credit cap: **18 maximum**; user can test 3, 6, 9, 12, 15 or 18.
- Every course has a fixed offering pattern (`every`, `odd`, `even`). Every pending course has a sample meeting block used solely for conflict tests.

## Exact hard constraints

1. A course may appear only once in future plan allocations.
2. Passed credits are not scheduled again; failed credits are treated as pending and must be passed.
3. All prerequisites must be passed **before** the semester in which the dependent course is scheduled. Two same-term courses do not satisfy one another's prerequisites.
4. Courses are allocated only to allowed offered semesters. `odd` and `even` refer to the **semester number**, not real calendar seasons.
5. The sum of allocated credits in one semester must not exceed the scenario's specified credit cap.
6. Two courses cannot coexist in the same semester if any of their published sample meeting blocks overlap on the same day.
7. The scenario can temporarily remove any one course (API supports multiple) from the **first planned semester only**. After that, normal offering rules resume.
8. The requested planning horizon must be 1–10 semesters at the API level (UI offers 4–10).
9. No unrecognized courses, invalid course codes, prerequisite cycles, duplicated passed courses or inconsistent total credits are accepted in the dataset.

The Python validator in `app/academic/engine.py::validate_semesters` is **separate from plan generation** and checks its outputs. A plan may be *valid but incomplete* if it obeys all rules but not all remaining courses have been scheduled.

## Planning algorithm

`make_plan` uses a bounded deterministic **beam search** over successive semesters. In each state it derives available and prereq-eligible courses; enumerates conflict-free, credit-compatible course groups; prefers courses with long downstream prerequisite chains, scarce offerings and early completion; and preserves the strongest distinct progress states.

The current exact parameters (candidate cap and beam width) are intentionally bounded for responsive local demonstration. The solver verifies every returned allocation. **It does not prove optimality**, and a partial result means the engine found no completion in the explored state space/horizon—not a mathematical impossibility statement about all potential schedules.

For publication-grade optimization or real institutional deployment, replace the heuristic with a CP-SAT/MILP solver and integrate genuine prerequisite/co-requisite exceptions, course section times, seats, term calendars, academic standing and approval workflows.

## Why 12 credits does not necessarily delay completion

The default 18-credit baseline schedules all 48 remaining credits by Semester 9. Reducing to 12 credits still allows completion by Semester 9 because dependent courses (`CS201` → `CS302` → `SE401` → `SE402`) already force a sequence spanning Semesters 6–9 and credit capacity remains adequate.

If `CS201` is unavailable in Semester 6, the chain shifts: it is retaken in Semester 7, Algorithms is then delayed to Semester 9 (odd offering), FYP I to Semester 10 (even), and FYP II to Semester 11 (odd). That *demonstrated* scenario causes a delay of two semesters relative to the baseline. Course scarcity and prerequisite bottlenecks matter more than raw credit summation.

## Limitations / safety

- Do **not** copy or present the dataset as UCP policy. The institution, policies, credits, student and timetable are synthetic.
- The fixed offering parity is a teaching device; it is not the real spring/fall schedule of any university.
- A plan is a validated proposed allocation, not a registration transaction, advisor approval, guaranteed course availability, or graduation clearance.
- Course grade improvements, GPA calculations, real semester calendars, tuition and registration seat capacity are not modeled.
- LLM chat currently lacks tool access to planning results. Do not claim an LLM generated or approved these schedules.
- No RAG index, MCP server, multi-agent orchestration or persistent student memory exists yet.
