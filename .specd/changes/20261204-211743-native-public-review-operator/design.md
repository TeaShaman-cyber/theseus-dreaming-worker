# Design: public native review operator

## Approach

Reuse prepareSources and deterministic exact lookup report. Verify reconstructed packet and exact property report against fixed accepted Git blob bytes; preserve every scoped observation, source digest, omission, and the two exact property receipts. Convert each to EvidenceItem with immutable Git locator and SHA256 of exact text. Keep PARTIAL/UNKNOWN coverage; archived public evidence is not current complete Session Search. Stable packet ID and task; existing Pilot0 verifies packet shape, existing Pilot2 handles independent model passes and validates proposal provenance. A read-only operator preview does not accept or persist a checkpoint. Keep original packet, derived request and separate provider results. Report deterministic facts without model re-interpretation; task asks for concrete next checks and limits, not invented scientific support. No automatic reuse/skip, no new authority or runtime source acquisition.

One manual bounded run of existing Pilot2: two explicitly named free OpenRouter catalog routes (different configured model families), each price zero and quota sufficient at preflight, one call per route, no retry/fallback. No claim of actual weight independence or financial debit without evidence. Freeze request and routes before run, unique private capture path, never resend on ambiguous outcome. Archive public sanitized result and human-reviewed claims. Native current source still accepted fixed history; no freshness claim.

## Affected areas

- `tools/agent/prepare-native-review.mjs`
- `test/native-public-review.test.mjs`
- `docs/native-public-review.md`
- `artifacts/acceptance/native-public-review/`

## Testing

Exact source and text hash identity, all scopes and omissions preserved, deterministic request replay, existing Pilot0 and checkpoint admission preview (unavailable means no calls), existing full JS tests, actual two-family result with honest partial failure and semantic review. No new dependencies.
