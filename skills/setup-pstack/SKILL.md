---
name: setup-pstack
description: Check pstack installation and configure role effort and panel size for Codex and Claude Code. Requests model inheritance from the chat. Use for setup-pstack or pstack configuration requests.
---


## Host compatibility

Read [pstack-harness](../pstack-harness/SKILL.md) before using this workflow.
Its native-tool, role-config, scope, and permission contract takes precedence over
backend-specific examples below. Request inheritance by omitting native model overrides. Separate review contexts
do not establish backend identity; follow the harness for evidence and reporting.
Read only the references needed for this task.

# Setup pstack

Read ../pstack-harness/SKILL.md. Resolve the installed skills root and the explicit
project destination. Run its bundled `pstack.py doctor --project <root>` to check
payloads, native agent files, config, and CLI versions. File readiness and live
agent loading are distinct: inspect the session's agent catalog before claiming
activation. Start a fresh session when agent definitions were newly installed.

Every role requests session-model inheritance. The user selects the model in the
chat; setup does not assign separate models to workers or reviewers. Two-arm
panels request two independent agents. Label completed reviews independent; identity and applied effort need host evidence.
Do not change host settings, credentials, global configuration, or permissions.

When the user wants effort or panel-size settings, create `.pstack-dual/models.json` in the
project with `pstack.py config-init --project <root>` if absent. Use user scope
only when requested. Show the resolved role choices before applying preference
changes; existing authorization can supply those choices. The schema and example
are in ../pstack-harness/references/models.md.

Use `inherit-parent` for all model fields. Existing valid configuration files
remain compatible: explicit legacy model choices are ignored and reported through
`ignored_model` in role resolution. Do not rewrite user configuration merely to
remove those choices. Effort and panel size remain configurable independently.
Roles `how explorer`, `how explainer`, `why investigators`, `why synthesizer`, `reflect tooling`, `reflect judgment`, `reflect divergent`, and `reflect synthesizer` are retired. Reflect now makes one bounded pass; the workflows no longer delegate these roles. A config that names them stays
valid, and `validate-config` lists them under `retired_roles`. Tell the user they
have no effect and offer to remove them; remove them only when the user agrees.
Do not migrate or apply a vendor model list, budget marker or effort cap from another host. Preserve explicit local effort and panel choices.

Validate with `pstack.py validate-config --file <path>` and resolve representative
code, judgment, and panel roles with `pstack.py resolve`; every arm must have
`model: null`. Unsupported per-agent
effort inherits and is reported. Configuration updates apply to the next resolved
delegation, not automatically to agents already running.

If the project has no behavioral verification path, offer once to create a
[verification skill](../create-verification-skill/SKILL.md). If it has no formal
verification skill, separately offer once to create a
[formal verification skill](../create-formal-verification-skill/SKILL.md).
Generate either only when accepted; declining does not block setup. For an
existing formal skill whose covered code changed after its sync commit, point
to [formal verification maintenance](../maintain-formal-verification-skill/SKILL.md).
These offers do not authorize installing verification tools or changing product code.
Report the actual checks, unresolved capabilities,
and how to invoke `$poteto-mode` in Codex or `/poteto-mode` in Claude.
