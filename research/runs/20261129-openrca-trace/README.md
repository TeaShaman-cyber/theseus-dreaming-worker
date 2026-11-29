# OpenRCA Telecom trace evidence-retention comparison

Issue #97, preregistration comment 7260455897; hosted run 46295097392 SUCCESS, exact executed SHA 6c741853405453b74860b0b10d965b7239c0b85b. 11/11 daily jobs succeeded; all artifact ZIP SHA-256 values verified against GitHub metadata. Same pinned mirror 07714872ea2cec77c13f9dec17a688e9df9621d1; original data CC BY-NC 4.0, no raw telemetry redistribution. 12,791,431,243 downloaded bytes including metrics and repeated labels. 105,677,373 valid spans; 322 invalid skipped with count; 47,335,011 valid JDBC target observations. Summed per-day execution 425.60 s. No model calls, paid runners or new dependencies. Scratch confined to temporary directories on standard hosted runners.

Frozen M metric ranking; T trace source cmdb_id; D observed JDBC dsName target; MT and MTD reciprocal rank fusion (1/(10+rank)). Trace aggregation minute buckets count, mean elapsed, failure fraction by component/call type; no absent-minute imputation. D is target-side observation, not physical topology or parent-span causal graph. No full topology reconstruction. Start-time bucketing means the prior-only arm is retrospective with preceding timestamp baseline; completion/ingestion-time online availability not established. Retrospective arm uses post-window samples too.

| Variant | Retrospective top 1/3/10/20/50/full | Prior-only top 1/3/10/20/50/full |
|---|---|---|
| M | 1/7/15/22/47/51 | 1/5/11/18/43/46 |
| T | 10/24/25/25/25/25 | 9/21/22/22/22/22 |
| D | 12/12/12/12/12/12 | 11/11/11/11/11/11 |
| MT | 9/22/30/37/51/51 | 8/20/26/33/46/46 |
| MTD | 3/21/38/46/51/51 | 6/18/33/41/46/46 |

Each count is of 51 query windows (one recorded component per query). All eligible M cards and scores match original metrics run on every row and budget, with identical input hashes. Excluding discovery day: prior-only M top10 10/45, MT 22/45, MTD 28/45; retrospective 14/45,25/45,32/45. Prior-only MTD top10 cards total 402545 bytes vs M 200515, about 2x larger for 3x retained components; same candidate count is not same byte/token budget. Five windows lack preceding reference for any arm. MTD top1 not improved over MT. No inference of final RCA accuracy or token saving, no out-of-domain held-out test. Rule remains research only. Compare byte-constrained evidence and per-source stratification before adopting; eventual model experiment requires separate bounded synthetic/public data review.

Independent verifier: from repository root run python3 -B research/openrca/verify_trace.py research/runs/20261129-openrca-trace research/runs/20261129-openrca-telecom and compare output to aggregate.json. Verifies metric parity, exact input identities, row coverage, aggregate totals. No independent repeat of 105M-span computation; archived aggregate is not ground truth.
