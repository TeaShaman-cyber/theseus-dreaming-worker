---
id: dreaming-worker-contract
name: Dreaming Worker contract and QA
paths:
  - "src/**"
  - "test/**"
  - "test_py/**"
  - "contracts/**"
  - "scripts/**"
  - "tools/**"
  - "qa/**"
---
Follow AGENTS.md, contracts/dreaming-worker.yaml and docs/qa.md. Concentrate on changed behavior and verifiable consequences, not duplicate Biome or typecheck findings.

- Preserve exact evidence provenance, independent model passes, typed epistemic states and deterministic sufficiency before model calls.
- Check zero model calls without accepted new evidence; partial or stale coverage must not imply absence. Keep retries, spend, batch bounds and external egress explicit.
- Distinguish model proposals from acceptance authority and observed runtime state from declarations.
- Prefer linear control flow without mechanically eliminating else or splitting functions to lower CRAP.
- Interpret measured CRAP and Stryker results only at comparable revisions; no inferred scores or new thresholds. Preserve canonical QA, SpecD and protected review gates.
- Cite changed code, violated contract and relevant test assertions. A missing assertion is not proof of a production failure; label inaccessible evidence as unknown.
