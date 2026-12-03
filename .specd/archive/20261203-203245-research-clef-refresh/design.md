# Design: research-clef-refresh

## Non-goals

No production gate, source deletion, new credentials, subscription, deployment, paid overage, private egress or threshold fitting.

## Affected areas

- `research/evidence-workspace/clef_refresh.py` — reuse public refresh request, conservative decision policy and existing transport.
- `research/evidence-workspace/test_clef_refresh.py` — identity, quota, replay, malformed response controls.
- `research/runs/20261203-clef-refresh/` — bounded receipts and result.

## Approach

Two fixed model selectors, 11 residual requests each, identical state and question, three deterministic replays each. Existing account and usage checks; conservative free allocation reserve, bounded requests and responses, no context truncation, no retry after ambiguous call. Hosted revision UNKNOWN. Compare all routes against prior exact-only and CPU observations. Never treat model output as authority. Preserve raw receipts, exact request hashes and explicit partial status. Independent count replay. If safe reuse exists, later test downstream usefulness, not production admission.

## Key decisions

Reuse the existing Cloudflare REST transport. No new framework. Run in private scratch, clean checkout, fixed batches.

## Trade-offs

Tiny author-labeled cohort; hosted model versions cannot be pinned; no controlled host timing or guaranteed billing readback.

## Spec impact

No-op deltas.

## Testing

Gold isolation, exact replays, strict response validation, bounded journal, deterministic result replay.
