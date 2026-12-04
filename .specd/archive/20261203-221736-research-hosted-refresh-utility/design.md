# Design: research-hosted-refresh-utility

## Non-goals

No production change, new paid route, private data egress, memory admission, tool calls, retry or automatic failover.

## Affected areas

- `research/evidence-workspace/refresh_hosted_transport/` — pinned MIT transport primitives, isolated from production.
- `research/evidence-workspace/public_refresh_hosted.py` — public-only frozen request dispatch and receipt classification.
- `research/evidence-workspace/test_public_refresh_hosted.py` — local transport and generation-limit controls.
- `research/runs/20261203-hosted-refresh-utility/` — sanitized provenance, results and limitations.

## Approach

Reuse the donor WireDebug, DeadlineReader, ResponseWindow, StreamEvidence and ResponseJournal at the exact Model Usage Lab revision. Preserve license and original file digests; only import isolation changes. Use existing #190 fixture/rubric and v2 system/user text without CPU-only grammar. Super retains prior tested 131072 max_tokens and high reasoning, temperature 1/top_p .95. Solar uses fresh literal free-route catalog ceiling 131072, zero prices, provider defaults. Neither has a lowered thinking budget. The maximum is a ceiling, not a required output length. A single explicit model/case dispatch writes a private durable reservation before POST; no replay of reserved attempts. Reuse 120/3600/3720-second response deadlines and 32 MiB capture, plus separate socket timeout. Connect/write remain outside the header/body hard deadline proof. Distinguish HTTP refusal, missing DONE, interrupted stream, length finish, empty final, unexpected model, format and semantic quality. Keep raw streams/reasoning in private local custody, publish only public evidence-linked final candidates and aggregate usage, hashes and status. Missing usage is unknown. Same source/rubric across providers, profile differences explicit; no inference on exact repeats or gold in prompts.

## Key decisions

Transfer mechanisms, not DeepSeek Harness or production settings. No threshold fitting, no retries after refusal, no claim of end-to-end wall-time savings from replay.

## Trade-offs

Hosted checkpoint and billing may remain unknown. Provider-native limits still exist. Long streams may exceed explicit operational custody/deadline bounds; those are incomplete attempts, not semantic failures.

## Spec impact

No-op deltas.

## Testing

Donor integrity, synthetic long SSE, missing terminal, length, error, partial custody and deadlines, exact roster and private reservation, provider-specific settings and source binding.

## Observed transport correction

The first Super request completed at 69.748s with stop/DONE and 8093
reasoning tokens, but the provider reported a different backend ID.
Preserve the original strict receipt; projection v2 separates reported
identity from completion without asserting an alias or checkpoint.
The direct Python Nous catalog probe returned HTML HTTP403, whereas
the established native curl client returned HTTP200. No Solar POST was
dispatched. Solar uses the known native curl route without identity
spoofing, retry, redirects or credential changes. Reuse the same SSE
decoder, final journal and readback. The small curl adapter applies native
connect/total clocks and polls header/body phase deadlines (50ms polling,
not a hard realtime guarantee); raw body and header custody remain
private. Only sanitized metadata and public candidates enter Git.

## Provider-specific terminal evidence

Solar returned HTTP200, clean curl exit, complete SSE framing, stop and final
usage but no DONE. See Hermes Agent #90848. A narrow Nous-only predicate
recognizes clean EOF after stop with complete final usage and no later
content/error; it never synthesizes a sentinel. Preserve original v1/v2
receipts; v3 projection and local controls are separate. Two pilot calls
complete the transport calibration; the remaining 20 planned model calls
are unstarted. Neither pilot passes the frozen content/format rubric.
