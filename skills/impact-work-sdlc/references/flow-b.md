# Flow B: sketch, walkthrough, and working slice

Read after Gate 0 and before Gate A.
Use [handoffs](handoffs.md) for direct PStack skills and [lifecycle](lifecycle.md) for state commands.

## Ground and sketch

After Gate 0, trace existing seams with `how`, using one specific question per call about current behavior, ownership, or placement.
Ask for the revision and call sites.
Use `why` for a prior change or decision whose rationale matters, requesting introducing and later commits, primary discussion when available, and labeled inference where the record is incomplete.
On greenfield, use the approved scenario and ground any real integration the slice touches.
Run the focused grill for unresolved choices and the technical grill one affected section at a time.
Use safe probes and source evidence to settle facts.

Invoke `architect` around a realistic caller and compare two shapes.
Save the chosen call sequence, types, signatures, failure behavior, module and state ownership, invariants, and short rationale including the alternative and its trade-off.
Link the approved scenario, affected requirements, grounding at its revision, grill decisions, and any Arena synthesis.
Keep the rationale with the sketch.
Use one [Arena](arena.md) when the design is large or contested and synthesize its findings into the sketch.
Require S6 when the trade-off needs an owner decision.

## Record the technical walkthrough

After Architect, invoke the sibling `walkthrough-video` skill with kind `technical`, one scenario, about five slides or diagrams, a target of 180–240 seconds, voice `en-US-AriaNeural`, and timed captions.
Use the Gate 0 brief, sketch, grounding, technical grill and Arena synthesis as source material.
Show the business goal, real caller and request path, state owners and boundaries, trade-off, and proof limits.
Label each claim as planned or observed and cite paths with revisions or decision IDs.
Use the production guide to save the storyboard, MP4, SRT, transcript, manifest, and playback review.
Check the full render with captions and confirm the text is legible at phone size.
Use S9 before sending the reviewed synthetic narration to Edge TTS.
If narration is pending approval, prepare the local storyboard while waiting and keep that review open.
Render in the private store and keep visuals and raw evidence local.

Greenfield reviews the technical walkthrough at Gate A alongside the slice clip.
Existing code uses the proposal recording for the short go and brings a verified revision to Gate A.
Refresh material changes and the proof beats after the slice.
Save new revisions at distinct paths so the approved proposal artifacts remain verifiable.

## Authorize, build, and prove one path

- **Greenfield.** Include the slice grant in the Gate 0 decision and check the sketch fits it.
  The grant names one approved scenario, the local branch, bounded scope, synthetic fixture boundary, and spend cap.
  Ask S10 or S12 before exceeding those bounds.
- **Existing code.** Use the grounded sketch and proposal walkthrough to ask the owner for a short S18 go before making app, fixture, scaffold, or project config changes.
  Show the same grant fields, the checked base revision in the sketch, and the exact target branch.
- After authorization, check out the isolated branch, enter the `slice` phase, and mark `slice` in flight.
  Drive only the selected scenario through real application layers or the public interface.
  Label synthetic inputs and stand-ins clearly and keep production data, credentials, remotes, service calls, and unrelated work outside the slice.
- Use `tdd` for an explicit request or a cheap local regression.
  Apply the existing pre-check-in checks and relevant reviews before a local check-in, including the Impeccable craft floor and detector for UI.
  Once a local revision is checked in, prove the real scenario on it with `principle-prove-it-works` and the project verifier or a direct browser or interface driver.
  Cover desktop and phone for UI and record commands, expected and observed results, fixture boundary, tested commit, and evidence pointers.
- Invoke `walkthrough-video` again for a 60–90 second captioned, narrated capture of the path with visible limits.
  Use its product capture for browser work and include real interface output for a CLI or API slice.
  Record what ran, what fixtures replace, and what remains to prove.

## Gate A and beyond

Have a different T2-or-higher reviewer check the sketch, proof, and media against the approved brief.
Map the slice to its scenario, account for every must requirement, and call out the scenarios that are still uncovered.
Resolve failed proof at the affected design or slice step.
Use the Gate A manifest to bind the brief hash, slice grant, sketch, videos, captions, transcript, scenario evidence, branch and commit.
Present the technical video, sketch and reasons, slice clip, scenario result, gaps, and reviewer findings in the same review.
Record the owner's exact decision against that manifest.

Gate A releases planning.
Gate B approves the remaining project units, spend, tools, and scenario coverage.
Post unit previews with the revision, observed behavior, limits, and evidence.
Keep working within the approved plan while feedback arrives and route changes to scope, spend, and irreversible actions to their existing stops.
Reconcile accepted deviations into the sketch with who accepted them and why.
Reopen Gate A for material changes to the approved architecture or slice evidence.
