# Worktree Cleanup

Inventory named worktrees read-only with git worktree list and git status including untracked and ignored files. Do not run helpers that scan host transcripts or unrelated directories. Age or merged state does not prove disposability. Report exact path, ownership, in-use status and all files at risk. Preserve dirty, active, pinned, unknown and unrelated entries. Remove only an exact separately authorized, rechecked clean worktree with normal git worktree removal. No force, bulk deletion, cache clearing or global pruning. Verify and report both removed and retained entries.
