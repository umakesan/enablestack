# Interaction: how questions are asked

Read at phases 2-6.

## Invariant

Every message to the owner ends with at most one question.

## Question styles by phase

| Phase | Style | Why |
|---|---|---|
| 2 Discover | Open, describe-it questions with **no** suggested answer (brainstorming) | The owner's own words carry intent |
| 3 Business grill | Closed, one at a time, exactly **one** recommended answer with its reason (grill-me) | Fast convergence on business facts |
| 4–5 Focused and technical grill | Closed questions on the unresolved design choice, then on each affected section | Resolve the decisions needed by the sketch |

Business grill asks only what is needed, for whom, what success looks like, and how a business person would check it. A technical question that comes up in phase 3 is written to the ledger with status `parked-technical` and asked in phase 5. The brief stays business-only.

For UI work, Impeccable's init and shape purpose/people/outcome/states questions join the same ledger and are asked once, inside discovery and the business grill (ui.md).

## Evidence before questions

Read transcripts, prior decisions, research, and existing evidence before opening discovery or grill nodes.
A fact the agent can observe (code, docs, running something, a cheap prototype) is looked up and recorded with its `file:line` or artifact path, never asked. Only product or preference calls reach the owner. Lookups go to T0/T1 explorer workers.

## Grill ledger

`<store>/grill.md`, one row per node (template `assets/grill-ledger.md`). Write the row the moment the owner answers, before composing the next message. Record answers verbatim with who gave them.

## Rules

1. **Grill before present.** For each affected technical section, close its nodes in dependency order and carry the result into the sketch.
   Ask the owner only for decisions covered by the stopping rule.
2. **A correction reopens nodes, not the tree.** Mark affected nodes and their dependents `reopened`, and re-grill only those.
   Carry affected decisions into the next sketch revision.
3. **Stopping rule.** Close a branch when every node is answered, evidenced, or delegated.
   If the owner says "enough" or "use your defaults", record the remaining nodes as `assumption` rows and list them at Gate 0 or alongside the technical sketch.
   After about ten questions in a phase or section, give the owner a chance to continue or delegate the rest.
4. **Reviewer findings.** Group findings in the Gate A evidence and ask only the decision needed to proceed.
5. **Arena choice** is one message with at most two options and one question; full candidates are linked, not pasted.
6. **Conflicting answers** (S11): show both verbatim, ask one question.

## Relay mode

Ask one keyed question per relay round trip.
Hold at the open stop until the answer arrives.
