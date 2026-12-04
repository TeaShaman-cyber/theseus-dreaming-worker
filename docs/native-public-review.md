# Native public review operator

The existing Dreaming Worker can review verified public engineering observations using the normal Pilot2 request format. This operator bridge is deliberately read-only and currently covers the fixed R04/C15 and Birch v5/v6 historical archives; it does not ingest arbitrary repositories or private Session Search records.

## Prepare a request (zero model calls)

From the repository root with Node 22 and installed pinned dependencies:

```sh
node tools/agent/prepare-native-review.mjs | tail -n +3 > /tmp/native-review-request.json
cmp /tmp/native-review-request.json artifacts/acceptance/native-public-review/request.json
```

The two initial lines are existing archive verifier diagnostics. The bridge verifies the exact accepted Git archive identities and preserves separate scope, coverage, omissions, source locators, and hashes. The request has eight evidence items; `PARTIAL/UNKNOWN` coverage is intentional. It is an operator-prepared historical input, not authorization to consume new source data, execute automatically or persist a checkpoint. Do not pipe arbitrary private input to this CLI.

## Read the actual review

[Operator findings](../artifacts/acceptance/native-public-review/operator-review.md), [request](../artifacts/acceptance/native-public-review/request.json), [sanitized result](../artifacts/acceptance/native-public-review/result.json), [admission](../artifacts/acceptance/native-public-review/admission.json), and [run receipt](../artifacts/acceptance/native-public-review/run-receipt.json) record the single manual #211 run. The two configured free routes are historical experimental parameters, not defaults or a recommendation to reuse them. Free pricing and quota were checked immediately before dispatch; no debit verification. Do not repeat this historical run to verify it. Local proposal-schema and provenance replay is sufficient to check the recorded artifact; raw provider streams are not retained by the existing Pilot2 CLI.

A future distinct admitted run can use the existing `tools/agent/run-pilot2.mjs` with explicitly approved public input and two distinct configured routes, bounded time and output limits, and independent verification of cost/egress. Preserve the result and all failures separately; the example route configuration is not production routing. This run returned PARTIAL, not durable completion or acceptance authority. The model's fact and uncertainty claims still need evidence review.
