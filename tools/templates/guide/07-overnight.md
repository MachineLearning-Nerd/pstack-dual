# Run work while you sleep

An unattended task needs a reproducible finish condition, a bounded worktree, a budget and a way to stop. Verify the task once while you can watch. A skill cannot keep a host awake or grant the worker additional permissions.

## The overnight contract

```text
/poteto-mode migrate every caller to the new parser in this worktree. Done means no old callers and all parser fixtures pass. Work locally, stop after 10 attempts, and keep a decision log. No commits, pushes, or remote jobs.
```

The [Autonomous run playbook](../../skills/poteto-mode/playbooks/autonomous-run.md) keeps each attempt small and compares it with the stated finish condition. Use a recurring check only when the host supports it and the user has authorized the check, its duration and its scope. Otherwise leave a manual resume point. “I'm going to bed” is not permission to publish or widen the task.

To stop, request a [safe pause](../../skills/poteto-mode/playbooks/pause-safely.md). A new session can use [Session pickup](../../skills/poteto-mode/playbooks/session-pickup.md) to verify the revision, local changes and next step against the handoff you supply.

## The morning audit

Use [show-me-your-work](../../skills/show-me-your-work/SKILL.md) to record the decision, reason, evidence and outcome of each attempt in a project-local TSV. Keep it local unless publishing it is specifically authorized. To audit, select the log, exact revisions and artifacts to check. A fresh read-only reviewer, if available and authorized, receives only relevant redacted evidence. Nobody searches private host session stores. Report what the evidence supports and what it cannot establish.

## Run many projects in parallel

Give each authorized writer an isolated worktree and a bounded task. Use the [shared worker brief](../../skills/poteto-mode/worker.md). Work through shared changes serially if isolation is unavailable. Use [figure-it-out](../../skills/figure-it-out/SKILL.md) to plan a larger program before starting it; user-owned approval gates remain in force.

- [Autopilot-stack](../../skills/poteto-mode/playbooks/autopilot-stack.md) prepares and verifies dependent PRs. It never merges.
- [Autopilot-full](../../skills/poteto-mode/playbooks/autopilot-full.md) uses only the named queue and explicit grant. [Shipping](../../skills/poteto-mode/playbooks/shipping.md) requires an independent passing verdict on the exact head and landing base for each PR; missing verification blocks that PR and its dependents. Preserve the requested draft/ready status.
- The bundled [automation pack](../../automations/benny/README.md) is an inactive upstream reference. Installing pstack-dual does not turn on a watcher, remote worker, chat integration or publishing.

Next: [Steer with principle names](./08-principles.md).
