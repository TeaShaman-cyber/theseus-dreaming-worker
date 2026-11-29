# OpenRCA fixed-byte evidence budget

Issue #97, preregistration 7260575624. Hosted run 46295960142 SUCCESS at exact execution SHA 1a640072ea4f0538c5bb7e198b9f3d0b9c39d6f4. All 11 ZIP digests verified against GitHub metadata. Same pinned CC BY-NC telemetry, no raw data redistributed. 105,677,373 valid spans, 322 invalid, 47,335,011 JDBC target observations; 12,791,431,243 bytes downloaded across temporary runner jobs, 442.94 summed seconds. No model calls.

Fixed UTF-8 JSON byte budgets including array delimiters. Longest whole-card prefix, no skipping an oversized higher-ranked card. Ranking and inputs unchanged. Exact prior curve parity for every row/arm, metric parity with initial run, exact input hashes and span counts. Each exact count falls within bounds independently computed from the old coarse curves.

Prior-start-time baseline (not proven real-time ingestion availability), all 51 windows:

| Bytes per query | M | T | D | MT | MTD |
|---:|---:|---:|---:|---:|---:|
| 1024 | 3 | 19 | 11 | 8 | 6 |
| 2048 | 7 | 21 | 11 | 15 | 15 |
| 4096 | 10 | 22 | 11 | 21 | 21 |
| 8192 | 17 | 22 | 11 | 26 | 33 |
| 16384 | 33 | 22 | 11 | 36 | 43 |

Primary 4096 B M vs MTD: 10/51 vs 21/51. T reaches 22/51; fusion not uniformly preferable. At 8192 B MTD 33/51 vs M 17/51; at 16384 B 43 vs 33. Excluding discovery day at 4096 B M 9/45, T 19/45, MTD 18/45; at 8192 B 14,19,28; at 16384 B 30,19,38. Five windows lack prior reference coverage. Byte budget is not a token budget; counts measure retention of recorded component, not diagnosis accuracy. Same evaluation corpus, no out-of-domain generalization. Do not select deployment policy from this experiment alone.

Offline replay from repository root:
python3 -B research/openrca/verify_budget.py research/runs/20261129-openrca-budget research/runs/20261129-openrca-trace research/runs/20261129-openrca-telecom
Compare stdout with aggregate.json. Check SHA256SUMS in archive. Original executable discovery source remains in issue 97 comment 7260131443; current slice.py contains only scoring functions; batch.py is the supported entrypoint.
