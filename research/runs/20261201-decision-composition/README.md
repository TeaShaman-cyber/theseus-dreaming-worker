# Matched decision composition (#166)

Retrospective diagnostic; zero new model calls. Compare the archived
independent model observations from bilingual-nli, hindsight-sufficiency,
azure-translation, translated-local and xnli-transfer. The exact manifest
hashes and all per-case outcomes are included in result.json. Existing
receipt verification is rerun; engineering inputs are matched by exact
pair digest, not only case ID; external inputs by frozen XNLI variant
hashes and request hashes. No source text redistributed.

The fixed rules were recorded before composition at
https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/166#issuecomment-7301721301.
No tuning, thresholds, new calls, calibration, or model selection.

Rules: encoder emits S/C or DEFER; judge is prior joint relation/level
policy; sufficiency keeps the encoder's decisive direction only if the
judge's level is 2; agreement additionally requires the same judge
direction. A shared wrong judgment can survive agreement. DEFER is not
proof of neutral meaning and never grants acceptance authority.
Gold N corresponds to DEFER in the benchmark policy only.

## Translated input (Azure)

Counts shown as correct decisive / false decisive / correct neutral
deferred / genuinely decisive deferred. Wrong decisive and decisive
deferred are distinct failure modes; all four counts sum to sample size.

| Dataset / judge | Encoder | Judge | Sufficiency | Agreement |
|---|---|---|---|---|
| XNLI30 / Flash | 18/3/8/1 | 12/3/7/8 | 11/1/10/8 | 11/0/10/9 |
| XNLI30 / Clef | 18/3/8/1 | 10/0/10/10 | 9/1/10/10 | 9/0/10/11 |
| Engineering18 / Flash | 11/5/1/1 | 12/1/5/0 | 11/1/5/1 | 11/1/5/1 |
| Engineering18 / Clef | 11/5/1/1 | 12/2/4/0 | 11/2/4/1 | 11/2/4/1 |
| Engineering18 / Hindsight | 11/5/1/1 | 11/1/5/1 | 10/1/5/2 | 10/1/5/2 |

On XNLI30, Flash agreement corrects three wrong judge decisions and
loses one correct decisive result; no false decisive remains on that
arm. Full Clef already had zero false decisive; agreement loses one
correct decisive. Its sufficiency-only composition introduces one
wrong decisive compared to the judge alone. On engineering18, agreement
retains all prior false decisive errors for each judge and loses one
correct decisive. Examples: actor/N (Flash), all/N and revision/N
(Clef), threshold/N (Hindsight). Shared wrong agreement demonstrates
why model consensus is not truth. The two datasets and all three
language arms remain separate in the machine-readable result.

The simulated encoder-first cascade skips judge on encoder N or tie
only for the two composition rules. On translated XNLI30, 21/30 calls
would be retained: 7246 of 10400 historical judge input tokens, 3154
skipped (30.3%). On translated engineering18, 16/18 calls retained:
5304/5971 hosted judge input tokens, 3464/3901 Hindsight input tokens.
No claim of live latency, actual billing, or equivalence under a new
sequential prompt; no skip of the research-generating LLM tested.
All archived judges already ran; actual new requests zero.

## Disposition

No production stage. The improvement on XNLI is not repeated on the
engineering diagnostic. An encoder is not a safe irreversible filter.
If evaluated later, a skipped or disagreeing case must remain
unresolved and recoverable, not be discarded. Hindsight XNLI arm
still unavailable (not imputed). Both sets are reused for this analysis;
not held out for composition, possible training overlap. Fresh
decision-critical held-out domain examples and a bounded live cascade
are needed before considering adoption. NLI annotation is not source
authority, scope, coverage, or provenance admission.

Replay: python -B research/evidence-workspace/decision_composition.py
Five focused tests include the 64-state policy table, shared-error
control, input mismatch rejection, exact archive replay, independent
set-based aggregate oracle for all fifteen arms.

## Derived counter correction

Codex identified that the original shared_wrong_decisive counter included
shared wrong relations with insufficient evidence. Count only actual
decisive agreement outcomes. Original result preserved in
result-v1-original.json; correction.json records exact hashes and changes.
All policy outputs, costs, input receipts and other metrics are unchanged.
No new inference.
