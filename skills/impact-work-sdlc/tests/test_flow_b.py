import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
BRIEF = "- UAT-1.1 (AC-1.1) Given a fixture, when it is submitted, then confirmation appears.\n"
GRANT = {
    "scenario": "UAT-1.1",
    "branch": "sdlc/slice",
    "scope": "Submit one invented fixture.",
    "synthetic_fixtures": "Invented records from a local file.",
    "spend_cap": "No paid calls.",
}
TECHNICAL = {
    "sketch": "sketch.md",
    "technical-video": "technical.mp4",
    "technical-captions": "technical.srt",
    "technical-transcript": "technical.md",
}
SLICE = {
    "slice-clip": "slice.mp4",
    "slice-captions": "slice.srt",
    "slice-transcript": "slice.md",
    "scenario-evidence": "proof.md",
}


class FlowBTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.project = root / "project"
        self.project.mkdir()
        self.store = root / "store"
        self.state_file = self.store / "test" / "state.json"
        self.git("init", "-q", "-b", "main")
        self.commit("Base")
        self.base = self.git("rev-parse", "HEAD")
        self.write("brief.md", BRIEF)
        self.write("grant.json", json.dumps(GRANT))
        self.write("plan.md", "Plan remaining units and costs.\n")
        for filename in (TECHNICAL | SLICE).values():
            self.write(filename, f"Test artifact for {filename}\n")

    def write(self, path, text):
        (self.project / path).write_text(text)

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.project), *args], check=True, capture_output=True, text=True,
        ).stdout.strip()

    def commit(self, name):
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", name, "--allow-empty")

    def cli(self, action, *args, code=0, message=""):
        env = {**os.environ, "LC_ALL": "C",
               "SDLC_PREFLIGHT_HIDE": "pstack brainstorming grill-me impeccable walkthrough-video"}
        result = subprocess.run(
            [sys.executable, str(SKILL / "scripts" / "sdlc_state.py"), action, "--project",
             str(self.project), *args],
            capture_output=True, text=True, env=env,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.assertIn(message, output)
        return output

    def init(self, entry="greenfield", size="project"):
        self.cli("init", "--slug", "test", "--title", "Slice test", "--ui", "no",
                 "--size", size, "--entry-path", entry, "--store-root", str(self.store))

    def approve(self, gate, artifact, *args, **kwargs):
        return self.cli("approve", "--gate", gate, "--artifact", artifact,
                        "--by", "owner", "--words", "I approve the reviewed artifacts.", *args, **kwargs)

    def create_slice(self):
        self.git("switch", "-qc", GRANT["branch"])
        self.cli("phase", "slice")
        self.cli("inflight", "begin", "--step", "slice")
        self.write("fixture.txt", "Fictional record\n")
        self.git("add", "fixture.txt")
        self.commit("Fixture slice")
        self.cli("phase", "slice-proof")
        self.cli("inflight", "end", "--step", "slice")
        return self.git("rev-parse", "HEAD")

    def make_manifest(self, revision, filename="gate-a.json", **kwargs):
        self.cli("gate-a-manifest", "--slice-revision", revision, "--output", filename,
                 *self.flags(TECHNICAL | SLICE), **kwargs)

    @staticmethod
    def flags(files):
        return [value for key, path in files.items() for value in ("--" + key, path)]

    def approve_greenfield(self):
        self.approve("S0", "brief.md", "--slice-grant", "grant.json")

    def test_greenfield_grant_releases_slice_then_gate_a_and_gate_b(self):
        self.init()
        self.cli("phase", "grounding", code=2, message="S0: approval missing")
        self.approve("S0", "brief.md", code=2, message="explicit --slice-grant")
        self.write("grant.json", json.dumps(GRANT | {"scenario": "UAT-1.2"}))
        self.approve("S0", "brief.md", "--slice-grant", "grant.json", code=2, message="not declared")
        self.write("grant.json", json.dumps(GRANT))
        self.approve_greenfield()
        self.cli("phase", "technical-walkthrough")
        self.cli("phase", "slice", code=2, message="authorized slice branch")
        self.cli("inflight", "begin", "--step", "slice", code=2, message="authorized slice branch")
        revision = self.create_slice()
        self.cli("phase", "planning", code=2, message="S1: approval missing")
        self.approve("S1", "sketch.md", code=2)
        self.make_manifest(revision)
        self.approve("S1", "gate-a.json")
        self.cli("phase", "planning")
        self.cli("phase", "executing", code=2, message="S2: approval missing")
        self.approve("S2", "plan.md")
        self.cli("phase", "executing")
        self.cli("phase", "closed", code=2, message="S8: approval missing")
        self.approve("S8", "proof.md", code=2, message="S16: approval missing")
        self.approve("S16", "proof.md")
        self.approve("S8", "proof.md")
        self.cli("phase", "closed")
        self.commit("More approved work")
        self.cli("check", message="Gate S1: ok")
        checkpoint = (self.project / "docs/sdlc/checkpoint.md").read_text()
        self.assertIn("Entry path: greenfield", checkpoint)
        self.assertIn(f"Reviewed scenario UAT-1.1 at {revision} on sdlc/slice", checkpoint)

    def test_existing_code_stays_read_only_until_short_go(self):
        self.init(entry="existing", size="small")
        self.approve("S0", "brief.md", "--slice-grant", "grant.json", code=2, message="greenfield S0")
        self.approve("S0", "brief.md")
        self.cli("phase", "grounding")
        self.cli("phase", "slice-go")
        self.cli("phase", "slice", code=2, message="S18: approval missing")
        self.approve("S18", "grant.json", code=2, message="requires the sketch")
        self.approve("S18", "grant.json", *self.flags(TECHNICAL))
        revision = self.create_slice()
        # The proposal remains readable while Gate A reviews the verified walkthrough.
        self.write("verified.mp4", "Observed interface path\n")
        self.cli("gate-a-manifest", "--slice-revision", revision, "--output", "gate-a.json",
                 *self.flags(TECHNICAL | SLICE | {"technical-video": "verified.mp4"}))
        self.approve("S1", "gate-a.json")
        self.cli("phase", "executing")
        self.write("technical.srt", "Modified proposal captions\n")
        self.cli("check", code=3, message="Gate S18: STALE (technical_captions changed")
        self.approve("S18", "grant.json", *self.flags(TECHNICAL))
        self.cli("verify", code=3, message="S1: STALE (Gate A manifest has a stale or missing proposal_sha256")

    def test_greenfield_slice_can_be_the_first_commit(self):
        self.git("switch", "-q", "--orphan", "empty")
        self.init()
        self.approve_greenfield()
        revision = self.create_slice()
        self.make_manifest(revision)
        self.approve("S1", "gate-a.json")
        self.cli("check", message="Gate S1: ok")

    def test_resume_rehashes_linked_artifacts_and_detects_reapproval_delta(self):
        self.init()
        self.approve_greenfield()
        revision = self.create_slice()
        self.make_manifest(revision)
        self.approve("S1", "gate-a.json")
        self.approve("S2", "plan.md")
        self.cli("park", "--by", "owner", "--reason", "review")
        self.write("technical.mp4", "Different media bytes\n")
        self.cli("verify", code=3, message="S1: STALE (technical_video changed")
        self.cli("check", code=3, message="Gate S2: STALE")
        self.cli("resume", code=3, message="stale approvals")
        self.make_manifest(revision, "gate-a-v2.json")
        self.approve("S1", "gate-a-v2.json")
        self.cli("verify", code=3, message="S2: STALE (Gate A manifest changed)")
        self.approve("S2", "plan.md")
        self.cli("resume")
        (self.project / "slice.srt").unlink()
        self.cli("check", code=3, message="required artifact is missing or empty")

    def test_manifest_requires_grant_scenario_and_revision_on_authorized_branch(self):
        self.init()
        self.approve_greenfield()
        revision = self.create_slice()
        self.make_manifest("a" * 40, code=2, message="slice commit")
        self.make_manifest(self.base, code=2, message="after the starting commit")
        self.git("switch", "-qc", "unrelated", self.base)
        self.commit("Unrelated work")
        self.make_manifest(self.git("rev-parse", "HEAD"), code=2, message="not on approved branch")
        self.make_manifest(revision)
        manifest_path = self.project / "gate-a.json"
        manifest = json.loads(manifest_path.read_text())
        self.write("gate-a.json", json.dumps(manifest | {"scenario": "UAT-2.1"}))
        self.approve("S1", "gate-a.json", code=2, message="missing scenario")
        self.write("gate-a.json", json.dumps(manifest | {"brief_sha256": "bogus"}))
        self.approve("S1", "gate-a.json", code=2, message="missing brief_sha256")
        self.write("gate-a.json", json.dumps(manifest))
        self.approve("S1", "gate-a.json")
        self.git("branch", "-f", GRANT["branch"], self.base)
        self.cli("check", code=3, message="not on approved branch")

    def test_resume_detects_interrupted_slice_and_scope_edits(self):
        self.init()
        self.approve_greenfield()
        self.git("switch", "-qc", GRANT["branch"])
        self.cli("phase", "slice")
        self.cli("inflight", "begin", "--step", "slice")
        self.cli("check", code=4, message="INTERRUPTED: slice")
        self.git("switch", "-q", "main")
        self.cli("check", code=2, message="authorized slice branch")
        self.write("grant.json", json.dumps(GRANT | {"spend_cap": "Pay for external calls."}))
        self.cli("check", code=3, message="slice_grant changed")
        self.cli("inflight", "begin", "--step", "slice", code=2, message="slice_grant changed")

    def test_legacy_checkpoint_preserves_approvals_without_early_slice_go(self):
        self.init()
        state = json.loads(self.state_file.read_text())
        state.pop("entry_path")
        state.pop("start_branch")
        state.pop("start_revision")
        self.state_file.write_text(json.dumps(state))
        self.approve("S0", "brief.md")
        self.approve("S1", "sketch.md")
        self.cli("check", message="entry: legacy")
        self.cli("phase", "slice", code=2, message="legacy checkpoints")
        self.write("sketch.md", "Edited legacy sketch\n")
        self.cli("verify", code=3, message="S1: STALE (artifact changed)")


@unittest.skipUnless(shutil.which("bash"), "preflight requires Bash")
class PStackPreflightTest(unittest.TestCase):
    def test_active_plugin_wins_over_cached_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugins = root / "claude/plugins"
            install = plugins / "cache/pstack-claude/pstack"
            for version in ("0.9.92", "0.9.184", "0.10.0"):
                architect = install / version / "skills/architect"
                architect.mkdir(parents=True)
                (architect / "SKILL.md").write_text("# Architect\n")
            active = install / "0.9.184"
            (plugins / "installed_plugins.json").write_text(json.dumps({
                "plugins": {"pstack@pstack-claude": [{"installPath": str(active)}]},
            }))
            env = {**os.environ, "CLAUDE_CONFIG_DIR": str(root / "claude")}
            for flag in ("SDLC_PSTACK_SKILLS", "SDLC_PREFLIGHT_HIDE"):
                env.pop(flag, None)
            result = subprocess.run(
                ["bash", str(SKILL / "scripts/preflight.sh"), "--pstack-skills"],
                env=env, capture_output=True, text=True, check=True,
            )
            self.assertEqual(Path(result.stdout.strip()), (active / "skills").resolve())
