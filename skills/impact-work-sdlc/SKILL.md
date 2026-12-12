---
name: impact-work-sdlc
description: >-
  Run a project from a business brief through a narrated working slice, a reviewed delivery plan, UAT, owner acceptance, and merge, with park and resume at any stop.
  Use for /impact-work-sdlc, "run the SDLC", or "resume my SDLC run".
metadata:
  display-name: Impact Work SDLC
---

# Impact Work SDLC

The conductor owns scope, approvals, and run state.
Call specialist skills by name and use the project owner's words for decisions.

## Start or resume

1. Disable PStack session routing before launching the conductor and workers (`PSTACK_SESSION_HOOK=off`, or the applicable `pstack-models.md` setting).
   Never enter `poteto-mode`.
   See [handoffs](references/handoffs.md) for launcher and phase-specific principle paths.
2. For a resume or an existing `docs/sdlc/checkpoint.md`, follow [lifecycle](references/lifecycle.md) and run `scripts/sdlc_state.py check --project <dir>` before continuing.
3. Use brainstorming for sizing and open discovery.
   State quick / small / project, `ui: yes|no`, and greenfield / existing code.
   Quick work proceeds directly and still needs approval for irreversible and outward actions.
4. Run `scripts/preflight.sh [--ui]` from the project for small or project runs, then initialize the checkpoint with the entry path.
   Read transcripts, prior approvals, and existing evidence before asking the owner anything those sources can answer.

## Phase map

| Phase | Work | Owner stop |
|---|---|---|
| 2–3 Business discovery | Open discovery, business `grill-me` one question at a time, then the brief with measurable scenarios. Read [business](references/business.md) and [interaction](references/interaction.md). | Unresolved business decisions |
| 3P Optional business mock | Use a throwaway mock and `walkthrough-video` when a business choice needs showing. | Feedback or park before Gate 0 |
| Gate 0 | Review the brief, requirements, criteria, and scenarios. Greenfield includes an explicit grant for one bounded local slice on a branch with synthetic fixtures. Existing code starts read-only technical grounding. | **S0** |
| 4–5 Ground and grill | Use `how` on touched existing systems and `why` on relevant history. Run the focused grill for unresolved choices and the technical grill for each affected section. Use [stack](references/stack.md) and [UI](references/ui.md) when applicable. | Consequential stack, product, visual, or architectural choices |
| 6 Sketch and record | Use `architect` for a caller-first sketch and rationale, with one scoped `arena` for a large or contested design. Invoke `walkthrough-video` after the sketch for a captioned 3–4 minute technical walkthrough. Read [Flow B](references/flow-b.md). | **S18** for existing code. Show the sketch, technical walkthrough, scope, branch, and synthetic fixture boundary before writes. |
| 6S Build and prove the slice | Check the greenfield grant or existing-code short go. Build one scenario on the authorized branch. Drive the real surface with synthetic data, pin the tested commit, and capture a narrated clip. | Scope, spend, credentials, or outward action changes |
| Gate A | Review the sketch and reasons, technical walkthrough, slice clip, scenario evidence, and limits together. Record approval against the manifest. | **S1** releases planning |
| 7 Plan | Sequence remaining units, cost, tools, checks, and complete scenario coverage. Read [routing](references/routing.md) and [pre-check-in](references/precheckin.md). | **S2** releases the remaining project build |
| 8 Deliver | Build verified units, post previews for asynchronous feedback, run pre-check-in and independent review, then [UAT](references/uat.md) against the approved brief. | Scope, spend, irreversible actions, and other applicable [stops](references/stops.md) |
| 9 Accept and close | Present UAT, re-run the gate on the merge result, and close the audit trail. | **S16** acceptance and **S8** merge |

Small runs use the same slice and Gate A, a short plan without a separate Gate B, and one combined acceptance and merge question.

## At every phase

- Read the phase's PStack principle files and pass their paths to authorized workers.
  Log the path and concrete decision it informed.
- Ask one owner question at a time, with evidence, one recommendation, and what approval releases.
  Park remains available and silence never counts as approval.
- Record exact owner words before proceeding.
  Use `sdlc_state.py` for approvals and resume validation.
  Reopen only affected decisions when the evidence changes.
- Keep the slice branch local and its scope within the grant.
  Get the owner's go for spending over the cap, pushes, sharing, deploys, other outward actions, and irreversible changes.
- Keep reviews independent at T2 or above.
  Use the approved brief, criteria, and scenarios throughout proof and acceptance.
