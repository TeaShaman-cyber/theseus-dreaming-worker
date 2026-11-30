# Tasks: research-incremental-certificates

## 1. Research witness

- [x] 1.1 Implement exact incremental refresh and independent controls.
      research/evidence-workspace/incremental.py, research/evidence-workspace/test_incremental.py — additions, removals, coverage, policy changes, provenance-only and unrelated edits.
      (Req: Deterministic sufficiency precedes additional model work)
- [x] 1.2 Freeze measured work counts and replay.
      research/evidence-workspace/incremental_probe.py, research/evidence-workspace/test_incremental_archive.py, research/runs/20261130-incremental-certificates/, research/evidence-workspace/DUCKDB-NOTES.md — compare each transition to full rebuild.
      (Req: Evidence remains separate from interpretation)
