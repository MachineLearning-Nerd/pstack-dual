# pstack-dual in Claude Code

Use the [portable host contract](../../skills/pstack-harness/SKILL.md) for the
current session. The installer writes project-local skills and native agent
definitions; it does not install the upstream marketplace plugin or change
global rules. Start with [setup](../guide/01-setup.md).

Invoke installed skills using `/name`. When authorized to delegate, use the
native agent tool and omit its `model` argument. Independent reviewers use
separate contexts and request session-model inheritance. Actual identity requires run-specific host evidence. Effort is independent of model
selection: use the appropriate installed effort agent only when the live catalog
supports it. If unavailable, report the limitation; never silently reroute.

For Codex the equivalent is `$name` and the native spawn tool with no model
override. Neither adapter invokes the other. Historical upstream adapter
instructions stay in the source snapshot; they are not fallback defaults.
