#!/usr/bin/env python3
"""Aggregate actual saved evaluation receipts, using only the selected run directories."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import evaluate

ROOT = Path(__file__).resolve().parent.parent


def receipt_from_run(path: Path) -> dict:
    record = json.loads(path.read_text())
    events = (path.parent / "events.jsonl").read_text()
    host = record["host"]
    record["delegation_event_observed"] = evaluate.delegation_observed(events, host)
    if host == "codex":
        record["native_spawn_receipts"] = evaluate.codex_spawn_receipts(events)
    if record["case"] == "native-delegation":
        # Old reports attributed the parent's answer to the child; recheck rather
        # than carrying that positive claim into a new summary. Never modify the input.
        native_claims = {"read-only delegate returned the source symbol",
                         "matching child returned the expected file and symbol citation",
                         "successful native delegation omitted a model override and requested high effort"}
        record["checks"] = [c for c in record.get("checks", []) if c not in native_claims]
        try:
            for check in evaluate.verify_native_case(record, events):
                if check not in record["checks"]:
                    record["checks"].append(check)
        except AssertionError as error:
            record.update({"pass": False, "error": str(error)})
    record.setdefault("upstream_commit", None)  # Unknown in older per-case receipts.
    record["effective_model_identity"] = "unverified"
    return record


def source_summary(records) -> dict:
    revisions = {r.get("upstream_commit") for r in records}
    known = sorted(value for value in revisions if isinstance(value, str) and value)
    homogeneous = len(revisions) == 1 and len(known) == 1
    status = "recorded" if homogeneous else "mixed" if len(known) > 1 else "partial" if known else "unknown"
    return {"upstream_commit": known[0] if homogeneous else None,
            "upstream_revision_status": status, "recorded_upstream_commits": known}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    selected = {}
    for run in args.runs:
        run = run.resolve()
        paths = sorted(run.glob("*/result.json"))
        if not run.is_dir() or not paths:
            parser.error(f"no completed receipts in {run}")
        for path in paths:
            record = receipt_from_run(path)
            record["receipt_directory"] = str(path.parent.relative_to(ROOT))
            selected[record["host"], record["case"]] = record
    missing = [f"{host}:{case}" for host in evaluate.pstack.HOSTS for case in evaluate.CORE_CASES if (host, case) not in selected]
    summary = {**source_summary(selected.values()),
               "missing_core_cases": missing, "results": sorted(selected.values(), key=lambda item: (item["case"], item["host"]))}
    (ROOT / "evals/latest.json").write_text(json.dumps(summary, indent=2) + "\n")
    rows = ["# Live evaluation results", "", "Historical receipts from the selected runs, not new runs or proof of the current checkout.",
            f"Upstream revision: {summary['upstream_commit'] or summary['upstream_revision_status']}.", "",
            "| Host | Case | Result | Seconds | Native delegation observed |", "| --- | --- | --- | --- | --- |"]
    for record in summary["results"]:
        rows.append(f"| {record['host']} | {record['case']} | {'PASS' if record['pass'] else 'FAIL'} | {record['duration_seconds']} | {record.get('delegation_event_observed', False)} |")
    rows += ["", f"Missing core cases: {', '.join(missing) if missing else 'none'}.", "",
             "Investigation and review graders assert project files remain unchanged. Bug/feature", "graders independently exercise CLI edge cases and existing behavior. The native-delegation",
             "case checks explicit model/effort arguments and the returned source symbol.", "",
             "Native observation uses only the selected run's structured events. The native case",
             "requires evidence of completion and spawn arguments. Missing evidence fails that gate.",
             "These checks do not attest which backend served the request. No private host session store is read.",
             "Local logs are ignored by Git.", "",
             "These cases do not establish advanced cloud/overnight workflow coverage.", ""]
    (ROOT / "docs/LIVE_RESULTS.md").write_text("\n".join(rows))
    print(json.dumps({"cases": len(selected), "passed": sum(bool(r["pass"]) for r in selected.values()), "missing_core_cases": missing}))
    return 0 if not missing and all(record["pass"] for record in selected.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
