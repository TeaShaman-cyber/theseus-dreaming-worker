# OpenRCA Telecom metric evidence retention

Issue #97, scope approved by maintainer. Workflow run 46293736401, exact execution SHA d115f7c176b5b960d98cd94a2e29719dc5bec7bf. All 11 daily jobs succeeded on standard public ubuntu-24.04 runners. Observed first runner free 88 GiB on 145 GiB filesystem, memory 15701 MiB. Downloaded only metric files and labels from pinned mirror; raw data was confined to TemporaryDirectory, not uploaded or committed. Original data CC BY-NC 4.0; mirror's MIT tag does not supersede it.

Frozen median/MAD detector carried from discovery day, rank budgets 1,3,10,20,50 and full candidate set, retrospective outside-window vs causal prior-only baseline. 51 queries on 11 dates, 6,260,685 metric values, 443,679,801 downloaded bytes including repeated labels, sum per-day elapsed 60.48 s. No model calls. First-day top-10 parity with local discovery confirmed. Archive ZIP digests independently verified against GitHub's artifact metadata before extraction. These aggregate summaries contain no raw metric values or incident labels.

| Mode | Top 1 | Top 3 | Top 10 | Top 20 | Top 50 | Full eligible |
|---|---:|---:|---:|---:|---:|---:|
| Retrospective | 1/51 | 7/51 | 15/51 | 22/51 | 47/51 | 51/51 |
| Causal | 1/51 | 5/51 | 11/51 | 18/51 | 43/51 | 46/51 |

Excluding already inspected discovery day: 45 queries. Top-10 retrospective 14/45; causal 10/45. Top-50 retrospective 41/45; causal 38/45. Full retrospective 45/45, causal 41/45. Causal no eligible components in 5/51 windows. Full coverage is candidate retention, not diagnostic accuracy; ranking by maximum deviation is insufficient. Retrospective uses future observations; cannot claim online performance. Bytes refer to compact serialized cards, not tokens. No proof of mirror equivalence to original Drive telemetry. No trace/log or fresh neural inference here. Next experiment should preserve coverage and add resource-specific/topological evidence, with fixed comparisons on other system(s) before selecting rules. Do not qualify top-k truncation as a production evidence gate.

Reproduce offline summary validation: python3 -B research/runs/20261129-openrca-telecom/verify.py. Full replay: branch-scoped workflow at executed SHA or pinned manifest via batch.py. Six focused tests passed on each runner. Artifact ZIP digests in artifacts.json, extracted summaries and aggregate pinned in SHA256SUMS. No claim of independently re-executed all daily calculations on a second runtime.
