---
id: behavior-evidence
name: Changed behavior test evidence
mode: warning
report: coderabbit
paths:
  - "src/**"
  - "contracts/**"
  - "scripts/**"
  - "tools/**"
  - "qa/**"
---
Using repository-visible changes and tests, identify material changes to the invariants in contracts/dreaming-worker.yaml, including provenance, evidence admission, partial coverage, independent model analysis and bounded calls. Inspect the relevant existing or changed test assertions. Existing tests may suffice.

- Passed: no material change in scope, or relevant assertions support each identified changed contract. Cite paths.
- Failed (Warning): identify a concrete missing or contradictory assertion for a changed contract, citing source and tests.
- Inconclusive: the contract or necessary evidence cannot be established. Explain what is missing without inferring a defect.

This is advisory assessment of visible assertions, not proof of execution, mutation score, CRAP or promotion eligibility. Do not rely on access to PR comments or private runtime evidence. Preserve canonical QA, SpecD and protected review gates.
