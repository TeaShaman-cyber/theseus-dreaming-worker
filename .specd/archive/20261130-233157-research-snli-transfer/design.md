# Design: research-snli-transfer

## Non-goals

No production stage, real history, authority changes, paid API, model ranking or claims of contamination-free testing.

## Affected areas

- research/evidence-workspace/snli/: separate CC BY-SA 4.0 selected data and provenance.
- research/evidence-workspace/select_snli.py: deterministic exact-parquet sample reproduction.
- research/evidence-workspace/snli_transfer.py: matched requests, score and replay via existing relation protocol.
- research/evidence-workspace/test_snli_transfer.py: independent label/selection/receipt controls.
- .github/workflows/evidence-workspace-cpu.yml: explicit new branch and marker.
- research/runs/20261201-snli-transfer/: original receipt and derived score, archive replay.

## Approach

Pin exact public dataset revision and Parquet SHA. Hash physical zero-based row index with preregistered seed, first 10 per valid label, no other exclusion. Preserve original premise/hypothesis/label and row indices, attribution and license separate from code. Map premise to evidence and hypothesis to claim, 0 entailment/S, 1 neutral/N, 2 contradiction/C. Add identical common assumed-true NLI framing to both previously frozen prompts; scope and role metadata are synthetic, not source authentication. Original vs insufficiency-first on all 30 cases; alternate order, same SCNX grammar and pinned Phi4 CPU, 60 calls max, existing preflight token and elapsed limits, no retries. No eligibility exclusions since labels concern textual entailment. Score all classes and paired errors, tokens, failures. Existing frozen relation protocol, no duplicated transport. Compare independent label-based score, archive exact request identities and original receipts.

## Key decisions

Select before sample inspection and freeze before model calls. No posthoc modifications or repeated runs after seeing scores. Use the existing CPU runner (20min cap), no new service. External labels independent of our authorship, not necessarily absent from model training.

## Trade-offs

Balanced tiny sample is not a representative estimate of population accuracy. Annotation disagreement and domain shift remain possible. No conclusions about source truth or actual Dreaming corpus.

## Spec impact

No-op deltas; preserve bounded failures and evidence provenance.

## Testing

Red/green, deterministic selection and labels, receipt and independent scoring, existing native QA and exact replay.
