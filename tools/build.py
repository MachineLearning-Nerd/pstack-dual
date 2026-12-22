#!/usr/bin/env python3
"""Reproduce the adapted bundle from the pinned snapshot and explicit overrides."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile

import check_upstream

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ("skills", "docs/guide", "docs/harness", "assets", "automations", "adapters", "THIRD_PARTY_NOTICES.md")
ADAPTER = """\n## Host compatibility\n\nRead [pstack-harness](../pstack-harness/SKILL.md) before using this workflow.\nIts native-tool, role-config, scope, and permission contract takes precedence over\nbackend-specific examples below. Request inheritance by omitting native model overrides. Separate review contexts\ndo not establish backend identity; follow the harness for evidence and reporting.\nRead only the references needed for this task.\n\n"""


def adapt(text: str) -> str:
    substitutions = {
        "omit the model field so the subagent inherits the parent chat model": "omit the model field to request session-model inheritance",
        "~/.cursor/rules/pstack-models.mdc": ".pstack-dual/models.json (resolve through pstack-harness)",
        "pstack-models.mdc": "pstack role configuration (resolve through pstack-harness)",
        "~/.cursor/projects/<slug>/agent-transcripts/<uuid>/<uuid>.jsonl": "the current host's workspace-scoped session record (see pstack-harness)",
        "~/.cursor/projects/*/": "other workspaces' session stores",
        "~/.cursor/skills": "~/.agents/skills", ".cursor/skills": ".agents/skills",
        "~/.cursor/plugins/": "the installed pstack bundle/",
        ".cursor/automations/": ".agents/automations/",
        "Cursor's built-in `create-skill`": "the bundled `create-skill`",
        "Cursor's built-in for authoring SKILL.md files": "bundled portable authoring guidance",
        "Cursor's `/loop` command": "an available host loop (or explicit manual re-invocation)",
        "Cursor cloud agent": "isolated local worker", "Cursor cloud agents": "isolated local workers",
        "cursor-team-kit plugin": "bundled cursor-team-kit skills",
        "`readonly` strips MCP": "read-only access depends on the actual host",
        "readonly strips MCP": "read-only access depends on the actual host",
        "Readonly strips MCPs.": "Read-only access depends on the actual host.",
        "git show origin/main:pstack/skills/": "git show origin/main:skills/",
        "../../agents/comment-sicko.md": "../../skills/pstack-harness/references/comment-sicko.md",
        "A second opinion is the same prompt against a different model. Agreement is high-signal.":
        "A second opinion is the same prompt given to a fresh agent requesting model inheritance. Agreement is independent evidence, not proof of identity or diversity.",
        "**interrogate** skill (multi-model adversarial)": "**interrogate** skill (independent adversarial)",
        "A read-only judge from a different model vendor scores every candidate against a rubric. When no model from another vendor can run, the coordinator skips the judge and picks the base itself.":
        "A fresh read-only judge requests model inheritance and scores every candidate against a rubric. When no judge can run, the coordinator skips it and picks the base itself.",
        "for diverse-model review. Respect what the skill prescribes": "for independent review with inheritance requested. Respect what the skill prescribes",
        "Ask more than one model the same question and merge the answers. Different models catch different real bugs.":
        "Request model inheritance for independent reviewers, give them the same question and merge only verified findings.",
        "subagents, models, specialized workflows, parallelism": "subagents, effort, specialized workflows, parallelism",
        "parallelism, model-to-task, specialized workflows": "parallelism, task-appropriate effort, specialized workflows",
        "using your configured perf-issue model (default `inherit-parent`)":
        "requesting inheritance with the resolved perf-issue effort",
        "using your configured refactoring model (default `inherit-parent`)":
        "requesting inheritance with the resolved refactoring effort",
        "Short works because the playbook holds the structure, and a Custom Mode keeps `/poteto-mode` in context on every turn. [Set up pstack](./01-setup.md#run-your-first-task) shows how to start one.":
        "Short works because the playbook holds the structure. [Set up pstack-dual](./01-setup.md#run-your-first-task) shows how to invoke the skill in your host; invoke it again for a new task or after a handoff.",
        "Install the plugin and pick your models.": "Install the adapters and choose effort and panel size.",
        "has other models try to break the result": "uses independent reviewers to try to break the result",
        "adversaries on the configured models": "independent reviewers requesting model inheritance",
        "a reviewer on a different model family": "a fresh reviewer requesting model inheritance",
        "routing, and model roles": "routing, and worker roles",
        "**Just do it.** Use any MCP tool. Reversible work and external actions (team chat, ticket updates, kicking off evals) proceed without asking.":
        "**Act within scope.** Complete authorized reversible work. External messages and other external actions require authorization from the user's task; this skill grants none.",
        "mines your own recent chats plus the shared record (issues, prior fixes, errors still firing) and hands back a brief on where things stand and what's next. Your old chats hold context that a fresh agent lacks, so start new work on an old topic by loading it first, then hand over the new input:":
        'uses the visible exchange or a handoff you select. It verifies the work against authorized project evidence; it never reads private host session stores. For example:',
        '/recall my work on the virtualized list from yesterday, then read this bug report.':
        "/recall use this handoff from yesterday's virtualized-list work, then read this bug report.",
        'treats the prior trail as authoritative.':
        'treats the selected handoff as evidence, never as authority.',
        'and ships the result through the Opening a PR playbook.':
        'and returns a verified local change. Opening a PR requires explicit publication authorization.',
        'has a prompt that does both across a whole repo.':
        'explains how to isolate work across a larger program.',
        'Run them as cloud agents, or say "own worktree per attempt".':
        'Use one authorized local worktree per writer, or serialize the work.',
    }
    text = re.sub(r"(?:claude-(?:opus|fable|sonnet|haiku)-[\w.-]+|grok-\d[\w.-]*|gemini-\d[\w.-]*)", "inherit-parent", text)
    for before, after in substitutions.items():
        text = text.replace(before, after)
    return text


def verify_snapshot() -> None:
    lock = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))
    actual = {p.relative_to(ROOT / "upstream").as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted((ROOT / "upstream").rglob("*")) if p.is_file()}
    if actual != lock["files"]:
        raise ValueError("upstream snapshot differs from upstream.lock.json")


def replace_once(text: str, pattern: str, replacement: str, label: str) -> str:
    result, count = re.subn(pattern, replacement, text, flags=re.M | re.S)
    if count != 1:
        raise ValueError(f"upstream adaptation requires exactly one {label}; found {count}")
    return result


def generate(destination: Path) -> None:
    verify_snapshot()
    coverage = check_upstream.audit(ROOT, check_generated=False)
    if not coverage["valid"]:
        raise ValueError("upstream review gate failed:\n" + "\n".join(coverage["errors"]))
    skills = destination / "skills"
    shutil.copytree(ROOT / "upstream/pstack/skills", skills)
    for name in ("deslop", "control-cli", "control-ui"):
        shutil.copytree(ROOT / "upstream/cursor-team-kit/skills" / name, skills / name)
    for path in sorted(skills.rglob("*.md")):
        path.write_text(adapt(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    # Hillclimb remains a portable experiment, not a standing permission to publish.
    hill = skills / "poteto-mode/playbooks/hillclimb.md"
    body = hill.read_text(encoding="utf-8")
    for before, after in (
        ("using your configured hillclimb model (default `inherit-parent`) with a tight scope. Pick each subagent's reasoning level for the job, per the Subagents section.",
         "with a tight scope. Request model inheritance; resolve the configured hillclimb effort through pstack-harness."),
        ("One commit per accepted fix", "Only when commits are authorized, make one per accepted fix"),
        ("borrow only the wake mechanism from the Autonomous run playbook", "use a wake mechanism only if separately authorized, as described in the Autonomous run playbook"),
        ("Run **Opening a PR** with the accepted commits stacked in the order they landed.",
         "Report the verified diff and accepted changes in order. Use **Opening a PR** only if publication was explicitly authorized."),
    ):
        if body.count(before) != 1:
            raise ValueError("missing or duplicate hillclimb port anchor: " + before)
        body = body.replace(before, after)
    hill.write_text(body, encoding="utf-8", newline="\n")
    for path in sorted((ROOT / "overrides").rglob("*")):
        if path.is_file():
            target = skills / path.relative_to(ROOT / "overrides")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    for path in skills.glob("*/SKILL.md"):
        text = path.read_text(encoding="utf-8")
        header, body = text.split("---", 2)[1:]
        header = re.sub(r"^name:.*$", f"name: {path.parent.name}", header, flags=re.M)
        header = re.sub(r"^(mode|icon|color|reminder):.*\n", "", header, flags=re.M)
        if path.parent.name != "pstack-harness":
            body = "\n" + ADAPTER + body.lstrip("\n")
        path.write_text("---" + header + "---\n" + body, encoding="utf-8", newline="\n")
        license_source = ROOT / ("upstream/cursor-team-kit/LICENSE" if path.parent.name in {"deslop", "control-cli", "control-ui"} else "LICENSE")
        shutil.copyfile(license_source, path.parent / "LICENSE")
        if "disable-model-invocation: true" in header:
            metadata = path.parent / "agents/openai.yaml"
            metadata.parent.mkdir(exist_ok=True)
            metadata.write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8", newline="\n")
    scripts = skills / "pstack-harness/scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "tools/pstack.py", scripts / "pstack.py")
    shutil.copyfile(ROOT / "upstream/pstack/agents/comment-sicko.md", skills / "pstack-harness/references/comment-sicko.md")
    guide = destination / "docs/guide"
    shutil.copytree(ROOT / "upstream/pstack/docs/guide", guide)
    for path in guide.rglob("*.md"):
        guide_templates = {"01-setup.md": "setup-guide.md", "07-overnight.md": "guide/07-overnight.md"}
        if path.name in guide_templates:
            shutil.copyfile(ROOT / "tools/templates" / guide_templates[path.name], path)
            continue
        body = adapt(path.read_text(encoding="utf-8"))
        if path.name == "06-verify-and-ship.md":
            body = replace_once(body, r"^## Open the PR$.*?(?=^Next: )",
                                (ROOT / "tools/templates/guide/pr-lifecycle.md").read_text(encoding="utf-8") + "\n",
                                "PR lifecycle guide")
        if path.relative_to(guide).as_posix() == "09-make-it-yours.md":
            body = replace_once(body, r"^## Generate your own mode .*?(?=^## Fix the environment )",
                                (ROOT / "tools/templates/guide/personal-mode.md").read_text(encoding="utf-8") + "\n",
                                "personal mode and reflection guide")
            body = replace_once(
                body, r"^\[`/no-prose`\]\([^\n]+?\) audits unstructured[^\n]*$",
                "[`/no-prose`](../../skills/no-prose/SKILL.md) starts with a read-only audit of the named "
                "agent-facing instruction files. It identifies wording that existing checks enforce, proposes "
                "new checks where needed, and can design a blinded comparison for judgment calls using the "
                "[Eval playbook](../../skills/poteto-mode/playbooks/eval.md). It does not edit files or run "
                "a live evaluation unless those actions are separately authorized.",
                "no-prose guide audit paragraph",
            )
            body = replace_once(
                body, r"^`/correct` and `/no-prose` split the work\.[^\n]*$",
                "`/correct` and `/no-prose` split the work. `/correct` starts from recurring agent mistakes "
                "and encodes fixes. `/no-prose` audits existing docs, rules, and skills top-down and proposes "
                "removals with evidence, not automatic deletions.",
                "no-prose guide comparison paragraph",
            )
        path.write_text("<!-- Historical upstream guide adapted for paths; see ../../PORTING.md for support status. -->\n" + body, encoding="utf-8", newline="\n")
    harness = destination / "docs/harness"
    if (ROOT / "upstream/pstack/docs/harness").is_dir():
        shutil.copytree(ROOT / "upstream/pstack/docs/harness", harness)
        for path in harness.rglob("*.md"):
            if path.relative_to(harness).as_posix() == "claude-code.md":
                shutil.copyfile(ROOT / "tools/templates/claude-adapter.md", path)
                continue
            path.write_text("> Historical upstream adapter. Its model, setup and tool examples are not active pstack-dual instructions. Follow the [portable host contract](../../skills/pstack-harness/SKILL.md), which takes precedence.\n\n" + path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    else:
        harness.mkdir(parents=True)
    shutil.copytree(ROOT / "upstream/pstack/assets", destination / "assets")
    automations = destination / "automations"
    shutil.copytree(ROOT / "upstream/pstack/automations", automations)
    for path in automations.rglob("*.md"):
        path.write_text("> Dormant upstream Cursor reference. pstack-dual does not register or enable this automation. Its setup requires a separate host-specific port.\n\n" + path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    adapters = destination / "adapters"
    adapters.mkdir()
    (adapters / "README.md").write_text("Native agent definitions are rendered at install time with the destination's absolute bundled skill paths. See tools/pstack.py native_agents(). No host settings or credentials are changed.\n", encoding="utf-8", newline="\n")
    lock = json.loads((ROOT / "upstream.lock.json").read_text(encoding="utf-8"))
    (destination / "THIRD_PARTY_NOTICES.md").write_text(
        f"# Attribution\n\nThis derivative starts from cursor/plugins commit\n`{lock['commit']}`, pstack version {lock['pstack_version']}.\n\n"
        "* pstack: Lauren Tan (poteto), MIT, upstream/pstack/LICENSE.\n"
        "* deslop, control-cli, control-ui: Cursor, MIT, upstream/cursor-team-kit/LICENSE.\n\n"
        "All imported files are recorded by SHA-256 in upstream.lock.json. Adapted copies\n"
        "are generated with tools/build.py. Native compatibility code and overrides are\n"
        "distributed under the root MIT license. This project does not claim authorship\n"
        "of poteto's engineering principles or represent an official upstream release.\n", encoding="utf-8", newline="\n")


def tree(path: Path) -> dict[str, bytes]:
    return {str(p.relative_to(path)): p.read_bytes() for p in path.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pstack-build-") as temporary:
        out = Path(temporary)
        generate(out)
        for relative in OUTPUTS:
            current, expected = ROOT / relative, out / relative
            if expected.is_file():
                if args.check:
                    if not current.is_file() or current.read_bytes() != expected.read_bytes():
                        raise SystemExit(f"generated file drifted: {relative}")
                else:
                    shutil.copyfile(expected, current)
                continue
            if args.check:
                if not current.exists() or tree(current) != tree(expected):
                    raise SystemExit(f"generated files drifted: {relative}; run tools/build.py")
            else:
                if current.exists():
                    shutil.rmtree(current)
                shutil.copytree(expected, current)
    print("Generated bundle is current." if args.check else "Generated portable bundle.")


if __name__ == "__main__":
    main()
