# Design: research-clef-sufficiency

## Non-goals

No production stage, deployment, credential changes, private history, paid overage or authority.

## Affected areas

- research/evidence-workspace/clef_sufficiency.py: fixed bounded REST protocol and offline scoring.
- research/evidence-workspace/test_clef_sufficiency.py: exact request, envelope, probability and receipt controls.
- research/runs/20261201-clef-sufficiency/: evidence and replay.

## Approach

Reuse exact prior joint questions and text state on 36 authored cases. Model selector clef-flash then clef; preserve raw response and argmax independently of provider confidence. Fixed existing credential-injecting proxy; single account, no secrets read or stored. Preflight daily usage and subscription inventory; conservative cost budget and no retries, stop on any transport/shape/usage failure. At most 72 requests, 36 per model, small inputs only. No threshold tuning. Preserve request hashes, model aliases, raw distributions, usage and latency. Score using same full+S/C policy, otherwise DEFER. Hosted alias revision unknown, analytics may lag; no claim exact model weights or verified invoice. Different runtime from Hindsight, no controlled speed ratio. Reused sample is diagnostic only.

## Key decisions

No new service or token. Use direct REST rather than unnecessary Gateway. Strict probability validation; no assumption of confidence semantics.

## Trade-offs

Small reused sample and unpinned hosted revisions. No qualification.

## Spec impact

No-op deltas.

## Testing

Red/green, offline replay, strict request identity, envelope and distribution rejection, partial handling.
