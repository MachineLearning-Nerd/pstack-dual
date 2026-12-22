---
name: show-me-your-work
description: Keep an evidence-backed, project-local decision log.
disable-model-invocation: true
---


## Host compatibility

Read [pstack-harness](../pstack-harness/SKILL.md) before using this workflow.
Its native-tool, role-config, scope, and permission contract takes precedence over
backend-specific examples below. Every delegate inherits the current chat's model;
never pass a model override, including when an imported example requests one.
Read only the references needed for this task.

# Show Me Your Work

Start a run with its scope and a run identifier. Follow references/decision-log-template.tsv: ts, phase, decision, why, evidence, result. Give a short engineering rationale, not a private reasoning trace. Use scripts/log.sh only with a verified project-local destination and normalize single-line fields without tabs or spreadsheet formulas. Append corrections instead of rewriting rows. Do not commit the log unless authorized.

Review only this run's rows against named revisions, test outputs and artifacts. If authorized, a fresh read-only native reviewer inherits the current model and configured effort and receives only redacted evidence necessary for its claim. Mark unverifiable or contradictory rows. Do not harvest private transcripts, credentials or unrelated files or send the log to external services.
