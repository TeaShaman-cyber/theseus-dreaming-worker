# Design: refresh compression control

## Non-goals

No threshold fitting, production change, new paid route, second model judge,
or claim of independent held-out qualification.

## Affected areas

- `research/evidence-workspace/public_refresh_packet.py` and hosted runner:
  opt-in research protocol with the same parser and packet.
- `research/runs/20261204-refresh-compression-control/`: source-span audit,
  frozen plan, receipts and paired assessment.

## Approach

Verify missing source distinctions against exact character spans. Repeat all
ten residual cases, only replacing the existing 1–2-sentence/50-word
instruction with "State the actual result and relevant uncertainty." Do not
change the 2000-character parser or native 131072-token generation ceiling.
Super developer testing route only, no retry. Stop on transport refusal,
preserve partial attempts. Use frozen author rubric; assess all ten cases,
including previous successes. Compare content/format separately, actual
usage and elapsed request times; no causal claim from sequential hosted runs.
Prepare a blind assessment packet without grades or protocol labels; a
different evaluator has not yet supplied independent judgments.

## Key decisions

Same cases intentionally reused for diagnosis, not a held-out test.
Evidence completeness is not semantic correctness. Preserve source hashes,
raw output and unassessed support.

## Trade-offs

Unknown hosted weights/load; one repeated realization per case.

## Spec impact

No-op deltas.

## Testing

Exact one-factor request difference, unchanged historical request hashes,
same parser/provenance, rejected wrong route/exact replays, full QA and
archive replay.

## Observed disposition

Ten complete calls, content 4 to 8, format 10 to 8, both 4 to 6.
Two remaining semantic failures and two delimiter failures. Source spans
verified, original receipts retained, blind paired review packet and key
separated. Independent adjudication not yet executed. No production admission.
