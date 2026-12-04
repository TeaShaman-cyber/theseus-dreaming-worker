# Design: research-refresh-packet-binding

## Non-goals

No source-support inference by parser, semantic repair, canonical memory,
production gate, private egress, paid route, or automatic fallback.

## Affected areas

- `research/evidence-workspace/public_refresh_packet.py` — deterministic packet binding and historical diagnostic.
- `research/evidence-workspace/test_public_refresh_packet.py` — fail-closed and archival controls.
- `research/evidence-workspace/public_refresh_hosted.py` — opt-in action/claim-only research protocol, preserving old wire/receipt identity.
- `research/runs/20261204-refresh-packet-binding/` — frozen plan, offline diagnostic and prospective comparison.

## Approach

First reproject all 22 previously completed outputs, independently verify
frozen request and final hashes, preserve original raw suffix and action/
claim spans. Only an unambiguous single line with exactly two separators
can be retrospectively segmented; ambiguous or truncated outputs remain
unbound. The result is a diagnostic, never a recovered supported proposal.
For a prospective paired control, replace only the v2 system prompt's
source-marker requirement with a single action/claim line. Keep prior and
incoming state, output ceilings, temperature/reasoning profile, routes,
transport, and frozen action/content rubric. Bind exact packet source IDs,
roles, text hashes and locators from the validated roster, not model text.
Mark support UNASSESSED. Preserve separate semantic judgment, no invented
source references. Retain the same 2000-character format constraint as
the original parser; never truncate output. Use no additional LLM serializer.
Repeat all eleven residual tasks per generator only in this diagnostic;
no claim of independent held-out validation. Stop admissions on refusal
or incomplete transport and preserve actual partial status.

## Key decisions

Packet custody is not proof of claim support. Old citations are not
silently corrected. Research routes remain within user-confirmed NIM
developer access and current Nous zero-price catalog. No cost debit claim.

## Trade-offs

Reused, correlated author-labeled cohort. Historical comparison is not
a simultaneous controlled trial; provider revisions may differ. Separate
structure and substantive rubric, not a new relaxed admission criterion.

## Spec impact

No-op deltas.

## Testing

Exact input and request identity, lossless field extraction, rejected
ambiguity/truncation, unchanged old receipts, no support admission, source
roles, and local transport projection/readback.
