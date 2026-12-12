# Arena: compare architectural shapes

Read when Architect identifies a large or contested design.
Run one scoped `pstack:arena` for that design and reuse its synthesis in the sketch.

## Entry

Use Arena when a consequential design decision has multiple plausible shapes and remains unresolved after grounding and focused grilling, or when the owner asks for a comparison.
Consider data ownership, public contracts, auth and security boundaries, integration, migration, and module decomposition.
Use source evidence or a safe read-only probe when a factual result would decide.
Keep small runs to one Architect pass unless the decision warrants increasing the run size.
Log an Arena skip when one viable shape remains, the decision is reversible, the owner declines the comparison, or a matching synthesis already exists.

## Seats

Default to three runners and a read-only judge with four runners at most.

| Seat | Tier | Rule |
|---|---|---|
| R1 | T3 | Family A |
| R2 | T3 | Family B if reachable, or document reduced diversity |
| R3 | T2 | Different effort, tasked with finding the smallest shape that holds the invariants |
| R4 | T2 | On request, or when more than two named directions need comparison |
| Judge | T2-high or T3 | Different family when reachable |

Use the same frame, brief, scenario, grounding, stop boundaries, and principle leaf paths for every seat.
Use fresh contexts and disjoint candidate folders under `arena/<run-id>/cand-<label>/`.
The judge starts after runners finish or drop out.
Blind the candidate labels and reveal the models after scoring.

## Synthesis

Use a 3–6 criterion rubric grounded in the brief and score each shape using quoted evidence.
Resolve disagreements with a lookup, a grill question, or a named trade-off.
Reframe once if proposals diverge because the task lacked a fact or constraint.
Pick a base and adopt only compatible improvements from other candidates.
Verify the synthesized artifact at the surface available within the current grant.
Record the pick, trade-offs, adopted changes, judge, dropouts, and proof in `synthesis.md`.
If the decision needs the owner, use the synthesis as the S6 recommendation.
Carry the accepted choice and its rationale into the caller-first sketch.

## Resume

Save one run frame and rubric with the candidate outputs, judge notes, and synthesis.
Use `inflight begin` before launching seats.
With the same frame, resume only missing seats.
With changed inputs, preserve the earlier run and use a fresh run ID.
