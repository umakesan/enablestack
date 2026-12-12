import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sdlc_state.py"
PLAN = """# Plan

Land PR 1 first.

## PR 1 - Add signup

- [ ] Unit. Run the signup tests.
- [ ] Live. Drive signup for UAT-1.1 and pass when the confirmation appears.
- [ ] Perf. Measure signup latency on trunk first and fail above 200 ms.
"""


class PlanCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.plan = self.project / "plan.md"
        self.plan.write_text(PLAN)
        (self.project / "brief.md").write_text(
            "## Acceptance scenarios (UAT plan)\n"
            "- UAT-1.1 (AC-1.1) Given a new volunteer, when they sign up, then they see confirmation.\n"
        )
        scripts = self.project / "scripts"
        scripts.mkdir()
        self.cli = scripts / SCRIPT.name
        shutil.copyfile(SCRIPT, self.cli)
        pstack = self.project / "pstack" / "poteto-mode"
        self.legacy = pstack / "scripts" / "check-plan.mjs"
        self.legacy.parent.mkdir(parents=True)
        (pstack / "SKILL.md").touch()
        preflight = scripts / "preflight.sh"
        preflight.write_text(
            '#!/bin/sh\n[ "$1" = --pstack-skill ] || exit 2\n'
            'printf "%s\\n" "${0%/*}/../pstack/poteto-mode/SKILL.md"\n'
        )
        preflight.chmod(0o755)

    def check_plan(self):
        return subprocess.run(
            [sys.executable, str(self.cli), "plan-check", "--project", str(self.project),
             "--plan", "plan.md", "--brief", "brief.md"],
            capture_output=True, text=True,
        )

    @unittest.skipUnless(shutil.which("node"), "legacy PStack checker requires Node.js")
    def test_uses_legacy_checker_and_preserves_its_status(self):
        self.plan.write_text("A legacy-format plan\n")
        for code in (0, 1):
            with self.subTest(code=code):
                self.legacy.write_text(
                    'import { readFileSync } from "node:fs";\n'
                    'if (readFileSync(process.argv[2], "utf8") !== "A legacy-format plan\\n") process.exit(2);\n'
                    f'console.log("legacy checker ran"); process.exit({code});\n'
                )
                result = self.check_plan()
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertIn("legacy checker ran", result.stdout)

    def test_validates_plan_without_legacy_checker(self):
        result = self.check_plan()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 approved scenario", result.stdout)

    def test_rejects_missing_coverage_and_proof_per_pr(self):
        self.plan.write_text(
            PLAN.replace("UAT-1.1", "UAT-1.10")
            + "\n## PR 2 - Add a reminder\n\n"
            + "- [ ] Unit. Run the reminder tests for UAT-1.1.\n"
            + "\n```md\n- [ ] Perf. A fenced example.\n```\n"
        )
        result = self.check_plan()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("uncovered scenarios: UAT-1.1", result.stderr)
        self.assertIn("PR 2 - Add a reminder: missing live, perf proof", result.stderr)
