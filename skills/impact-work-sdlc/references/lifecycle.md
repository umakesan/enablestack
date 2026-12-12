# Lifecycle: state, checkpoints, park, and resume

Read at entry and on every resume.

## State sequence

```text
sized -> discovering -> grilling-business -> brief-written [-> prototype] -> gate-0
  -> [stack] -> grounding -> designing:<section> [-> arena] -> sketch -> technical-walkthrough
  -> [slice-go for existing code] -> slice -> slice-proof -> gate-a
  -> planning [-> gate-b for project size] -> executing -> precheckin
  -> review -> uat -> s16 -> s8-merge -> closed
```

Greenfield records the slice grant with S0.
Existing code records it with S18 after the technical proposal is ready.
The slice phase and its in-flight record require a valid grant and the named branch checked out.
Gate A and its manifest require a valid grant and a commit on that branch.
Project delivery requires S2 and small delivery requires S1.
Small runs use a short sketch and plan and combine the S16 and S8 question.

A change to the brief returns to S0 for the delta and invalidates dependent approvals.
A material change to sketch intent or evidence returns to the affected design or slice step and reopens Gate A.
Return to the short go on existing code if the change exceeds the granted scope.
If complexity increases, revise the size and resume from the earliest affected phase.

## Records

| Record | Where |
|---|---|
| Business brief, decision log, UAT report, stakeholder feedback | project `docs/business/` |
| Checkpoint | project `docs/sdlc/checkpoint.md` |
| Machine state, rendered summary, grill and routing ledgers | store `state.json`, `sdlc.md`, `grill.md`, `routing.tsv` |
| Boards and verbatim feedback, prototype and share pack | store `boards/`, `prototype/`, `share/<date>/` |
| Sketch, technical decision trail, and plan | store `docs/` |
| Slice grant, media, scenario proof, and Gate A manifest | store `slice/` or versioned run folders under the store |
| Arena inputs, isolated candidates and synthesis | store `arena/<run-id>/` |
| Full UAT captures, traces, and reports | store `uat/<run-id>/` |

The conductor is the single writer for `sdlc_state.py` and the checkpoint.
The store defaults to `~/.claude/orchestrate/<slug>/`.
Override the root with `SDLC_STORE_ROOT` or `init --store-root`.
The owner may opt out of keeping business documents in the project, in which case store them privately and log the choice.

## Commands

Run from anywhere with absolute or project-relative artifact paths.
Keep approved proposals and evidence at stable paths and use fresh paths for revisions.

```bash
S=<skill>/scripts/sdlc_state.py
$S init --project . --slug volunteer-signup --title "Volunteer sign-up" --size project --ui yes --entry-path greenfield
$S phase --project . grilling-business --next "ask node G-3" --question ""
$S decide --project . --title "..." --decision "..." --by owner --words "exact words" --affects "BR-1, UAT-1.1"
```

Prepare a private JSON grant for the owner's review.

```json
{
  "scenario": "UAT-1.1",
  "branch": "sdlc/signup-slice",
  "scope": "Submit one volunteer signup locally and show its confirmation.",
  "synthetic_fixtures": "Invented volunteer in a local fixture file.",
  "spend_cap": "No additional paid calls, tooling, or installs."
}
```

For greenfield, record the explicit brief and slice approval together.

```bash
$S approve --project . --gate S0 --artifact docs/business/brief.md \
  --slice-grant "$store/slice/grant.json" --words '<exact brief and slice approval>' --by owner
```

For existing code, use `init --entry-path existing` and approve the brief at S0 without the grant.
Record the short go after the sketch and technical walkthrough.

```bash
$S approve --project . --gate S18 --artifact "$store/slice/grant.json" \
  --sketch "$store/docs/sketch.md" --technical-video "$store/proposal/walkthrough.mp4" \
  --technical-captions "$store/proposal/walkthrough.srt" --technical-transcript "$store/proposal/transcript.txt" \
  --words '<exact go for the named branch and fixture boundary>' --by owner
```

After checking out the authorized branch, record `phase slice` and `inflight begin --step slice`.
After checking in the slice and proving the scenario, save the tested commit and record `inflight end --step slice`.
Generate the review manifest from the verified revision and the actual review files.

```bash
$S gate-a-manifest --project . --output "$store/slice/gate-a.json" --slice-revision "$tested_commit" \
  --sketch "$store/docs/sketch.md" --technical-video "$store/technical/walkthrough.mp4" \
  --technical-captions "$store/technical/walkthrough.srt" --technical-transcript "$store/technical/transcript.txt" \
  --slice-clip "$store/slice/walkthrough.mp4" --slice-captions "$store/slice/walkthrough.srt" \
  --slice-transcript "$store/slice/transcript.txt" --scenario-evidence "$store/slice/scenario-proof.md"
$S approve --project . --gate S1 --artifact "$store/slice/gate-a.json" --words '<exact Gate A approval>' --by owner
$S approve --project . --gate S2 --artifact "$store/docs/plan.md" --words '<exact Gate B approval>' --by owner
```

- `approve` records the owner's identity, exact words, channel, and artifact hash.
  Use `--channel chat|lavish|relay` and the documented stand-in identity for test runs.
- `verify` and `check` report missing or changed approvals with exit 3.
  Gate A validates the referenced files, brief and grant hashes, scenario, and reachability of the tested commit on the approved branch.
  Later commits on that branch preserve the evidence pin.
  Gate B binds to the Gate A manifest.
- `hash` prints the normalized text hash for the brief and approvals.
  Gate A's linked files use byte-for-byte hashes, including media and captions.
- Use `made --label <label> --path <artifact>` for ancillary artifacts and `unit --id <id> --status done --commit <sha>` for verified plan units.

## Checkpoint cadence

Record each answer in the grill ledger immediately and use `decide` for business decisions.
Use `phase` at phase boundaries and `approve` after the owner answers.
Use `inflight begin/end` around long or interruptible work, including Arena, capture and render, slice, and UAT.
Close routing rows marked `pending` before close.
Use `unit` after a unit passes its checks and is committed.
Append each UAT scenario result as it runs.

## Park and resume

1. Finish or back out of the atomic step, save partial work locally on an already authorized branch, and stop workers and board servers.
   Save the checkpoint before the slice go without creating application commits.
2. Run `park --project <dir> --by <who> --reason <words> --next <step>`.
   Save the optional prototype share pack privately and report the resume point.
3. Relaunch with PStack routing off and run `check --project <dir>`.
   A missing or corrupt checkpoint needs recovery from the saved record.
   Pre-Flow-B checkpoints report `entry: legacy` and retain their original artifact approvals.
   Continue those with the original skill version or get the owner's agreement to start a Flow B run.
4. On exit 3, show the affected delta and return to the earliest stale approval.
   Refresh dependent evidence after that decision, preserving approvals whose inputs still match.
5. On exit 4, save partial work safely within the existing grant and retry the interrupted step from its inputs.
   Relaunch only incomplete Arena seats, rerun only UAT scenarios without results, and render from the saved script.
   Review any moved tool versions, model catalog, and default branch before continuing.
6. Run `resume --project <dir>` after clearing stale approvals.
   Return to the saved step and any open question.
   Reuse closed grill answers whose evidence and dependencies still hold.

On rate limits, retry within the same tier and follow the routing fallback.
If quota takes all reachable models at the required tier, checkpoint and park, then ask S12 when spend or effort changes are needed.

## Close

Invoke `show-me-your-work` to audit the trail.
List gate hashes, decisions, routing outcomes, pre-check-in warnings and waivers, UAT results and evidence, UI disposition when applicable, and anything open.
