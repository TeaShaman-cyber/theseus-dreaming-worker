# Public knowledge refresh — initial System 1 comparison (#190)

Frozen 14 scoped tasks from 16 public records, including prior derived
knowledge from #134. Seven material updates and seven reuse labels,
including three constructed exact-source replays. Labels are author-assigned
before inference, not independent gold. The decision concerns one knowledge
item; no event deletion or automatic knowledge admission.

## Execution

Both initial v1 runs stopped before question seven at the 1024-token research
budget. See partial-v1 for original receipts and exact archive identity.
V2 changes only the budget to 1792, leaving all source texts, prompts,
labels and model pins unchanged. Execution commit:
1ea9ba7313c36e86008bc030b3adea2b78161bc1.

- Hindsight run 47190663374 SUCCESS; artifact 15766343464, ZIP SHA256
  c86ec0f82fd733ea51af5e6cc83bc82b82e66dc38d5dd59c6be6272ee6a1fc6e.
  Nine original members byte-identical.
- T-Decision run 47190663425 SUCCESS; artifact 15768257757, ZIP SHA256
  b7ecdf6217e993037d1eaf213fdb2b1457269c3d34ec8ea82bd8b02dbb662c7e.
  Fifteen original members byte-identical.

Primary receipt replay and independent probabilities, journal and counts
audit PASS. Partial v1 is not aggregated with complete v2.

## Results

| Strategy | Safe reuse | Missed review | Correct review | Unnecessary review | Deep reviews routed |
|---|---:|---:|---:|---:|---:|
| Always review | 0 | 0 | 7 | 7 | 14 |
| Exact identity | 3 | 0 | 7 | 4 | 11 |
| Hindsight | 3 | 0 | 7 | 4 | 11 |
| T-Decision | 7 | 2 | 5 | 0 | 5 |
| Label oracle | 7 | 0 | 7 | 0 | 7 |

Hindsight has zero additional safe reuse; eleven logical and physical
decisions, 8303 input tokens, zero output, 37.563 s summed request
latency, 42.30 s client wall, longest prompt 1067 tokens.
T-Decision adds four safe reuses but misses two material changes; eleven
logical and physical decisions, 8051 input tokens, 11 generated tokens,
21.644 s summed request latency, 25.49 s client wall, longest prompt 1044.
Separate hosts and model runtimes; not a controlled performance comparison.

False reuse:
- math-postmerge: pending checks became verified SUCCESS for the same
  main revision. REUSE 0.481077 vs REVIEW 0.479523.
- cost-new-evidence: measured cross-generation content reuse adds relevant
  evidence to the operational-cost hypothesis, without establishing
  current interactive latency. REUSE 0.559906 vs REVIEW 0.244296.

Hindsight routes both correctly but adds no savings. A conservative
agreement rule requiring both to choose REUSE would yield no semantic
reuse on this roster. Do not select or tune a confidence threshold using
these outcomes. Both models fail to demonstrate safe incremental reuse.

## Limits and disposition

Deep review counts are routed/counterfactual, not observed downstream
generative executions. No net monetary, token or wall-time savings
demonstrated. Hindsight adds cost without avoiding work; T-Decision
cannot be admitted as a skip gate under the zero-missed-update criterion.
The downstream baseline and broader candidate comparison remain open in
#190. First test meaningful alternatives or a deterministic scope/status
guard on a new frozen cohort; do not treat this reused tiny diagnostic as
a qualification dataset. No production, private egress or paid calls.

Replay: run the existing primary verifier with the backend environment
and each receipt on stdin; independent.py takes no arguments and
reproduces audit.json, including the two partial histories.
