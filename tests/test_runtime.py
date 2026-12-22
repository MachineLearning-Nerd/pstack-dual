from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("pstack", ROOT / "tools/pstack.py")
assert spec and spec.loader
pstack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pstack)


class RuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="pstack tests ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def config(self, base: Path, data: dict) -> None:
        path = base / ".pstack-dual/models.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))

    def test_generated_bundle_indexes_and_explicit_exceptions_validate(self) -> None:
        self.assertEqual(pstack.validate_bundle()["references"], "valid")
        for target in ("principle-sequence-verifiable-units/SKILL.md",
                       "poteto-mode/playbooks/authoring-a-skill.md",
                       "poteto-mode/playbooks/multi-phase-plan.md",
                       "poteto-mode/playbooks/worktree-cleanup.md"):
            with self.subTest(target=target):
                self.assertTrue((ROOT / "skills" / target).is_file())

    def test_installed_guides_cannot_reinstate_named_models(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        base = self.root / ".pstack-dual/bundle"
        for relative, bad in (("docs/guide/01-setup.md", "Use Fable after two failures."),
                              ("docs/harness/claude-code.md", "Run Opus in the parent chat."),
                              ("skills/arena/SKILL.md", "Ask more than one model.")):
            path = base / relative
            original = path.read_text()
            try:
                path.write_text(original + "\n" + bad)
                with patch.object(pstack, "skills_root", return_value=base / "skills"):
                    with self.subTest(path=relative), self.assertRaisesRegex(ValueError, "portable guidance"):
                        pstack.validate_bundle()
            finally:
                path.write_text(original)

    def test_worker_briefs_and_manual_skills_in_both_host_layouts(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        bundle = self.root / ".pstack-dual/bundle/skills"
        worker = bundle / "poteto-mode/worker.md"
        self.assertTrue(worker.is_file())
        self.assertIn("bounded brief", worker.read_text())
        for host in pstack.HOSTS:
            for name, body in pstack.native_agents(self.root, host).items():
                with self.subTest(host=host, name=name):
                    prompt = tomllib.loads(body.decode())["developer_instructions"] if host == "codex" else body.decode()
                    self.assertIn(str(worker), prompt)
        for name in ("no-prose", "reframe"):
            for directory in (".agents", ".claude"):
                skill = self.root / directory / "skills" / name
                self.assertIn("disable-model-invocation: true", (skill / "SKILL.md").read_text())
                self.assertIn("allow_implicit_invocation: false", (skill / "agents/openai.yaml").read_text())

    def test_no_prose_guide_matches_read_only_skill_contract(self) -> None:
        self.assertIn("An audit is read-only.", (ROOT / "skills/no-prose/SKILL.md").read_text())
        guide = (ROOT / "docs/guide/09-make-it-yours.md").read_text()
        section = guide.split("## Prune agent-facing prose", 1)[1].split("## Author a focused skill", 1)[0]
        self.assertIn("starts with a read-only audit", section)
        self.assertIn("does not edit files or run a live evaluation unless those actions are separately authorized", section)
        self.assertIn("proposes removals with evidence, not automatic deletions", section)

    def test_selector_lint_accepts_mentions_but_rejects_literal_dispatch(self) -> None:
        path = Path("example.md")
        for mention in ["This poem is a sonnet, the memo a fable.", "An archived run used GPT-5.",
                        "Do not switch to Opus.", "The model: study the graph first.",
                        'model: inherit', 'Read the receipt `model: null`.']:
            pstack.check_portable_guidance(path, mention)
        for instruction in ['model: vendor/new@1', 'model = "other"', '{"model":"other:4"}',
                            '`--model lab/new+rev`', 'Pick haiku for reviews.', 'Use model `vendor/name@123` for the judge.']:
            with self.subTest(instruction=instruction), self.assertRaisesRegex(ValueError, "portable guidance"):
                pstack.check_portable_guidance(path, instruction)

    def test_doctor_cli_checks_actual_target_and_selected_hosts(self) -> None:
        import os
        project = self.root / "installed project"
        project.mkdir()
        # An invalid, unrelated global config must not affect project-local diagnostics.
        home = self.root / "temporary home"
        self.config(home, {"version": 99})
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT / "tools/pstack.py"), *args],
                                  text=True, capture_output=True, env=env)
        def doctor():
            return run("doctor", "--project", str(project))
        self.assertNotEqual(doctor().returncode, 0)
        installed = run("install", "--agents", "codex", "--target", str(project))
        self.assertEqual(installed.returncode, 0, installed.stderr)
        env.update(LC_ALL="C", PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        valid = doctor()
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertEqual(set(json.loads(valid.stdout)["native_files"]), {"codex"})
        skill = project / ".agents/skills/arena/SKILL.md"
        original = skill.read_bytes()
        skill.write_bytes(original + b"\nmodel: lab/selected@rev")
        bad = doctor()
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("arena/SKILL.md", bad.stderr.replace("\\", "/"))
        skill.write_bytes(original)
        wrapper = project / ".codex/agents/poteto-agent.toml"
        original = wrapper.read_bytes()
        wrapper.write_bytes(original + b"\n# changed")
        self.assertNotEqual(doctor().returncode, 0)
        wrapper.write_bytes(original)
        # A new symlink in the installed bundle must not pull outside material into validation.
        foreign = self.root / "unrelated directory"
        foreign.mkdir()
        (foreign / "SKILL.md").write_text("not part of this project")
        link = project / ".pstack-dual/bundle/skills/not-enrolled"
        link.symlink_to(foreign, target_is_directory=True)
        self.assertNotEqual(doctor().returncode, 0)
        link.unlink()
        (project / ".agents/skills/arena").unlink()
        self.assertNotEqual(doctor().returncode, 0)

    def test_doctor_unicode_project_agent_toml(self) -> None:
        project = self.root / "project 🔧"
        project.mkdir()
        for args in (["install", "--target", str(project), "--agents", "codex"],
                     ["doctor", "--project", str(project)]):
            result = subprocess.run([sys.executable, str(ROOT / "tools/pstack.py"), *args],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        expected = project / ".pstack-dual/bundle/skills/poteto-mode/worker.md"
        actual = tomllib.loads((project / ".codex/agents/poteto-agent.toml").read_text(encoding="utf-8"))
        self.assertIn(str(expected), actual["developer_instructions"])

    @unittest.skipUnless(os.name == "posix", "Unix mode bits are POSIX-only")
    def test_doctor_cli_detects_installed_launcher_losing_execute_permission(self) -> None:
        pstack.install(self.root, ["codex"])
        helper = self.root / ".agents/skills/statechart/scripts/statechart"
        original = helper.stat().st_mode
        doctor = [sys.executable, str(ROOT / "tools/pstack.py"), "doctor", "--project", str(self.root)]
        self.assertEqual(subprocess.run(doctor, capture_output=True).returncode, 0)
        helper.chmod(original & ~0o111)
        result = subprocess.run(doctor, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("installed helper not executable", result.stderr)
        helper.chmod(original)
        self.assertEqual(subprocess.run(doctor, capture_output=True).returncode, 0)

    def test_retired_reflect_roles_are_readable_but_not_active(self) -> None:
        roles = {key: {"effort": "low"} for key in ("reflect tooling", "reflect judgment",
                                                     "reflect divergent", "reflect synthesizer")}
        config = {"version": 1, "codex": {"roles": roles}}
        pstack.validate_config(config)
        self.assertEqual(pstack.retired_roles(config), sorted(roles))
        for role in roles:
            with self.assertRaisesRegex(ValueError, "retired role"):
                pstack.resolve("codex", self.root, role)

    def test_missing_indexed_principle_and_playbook_fail_validation(self) -> None:
        bundle = self.root / "skills"
        shutil.copytree(ROOT / "skills", bundle)
        for target in ("principle-laziness-protocol/SKILL.md",
                       "poteto-mode/playbooks/investigation.md"):
            path = bundle / target
            original = path.read_bytes()
            path.unlink()
            with self.subTest(target=target), patch.object(pstack, "skills_root", return_value=bundle):
                with self.assertRaisesRegex(ValueError, "broken indexed reference"):
                    pstack.validate_bundle()
            path.write_bytes(original)

    def test_unadapted_models_and_missing_plain_text_references_fail_validation(self) -> None:
        bundle = self.root / "skills"
        shutil.copytree(ROOT / "skills", bundle, ignore=shutil.ignore_patterns("node_modules"))
        path = bundle / "arena/SKILL.md"
        original = path.read_text()
        for addition, message in [("Use gemini-4-carbon-high.", "unadapted"),
                                  ("Use claude-fable-5-2-high.", "unadapted"),
                                  ("Read references/missing-prompt.md first.", "broken plain-text reference")]:
            path.write_text(original + "\n" + addition + "\n")
            with self.subTest(addition=addition), patch.object(pstack, "skills_root", return_value=bundle):
                with self.assertRaisesRegex(ValueError, message):
                    pstack.validate_bundle()
        path.write_text(original)

    def test_generated_arena_judges_on_the_current_chat_model(self) -> None:
        text = (ROOT / "skills/arena/SKILL.md").read_text()
        self.assertIn("independent review with inheritance requested", text)
        self.assertIn("only with host evidence of both identities", text)
        self.assertNotIn("never from the parent's vendor", text)
        self.assertNotRegex(text, r"gemini-|claude-fable-")

    def test_retired_roles_stay_readable_but_do_not_resolve(self) -> None:
        config = {"version": 1, "codex": {"roles": {"how explorer": {"effort": "high"},
                                                    "feature": {"effort": "low"}}},
                  "claude-code": {"roles": {"why synthesizer": {"model": "opus"}}}}
        pstack.validate_config(config)
        self.assertEqual(pstack.retired_roles(config), ["how explorer", "why synthesizer"])
        self.config(self.root, config)
        self.assertEqual(pstack.resolve("codex", self.root, "feature", self.root / "user")[0]["effort"], "low")
        with self.assertRaisesRegex(ValueError, "retired role: how explorer"):
            pstack.resolve("codex", self.root, "how explorer", self.root / "user")

    def test_session_defaults_keep_two_panel_arms(self) -> None:
        arms = pstack.resolve("codex", self.root, "interrogate reviewers", self.root / "user")
        self.assertEqual([arm["arm"] for arm in arms], [1, 2])
        self.assertTrue(all(arm["model"] is None and arm["effort"] is None for arm in arms))

    def test_project_roles_override_user_without_crossing_hosts(self) -> None:
        user = self.root / "user"
        self.config(user, {"version": 1, "codex": {"roles": {"feature": {"model": "gpt-6-sol", "effort": "high"}}},
                           "claude-code": {"roles": {"feature": {"model": "sonnet"}}}})
        self.config(self.root, {"version": 1, "codex": {"roles": {"feature": {"model": "gpt-6.1-sol", "effort": "medium"}}}})
        self.assertEqual(pstack.resolve("codex", self.root, "feature", user), [
            {"host": "codex", "role": "feature", "arm": 1, "model": None,
             "effort": "medium", "source": "project:feature", "ignored_model": "gpt-6.1-sol"}])
        self.assertEqual(pstack.resolve("claude-code", self.root, "feature", user), [
            {"host": "claude-code", "role": "feature", "arm": 1, "model": None,
             "effort": None, "source": "user:feature", "ignored_model": "sonnet"}])

    def test_legacy_defaults_preserve_effort_and_panel_count(self) -> None:
        self.config(self.root, {"version": 1, "codex": {"default": {"model": "gpt-6-sol", "effort": "max"}}})
        for role, count in [("bug-fix", 1), ("architect runners", 2)]:
            with self.subTest(role=role):
                self.assertEqual(pstack.resolve("codex", self.root, role, self.root / "user"), [
                    {"host": "codex", "role": role, "arm": arm, "model": None,
                     "effort": "max", "source": "project:default", "ignored_model": "gpt-6-sol"}
                    for arm in range(1, count + 1)])

    def test_legacy_panel_preserves_distinct_arms_and_efforts(self) -> None:
        user = self.root / "user"
        self.config(user, {"version": 1, "claude-code": {"panels": {"interrogate reviewers": [
            {"model": "sonnet", "effort": "high"}, {"model": "opus", "effort": "max"},
            {"model": "inherit-parent", "effort": "low"}]}}})
        self.assertEqual(pstack.resolve("claude-code", self.root, "interrogate reviewers", user), [
            {"host": "claude-code", "role": "interrogate reviewers", "arm": 1, "model": None,
             "effort": "high", "source": "user:interrogate reviewers", "ignored_model": "sonnet"},
            {"host": "claude-code", "role": "interrogate reviewers", "arm": 2, "model": None,
             "effort": "max", "source": "user:interrogate reviewers", "ignored_model": "opus"},
            {"host": "claude-code", "role": "interrogate reviewers", "arm": 3, "model": None,
             "effort": "low", "source": "user:interrogate reviewers"}])

    def test_inheritance_aliases_and_missing_models_do_not_report_ignored_models(self) -> None:
        for entry in [{}, {"model": "auto"}, {"model": "inherit"}, {"model": "inherit-parent"}]:
            with self.subTest(entry=entry):
                self.config(self.root, {"version": 1, "codex": {"roles": {"feature": entry}}})
                self.assertEqual(pstack.resolve("codex", self.root, "feature", self.root / "user"), [
                    {"host": "codex", "role": "feature", "arm": 1, "model": None,
                     "effort": None, "source": "project:feature"}])

    def test_partial_entry_does_not_borrow_effort_from_user(self) -> None:
        user = self.root / "user"
        self.config(user, {"version": 1, "codex": {"roles": {"feature": {"model": "gpt-6-sol", "effort": "max"}}}})
        self.config(self.root, {"version": 1, "codex": {"roles": {"feature": {"model": "inherit-parent"}}}})
        arm = pstack.resolve("codex", self.root, "feature", user)[0]
        self.assertIsNone(arm["model"])
        self.assertIsNone(arm["effort"])

    def test_malformed_legacy_identifiers_and_bad_efforts_are_rejected(self) -> None:
        for host, entry in [("codex", {"model": []}), ("claude-code", {"model": "bad\nvalue"}),
                            ("claude-code", {"effort": "ultra"}), ("codex", {"effort": "typo"})]:
            with self.subTest(host=host, entry=entry), self.assertRaises(ValueError):
                pstack.validate_config({"version": 1, host: {"default": entry}})

    def test_legacy_model_identifiers_are_opaque_on_both_hosts(self) -> None:
        for host in pstack.HOSTS:
            for model in ("vendor/future:release", "other-family", "other.family[1]", "vendor@20251001"):
                with self.subTest(host=host, model=model):
                    self.config(self.root, {"version": 1, host: {"default": {"model": model}}})
                    arm, = pstack.resolve(host, self.root, "feature", self.root / "empty")
                    self.assertIsNone(arm["model"])
                    self.assertEqual(arm["ignored_model"], model)

    def test_empty_panel_unknown_role_and_unknown_fields_fail(self) -> None:
        for config in [{"version": 1, "codex": {"panels": {"arena runners": []}}},
                       {"version": 1, "codex": {"roles": {"typo": {}}}},
                       {"version": 1, "codex": {"default": {"effrot": "high"}}}]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                pstack.validate_config(config)

    def test_non_scalar_effort_and_boolean_version_fail_cleanly(self) -> None:
        for config in [{"version": True}, {"version": 1, "codex": {"default": {"effort": []}}}]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                pstack.validate_config(config)

    def test_native_codex_manifests_parse_with_read_only_reviewers(self) -> None:
        files = pstack.native_agents(self.root, "codex")
        for path, data in files.items():
            manifest = tomllib.loads(data.decode())
            self.assertIn(str(self.root), manifest["developer_instructions"])
            if "poteto-agent" not in path:
                self.assertEqual(manifest["sandbox_mode"], "read-only")
            self.assertNotIn("model", manifest)

    def test_native_claude_metadata_inherits_model_for_all_agents(self) -> None:
        files = pstack.native_agents(self.root, "claude-code")
        self.assertIn(".claude/agents/poteto-agent.md", files)
        self.assertIn(".claude/agents/pstack-reviewer.md", files)
        for path, data in files.items():
            header = data.decode().split("---", 2)[1]
            with self.subTest(agent=path):
                self.assertEqual(re.findall(r"^model\s*:\s*(.+)$", header, re.M), ["inherit"])
        reviewer = files[".claude/agents/pstack-reviewer.md"].decode().split("---", 2)[1]
        self.assertIn("permissionMode: plan", reviewer)

    def test_install_is_self_contained_and_idempotent(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        link = self.root / ".agents/skills/poteto-mode"
        self.assertTrue(link.is_symlink())
        self.assertTrue(link.resolve().is_relative_to(self.root))
        self.assertTrue((link / "playbooks/bug-fix.md").is_file())
        self.assertTrue((self.root / ".pstack-dual/bundle/README.md").is_file())
        before = (self.root / ".codex/agents/poteto-agent.toml").stat().st_mtime_ns
        pstack.install(self.root, ["codex"])
        self.assertEqual((self.root / ".codex/agents/poteto-agent.toml").stat().st_mtime_ns, before)
        self.assertTrue((self.root / ".claude/skills/poteto-mode").is_symlink())

    def test_install_preserves_reference_pack_without_activating_it(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        bundle = self.root / ".pstack-dual/bundle"
        for target in ("automations/benny/FOR_AGENTS.md", "automations/benny/README.md",
                       "automations/benny/skills/setup-benny/SKILL.md", "assets/logo.png",
                       "docs/PARITY.md"):
            with self.subTest(target=target):
                self.assertEqual((bundle / target).read_bytes(), (ROOT / target).read_bytes())
        for guide in (bundle / "docs/guide").rglob("*.md"):
            for target in re.findall(r"\]\(([^)\s]+)\)", guide.read_text()):
                if "://" in target or target.startswith(("#", "mailto:")):
                    continue
                with self.subTest(guide=guide.name, target=target):
                    self.assertTrue((guide.parent / target.split("#", 1)[0]).exists())
        self.assertFalse((self.root / ".agents/skills/setup-benny").exists())
        self.assertFalse((self.root / ".claude/skills/setup-benny").exists())
        self.assertFalse((self.root / ".cursor/settings.json").exists())

    def test_installed_validation_ignores_dependencies_but_checks_owned_references(self) -> None:
        pstack.install(self.root, ["codex"])
        bundle = self.root / ".pstack-dual/bundle/skills"
        dependency = bundle / "poteto-mode/scripts/node_modules/commander/Readme.md"
        dependency.parent.mkdir(parents=True)
        dependency.write_text("[third-party reference](missing.md)\n")
        with patch.object(pstack, "skills_root", return_value=bundle):
            self.assertEqual(pstack.validate_bundle()["references"], "valid")
            owned = bundle / "poteto-mode/references/broken.md"
            owned.write_text("[owned reference](missing.md)\n")
            with self.assertRaisesRegex(ValueError, "broken reference missing.md"):
                pstack.validate_bundle()

    def test_self_contained_reinstall_does_not_adopt_dependencies(self) -> None:
        pstack.install(self.root, ["codex"])
        bundle = self.root / ".pstack-dual/bundle/skills"
        dependency = bundle / "poteto-mode/scripts/node_modules/commander/Readme.md"
        dependency.parent.mkdir(parents=True)
        dependency.write_text("unmanaged dependency")
        destination = self.root / "other-project"
        destination.mkdir()
        with patch.object(pstack, "skills_root", return_value=bundle):
            pstack.install(self.root, ["codex"])
            pstack.install(destination, ["codex"])
        ledger = json.loads((self.root / pstack.LEDGER).read_text())
        self.assertNotIn(str(dependency.relative_to(self.root)), ledger["files"])
        self.assertFalse((destination / ".pstack-dual/bundle/skills/poteto-mode/scripts/node_modules").exists())
        self.assertEqual(dependency.read_text(), "unmanaged dependency")
        pstack.uninstall(self.root)
        self.assertEqual(dependency.read_text(), "unmanaged dependency")

    def test_install_preserves_all_upstream_skills_and_support_files(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        original = ROOT / "upstream/pstack/skills"
        installed = self.root / ".pstack-dual/bundle/skills"
        original_files = {path.relative_to(original) for path in original.rglob("*") if path.is_file()}
        installed_files = {path.relative_to(installed) for path in installed.rglob("*") if path.is_file()}
        self.assertEqual(original_files - installed_files, set())
        for relative in sorted(original_files):
            if relative.suffix != ".md":
                with self.subTest(file=str(relative)):
                    source = original / relative
                    ledger = json.loads((ROOT / "upstream-reviews.json").read_text())
                    review = ledger["reviews"].get("pstack/skills/" + relative.as_posix(), {})
                    if review.get("disposition") == "overridden":
                        self.assertIn("overrides/" + relative.as_posix(), review["evidence"])
                        source = ROOT / "overrides" / relative
                    self.assertEqual((installed / relative).read_bytes(), source.read_bytes())
        for name in sorted(path.parent.name for path in original.glob("*/SKILL.md")):
            for host in (".agents", ".claude"):
                link = self.root / host / "skills" / name
                with self.subTest(host=host, skill=name):
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(link.resolve(), installed / name)
                    self.assertTrue((link / "SKILL.md").is_file())
        self.assertFalse((self.root / ".codex/skills").exists())

    @unittest.skipUnless(any(shutil.which(name) for name in ("node", "bun", "deno")),
                         "Node, Bun, or Deno is required for the statechart CLI")
    def test_installed_statechart_rejects_bad_input_without_optional_tools(self) -> None:
        pstack.install(self.root, list(pstack.HOSTS))
        script = self.root / ".agents/skills/statechart/scripts/statechart"
        self.assertTrue(script.stat().st_mode & 0o111)
        # Each case fails before the launcher reaches TLC, Java, or the mise installer.
        for arguments, message in [([], "Give one SPEC.tla."),
                                   (["Spec.tla", "--nope"], "Usage: statechart SPEC.tla"),
                                   (["Missing.tla"], "Cannot find the TLC config Missing.cfg")]:
            with self.subTest(arguments=arguments):
                run = subprocess.run([str(script), *arguments], cwd=self.root,
                                     capture_output=True, text=True, timeout=30)
                if run.returncode == 127:
                    self.skipTest(run.stderr.strip())
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn(message, run.stderr)
                self.assertEqual(run.stdout, "")
        self.assertEqual(sorted(path.name for path in self.root.iterdir() if path.suffix == ".tla"
                                or path.name.endswith("-chart")), [])

    def test_installed_helpers_run_and_reinstall_restores_executability(self) -> None:
        unrelated = self.root / "own-script.sh"
        unrelated.write_text("#!/bin/sh\nexit 0\n")
        unrelated.chmod(0o640)
        pstack.install(self.root, ["codex"])
        relative = Path("poteto-mode/scripts/worktree-audit.sh")
        helper = self.root / ".agents/skills" / relative
        original = ROOT / "upstream/pstack/skills" / relative
        self.assertEqual(helper.read_bytes(), original.read_bytes())
        run = subprocess.run([str(helper), "--help"], cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Usage: worktree-audit.sh", run.stdout)
        self.assertEqual(run.stderr, "")
        helper.chmod(0o644)
        pstack.install(self.root, ["codex"])
        self.assertEqual(helper.stat().st_mode & 0o111, original.stat().st_mode & 0o111)
        before = (helper.stat().st_mtime_ns, helper.stat().st_mode)
        pstack.install(self.root, ["codex"])
        self.assertEqual((helper.stat().st_mtime_ns, helper.stat().st_mode), before)
        self.assertEqual(unrelated.stat().st_mode & 0o777, 0o640)

    def test_conflicts_fail_before_any_write(self) -> None:
        path = self.root / ".claude/skills/how/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("existing user skill")
        with self.assertRaisesRegex(ValueError, "conflicts"):
            pstack.install(self.root, list(pstack.HOSTS))
        self.assertEqual(path.read_text(), "existing user skill")
        self.assertFalse((self.root / ".pstack-dual").exists())

    def test_modified_payload_prevents_update_and_uninstall(self) -> None:
        pstack.install(self.root, ["codex"])
        path = self.root / ".agents/skills/how/SKILL.md"
        path.write_text("user modification")
        with self.assertRaisesRegex(ValueError, "conflicts"):
            pstack.install(self.root, ["codex"])
        with self.assertRaisesRegex(ValueError, "nothing removed"):
            pstack.uninstall(self.root)
        self.assertEqual(path.read_text(), "user modification")

    def test_uninstall_preserves_config_and_unrelated_files(self) -> None:
        self.config(self.root, {"version": 1})
        extra = self.root / ".claude/agents/user-agent.md"
        extra.parent.mkdir(parents=True)
        extra.write_text("mine")
        pstack.install(self.root, list(pstack.HOSTS))
        pstack.uninstall(self.root)
        self.assertEqual(extra.read_text(), "mine")
        self.assertTrue((self.root / ".pstack-dual/models.json").is_file())
        self.assertFalse((self.root / ".agents/skills/how").exists())

    def test_parent_symlink_escape_and_ledger_symlink_are_rejected(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        project = self.root / "project"
        project.mkdir()
        (project / ".codex").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "escapes"):
            pstack.install(project, ["codex"])
        self.assertEqual(list(outside.iterdir()), [])
        (project / ".codex").unlink()
        (project / ".pstack-dual").mkdir()
        ledger = outside / "ledger.json"
        ledger.write_text('{"version":1,"hosts":[],"files":{}}')
        (project / ".pstack-dual/install.json").symlink_to(ledger)
        with self.assertRaisesRegex(ValueError, "symlink"):
            pstack.install(project, ["codex"])

    def test_interrupted_install_can_resume(self) -> None:
        real_symlink = Path.symlink_to
        calls = 0

        def fail_once(path: Path, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated interrupted installation")
            return real_symlink(path, *args, **kwargs)

        with patch.object(Path, "symlink_to", fail_once), self.assertRaises(OSError):
            pstack.install(self.root, ["codex"])
        pstack.install(self.root, ["codex"])
        self.assertTrue((self.root / ".agents/skills/poteto-mode/SKILL.md").is_file())
        self.assertNotIn("previous_files", pstack.load_json(self.root / pstack.LEDGER))

    def test_dry_run_does_not_write(self) -> None:
        result = pstack.install(self.root, list(pstack.HOSTS), dry_run=True)
        self.assertTrue(result["dry_run"])
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
