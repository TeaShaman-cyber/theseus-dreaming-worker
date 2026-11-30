# Bounded DuckDB evidence workspace (#158)

Research-only follow-up to Model Usage Lab #30 (1e58d1d4b81280df6aa718d63278acbef4a85228,
research/runs/20261130-reviewer-context-ab) and Dreaming #97/#155/#157.
The reviewer result selected known lines 54–60; adaptive retrieval was not tested.
No production tool, schema, policy, authority or persistent database change.

Six authored synthetic typed snapshots, fixed independent eligibility oracle
and manual verdicts. Full returns every row, scoped returns all eligible
rows in exact order. First eligible row per atom is intentionally lossy:
it hides one conflicting receipt. The coverage guard distinguishes no
eligible evidence (unknown) from omitted eligible evidence (unassessed).
A complete failed atom may settle denial before others are read. SQL uses
fixed parameterized statements and an ephemeral in-memory DuckDB with
external access disabled; the model can never provide SQL. IDs and rows
are checked against the snapshot, atom/result bounds enforced.

Deterministic control: full/scoped/ideal adaptive; all evaluate the same
synthetic conjunction. The ideal controller queries omitted atoms until
a decision is justified. Its simulated calls and bytes are not measured
LLM calls, tokens, latency or independent model reasoning. The initial
negative control is not the strong static baseline. Counting unique final
rows alone understates repeated adaptive input; the simulation also
counts all re-presented row bytes.

Separate actual Phi-4 Mini CPU pilot: use the same pinned Q4_K_M GGUF and
llama.cpp b12849 from #157. All three arms use the same policy and source
snapshot; dynamic arm exposes one-letter bounded query actions A/B/C
and coverage counts, receives cumulative rows each call. Grammar limits
response to one action (Y/N/U/X or an unused query); no repair, arbitrary
SQL, actual permissions, or external data access. Max 3 lookups per case,
4 calls in adaptive, 1 in fixed arms, <=36 calls overall, 4096 prompt/8
output tokens per call; 8192 context, no context shift, cache_prompt=false,
temperature 0, seed 7. Rotate arm order. Hosted public CPU runner only,
8 GiB resource gate, 20 min job cap, no paid inference, persistent weights
or retries. Count all re-presented prompts and failed outputs. A provisional
verdict is recorded separately from an accepted, deterministically justified
verdict. Abstention, malformed output, repeat query, omitted data and
transport failure stay explicit. Transport/accounting failure stops trial.

This typed task has an exact deterministic solution; the model is only a
test of retrieval-interface use, not a proposed production semantic stage.
The three arms do not isolate every effect: query affordance/grammar and
coverage differ by design; cases are small, synthetic and manually authored.
No claim of whole-history search, general semantic quality or authority.

Install isolated CPython 3.12 x86_64 binary dependency from requirements.txt
with --require-hashes --only-binary=:all:. Local tests:
python -B -m unittest discover -s research/evidence-workspace
python -B research/evidence-workspace/pilot.py deterministic
python -B research/evidence-workspace/pilot.py simulate
Offline actual receipt replay: python -B research/evidence-workspace/pilot.py verify < receipt.jsonl.
CPU run is explicit commit marker [run-workspace-cpu] on the research branch;
the independent verify job runs for relevant changes, not inference.

## Observed outcome

Run 46508504115 complete, all 18 cells, 18 actual local calls, no lookup
selected by Phi4. Full/scoped/adaptive prompt tokens 5793/2637/2453;
raw correct 2/6,2/6,3/6; guarded 2/6 each; false ALLOW 0/1/2;
unsupported ALLOW 0/1/3, blocked by deterministic verification.
Ideal deterministic controller recovers all decisions, but cumulative
row bytes 4720 vs 3462 scoped. No model incremental value on these typed
cases; shorter context alone is not an accuracy or efficiency guarantee.
Exact original archive, independent replay and limitations:
research/runs/20261130-duckdb-evidence-workspace.
