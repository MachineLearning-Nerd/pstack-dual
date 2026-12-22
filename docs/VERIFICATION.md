# Verification

The release checks are reproducible generated content, complete local references,
valid skill metadata and license payloads, role resolution, conflict-safe install,
and preservation of unrelated files during update/removal. Unit tests cover
observable installation and resolution behavior, including paths with spaces.

Live verification uses tools/evaluate.py. Each case receives a fresh isolated Git
repository with the installed bundle and a minimal application. Both CLIs use
their existing login and normal permission scope; tests do not bypass sandboxing.
Codex uses workspace-write and ignores user config for reproducibility. Claude
uses project settings and explicit allowlisted local development tools.

Cases:
* Investigation: source-grounded explanation and the correct entry-point result;
  original project file hashes remain unchanged.
* Bug fix: CLI reproduction changes from failing contract to passing contract,
  with edge-case assertions outside the fixture; no unrelated files changed.
* Feature: new CLI behavior passes hidden normal, empty, and duplicate-input
  assertions while existing behavior stays intact.
* Review: detect seeded reachable defects, cite the changed file, and keep source
  and test files unchanged. Findings are graded independently of agent self-report.

The runner records exit status, duration, CLI versions, grader outcome, final
response, events, and the resulting source diff. Native delegation is recorded
when events expose it; a transcript not exposing agent execution cannot establish
it. Passing fixtures establishes these cases, not universal correctness or
readiness of advanced cloud/overnight workflows.

Actual live results are written to evals/latest.json and summarized in
docs/LIVE_RESULTS.md after the first completed run. A failed or unavailable case
is not represented as passed.

The completed v1 verification has 19 passing unit tests and 10 passing live cases:
the eight core host/workflow combinations, plus explicit native model/effort
delegation in each host. Installed payload validation and all 11 rendered native
agent definitions were checked from a separate temporary installation. The pinned
upstream update command was exercised without changing the selected source version.

Those live receipts were recorded for the 0.15.15 source. The 0.15.17, 0.15.25, 0.15.29, 0.15.32, 0.15.42 and 0.15.51
updates use package and unit checks; no new live result or unchanged agent behavior is
implied. See [the source comparison](PARITY.md) for the remaining differences.

When evaluating cases in separate runs, aggregate their saved receipts with:

```sh
python3 tools/report_evaluations.py --runs evals/runs/<run-1> evals/runs/<run-2>
```

Use only actual completed run directories. The aggregator refuses missing inputs.
For the optional inheritance test, run evaluate.py with
`--cases native-delegation`. It checks that native calls omit model overrides
and request the configured effort. The grader uses only the isolated run's structured
stdout events: a matching completed child state for Codex or a successful foreground
agent result for Claude. The identified child must return the requested file-and-symbol citation. A launch, a
parent’s correct answer, another child’s answer, or private session history cannot supply it. A passing receipt verifies the requested
call and its completion, not the effective model identity or applied effort.
The older model-selection receipts do not verify this current-chat policy. New runs record the
upstream pin and, in a Git checkout, the derivative revision and dirty status. Aggregating
historical receipts reports missing or mixed pins rather than substituting the current release.

For the 0.15.25 import, the upstream helper suite passed 68 tests covering plan
fences, orchestration state, review-thread pagination, and approval gates. Strict
TypeScript checking also passed. These checks ran on a disposable copy of the
generated scripts with the frozen Bun lockfile. They use local fixtures and fake
forge readers, not live agent sessions or permission to merge anything.

To run the **current** helper suite (the plan checker was retired in 0.15.51), copy the scripts to a temporary directory first. This does not replay the historical plan-check receipt:

```sh
pstack_test_dir=$(mktemp -d /tmp/pstack-script-check.XXXXXX)
cp -a skills/poteto-mode/scripts/. "$pstack_test_dir/"
cd "$pstack_test_dir"
bun install --frozen-lockfile
bun run test
./node_modules/.bin/tsc --project watch-pr/tsconfig.json --noEmit --strict
```

Use an installed Bun executable. No global runtime configuration is needed.

Packaging checks execute an installed helper directly and verify executable-bit
repair on reinstall. Existing helper `node_modules` directories are local runtime
dependencies, not pstack source. Validation excludes them from skill-link checks,
and reinstalling from a bundle does not adopt them into the managed payload.
Uninstall preserves those unmanaged dependencies.

The 0.15.29 update adds source-accounting and review-freshness checks. Negative
fixtures change a masked playbook while refreshing the snapshot lock, remove
source behind an override, introduce unknown source or metadata collisions,
change copied helpers, and alter critical mode transformation anchors. Transaction
fixtures run the updater against disposable source trees and force partial build
and late validation failures. They compare the previous snapshot, lock, review
ledger, license, generated bytes and executable permissions after rollback.
No actual host session or formal verifier runs as part of these tests.

For the 0.15.32 import at `99b609a72323b70204eab407c622f436e858e112`,
63 Python tests passed. Installation checks cover every upstream skill link in
both hosts and execute the installed statechart help and invalid-input paths.
The helper suite passed 82 tests with 282 assertions, and strict TypeScript
checking passed, using Bun 1.4.3 in a disposable copy with frozen dependencies.

The 0.15.32 statechart receipts above cover the retired `.mjs` scripts.

For the 0.15.42 import at `bf0c7cd80abdbf7fe47b634978a7d1b4071f71a7`, 66 Python
tests passed, including new checks for retired roles, rejected upstream model
slugs, missing plain-text references, and the same-model arena judge. The
installed `scripts/statechart` launcher kept its executable bit and, on Node
25.2.1, rejected a missing spec, an unknown option, and a missing config with
exit 2 before reaching TLC, Java, or mise. Upstream's own statechart suite
(`node --test test/*.test.ts`, which needs `fast-check`) and the Bun helper suite
were not run for this import, so neither is claimed. Orch tests no longer exist
upstream. No real model check, PNG output, or live host session ran.

Before running the upstream statechart suite, copy `skills/statechart/` to a
disposable directory and install its frozen dev dependency there. Tests that
need real TLC may call mise and download TLC and Java, so run them only with an
isolated cache and explicit approval for the network.

These receipts do not establish live LLM behavior, a formal proof, actual PNG
output, or a rendered ketchup-video. The two new workflows retain those runtime
prerequisites and limits in their skill and native host instructions.

## 0.15.51 verification

The official input is `cursor/plugins@aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`. All 647 locked source files passed the hash/coverage audit, with 46 file-specific reviews. Rebuilding produced no generated differences. Both disposable, single-host installs and their doctor commands passed: 67 licensed skills with valid references, actual per-project worker paths and no edits to a user's install.

The Python fixture suite passed **71/71**, including changed-source rollback, installer behavior with spaces, native wrapper and reviewer scope, and scratch-boundary controls. Five Node 24.24.0 Lean diagram suites (`lean-{cli,attribute,deps,steps,view}.test.ts`) passed **54/54**, using golden corpus replay and synthetic fixtures or a mocked local toolchain. Their fast-check 4.5.3 development dependency was installed only in the disposable copy with lifecycle scripts disabled.

No live model evaluation, Claude Code runtime invocation, real Lean elaboration, TLC model check or external rendering was performed. The optional render/property suite was not completed: it provisions its own rendering packages. These receipts establish package/fixture behavior, not model quality, native Windows execution, proof correctness or live discovery in either host.

## Choosing models for optional live evaluations

The live evaluator starts separate, isolated native CLI processes, not the current
interactive chat. By default it requests no parent model: the isolated CLI makes
that choice. To reproduce a specific run, the caller can pass `--codex-model ID`
and/or `--claude-code-model ID` for the selected hosts. The receipt's
`requested_parent_model` records the request, not proof of which backend ran.
Delegates request inheritance by omitting the model override. That request alone
does not establish the backend identity of either process; actual identity needs
direct host evidence. Existing archived receipts describe their original runs and
are not rerun by this change.
