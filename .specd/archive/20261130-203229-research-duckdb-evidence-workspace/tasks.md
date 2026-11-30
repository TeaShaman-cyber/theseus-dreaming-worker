# Tasks: research-duckdb-evidence-workspace

## 1. Research witness

- [x] 1.1 Freeze fixtures and implement scoped bounded evidence lookup.
      research/evidence-workspace/fixtures.py, research/evidence-workspace/workspace.py, research/evidence-workspace/test_workspace.py — manual gold, eligibility parity, incomplete coverage and fixed SQL.
      (Req: Deterministic sufficiency precedes additional model work)
- [x] 1.2 Implement model protocol, offline replay and hosted experiment.
      research/evidence-workspace/pilot.py, research/evidence-workspace/test_pilot.py, research/evidence-workspace/requirements.txt, .github/workflows/evidence-workspace-cpu.yml — test budgets, exact identity and unsafe provisional outcomes.
      (Req: Model output is untrusted data)
- [x] 1.3 Record outcome and complete native lifecycle.
      research/evidence-workspace/README.md, research/evidence-workspace/test_archive.py, research/runs/20261130-duckdb-evidence-workspace/ — preserve exact receipts, deterministic and model results separately.
      (Req: Failure and cost boundaries are explicit)
