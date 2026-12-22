# Pause safely

Pause only when requested; “going to bed, keep going” is not a pause. Stop at a safe boundary and tell active workers to stop. Preserve changes and report anything still running. Record the revision, dirty files, verification and next step in the authorized project-local decision log or in the handoff itself. Do not discard edits, make a WIP commit, push or open a PR merely to pause; an existing PR does not authorize a new push. State where the operator can resume.
