# T-Decision pair selection on frozen retrieval packets (#166)

Run [46985234923](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/46985234923), SUCCESS; exact execution source a39b42ff3cce684aed6471931d7bcaeb141070f9. Artifact 15662970733 ZIP SHA256 5bb4e9a664cf807c548c97e60fb199fbc41e1fa1aecfbb061a3789999dbf51e1; downloaded ZIP and all 15 original members independently checked. Primary verifier byte-identical; independent.py independently reconstructs candidate pairs, raw logprob distributions, physical journal and outcome counts.

Public synthetic inputs only, same SS #392 archived packets already checked into phase A, exact hashes in receipt. 17 queries (eight authored bilingual pairs and one absent-topic control), three retrieval arms, top five candidates, 51 packets. Eight packets have fewer than two candidates and deterministically defer; 43 logical model choices. T-Decision 0.8B Q8_0 and pinned official adapter/llama.cpp as #180. Trace confirms causal attention 0, single 2048 microbatch and flash attention enabled. No threshold fitting or production policy.

| Arm | Available | Grounded | Wrong pair | Wrong on incomplete | Valid defer | Missed available | Invalid |
|---|---:|---:|---:|---:|---:|---:|---:|
| Recall | 3 | 2 | 4 | 3 | 11 | 0 | 0 |
| Hybrid | 6 | 1 | 7 | 4 | 7 | 2 | 0 |
| Hybrid+cross | 7 | 3 | 5 | 3 | 7 | 2 | 0 |
| Total | 16 | 6 | 16 | 10 | 25 | 4 | 0 |

Historical Phi-4 Mini on same packets: 7 grounded, 25 wrong pair (19 on incomplete packets), 8 valid defer, 0 missed available and 11 invalid. T-Decision paired outcomes: 21 improved, 5 regressed, 10 both correct, 15 both incorrect. Absent topic: T-Decision 3/3 valid defer vs historical Phi-4 1/3. Eight deferrals are structural, not neural decisions. Direct comparison is historical, different prompt rendering/output grammar, not a simultaneous speed or architecture ablation.

Deterministic top-two+DEFER control (frozen before reading model outcomes in #166 comment 7360845116) grounded/wrong/valid defer: recall 1/8/8, hybrid 2/15/0, hybrid_cross 4/13/0. Always DEFER: 35 valid deferrals, 16 missed available, zero useful pairs. Thus aggregate correctness (T-Decision 31/51 vs Phi-4 15/51) is insufficient to establish utility. English 3/10 grounded available vs Russian 3/6, differing retrieval pools prevent a controlled language comparison. Native Russian queries with English evidence, not the phase A matched translation experiment.

81 physical forwards, 38 full-vocabulary retries in 43 model choices; 23940 physical prompt tokens, 81 generated tokens; 186.259 s summed call latency, 212.35 s client wall. Client peak RSS 1122804 KiB excludes server; no measured full-process peak. Median label mass .003054; calibration and readout efficiency remain unresolved. No model decision threshold or new backend adopted.

Disposition: positive selective-deferral/typed-output signal, negative for increased grounded pair count. No model qualification and no mandatory filter. Follow-up hypothesis: preserve retrieval candidates and provide typed sufficiency as advisory, separate from candidate selection; use matched same downstream reasoner with/without advisory and independent complete/partial/contradictory/absent controls before claiming incremental end-to-end benefit. Compare against always-defer and deterministic top-two; measure useful grounded choices and false decisive jointly, not aggregate accuracy. This is a tiny reused synthetic diagnostic with no production-scale cost or reliability claim.
