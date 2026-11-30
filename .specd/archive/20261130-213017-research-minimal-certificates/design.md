# Design: research-minimal-certificates

## Non-goals

No production verifier, model stage, deletion of evidence, truth or authority inference.

## Affected areas

- research/evidence-workspace/certificates.py: scoped finite policy evaluation and SQL completion groups.
- research/evidence-workspace/test_certificates.py: independent completion and analytical oracle, adverse controls.
- research/evidence-workspace/certificate_probe.py: pinned historical snapshot comparisons and sensitivity.
- research/evidence-workspace/test_certificate_archive.py: frozen replay.
- research/runs/20261130-minimal-certificates/: deterministic result.
- research/evidence-workspace/DUCKDB-NOTES.md: interpretation.
- .github/workflows/evidence-workspace-cpu.yml: offline archive path trigger only.

## Approach

Enumerate complete T/F/U states and group every observed-subset projection by its possible decisions in DuckDB. A sufficient certificate fixes the decision for all completions; inclusion-minimal means no immediate proper subset suffices. Distinguish all inclusion-minimal alternatives from globally minimum cardinality. Compare to independent analytical certificates: true support term for ALLOW, hitting false atoms of every term for DENIED, and a known nonfalse term plus a hitting set of nontrue atoms for DEFER. Bound six atoms. Verify all partial assignments with independent Python completion enumeration. Retain all original rule and source data. Compare certificate reference union and full source refs; identify one-atom decision-changing alternatives and invalid reuse of old certificate under changed evidence.

## Key decisions

Only exact frozen policies; no semantic derivation from model outputs. No cost or token claim from reference counts. No production changes.

## Trade-offs

Exponential finite enumeration is a bounded correctness oracle, not a scalable production algorithm. Minimum premise count is not minimum byte size or query cost.

## Spec impact

No-op deltas; preserve deterministic sufficiency and provenance.

## Testing

Red/green, exhaustive finite parity, frozen archive replay, existing workspace and SpecD gates.
