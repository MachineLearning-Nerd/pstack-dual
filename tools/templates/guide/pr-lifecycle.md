## Open the PR

```text
/poteto-mode open a draft PR into main for this branch. Summarize the scope and test evidence.
```

[Opening a PR](../../skills/poteto-mode/playbooks/opening-a-pr.md) checks the authorized repository, range, audience and verification. Preserve the requested draft or ready status. Prefer draft when checks are incomplete and the user has not specified status. Local-only work ends with a diff and evidence, not a PR. Opening one does not start monitoring or grant permission to merge.

## Drive the PR to merge-ready with Babysit

A [Babysit](../../skills/poteto-mode/playbooks/babysit.md) check is one read-only pass. Inspect conflicts, unresolved review threads, the checks on the exact head, and the forge's merge verdict. A green list of checks is not proof of owner approval. Use a drive loop, post replies or push repairs only within explicit authorization. Never merge, rebase or force-push while babysitting.

## Land the stack with Shipping

[Shipping](../../skills/poteto-mode/playbooks/shipping.md) requires explicit merge authority and, for each exact head and landing base, a passing independent verdict from a verifier who did not author the change. Local verification suffices; no forge comment is required. Missing or inconclusive evidence blocks that PR and its dependents. If a revision changes, obtain a new verdict. Land only the contiguous passing prefix from the bottom and confirm each merge actually landed, not merely queued.
