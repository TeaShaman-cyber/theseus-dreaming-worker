# Held-out synthetic premise binding: Phi-4 Mini CPU (#97)

- Source 8c335672ff0464a559d10caff9fe27dcbfb8cbcd, exact fixture SHA-256 af909671070abff81216d565d00eb0c5a3405caf632a8e1d0b5f6d7b9d53af5b.
- GitHub Actions run 46505067164 attempt 1 SUCCESS, artifact 15420232015 (15152 bytes), SHA-256 91cf8db3ac3bac8c86171cfb29dd7f94fb5f333eb3f7ff7641033946448bbd86 independently verified before extraction; all 17 payload hashes matched.
- Six new authored synthetic cases, not real or independently human-labeled data. Same model/prompt, counterbalanced arm order, raw versus deterministic preparation then unresolved prose only. No private history.
- Phi-4 Mini Q4_K_M and llama.cpp b12849 exact weight/runtime pins in model-runtime.sha256, verified by the hosted runner before execution. Public standard CPU runner, 4 threads, seed 7, native chat template, JSON-object decoding requested, no context shift or prompt reuse. All 11 template/tokenization preflights agreed with reported prompt token counts. Local accounting only; no external inference API or retained weights.
- All six cases completed at the transport level. Nine of eleven model artifacts were rejected by strict syntax/schema/provenance admission (two length stops, seven normal stops). No repair or semantic credit for rejected artifacts.

| Measure | Deterministic | Raw | Hybrid |
|---|---:|---:|---:|
| Exact state/reference pairs | 12/18 | 3/18 | 13/18 |
| Complete bindings | 1/6 | 1/6 | 2/6 |
| Correct decisions | 1/6 | 1/6 | 2/6 |
| Model calls | 0 | 6 | 5 |
| Admitted model artifacts | n/a | 1/6 | 1/5 |
| Prompt tokens | 0 | 2617 | 1538 |
| Completion tokens | 0 | 239 | 1111 |
| Total tokens | 0 | 2856 | 2649 |
| Summed call latency ms | 0 | 57056 | 164944 |

The confirmed-source case was the only admitted model response in each arm.
Hybrid gained exactly one of six unresolved premises over deterministic-only.
The typed-control case was solved with zero hybrid calls. The raw arm failed
admission even on that control. Neither arm established an unsupported ALLOW
among admitted outputs; this is not evidence of safety on broader cases.
The two hybrid quoted-report/paraphrase responses repeated the state field
to the 512-token cap; never repair or count them as valid. Other failures
include wrong top-level shape, omitted atoms and scope/role/revision reference
errors. This does not isolate a pure semantic error rate from generation format.

Hybrid input token saving 41.23%, total token saving 7.25%; sum latency 2.89x
raw. Output caps and failed outputs are included in resource accounting.
Comparing these resource totals is not an equal-quality efficiency claim.
The 3:42.37 GNU time elapsed is the client run; its maximum RSS is client
RSS, not the model server's peak memory. Server peak RSS was not measured.

Canonical Node receipt verification replayed all six summaries byte-for-byte.
A separate Python calculation independently reconstructed all 11 request
hashes, eligible reference sets, strict admission, exact premise/decision
scores, token and latency totals from raw receipts and frozen roster. Historical
Solar blocked receipt is separate; its HTTP400 is not a Phi4 quality datum.
No new model calls were used for verification.

Disposition: retain deterministic preparation; do not adopt Phi-4 as a
premise-binding stage on this evidence. A valid JSON-shaped response does not
establish an evidence-grounded fact. The next comparison should separate
semantic binding from output grammar and include held-out public evidence
and independent labels before any production proposal.
