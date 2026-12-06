# Verification: candidate-recovery-cli

- Unit regression reproduces commit-success/readback-failure and proves exact digest/bytes remain discoverable.
- Corrupt rows and more than 64 rows fail closed.
- Real PostgreSQL QA exercises the read-only recovery index using the existing runtime role.
- CLI help and explicit digest parsing are checked locally.
- No model callback, route lookup, write or admission occurs.
