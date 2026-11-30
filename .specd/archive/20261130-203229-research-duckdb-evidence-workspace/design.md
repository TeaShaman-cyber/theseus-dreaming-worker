# Design: research-duckdb-evidence-workspace

## Non-goals

No production inference or tool authority, canonical data writes, external database, arbitrary SQL or paid requests.

## Affected areas

- research/evidence-workspace/fixtures.py: independent synthetic snapshots and manual gold.
- research/evidence-workspace/workspace.py: fixed parameterized DuckDB queries, bounded access, independent eligibility and coverage.
- research/evidence-workspace/test_workspace.py: real engine tests including hidden contradiction and adversarial input.
- research/evidence-workspace/pilot.py: full/scoped/adaptive prompt and receipt/replay.
- research/evidence-workspace/test_pilot.py: offline protocol tests.
- research/evidence-workspace/requirements.txt: pinned isolated binary wheel.
- research/evidence-workspace/test_archive.py: exact original archive and replay regression.
- research/runs/20261130-duckdb-evidence-workspace/: original deterministic/hosted results and independent calculation.
- research/evidence-workspace/README.md: protocols, provenance and limitations.
- .github/workflows/evidence-workspace-cpu.yml: public hosted CPU execution, opt-in marker and small receipts.

## Approach

Six typed synthetic snapshots with fixed context, eligible rows and unrelated subject/revision/role/freshness decoys. Use exact source ids and ordered rows. Initial lossy selection shows one eligible row per atom; coverage counts are independent of selection. Full and complete scoped arms expose all respective rows; adaptive starts with initial selection and can fetch an atom at most once, max three lookups. A fixed-position first-only naive verdict is a negative control. Deterministic adaptive oracle fetches all omitted atoms; no claim of model autonomy from that oracle. Only a complete atom with explicit F can settle early denial; ALLOW requires full eligible coverage and all T, unknown from missing or conflicting evidence distinct from unassessed.

Actual model trial uses same pinned Phi4 Q4_K_M and llama.cpp b12849 from #157, public hosted CPU only. Six cases, three arms, max 36 local calls (full/scoped one each, adaptive up to four). Identical semantic policy, constrained single-letter grammar Y/N/U (verdict), X (abstain), A/B/C (lookup; adaptive only). Reuse original scoped rows and include all decoys only in full. Model output never becomes SQL, tool authority or final truth. Reject invalid/repeated request, stop on transport/accounting failure. Record raw reply, prompt hash, actual input/output tokens, coverage, selected actions and guarded outcome. Compare total tokens across all calls including failed ones. No external inference, no cache reuse, no paid runner. Fixed 4096 prompt/8 output cap, 8192 context, 120s per request, 20min job. Replay from frozen fixture and ordered receipts.

## Key decisions

Static complete scoped is the strong baseline, first-row-only is intentionally incomplete. Model is tested as a retrieval controller, not an authority. In-memory database disables external access; no user/model SQL entrypoint.

## Trade-offs

Typed fixtures are deterministic, synthetic and small; observed results not generalizable to prose or whole-history search. Constrained labels and coverage hints simplify the task.

## Spec impact

No-op deltas; preserve evidence provenance, deterministic sufficiency and bounded failures.

## Testing

Red/green real DuckDB checks, independent Python oracle and replay, exact source and fixture hashes, explicit negative controls, canonical QA. No model needed for archive replay.
