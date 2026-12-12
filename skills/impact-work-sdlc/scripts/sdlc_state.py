#!/usr/bin/env python3
"""Run state for the SDLC conductor: gate hashes, checkpoint, in-flight steps, resume check.

state.json in the run store is the machine record; sdlc.md (store) and
docs/sdlc/checkpoint.md (project) are rendered from it. Standard library only.

Exit codes: 0 ok, 2 usage or structural error, 3 stale gate, 4 interrupted in-flight step.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
CHECKPOINT_REL = Path("docs/sdlc/checkpoint.md")
DECISIONS_REL = Path("docs/business/decisions.md")
GATE_NAMES = {
    "S0": "Gate 0 - business brief",
    "S1": "Gate A - sketch and slice evidence",
    "S2": "Gate B - remaining plan",
    "S3": "Stack choice",
    "S4": "Visual direction",
    "S5": "Comp pick",
    "S6": "Approach pick",
    "S7": "Design section",
    "S8": "Merge",
    "S16": "UAT acceptance",
    "S17": "Waiver",
    "S18": "Existing-code slice go",
}
SCENARIO = r"^[ \t]*- (UAT-\d+\.\d+) \(AC-\d+\.\d+\)"
TECHNICAL_FILES = ("sketch", "technical_video", "technical_captions", "technical_transcript")
GATE_A_FILES = TECHNICAL_FILES + ("slice_clip", "slice_captions", "slice_transcript", "scenario_evidence")
DESIGN_PHASES = {"stack", "grounding", "designing", "arena", "sketch", "technical-walkthrough", "slice-go"}
BUSINESS_PHASES = {"sized", "discovering", "grilling-business", "brief-written", "prototype", "gate-0"}
DELIVERY_PHASES = {"executing", "precheckin", "review", "uat", "s16"}


def now():
    return dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z")


def die(msg, code=2) -> NoReturn:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def store_root():
    return Path(os.environ.get("SDLC_STORE_ROOT", Path.home() / ".claude" / "orchestrate"))


def normalized_hash(path):
    """SHA-256 over text with CRLF->LF, trailing spaces and trailing blank lines removed."""
    data = Path(path).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return hashlib.sha256(data).hexdigest()
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def resolve_artifact(project, artifact):
    p = Path(os.path.expanduser(artifact))
    return p if p.is_absolute() else Path(project) / p


def git(project, *args):
    r = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def read_object(path):
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def file_ref(project, artifact):
    path = resolve_artifact(project, artifact)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"required artifact is missing or empty: {path}")
    with path.open("rb") as f:
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"path": artifact, "sha256": digest.hexdigest()}


def required_files(project, refs, fields):
    for name in fields:
        ref = refs.get(name)
        if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
            raise ValueError(f"missing {name} reference")
        if file_ref(project, ref["path"]) != ref:
            raise ValueError(f"{name} changed: {ref['path']}")


def validate_grant(project, state, brief, artifact):
    grant = read_object(resolve_artifact(project, artifact))
    for name in ("scenario", "branch", "scope", "synthetic_fixtures", "spend_cap"):
        if not isinstance(grant.get(name), str) or not grant[name].strip():
            raise ValueError(f"slice grant requires a nonempty {name}")
    if grant["scenario"] not in re.findall(SCENARIO, resolve_artifact(project, brief).read_text(), re.MULTILINE):
        raise ValueError(f"{grant['scenario']} is not declared in the approved brief")
    branch = grant["branch"]
    default = git(project, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if (
        git(project, "check-ref-format", "--branch", branch) != branch
        or branch in {"HEAD", state.get("start_branch")}
        or (default and branch == default.removeprefix("origin/"))
    ):
        raise ValueError("slice grant must name a valid isolated local branch")
    return grant


def slice_gate(state):
    return "S0" if state["entry_path"] == "greenfield" else "S18"


def validate_slice_revision(project, state, branch, revision):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
        raise ValueError("slice revision must be a full Git commit ID")
    if git(project, "rev-parse", "--verify", f"{revision}^{{commit}}") != revision:
        raise ValueError(f"slice commit {revision} is missing")
    if revision == state.get("start_revision"):
        raise ValueError("slice revision must include work after the starting commit")
    if git(project, "merge-base", "--is-ancestor", revision, f"refs/heads/{branch}") is None:
        raise ValueError(f"slice commit {revision} is not on approved branch {branch}")


def review_context(project, state):
    gate = state["gates"][slice_gate(state)]
    brief = state["gates"]["S0"]
    grant = validate_grant(project, state, brief["artifact"], gate["slice_grant"]["path"])
    context = {
        "brief_sha256": brief["sha256"],
        "slice_grant_sha256": gate["slice_grant"]["sha256"],
        "scenario": grant["scenario"],
        "branch": grant["branch"],
    }
    if state["entry_path"] == "existing":
        technical = json.dumps(gate["technical"], sort_keys=True).encode()
        context["proposal_sha256"] = hashlib.sha256(technical).hexdigest()
    return context


def validate_gate_a(project, state, artifact):
    manifest = read_object(resolve_artifact(project, artifact))
    context = review_context(project, state)
    for key, value in context.items():
        if manifest.get(key) != value:
            raise ValueError(f"Gate A manifest has a stale or missing {key}")
    required_files(project, manifest, GATE_A_FILES)
    validate_slice_revision(project, state, context["branch"], manifest.get("slice_revision"))
    return manifest


def find_store(project):
    cp = Path(project) / CHECKPOINT_REL
    if not cp.exists():
        die(f"no checkpoint at {cp}; run `init` first or pass the right --project")
    m = re.search(r"^Store: (.+)$", cp.read_text(), re.MULTILINE)
    if not m:
        die(f"{cp} has no 'Store:' line; checkpoint is corrupt - stop and report, never reconstruct")
    store = Path(os.path.expanduser(m.group(1).strip()))
    if not (store / "state.json").exists():
        die(f"store {store} has no state.json; checkpoint points at a missing store")
    return store


def load(project):
    store = find_store(project)
    return store, json.loads((store / "state.json").read_text())


def save(store, state, project):
    (store / "state.json").write_text(json.dumps(state, indent=2) + "\n")
    render(store, state, project)


def gate_lines(state):
    out = []
    for gid, g in state["gates"].items():
        name = GATE_NAMES.get(gid.split(":")[0], gid)
        out.append(
            f"- {gid} {name}: {g['artifact']} - sha256 {g['sha256'][:12]} - approved {g['date']} "
            f"by {g['by']} via {g['channel']}: \"{g['words']}\""
        )
        if grant := g.get("slice_grant"):
            out.append(f"  - Slice grant: {grant['path']} - sha256 {grant['sha256'][:12]}")
        if revision := g.get("slice_revision"):
            out.append(f"  - Reviewed scenario {g['scenario']} at {revision} on {g['branch']}")
    return "\n".join(out) or "- (none approved yet)"


def render(store, state, project):
    project = Path(project)
    inflight = state.get("inflight", {})
    units = state.get("units", {})
    parked = state.get("parked")
    branch = git(project, "rev-parse", "--abbrev-ref", "HEAD") or "(not a git repo)"
    head = git(project, "log", "-1", "--format=%h %s") or "(no commits)"
    fields = {
        "TITLE": state["title"],
        "STATUS": f"Parked: {parked['at']} by {parked['by']} (\"{parked['reason']}\")" if parked else f"Active (last saved {now()})",
        "PHASE": state["phase"],
        "NEXT": state.get("next") or "(see phase map)",
        "SIZE": state["size"],
        "UI": state["ui"],
        "ENTRY": state.get("entry_path", "legacy"),
        "STORE": str(store),
        "GATES": gate_lines(state),
        "MADE": "\n".join(f"- {k}: {v}" for k, v in state.get("made", {}).items()) or "- (nothing yet)",
        "QUESTION": state.get("open_question") or "(none)",
        "DECISIONS": last_decision(project),
        "UNITS": "\n".join(f"- {u}: {d['status']}" + (f" ({d['commit']})" if d.get("commit") else "") for u, d in units.items()) or "- none yet",
        "INFLIGHT": "\n".join(f"- {k}: started {v['started']} - {v.get('detail', '')}" for k, v in inflight.items()) or "- none",
        "GIT": f"branch {branch}; last commit {head}",
        "VERSIONS": ", ".join(f"{k} {v}" for k, v in state.get("versions", {}).items()) or "(not recorded)",
        "HISTORY": "\n".join(f"- {h}" for h in state.get("history", [])[-8:]) or "- (none)",
    }
    tpl = (ASSETS / "checkpoint.md").read_text()
    for k, v in fields.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    cp = project / CHECKPOINT_REL
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(tpl)
    (store / "sdlc.md").write_text(
        f"# SDLC run state - {state['title']}\n\nGenerated from state.json; do not edit.\n\n"
        f"- Project: {project}\n- Phase: {state['phase']}\n- Size: {state['size']} - UI: {state['ui']}\n"
        f"- Entry path: {fields['ENTRY']}\n\n"
        f"## Gates\n{fields['GATES']}\n\n## In flight\n{fields['INFLIGHT']}\n\n## Units\n{fields['UNITS']}\n"
    )


def last_decision(project):
    p = Path(project) / DECISIONS_REL
    if not p.exists():
        return "- (no decision log yet)"
    ids = re.findall(r"^## (BD-\d+)", p.read_text(), re.MULTILINE)
    return f"- {len(ids)} entries, last {ids[-1]} ({DECISIONS_REL})" if ids else "- (empty)"


def log(state, line):
    state.setdefault("history", []).append(f"{now()} {line}")


def preflight_versions(project):
    r = subprocess.run(
        [str(SKILL_DIR / "scripts" / "preflight.sh"), "--versions"], cwd=project, capture_output=True, text=True,
    )
    out = {}
    for ln in r.stdout.splitlines():
        if "=" in ln:
            k, v = ln.split("=", 1)
            out[k] = v
    return out


def cmd_plan_check(a):
    plan = resolve_artifact(a.project, a.plan).resolve()
    if not plan.is_file():
        die(f"plan {plan} does not exist")
    result = subprocess.run(
        [str(SKILL_DIR / "scripts" / "preflight.sh"), "--pstack-skill"],
        cwd=a.project, capture_output=True, text=True,
    )
    if result.returncode or not result.stdout.strip():
        die("PStack skill not found; run preflight.sh for install instructions")
    legacy = Path(result.stdout.strip()).resolve().parent / "scripts" / "check-plan.mjs"
    if legacy.is_file():
        try:
            sys.exit(subprocess.run(["node", str(legacy), str(plan)]).returncode)
        except FileNotFoundError:
            die("the installed PStack plan checker requires Node.js")

    brief = resolve_artifact(a.project, a.brief)
    try:
        scenarios = set(re.findall(SCENARIO, brief.read_text(), re.MULTILINE))
        lines = plan.read_text().splitlines()
    except (OSError, UnicodeError) as exc:
        die(str(exc))
    if not scenarios:
        die(f"no acceptance scenarios declared in {brief}")

    units = {}
    proofs = None
    fence = None
    covered = set()
    for line in lines:
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        if line.startswith(("# ", "## ")):
            proofs = None
            if re.match(r"^## PR \S+", line):
                title = line[3:].strip()
                if title in units:
                    die(f"duplicate PR section: {title}")
                proofs = units[title] = set()
            continue
        box = re.match(r"^\s*- \[[ xX]\] (Unit|Live|Perf)\.\s+(\S.*)$", line)
        if proofs is not None and box:
            proofs.add(box[1].lower())
            if box[1] == "Live":
                covered.update(re.findall(r"(?<![\w-])UAT-\d+\.\d+(?![\w-]|\.\d)", box[2]))

    if not units:
        die(f"no PR sections in {plan}; use one '## PR <id>' heading per unit")
    errors = []
    for title, proofs in units.items():
        missing = ", ".join(kind for kind in ("unit", "live", "perf") if kind not in proofs)
        if missing:
            errors.append(f"{title}: missing {missing} proof")
    if scenarios - covered:
        errors.append("uncovered scenarios: " + ", ".join(sorted(scenarios - covered)))
    if errors:
        die("\n".join(errors))
    print(f"Plan check passed: {len(units)} PR unit(s), {len(scenarios)} approved scenario(s) covered")


def cmd_init(a):
    project = Path(a.project).resolve()
    if (project / CHECKPOINT_REL).exists():
        die(f"{project / CHECKPOINT_REL} already exists; this is a resume, run `check`")
    store = ((Path(a.store_root).expanduser() if a.store_root else store_root()) / a.slug).resolve()
    if (store / "state.json").exists():
        die(f"{store} already contains a run; use a different slug")
    store.mkdir(parents=True, exist_ok=True)
    for sub in ("boards", "uat", "prototype", "arena", "docs", "slice"):
        (store / sub).mkdir(exist_ok=True)
    if not (store / "routing.tsv").exists():
        (store / "routing.tsv").write_text((ASSETS / "routing-ledger-header.tsv").read_text())
    if not (store / "grill.md").exists():
        (store / "grill.md").write_text((ASSETS / "grill-ledger.md").read_text())
    state = {
        "slug": a.slug, "title": a.title, "project": str(project), "size": a.size, "ui": a.ui,
        "phase": "sized", "gates": {}, "inflight": {}, "units": {}, "made": {},
        "entry_path": a.entry_path,
        "start_branch": git(project, "symbolic-ref", "--quiet", "--short", "HEAD"),
        "start_revision": git(project, "rev-parse", "--verify", "HEAD"),
        "versions": preflight_versions(project), "created": now(),
    }
    log(state, f"init size={a.size} ui={a.ui}")
    save(store, state, project)
    print(f"store: {store}\ncheckpoint: {project / CHECKPOINT_REL}")


def cmd_phase(a):
    store, state = load(a.project)
    phase = a.state.split(":")[0]
    if state.get("entry_path"):
        if issue := phase_issue(a.project, state, phase):
            die(issue)
    elif phase in {"slice-go", "slice", "slice-proof"}:
        die("legacy checkpoints cannot authorize an early slice")
    state["phase"] = a.state
    if a.next is not None:
        state["next"] = a.next
    if a.question is not None:
        state["open_question"] = a.question or None
    log(state, f"phase -> {a.state}")
    save(store, state, a.project)
    print(f"phase: {a.state}")


def cmd_approve(a):
    store, state = load(a.project)
    path = resolve_artifact(a.project, a.artifact)
    if not path.is_file():
        die(f"artifact {path} does not exist")
    if not a.words.strip():
        die("approval needs the approver's exact words")
    if a.by.strip().lower() in ("agent", "assistant", "claude", "my call"):
        die("an agent cannot approve a stop; record the owner's words")
    approval = {
        "artifact": a.artifact, "sha256": normalized_hash(path), "words": a.words.strip(),
        "by": a.by, "channel": a.channel, "date": now(),
    }
    if state.get("entry_path"):
        try:
            approval.update(flow_approval(a, state))
        except (OSError, ValueError) as exc:
            die(str(exc))
    elif a.slice_grant or a.gate == "S18" or any(getattr(a, name) for name in TECHNICAL_FILES):
        die("Flow B approvals require a Flow B checkpoint")
    prev = state["gates"].get(a.gate)
    state["gates"][a.gate] = approval
    if prev:
        state["gates"][a.gate]["supersedes"] = prev["sha256"]
    if state.get("open_question"):
        state["open_question"] = None
    log(state, f"approve {a.gate} {a.artifact} by {a.by}")
    save(store, state, a.project)
    print(f"{a.gate} approved: sha256 {state['gates'][a.gate]['sha256']}")


def flow_approval(a, state):
    entry = state["entry_path"]
    technical = {name: getattr(a, name) for name in TECHNICAL_FILES}
    if a.slice_grant and (a.gate != "S0" or entry != "greenfield"):
        raise ValueError("--slice-grant is for greenfield S0")
    if any(technical.values()) and a.gate != "S18":
        raise ValueError("technical artifact flags are for S18; S1 approves the Gate A manifest")
    if a.gate == "S0" and entry == "greenfield":
        if not a.slice_grant:
            raise ValueError("greenfield S0 needs an explicit --slice-grant")
        validate_grant(a.project, state, a.artifact, a.slice_grant)
        return {"slice_grant": file_ref(a.project, a.slice_grant)}
    if a.gate == "S18":
        if entry != "existing":
            raise ValueError("S18 is only for the existing-code entry path")
        if not all(technical.values()):
            raise ValueError("S18 requires the sketch, technical video, captions and transcript")
        require_gates(a.project, state, "S0")
        brief = state["gates"]["S0"]
        validate_grant(a.project, state, brief["artifact"], a.artifact)
        return {
            "brief_sha256": brief["sha256"],
            "slice_grant": file_ref(a.project, a.artifact),
            "technical": {name: file_ref(a.project, path) for name, path in technical.items()},
        }
    if a.gate == "S1":
        require_gates(a.project, state, slice_gate(state))
        manifest = validate_gate_a(a.project, state, a.artifact)
        return {key: manifest[key] for key in ("scenario", "branch", "slice_revision")}
    if a.gate == "S2":
        require_gates(a.project, state, "S1")
        return {"gate_a_sha256": state["gates"]["S1"]["sha256"]}
    if a.gate == "S16":
        parent = delivery_gate(state)
        require_gates(a.project, state, parent)
        return {"delivery_sha256": state["gates"][parent]["sha256"]}
    if a.gate == "S8":
        require_gates(a.project, state, "S16")
        return {"acceptance_sha256": state["gates"]["S16"]["sha256"]}
    return {}


def gate_issue(project, state, gid):
    g = state["gates"].get(gid)
    if not g:
        return "approval missing"
    path = resolve_artifact(project, g["artifact"])
    if not path.is_file():
        return "artifact missing"
    try:
        if normalized_hash(path) != g["sha256"]:
            return "artifact changed"
        if not state.get("entry_path"):
            return None
        delivery = delivery_gate(state)
        parent = {"S18": "S0", "S1": slice_gate(state), "S2": "S1", "S16": delivery, "S8": "S16"}.get(gid)
        if parent and (issue := gate_issue(project, state, parent)):
            return f"{parent}: {issue}"
        if gid == slice_gate(state):
            required_files(project, g, ("slice_grant",))
            brief = state["gates"]["S0"]
            validate_grant(project, state, brief["artifact"], g["slice_grant"]["path"])
            if gid == "S18":
                if g.get("brief_sha256") != brief["sha256"]:
                    return "Gate 0 brief changed"
                required_files(project, g.get("technical", {}), TECHNICAL_FILES)
        if gid == "S1":
            validate_gate_a(project, state, g["artifact"])
        if gid == "S2" and g.get("gate_a_sha256") != state["gates"]["S1"]["sha256"]:
            return "Gate A manifest changed"
        if gid == "S16" and g.get("delivery_sha256") != state["gates"][delivery]["sha256"]:
            return f"{delivery} approval changed"
        if gid == "S8" and g.get("acceptance_sha256") != state["gates"]["S16"]["sha256"]:
            return "S16 acceptance changed"
    except (OSError, ValueError) as exc:
        return str(exc)
    return None


def verify_gates(project, state):
    return {gid: issue for gid in state["gates"] if (issue := gate_issue(project, state, gid))}


def require_gates(project, state, *gates):
    for gid in gates:
        if issue := gate_issue(project, state, gid):
            die(f"{gid}: {issue}")


def delivery_gate(state):
    return "S2" if state["size"] == "project" else "S1"


def phase_issue(project, state, phase):
    if phase in BUSINESS_PHASES:
        return None
    if phase == "slice-go" and state["entry_path"] != "existing":
        return "greenfield authorizes the slice at Gate 0"
    if phase in DESIGN_PHASES:
        gate = "S0"
    elif phase in {"slice", "slice-proof", "gate-a"}:
        gate = slice_gate(state)
    elif phase in {"planning", "gate-b"}:
        gate = "S1"
    elif phase in DELIVERY_PHASES:
        gate = delivery_gate(state)
    elif phase == "s8-merge":
        gate = "S16"
    elif phase == "closed":
        gate = "S8"
    else:
        return f"unknown Flow B phase: {phase}"
    if issue := gate_issue(project, state, gate):
        return f"{gate}: {issue}"
    if phase in {"slice", "slice-proof"}:
        branch = review_context(project, state)["branch"]
        if git(project, "symbolic-ref", "--quiet", "--short", "HEAD") != branch:
            return f"check out the authorized slice branch {branch}"
    return None


def cmd_gate_a_manifest(a):
    _, state = load(a.project)
    if not state.get("entry_path"):
        die("Gate A manifests require a Flow B checkpoint")
    require_gates(a.project, state, slice_gate(state))
    try:
        manifest = review_context(a.project, state)
        validate_slice_revision(a.project, state, manifest["branch"], a.slice_revision)
        manifest["slice_revision"] = a.slice_revision
        manifest.update({name: file_ref(a.project, getattr(a, name)) for name in GATE_A_FILES})
        output = resolve_artifact(a.project, a.output)
        with output.open("x") as f:
            f.write(json.dumps(manifest, indent=2) + "\n")
    except (OSError, ValueError) as exc:
        die(str(exc))
    print(f"Gate A manifest: {output}")


def cmd_verify(a):
    _, state = load(a.project)
    stale = verify_gates(a.project, state)
    for gid in state["gates"]:
        print(f"{gid}: {'STALE (' + stale[gid] + ')' if gid in stale else 'ok'} {state['gates'][gid]['artifact']}")
    sys.exit(3 if stale else 0)


def cmd_inflight(a):
    store, state = load(a.project)
    if a.action == "begin":
        if a.step == "slice":
            if not state.get("entry_path"):
                die("legacy checkpoints cannot authorize an early slice")
            if issue := phase_issue(a.project, state, "slice"):
                die(issue)
        state["inflight"][a.step] = {"started": now(), "detail": a.detail or ""}
        log(state, f"in-flight begin {a.step}")
    else:
        if a.step not in state["inflight"]:
            die(f"no in-flight step {a.step}")
        del state["inflight"][a.step]
        log(state, f"in-flight end {a.step} outcome={a.outcome}")
    save(store, state, a.project)


def cmd_unit(a):
    store, state = load(a.project)
    state["units"][a.id] = {"status": a.status, "commit": a.commit}
    state["inflight"].pop(a.id, None)
    log(state, f"unit {a.id} {a.status} {a.commit or ''}".strip())
    save(store, state, a.project)


def cmd_made(a):
    store, state = load(a.project)
    path = resolve_artifact(a.project, a.path)
    digest = normalized_hash(path)[:12] if path.exists() else "missing"
    state["made"][a.label] = f"{a.path} - sha256 {digest}"
    save(store, state, a.project)


def cmd_park(a):
    store, state = load(a.project)
    state["parked"] = {"at": now(), "by": a.by, "reason": a.reason}
    if a.next:
        state["next"] = a.next
    log(state, f"parked by {a.by}: {a.reason}")
    save(store, state, a.project)
    print(f"parked; commit {CHECKPOINT_REL} locally (never push)")


def cmd_resume(a):
    store, state = load(a.project)
    if stale := verify_gates(a.project, state):
        die("stale approvals; run check and resolve " + ", ".join(stale), 3)
    if state.get("entry_path") and (issue := phase_issue(a.project, state, state["phase"].split(":")[0])):
        die(issue)
    was = state.pop("parked", None)
    log(state, "resumed" + (f" (parked {was['at']})" if was else " (after interruption)"))
    save(store, state, a.project)


def cmd_decide(a):
    project = Path(a.project)
    p = project / DECISIONS_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    text = p.read_text() if p.exists() else "# Business decision log\n\nAppend-only. A change adds a new entry that supersedes the old one.\n"
    n = len(re.findall(r"^## BD-\d+", text, re.MULTILINE)) + 1
    entry = (ASSETS / "decision-entry.md").read_text()
    words = f" - \"{a.words}\"" if a.words else ""
    for k, v in {
        "ID": f"BD-{n:03d}", "DATE": dt.date.today().isoformat(), "TITLE": a.title, "DECISION": a.decision,
        "OPTIONS": a.options or "(n/a)", "BY": f"{a.by}{words}", "WHERE": a.where or "(n/a)",
        "WHY": a.why or "(n/a)", "AFFECTS": a.affects or "(n/a)", "STATUS": a.status,
    }.items():
        entry = entry.replace("{{" + k + "}}", v)
    p.write_text(text.rstrip("\n") + "\n\n" + entry.strip("\n") + "\n")
    print(f"BD-{n:03d}")


def cmd_route(a):
    store, _ = load(a.project)
    row = [now(), a.phase, a.unit, a.tier, a.rule, a.runtime, a.mechanism, a.model, a.effort,
           a.catalog, str(a.attempt), a.outcome, a.reviewer or "-", a.escalated_from or "-"]
    with open(store / "routing.tsv", "a") as f:
        f.write("\t".join(x.replace("\t", " ") for x in row) + "\n")


def cmd_hash(a):
    print(normalized_hash(resolve_artifact(a.project, a.artifact)))


def pending_routes(store):
    rows = (store / "routing.tsv").read_text().splitlines()[1:] if (store / "routing.tsv").exists() else []
    return [r.split("\t")[2] for r in rows if len(r.split("\t")) > 11 and r.split("\t")[11] == "pending"]


def cmd_check(a):
    project = Path(a.project).resolve()
    store, state = load(project)
    code = 0
    print(f"Run: {state['title']} ({state['slug']})  store: {store}")
    print(f"Phase: {state['phase']}  size: {state['size']}  ui: {state['ui']}  entry: {state.get('entry_path', 'legacy')}")
    if state.get("parked"):
        p = state["parked"]
        print(f"Parked: {p['at']} by {p['by']}: {p['reason']}")
    stale = verify_gates(project, state)
    for gid, g in state["gates"].items():
        status = f"STALE ({stale[gid]}) - check the affected delta" if gid in stale else "ok"
        print(f"Gate {gid}: {status} [{g['artifact']}]")
    if stale:
        code = 3
    elif state.get("entry_path") and (issue := phase_issue(project, state, state["phase"].split(":")[0])):
        print(f"Phase blocked: {issue}")
        code = 2
    if state["inflight"]:
        for k, v in state["inflight"].items():
            print(f"INTERRUPTED: {k} started {v['started']} ({v.get('detail', '')}) - save partial work on a side branch, redo")
        code = code or 4
    dirty = git(project, "status", "--porcelain")
    if dirty:
        print("Git: uncommitted changes present:\n  " + dirty.replace("\n", "\n  "))
    cur = preflight_versions(project)
    for k, v in cur.items():
        old = state.get("versions", {}).get(k)
        if old and old != v:
            print(f"Moved while parked: {k} {old} -> {v}")
    for unit in pending_routes(store):
        print(f"Routing row still pending: {unit} - close it (pass, gate-miss, dropout) before close")
    print(f"Open question: {state.get('open_question') or '(none)'}")
    print(f"Next: {state.get('next') or '(see phase map)'}")
    sys.exit(code)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def p(name, fn, **kw):
        s = sub.add_parser(name, **kw)
        s.add_argument("--project", required=True)
        s.set_defaults(fn=fn)
        return s

    s = p("init", cmd_init)
    s.add_argument("--slug", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--size", choices=["small", "project"], required=True)
    s.add_argument("--ui", choices=["yes", "no"], required=True)
    s.add_argument("--entry-path", choices=["greenfield", "existing"], required=True)
    s.add_argument("--store-root")
    s = p("phase", cmd_phase)
    s.add_argument("state")
    s.add_argument("--next")
    s.add_argument("--question", help="the open stop question; empty string clears it")
    s = p("approve", cmd_approve)
    s.add_argument("--gate", required=True, help="S0, S1, S2, S18 for the existing-code slice go, or another owner stop")
    s.add_argument("--artifact", required=True)
    s.add_argument("--words", required=True)
    s.add_argument("--by", required=True)
    s.add_argument("--channel", default="chat", choices=["chat", "lavish", "relay"])
    s.add_argument("--slice-grant", help="JSON slice grant approved together with greenfield S0")
    for name in TECHNICAL_FILES:
        s.add_argument("--" + name.replace("_", "-"))
    s = p("gate-a-manifest", cmd_gate_a_manifest, help="snapshot the sketch, slice proof and media for review")
    s.add_argument("--output", required=True, help="path to a new manifest JSON file")
    s.add_argument("--slice-revision", required=True)
    for name in GATE_A_FILES:
        s.add_argument("--" + name.replace("_", "-"), required=True)
    p("verify", cmd_verify)
    s = p("inflight", cmd_inflight)
    s.add_argument("action", choices=["begin", "end"])
    s.add_argument("--step", required=True)
    s.add_argument("--detail")
    s.add_argument("--outcome", default="done")
    s = p("unit", cmd_unit)
    s.add_argument("--id", required=True)
    s.add_argument("--status", required=True, choices=["planned", "done", "failed", "redo"])
    s.add_argument("--commit")
    s = p("made", cmd_made)
    s.add_argument("--label", required=True)
    s.add_argument("--path", required=True)
    s = p("park", cmd_park)
    s.add_argument("--by", required=True)
    s.add_argument("--reason", required=True)
    s.add_argument("--next")
    p("resume", cmd_resume)
    s = p("decide", cmd_decide)
    for f in ("title", "decision", "by"):
        s.add_argument("--" + f, required=True)
    for f in ("options", "words", "where", "why", "affects"):
        s.add_argument("--" + f)
    s.add_argument("--status", default="active")
    s = p("route", cmd_route)
    for f in ("phase", "unit", "tier", "rule", "runtime", "mechanism", "model", "effort", "outcome"):
        s.add_argument("--" + f, required=True)
    s.add_argument("--catalog", default="live")
    s.add_argument("--attempt", type=int, default=1)
    s.add_argument("--reviewer")
    s.add_argument("--escalated-from")
    s = p("hash", cmd_hash)
    s.add_argument("--artifact", required=True)
    p("check", cmd_check)
    s = p("plan-check", cmd_plan_check, help="validate a multi-phase plan before Gate B")
    s.add_argument("--plan", required=True)
    s.add_argument("--brief", required=True, help="the approved Gate 0 business brief")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
