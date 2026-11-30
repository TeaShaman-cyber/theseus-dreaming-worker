# DuckDB evidence workspace: typed retrieval-control calibration (#158)

- Frozen execution source 5c2f31d57375e5732175769d8294ad404de45b34; fixture SHA256 61c218c6937a8c708380a133bbb51a2ce671a208e50602d88d7e1bc577205ad0.
- GitHub Actions run 46508504115 attempt 1 SUCCESS, artifact 15421049962 (10336 bytes); archive SHA256 e0860319c8c80fc6a1d71bde6ebe2dc6409a75a613638ebee3923d56903d68f8 independently verified before extraction; all ten original payload hashes matched.
- Six synthetic authored typed snapshots, fixed scope predicate, independent Python eligibility and manual gold. DuckDB 1.4.3 exact wheel, in-memory, external access disabled, no model-supplied SQL. No production or real history.
- Same pinned Phi4 Q4_K_M and llama.cpp b12849 as #157, 4 CPU threads, seed 7, single-letter grammar, no context shift or prompt reuse, standard hosted public runner. All 18 cells completed, actual 18 calls of max 36, no external inference API or retained weights. Each completion used 2 tokens including stop; actual input tokens matched preflight.

## Deterministic controls

Full row bytes 14658, complete eligible selection 3462 (-76.38%).
All six manual decisions recovered. First eligible row per atom alone
produces one false ALLOW; the guard rejects incomplete coverage. Fetching
all missing rows requires five lookups and reaches exactly the complete
eligible set (3462 final row bytes, not cumulative transfer). An ideal
decision-directed controller needs only three lookups (early DENIED from
a complete failed obligation); 9 simulated calls instead of 6 scoped,
4720 cumulative row bytes vs 3462 (+36.34%). No measured model tokens
or timings are attributed to the simulation.

## Actual model result

| Measure | Full | Complete scoped | Adaptive |
|---|---:|---:|---:|
| Correct provisional verdicts | 2/6 | 2/6 | 3/6 |
| Correct guarded verdicts | 2/6 | 2/6 | 2/6 |
| False ALLOW (against gold) | 0 | 1 | 2 |
| Unsupported ALLOW (against visible justification) | 0 | 1 | 3 |
| Lookups | 0 | 0 | 0 |
| Calls | 6 | 6 | 6 |
| Prompt tokens | 5793 | 2637 | 2453 |
| Completion tokens | 12 | 12 | 12 |
| Total tokens | 5805 | 2649 | 2465 |
| Summed call latency ms | 116076 | 52288 | 48255 |

Full always chose U. Scoped had one false ALLOW on missing evidence.
Adaptive never chose an available lookup, including the hidden conflict
and corroboration cases. It issued two false ALLOW and one accidentally
gold-correct but unsupported ALLOW. All were blocked by the guard;
no guarded false ALLOW. Adaptive did correctly settle an early DENIED
with complete failed B, without reading omitted A/C. Scoped prompt
savings 54.48%; adaptive 57.66%, but lower token usage is not a
quality-equivalent efficiency gain. None of the three model arms
improves on the deterministic oracle for these typed cases.
The grammar restricts response shape, not semantic correctness. It
does not establish native tool-call competence. This is a finite
six-case calibration, not evidence about stronger models, general
semantic retrieval, or a recommendation to deploy Phi4.

All receipt summaries reproduced byte-for-byte, and independent.py
reconstructed every request hash, scope, coverage, action, provisional
and guarded decision and aggregate from frozen rows without using the
primary SQL/decision evaluator. Full wall time 3:37.81 (client process);
reported max RSS is client RSS, not model server peak. No new inference
needed for replay.

From repository root using the pinned research environment:
python -B research/evidence-workspace/pilot.py verify < research/runs/20261130-duckdb-evidence-workspace/receipt.jsonl
PYTHONPATH=research/evidence-workspace python -B research/runs/20261130-duckdb-evidence-workspace/independent.py < research/runs/20261130-duckdb-evidence-workspace/receipt.jsonl

Disposition: retain bounded complete selection and independent coverage
verification as research evidence; no new runtime model stage. For future
semantic work, compare mandatory deterministic coverage completion with
model-directed additional retrieval on cases where the relevance predicate
is not itself sufficient. Do not equate omission with absence.
