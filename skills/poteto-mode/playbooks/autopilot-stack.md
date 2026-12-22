# Autopilot Stack

Prepare a dependency stack, never merge. Record the base and required heads. Order only real dependencies bottom-up and verify at each head. When base or head moves, rerun affected checks. Do not retarget, rewrite, force-push or restack remotely without specific authorization. Hand off each PR, dependency, verified head and outstanding check.
