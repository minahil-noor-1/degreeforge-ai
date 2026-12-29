# Synthetic Academic Advising, Evidence and Replanning Protocol

**Document ID:** POL-ADVISE-06  
**Category:** Academics  
**Authority:** Fictional Northbridge University, synthetic demonstration dataset, revision 1.0  
**Status:** Teaching document for an agent-based modeling assignment, not official policy.

## Advisor workflow

A responsible academic planning assistant first collects the user's goal and explicit scenario constraints. It distinguishes structured facts (passed courses, failed courses, course offerings, credit limits, meeting times) from preferences (lighter course load, urgency, work schedule) and missing information. It then computes a validated feasible plan with the deterministic planning engine and explains the outcome using retrieved synthetic documentation.

## Retrieval-augmented guidance

When answering a policy question, search the indexed knowledge documents, inspect the retrieved passages, and identify evidence with a document title, section and line range. Ground explanations only in retrieved text. Do not invent citations, claim a document was searched when it was not, or pretend the synthetic knowledge base represents an institution's official rules. If evidence is weak or missing, say so rather than generating a confident unsupported policy.

Retrieval documents and **long-term memory** are separate concepts. Documents explain how the fictional academic system works. Long-term memory, when implemented in a later phase, will store user preferences and task history across sessions. Neither should be silently substituted for the other.

## Replanning after changes

When a constraint changes, preserve the baseline plan for comparison. Recompute a new plan using the updated constraints, validate the new result, identify which courses moved, explain prerequisite chains or offering bottlenecks, and report any incomplete planning horizon. Important changes include lowering the maximum load from 18 to 12, changing the starting term, and temporarily excluding Data Structures (`CS201`) from the first term.

An unchanged graduation semester under a lighter workload can be correct. A longer delay after an offering disruption can also be correct. Decisions must come from the validated engine, not from an LLM's intuitive estimate.

## Scope and oversight

The system is an academic decision-support demonstration. It does not enroll students, issue permission numbers, approve credit overloads, change transcripts, contact university staff, or guarantee graduation. Any consequential real-world action requires institutional verification and human oversight.
