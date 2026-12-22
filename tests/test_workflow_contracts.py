"""Contracts shipped to real skill consumers, plus the upstream update guard."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_upstream


class WorkflowContracts(unittest.TestCase):
    def test_installed_contracts_for_both_hosts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for host, layout in (("codex", ".agents"), ("claude-code", ".claude")):
                with self.subTest(host=host):
                    project = Path(tmp) / (host + " checkout")
                    project.mkdir()
                    env = {**os.environ, "HOME": tmp}
                    subprocess.run([sys.executable, str(ROOT / "tools/pstack.py"), "install",
                                    "--target", str(project), "--agents", host], env=env,
                                   stdout=subprocess.PIPE, check=True)
                    skills = project / layout / "skills"
                    bundle = project / ".pstack-dual/bundle"
                    guide = bundle / "docs/guide"
                    cfg = {"version": 1, host: {"panels": {
                        "architect runners": [{"effort": "low"}, {"effort": "high"}],
                        "arena runners": [{"effort": "medium"}]}}}
                    (project / ".pstack-dual/models.json").write_text(json.dumps(cfg))
                    cli = skills / "pstack-harness/scripts/pstack.py"
                    for role, expected in (("architect runners", ["low", "high"]),
                                           ("arena runners", ["medium"])):
                        arms = json.loads(subprocess.check_output(
                            [sys.executable, str(cli), "resolve", "--project", str(project),
                             "--host", host, "--role", role], env=env))
                        self.assertEqual([(a["model"], a["effort"]) for a in arms],
                                         [(None, e) for e in expected])
                    self.assertIn("Pass the `architect runners` panel", (skills / "architect/SKILL.md").read_text())
                    harness = (skills / "pstack-harness/SKILL.md").read_text()
                    for label in ("inheritance requested", "run-specific", "identity unverified",
                                  "host-enforced override"):
                        self.assertIn(label, harness)
                    for installed_skill in skills.glob("*/SKILL.md"):
                        normalized = " ".join(installed_skill.read_text().casefold().split())
                        for unverified in ("label the panel independent same-model",
                                           "labeled independent same-model",
                                           "every delegate inherits the current chat's model",
                                           "this is independent same-model judgment"):
                            self.assertNotIn(unverified, normalized, installed_skill)
                    arena = (skills / "arena/SKILL.md").read_text()
                    self.assertIn("When Architect calls Arena, resolve `architect runners`", arena)
                    self.assertIn("Do not silently expand the panel", arena)
                    shipping = (skills / "poteto-mode/playbooks/shipping.md").read_text()
                    for predicate in ("each exact head and landing base", "did not author",
                                      "BLOCKED and do not merge", "cannot substitute",
                                      "fresh independent verdict", "queued is not merged"):
                        self.assertIn(predicate, shipping)
                    for rel, required, forbidden in [
                        ("automate-me/SKILL.md", "interview the user instead", "Locate the active workspace's transcripts"),
                        ("poteto-mode/playbooks/pause-safely.md", "Do not discard edits", "Commit uncommitted edits"),
                    ]:
                        content = (skills / rel).read_text()
                        self.assertIn(required, content)
                        self.assertNotIn(forbidden, content)
                    for file, required, forbidden in [
                        ("03-understand.md", "never reads private host session stores", "treats the prior trail as authoritative"),
                        ("06-verify-and-ship.md", "Preserve the requested draft or ready status", "opens the PR ready"),
                        ("07-overnight.md", "Nobody searches private host session stores", "read the trail and the transcript"),
                        ("09-make-it-yours.md", "it interviews you", "mines your recent transcripts"),
                    ]:
                        content = (guide / file).read_text()
                        self.assertIn(required, content)
                        self.assertNotIn(forbidden, content)
                    verification = (bundle / "docs/VERIFICATION.md").read_text()
                    self.assertNotIn("check-plan.test.ts", verification)
                    recipe = json.loads((skills / "poteto-mode/scripts/package.json").read_text())["scripts"]["test"]
                    self.assertIn("bun run test", verification)
                    self.assertTrue((skills / "poteto-mode/scripts" / recipe.split()[-1]).is_dir())

    def test_update_rejects_trailing_contract_change_after_arena_selector(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "incoming"
            shutil.copytree(ROOT / "upstream", src)
            rel = "pstack/skills/arena/SKILL.md"
            f = src / rel
            before = f.read_text()
            lines = before.splitlines(keepends=True)
            index = next(i for i, s in enumerate(lines) if s.startswith("3. Pick the runners from "))
            lines[index] = lines[index].rstrip("\n") + " Recheck the base before grading.\n"
            f.write_text("".join(lines))
            lock = json.loads((ROOT / "upstream.lock.json").read_text())
            lock["files"][rel] = hashlib.sha256(f.read_bytes()).hexdigest()
            outcome = check_upstream.audit(ROOT, snapshot=src, lock=lock, check_generated=False)
            self.assertFalse(outcome["valid"])
            self.assertIn("review hash differs from current source: " + rel, outcome["errors"])
