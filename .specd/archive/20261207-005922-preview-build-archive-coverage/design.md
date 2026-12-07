# Design: preview-build-archive-coverage

## Affected areas

- `api/pilot.ts` — exact Preview handler entrypoint.
- `tools/build/build-vercel-preview.mjs` — lock-pinned standalone bundle and raw request stream configuration.
- `vercel.json` — Preview function routing and deployment configuration.

## Approach

Keep the already implemented executable boundary intact. Extend the existing deterministic SpecD diff gate to protect these exact paths; do not broaden permissions or alter request semantics. The prior implementation archive remains immutable. No-op deltas avoid modifying the canonical spec while the separate live acceptance change remains open.

## Testing

The new exact-path regression fails for all three paths before the gate fix and passes afterwards. Run existing isolated bundle HTTP POST test and exact Git diff coverage against current main. Live deployment, inference and hosted review are not part of this local archive.
