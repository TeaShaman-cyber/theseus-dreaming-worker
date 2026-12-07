# Design: public-hypothesis-readback

## Approach

Read a bounded UTF-8 JSON envelope from standard input with the exact
candidate string, plus optional explicitly configured routes. Retain the
explicit digest argument and invocation bound. Reject invalid envelope,
unexpected arguments and oversized input. Do not open a caller-provided
path in the CLI. The caller retains file custody and chooses stdin.

In readback mode require zero inference budget. Read the existing pool
journal with the exact admitted input; replay its hash chain and proposal
provenance via the existing verifier. Read the independently verified
completion, compare with the existing pool completion projection when
applicable. Fail closed on inconsistent state, no mutation or recovery.
Return verified candidate proposals with route, attempt identity, proposal
fingerprint, receipt and source refs, plus typed failures and explicit
partial/complete/unknown status. Do not expose reservation owner token
or original evidence text. Empty input and unavailable storage are not
absence of hypotheses. No model call and no external delivery in this tool.

## Affected areas

- `tools/agent/run-history-public-packet.mjs`
- `test/history-public-admission.test.mjs`
- `docs/history-public-selection.md`

## Testing

Red/green tests for stdin bounds, invalid envelope, partial readback and
inconsistent completion. Test with existing actual pooled execution and
test store, verify no writes or model calls during report. Read actual
prior public work from existing laboratory Neon without inference and
compare exact validated proposal/receipt. Run repository QA and SpecD.
