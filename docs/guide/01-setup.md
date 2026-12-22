# Set up pstack-dual

Use the model you already selected in Codex or Claude Code. Skills describe jobs
such as implementation and independent review, not which model should do them.
A failed check is a reason to revisit the work, not to switch models.

## Install and verify

From a pstack-dual source checkout, install into an existing project you choose:

```sh
python3 tools/pstack.py install --target /absolute/path/to/project
python3 tools/pstack.py doctor --project /absolute/path/to/project
```

This installs both adapters by default; add `--agents codex` or
`--agents claude-code` to install just one. See the [installation guide](../../README.md#install-in-a-project).
Start a fresh session after installing native agents and check the host's agent
catalog. A successful filesystem check is not proof they loaded.

## Choose effort and panel size

Invoke `$setup-pstack` in Codex or `/setup-pstack` in Claude Code. The
[setup workflow](../../skills/setup-pstack/SKILL.md) checks the installation.
You need no role configuration to use it. By default, delegates request inheritance of the chat model and effort; a panel requests two independent agents. An omitted override does not verify the effective model. If you want a smaller
budget, reduce the panel size or select a supported effort in the
[role configuration](../../skills/pstack-harness/references/models.md).
Legacy role model selections are ignored and reported, never forwarded.
To change models, change your host session, not a pstack role.

Setup may offer to create a [verification skill](../../skills/create-verification-skill/SKILL.md)
or [formal verification skill](../../skills/create-formal-verification-skill/SKILL.md)
if your project lacks one. Declining either offer does not block setup.

## Run your first task

In Codex, try `$poteto-mode add a --json flag to this command; keep text output
unchanged and verify both`. In Claude Code, use `/poteto-mode` with the same
brief. Re-invoke the skill for a new task or after a handoff.

Next: [Route work through poteto-mode](./02-poteto-mode.md).
