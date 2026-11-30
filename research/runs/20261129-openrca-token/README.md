# OpenRCA lossless card representation and Qwen token budget

Issue #97, preregistration 7260708856. Run 46296934715 SUCCESS, exact execution SHA bd56a4214baf956581315b9a0b4577b64355c6b1. Initial run 46296901558 cancelled due to workflow path escaping and missing tokenizer argument; no result claimed from it. All 11 final artifacts ZIP digests verified. Same pinned corpus and rankings: exact parity with previous byte experiment for every row, arm, input hash and span count. 105,677,373 valid spans, 51 queries, 11 days, 643.73 s summed per-day processing. No model weights or inference; raw data only temporary hosted runner scratch.

Qwen2.5-0.5B-Instruct tokenizer.json at 7ae557604adf67be50417f59c2c2f167def9a775, Git blob 443909a61d429dff23010e5bddd28ff530edda00, independently verified SHA256 c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539. tokenizers 0.22.2. Count entire evidence packet with schema using add_special_tokens=False; excludes task prompt, chat template and output. Compact columnar JSON stores metric fields once, retains exact numbers, component/source/rank associations, and card order. Every serialized prefix round-trips to canonical JSON equality, including numeric spelling in Python's serialization. This is lossless relative to already computed cards, not raw telemetry. Whole-card prefix stops at first overflow, no skipping. All evaluation labels excluded from packing and ranking.

Prior-start-time baseline (not verified real-time ingestion), MTD (metric+trace+JDBC) full packets 652613 vs 453804 tokens; top10 packets 188758 vs 136479 tokens, 27.7% reduction across all 51 queries. Same full/top10 candidate identities. Fixed token limits:
| Tokens | Verbose MTD retained /51 | Compact MTD retained /51 |
|---:|---:|---:|
| 256 | 0 | 0 |
| 512 | 6 | 6 |
| 1024 | 15 | 18 |
| 2048 | 21 | 31 |
| 4096 | 33 | 39 |

Primary 1024 token comparison 15 vs 18; not all budgets improve. At 1024 compact T retains 22, MTD 18; at 2048 compact MTD 31 vs T 22; at 4096 MTD 39 vs T 22. Excluding discovery day MTD 12->15 at 1024, 18->26 at 2048, 28->34 at 4096 (45 queries). No generalization beyond reused Telecom. Model comprehension of compact format and final decision accuracy NOT tested. Token counts do not equal API billing or end-to-end prompt costs. No production integration.

Verification:
- python3 -B research/runs/20261129-openrca-telecom/verify.py
- python3 -B research/openrca/verify_budget.py research/runs/20261129-openrca-budget research/runs/20261129-openrca-trace research/runs/20261129-openrca-telecom
- python3 -B research/openrca/verify_token.py research/runs/20261129-openrca-token research/runs/20261129-openrca-budget
- compare aggregate output to archived JSON, check SHA256SUMS. Independent readback validates archive identities, parity and aggregate counts; no second full re-execution of tokenization. 22 local unit/regression tests passed. Previous metric verifier additionally rejects tampered curve totals and non-LFS digests; 35 source files independently streamed, verified Git blob IDs and pinned SHA256 matched all prior receipts. No raw bytes retained on VM.
Next: test actual model comprehension of verbose vs compact on frozen labeled synthetic/public evidence with matched cards and output contract, before interpreting token reduction as safe inference saving. Then out-of-domain validation. No paid inference.
