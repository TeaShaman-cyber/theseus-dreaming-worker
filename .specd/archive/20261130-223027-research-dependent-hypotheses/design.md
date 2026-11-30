# Design: research-dependent-hypotheses

## Non-goals

No production hypothesis promotion, model cache, graph extraction or authority changes.

## Affected areas

- research/evidence-workspace/dependent.py: bounded dependency graph, transitive candidate identity and refresh.
- research/evidence-workspace/test_dependent.py: independent oracle and adverse controls.
- research/evidence-workspace/dependent_probe.py: deterministic comparison.
- research/evidence-workspace/test_dependent_archive.py: frozen replay.
- research/runs/20261201-dependent-hypotheses/: results and interpretation.
- research/evidence-workspace/DUCKDB-NOTES.md: cross-research connection.

## Approach

Input is a supplied bounded complete snapshot with exact source strings, candidate node definitions (ordered dependency IDs, transform, version, direct source), and independently declared graph edge roster. Verify exact roster, scope and coverage before processing. Topological processing evaluates ready nodes; missing sources/dependencies and cycles plus their downstream consumers remain unassessed. Independent branches continue; U is a real assessed value, not unassessed. Never bootstrap cyclic proof from old cached candidates.

Each assessed candidate records the exact input request digest, output value and source identities through dependency artifact IDs. Local exact reuse binds full dependency artifacts, transform/version, source bytes and scope. Value-only control ignores dependency artifact identity and can retain old provenance despite unchanged input values. All candidates retain original provenance, no trust promotion. Independent recursive full oracle uses separately expressed value rules and independently constructs exact artifact identities. Compare complete outputs after each transition. Use plain Python topological processing; native SQL graph closure already validated elsewhere.

## Key decisions

No model calls; evaluation counts are synthetic candidate computations, not measured LLM calls/tokens. Use authored explicit dependencies; no claim that real extraction is complete. Global incomplete coverage blocks all; local cycles/missing dependencies block only affected branches in a complete snapshot.

## Trade-offs

Conservative exact identity refreshes downstream even if value unchanged. No general fixed point semantics or real-world dependency inference.

## Spec impact

No-op deltas; preserve evidence provenance, bounded failures and candidate status.

## Testing

Red/green, independent full replay, explicit cycle/missing/binding/version/provenance controls, deterministic archive and existing workspace QA.
