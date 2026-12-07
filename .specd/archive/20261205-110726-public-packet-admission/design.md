# Design: public-packet-admission

## Approach

Emit acceptedNewEvidence=false for every prepared request. Fetch the
canonical allowlisted GitHub API using anonymous GET with bounded timeout
and no operator token. Public evidence is thus read with public access
at retrieval time, not merely inferred from a cached visibility flag.

Add a bounded operator composition: verify an independently supplied
exact SHA-256 of candidate bytes, parse the existing request schema,
reject already admitted requests, verify public issue/comment locator
shape, bounded excerpt sizes and exact evidence digests. Freeze the
content identity (existing work identity, fixed analysis version). Explicit
admission of a nonempty public packet is an operator decision, not a
claim that the source corpus is complete or that any hypothesis is true.
Use existing runPooledDurablePilot2, Postgres journal and completion store
without modifying their semantics. Probe with zero invocation budget
before checking any model catalog. If work is already completed, return
the verified completion; if partial, only the untried eligible missing
perspective can execute. No automatic retry of unknown outcomes. New
work uses a fixed total attempt cap of four and explicit per-invocation
budget up to four. Free model candidates must be explicitly configured,
use known existing proxy routes, and pass fresh exact zero pricing
catalog checks; no paid fallback. No new route credential, no secret
output, no new storage authority. A different evidence packet is not
deduplicated merely by overlapping some sources; source-level admission
and scheduler remain separate.

## Affected areas

- `tools/agent/prepare_history_public_packet.py`
- `tools/agent/run-history-public-packet.mjs`
- `test_py/test_history_public_packet.py`
- `test/history-public-admission.test.mjs`
- `docs/history-public-selection.md`

## Testing

Red/green regression for candidate acceptance and anonymous source read.
Test exact digest and evidence validation, unaccepted/empty inputs,
free-route catalog policy, zero-invocation replay and blocked outcomes
using actual pooled runner with the existing test-store pattern. Run
existing Python/JS suite and native SpecD validation. Verify real
prepared packet with no inference. Live journal acceptance is separate
and must use an existing explicitly authorized lab target.
