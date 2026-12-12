# Direct skills and phase handoffs

Read at phase transitions and after an owner skill upgrade.

## Start with session routing off

Set `PSTACK_SESSION_HOOK=off` in the environment that launches the conductor, each fresh worker, and resumed sessions.
For example, start Claude Code with `PSTACK_SESSION_HOOK=off claude` and pass the same variable to each `claude -p`.
You can also set `session hook: off` in the project's `.claude/pstack-models.md` for Claude Code or the applicable runtime sheet.
If the current session already received the routing mandate, save the checkpoint and relaunch with routing disabled.
Do not enter `poteto-mode` or dispatch its playbooks.
Read platform tool mappings directly if a named skill points to them.

| Capability | Claude Code | Codex |
|---|---|---|
| Sizing and open discovery | `superpowers:brainstorming` | `brainstorming` |
| Business, focused and technical-section grill | `grill-me` | `grill-me` |
| Grounding, sketch, Arena | `pstack:how`, `pstack:why`, `pstack:architect`, `pstack:arena` | Direct installed PStack skill, or `claude -p` |
| Behavior-first implementation | `pstack:tdd` where applicable | Direct installed skill, or `claude -p` |
| Verification driver | `pstack:create-verification-skill`, `pstack:maintain-verification-skill` | Direct installed skill, or `claude -p` |
| Independent review and audit | `pstack:thermo-nuclear-review`, `pstack:show-me-your-work` | Direct installed skill, or `claude -p` |
| UI | `impeccable` | `claude -p`, or the documented UI fallback |
| Media | `walkthrough-video` | `walkthrough-video` |

Brainstorming owns discovery.
The SDLC gates govern when work starts and Architect owns the sketch.
Use one scoped design Arena when Architect requests it or the decision warrants it.

## Read principles by phase

From the project, use `preflight.sh --pstack-skills` once per session to resolve the active PStack skills directory and `preflight.sh --versions` to record its version.
Set `SDLC_PSTACK_SKILLS` to the skills directory when using a PStack install outside the detected runtime locations.
Read each applicable `<skills-dir>/principle-<stem>/SKILL.md` in full.
Record the phase, version, absolute path, and the concrete decision it informed in the technical decision trail.
When a leaf is missing, record its expected path and version and apply the phase's SDLC evidence checks.

| Phase | Leaf stems and decisions |
|---|---|
| Business grill and Gate 0 | `experience-first` for one observable user outcome |
| Ground and sketch | `foundational-thinking`, `model-the-domain`, `boundary-discipline` for state owners, core types, and validation seams |
| Ground and sketch, as applicable | `type-system-discipline` for typed seams, `make-operations-idempotent` for retryable effects, `fix-root-causes` for an existing defect |
| Compare shapes | `separate-before-serializing-shared-state`, `laziness-protocol`, `redesign-from-first-principles`, `prove-it-works` for independent candidates, simple callers, synthesis and its available proof |
| Slice, plan and build | `sequence-verifiable-units`, `test-behavior-not-implementation` for ordering units and observable results |
| Slice proof, Gate A and UAT | `prove-it-works` for exercising the real browser or public interface against the pinned revision |
| Close | `encode-lessons-in-structure` for recurring checks or invariants |

Pass matching absolute leaf paths and the resolved version to each authorized worker with the approved brief and sketch pointers, scenario, scoped task, expected evidence, and stop boundaries.
Ask workers to return the paths they read and the decisions they informed.
For repeated scenario checks, use `create-verification-skill` to set up the driver and `maintain-verification-skill` when the behavior changes.
For Arena, supply the routing tiers from this SDLC and use fresh seats with the same frame and disjoint outputs.

## Multi-phase plan validation

Build the remaining plan from the Gate A manifest, Gate 0 brief, open risks, and grill ledger.
List releases in dependency order and include units, tier and cost, proof and coverage, tool installs, UAT automation, and pre-check-in setup.
Run the check before presenting Gate B.

```bash
<skill>/scripts/sdlc_state.py plan-check --project <dir> --plan <plan.md> --brief <approved-brief.md>
```

Use absolute paths or paths relative to the project.
The command uses the installed legacy PStack checker when present.
For 0.9.184, open the plan with the landing order and dependency graph, then use one `## PR <id>` section per unit.
Give each section proof checkboxes starting with `- [ ] Unit.`, `- [ ] Live.`, and `- [ ] Perf.` followed by the planned evidence.
Cite approved `UAT-n.m` IDs in the live boxes that exercise them.
Name the real surface, driver, concrete scenario, and pass predicate in each live box.
Name the metric, probe, trunk baseline measured first, and numeric failure threshold in the perf evidence.
Review actual coverage, details, and any interaction review gates before handing the plan to the owner.
Check off proof when its evidence exists.

## Versions and records

Flow B uses the direct skills from PStack 0.9.184.
`init` records detected owner versions and `check` reports changes on resume.
Re-run validation for the affected phase after an owner upgrade.
Keep the SDLC checkpoint and technical decision trail current.
PStack's standalone `resume.mjs` record is optional when installed.
