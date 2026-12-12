# Business: brief, Gate 0, decision log, prototype

Read at phases 3 through Gate 0, and whenever the brief changes.

## The brief

`docs/business/brief.md` in the project, from `assets/business-brief.md`, written by the conductor from the grill ledger.

- **Business language only.** No screens, endpoints, tables, frameworks or tools. Test: a business person could read every line and run every scenario by hand.
- **Requirements** `BR-n`, each `must` or `should`, with the owner's own words beside it (`Said: "..."`).
- **Success criteria** `AC-n.m`, each measurable: a time, a count, an amount, or a state. Grill "fast" or "easy" into a number; if the owner will not give one, list it under open business decisions.
- **Acceptance scenarios** `UAT-n.m (AC-n.m)`: Given / When / Then, at least one per criterion. A criterion with no scenario cannot pass Gate 0.
- Out of scope; open business decisions; assumptions the owner delegated ("agent, my call").
- Small runs: a few lines, shown in chat.
- The owner owns every line. **An agent never edits the brief, a criterion, or a scenario to make something pass.**

## Gate 0 (S0)

- Read existing evidence and transcripts and finish the business grill before presenting Gate 0.
- Show requirements, criteria, scenarios, out of scope, open decisions and delegated assumptions on a board for project work or in chat for small work.
- Greenfield also presents the grant for one local synthetic-data scenario, including scope, branch, fixture boundary, and spend cap.
  Ask for explicit approval of both the brief and the bounded slice, and record them together with `approve --gate S0 --slice-grant ...`.
- Existing code asks for brief approval and proceeds to read-only grounding and sketch.
  S18 authorizes the slice after the technical walkthrough.
- Offer a throwaway mock first if it would clarify a business choice.
  Park is available at review.
- Log the exact approval and brief hash in the decision trail.
  A later brief change returns to Gate 0 for the affected delta.

## Decision log

`docs/business/decisions.md`, append-only, written with `sdlc_state.py decide` (assigns `BD-nnn`). Never edit an entry; a change adds a new entry with `--status "supersedes BD-00n"`.

Record business calls from discovery and the grill, delegated defaults, Gate 0 approval, and prototype feedback.
Log the business consequences of scope changes, any other owner stops, and waivers.
Keep technical decisions in the technical decision trail.

## Prototype and walkthrough video (optional, before Gate 0)

Offer before Gate 0 when an unresolved business choice needs showing.
Prioritize it for new or complex user journeys.
A "yes, prototype first" holds Gate 0 open.

Use one self-contained HTML file at `<store>/prototype/index.html` to show the relevant journeys with labeled invented data.
Use Impeccable visual guidance for a UI mock and keep it separate from the application source.
Record the mock with `sdlc_state.py made --label prototype`.
Use T2 for building the mock and T3 for direction.

**Narrated video.** Invoke `walkthrough-video` in product mode when the owner wants a video.
Pass the prototype path, the key brief scenarios with their evidence pointers, the intended audience and runtime, and an output directory under `<store>/prototype/`.
Request desktop and phone capture for the key journeys and leave captions on.
Get the applicable S9 go before any synthetic or approved narration text goes to the online service.
Skip the video and state the gap if the optional skill or its tools are unavailable, or if online narration lacks approval and no local narration is available.
Use T2 for the script and T0 for capture and assembly.

**Review.** Show the prototype path and video on the Gate 0 board. Feedback may change the brief before approval; one short prototype revision round is allowed, more only if the owner asks. Brief changes prompted here are logged "prompted by prototype review".

## Share pack (park after the prototype)

This is the recommended park point when stakeholders should see it.
On park, prepare `<store>/share/<date>/` with `prototype.html`, `brief-summary.md` (requirements, criteria, scenarios), and `feedback-template.md` (from `assets/feedback-template.md`, one section per scenario).
Include `walkthrough.mp4` and its `walkthrough.srt` sidecar when made.
Sharing the pack is the owner's action (S9).

## Stakeholder feedback on resume

- Save each piece verbatim as `docs/business/feedback/<date>-<who>.md` with who said it. It is input, not a decision.
- Propose brief changes item by item, each tied to the feedback that prompted it; ask Gate 0 for the changed items only. Log accepted changes "prompted by stakeholder feedback (<who>)".
- Stakeholders disagree: one question with both views quoted (S11).
