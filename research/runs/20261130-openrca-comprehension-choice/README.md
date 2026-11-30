# Counterbalanced restricted choice on OpenRCA representations (#155)

- Source 082ef935af8723cd56778eb24e014bef0f1efa88; protocol preregistered in issue #155 comments 7290130806 and 7290185990.
- GitHub Actions run 46500817442 attempt 1 SUCCESS, artifact 15418901419, 14904 bytes, SHA-256 5d810fd9d289d6cc28fc5811d3732ecf1af54568c091754648b6633cb7a27695 independently verified before extraction. All six payload hashes matched.
- Same public Qwen/Qwen2.5-0.5B-Instruct revision 7ae557604adf67be50417f59c2c2f167def9a775, exact seven weight/tokenizer hashes and versions as previous CPU generation experiment. CPU FP32, 4 threads, seed 7. No external inference API, weights retained only in ephemeral runner.
- Frozen roster SHA-256 6a3d466e21b13fd7a49f7144917b879538f7ecb958679be2e57ac8d0f15fd7af, original fixture SHA-256 20a145756d22ba5e80bac909260295bfe6e44ff6bcdf2d26bb7b0fe2c4334313.
- 24 questions, three options in three cyclic orders, both formats, 144 actual forward passes. Single-token continuations X/Y/Z preflighted for every prompt, observed IDs 55/56/57. Read logits for those tokens only; this is a forced candidate comparison, not free generation. All 144 completed, no tied maxima.

| Measure | Verbose | Compact |
|---|---:|---:|
| Correct | 26/72 | 22/72 |
| Fixed-position control | 24/72 | 24/72 |
| Uniform random expected | 24/72 | 24/72 |
| All rotations correct | 0/24 | 0/24 |
| Same answer in all rotations (even if wrong) | 0/24 | 0/24 |
| Prompt tokens | 28583 | 23903 |
| X / Y / Z choices | 34 / 22 / 16 | 33 / 34 / 5 |

Paired discordance over 72 presentations: both correct 14, verbose only
12, compact only 8, both wrong 38. Input saving 4680/28583 = 16.37%.
Independent offline replay reconstructed all 144 request hashes, answer
identities, per-arm totals, consistency and paired discordance from raw logits.
The original summary matched the canonical verifier byte-for-byte.

Process wall time 190.67 s, peak RSS 3435868 KiB. No new generations were
needed for replay.

Disposition: no demonstrated reliable discrimination above the simple
control for this model/task; neither format has an order-stable answer on
any question. This is not a statistical equivalence or inferiority claim:
presentations are correlated, only three cyclic permutations were used,
distractors are manually chosen and sometimes easy to eliminate, and
restricted next-token choice changes both prompt scope and readout compared
with the prior free-generation arm. The findings rule out output JSON
compliance as a sufficient explanation for the observed failure, not all
other explanations (e.g. label calibration). Do not use this model as a
production semantic decoder for this task. Deterministic lookup suffices.
Preserve the measurement method and explore task-conditioned semantic
evidence on independently held-out questions, not a larger obligatory swarm.

Replay from repository root:
python3 -B research/openrca/run_choice_comprehension.py --verify < research/runs/20261130-openrca-comprehension-choice/receipt.jsonl
