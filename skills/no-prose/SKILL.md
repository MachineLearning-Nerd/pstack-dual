---
name: no-prose
description: Audit agent-facing prose, propose executable checks for enforceable rules, and design a blinded ablation of judgment calls. Use on explicit request.
disable-model-invocation: true
---


## Host compatibility

Read [pstack-harness](../pstack-harness/SKILL.md) before using this workflow.
Its native-tool, role-config, scope, and permission contract takes precedence over
backend-specific examples below. Request inheritance by omitting native model overrides. Separate review contexts
do not establish backend identity; follow the harness for evidence and reporting.
Read only the references needed for this task.

# No prose

An audit is read-only. Start with the requested repository or named paths; do
not expand to home-directory settings, external services or other workspaces.
List the in-scope instruction files, their byte sizes and the behavior each
claim protects. Separate restatements of existing, tested behavior from rules
that could be enforced and decisions that still require judgment.

For each proposed removal, cite the actual enforcement point and the test that
would fail on a violation. If a check does not exist, propose one first. Keep
operational, runtime, safety and security requirements rather than relying on a
sketch or a passing score. A request to audit does not authorize edits. Before
editing, establish the exact files and changes the user approved. Do not change
user/host instructions or scoped permissions as a side effect. Do not delete a
file or guardrail merely because an agent did not open it.

For irreducible prose, consider [a blinded eval](../poteto-mode/playbooks/eval.md).
Choose one or two representative tasks, freeze the objective rubric, negative
controls, prune criterion and budget. In disposable fixtures, compare full,
domain-only and minimal *task guidance*, leaving permissions and safety rules
identical. Where justified and authorized, plan three fresh independent trials
per condition, with neutral labels and balanced ordering. Check actual exposure
using the run's permitted, redacted event evidence, not private chat histories.
Report medians, spread, probe regressions, missing evidence, and bytes saved.
Within the scoped edit authorization, replace proven redundancy with a tested
check; otherwise give a proposal. If a live evaluation is not authorized,
return the audit and proposed test design, not fabricated scores.
