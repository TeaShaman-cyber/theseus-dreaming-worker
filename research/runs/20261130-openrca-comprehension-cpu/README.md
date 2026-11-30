# OpenRCA paired representation comprehension: hosted CPU arm (#155)

- Executed source: 218dc2d67ddb5efd8a1adc6a7568ae6f2619864c.
- GitHub Actions run [46498252311](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/46498252311), attempt 1, success.
- Artifact 15413839650, 4637 bytes, SHA-256 5a8f78f2ee538197b46d96f0d35ed674ecf6f69611802ff0361e1ccbca7e5158 independently verified before extraction; all six payload file hashes matched.
- Model Qwen/Qwen2.5-0.5B-Instruct at 7ae557604adf67be50417f59c2c2f167def9a775, seven exact model/tokenizer file hashes match the pre-existing Model Usage Lab #25 receipt. Native chat template, CPU FP32, four threads, greedy, seed 7, no grammar or repair. No model inference API or persistent weights.
- Same frozen six packets / 24 questions as #155, same messages in both API and CPU protocols (verified for all 12), 256 output token cap. All 12 generations stopped naturally.

| Arm | Valid packets | Strict item credit | Prompt tokens | Generated tokens |
|---|---:|---:|---:|---:|
| Verbose | 0/6 | 0/24 | 2819 | 344 |
| Compact | 0/6 | 0/24 | 2428 | 253 |

Input reduction 391/2819 = 13.87%, including the shared prompt and questions. Output length is not evidence of efficiency: both arms rejected all responses. No length stops; 11 responses contained Markdown fences and the remaining response contained nested/non-scalar answers. Raw responses also show missing questions, incorrect field binding and incorrect missing-value handling. Rejection is not proof of zero underlying semantic understanding. No evidence of representation-quality equivalence or benefit of deploying this model. The observed reduction in prompt tokens alone is real; no meaningful model-quality comparison can be claimed from zero admitted answers.

Process wall time 118.21 s (GNU time), maximum RSS 3435136 KiB. Header and summary independently verified with Python and the existing JS strict scorer; 12 message hashes and every paired outcome agree. Original artifact bytes and manifest were read back independently, not regenerated. Reproduction without inference from repository root: python3 -B research/openrca/run_cpu_comprehension.py --verify < research/runs/20261130-openrca-comprehension-cpu/receipt.jsonl

Next research hypothesis: isolate a single question and minimal scalar/choice output, counterbalance candidate order as in Model Usage Lab #25; compare against deterministic oracle and random/fixed choice controls, not post-hoc repair of this run. Separate output-format effect from scope and evidence selection. Do not introduce a model for deterministically answerable fields in production.
