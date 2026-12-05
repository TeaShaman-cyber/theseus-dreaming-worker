# Design: canonical-public-admission

## Approach

Keep exact candidate byte approval and strict existing schema parsing.
Derive canonical evidence order by ASCII sourceRef (unique), with
validated fixed field order; recompute packetId from that exact array.
A permutation or original packet label cannot create new work. Python
preparation emits this same order. Verify the one actually admitted
public packet retains the exact previous work identity and receipt;
other historical exploratory inputs were not durable admissions.

Record the expiry of a fresh provider catalog at retrieval, not at
route construction. Wrap the physical inference adapter with a final
clock/deadline guard. If authority expired after START, refuse dispatch.
The existing runner conservatively records a local callback exception
as unresolved execution; do not claim a provider responded or retry.
This leaves the existing attempt budget conservative and unchanged.

Clarify title prefixes, LEDGER_DATABASE_URL and distinct model families
with a route configuration example. No unattended source access.

## Affected areas

- `tools/agent/prepare_history_public_packet.py`
- `tools/agent/run-history-public-packet.mjs`
- `test/history-public-admission.test.mjs`
- `test_py/test_history_public_packet.py`
- `docs/history-public-selection.md`

## Testing

Red/green canonical permutation and property-order equivalence, exact
digest requirement, expiry guard refuses physical dispatch; public
preparer canonical ordering. Replay actual preserved Neon work with zero
inference and compare exact report. Existing repository QA and SpecD.
