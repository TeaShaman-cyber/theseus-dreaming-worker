# Hindsight decision-model CPU diagnostic (#166)

Frozen source 8022b71d64a346a4ca5f7e4957796d9434e444bf.
GitHub Actions run 46567695851 attempt 1 SUCCESS, artifact 15449057076,
ZIP SHA256 ad8bfbf4036a8800979d141b68fb2a7cafa81846da1158581761a4619eeee16e.
Original eight artifact files preserved; model and tokenizer pinned
and verified in runner. Offline request/response replay and independent
scoring agree; independent.py and audit.json are derived locally.

Official hindsight-ai/hs-decide-1-flash, Apache-2.0, checkpoint 1127,
revision 75ac8fbc27d29b4a10a0dedc84ccfce9e71cc7f7.
1,706,030,528-byte BF16 safetensors, SHA256
ce12180edeec1a17b97f874f95d58e49cc04e7a113bc38e573f8802a467dee56.
Exact upstream serving/model files listed in model-files.sha256.
Official local DecisionModel Transformers route; torch 2.9.1+cpu,
transformers 5.16.1, CPU float32, four threads, no server.
Dependency resolver closure recorded in runtime.txt, not hash-locked
before execution; do not claim bit-identical environment reproduction.
No model weights redistributed. No paid API or private history.

Same 36 authored EN/RU cases as bilingual DeBERTa control, same premise
and hypothesis. Single typed three-option choice per request, option
order S,C,N, English instructions and criteria for both languages.
Gold absent from model request. No retries, confidence thresholds or
tuning; ties unresolved. No generated output tokens. Raw probabilities
and exact request identities retained. 36/36 responses completed.
Russian is not in the model card's eight listed languages.

| Measure | DeBERTa historical | Hindsight |
|---|---:|---:|
| Total correct | 20/36 | 25/36 |
| English | 11/18 | 13/18 |
| Russian | 9/18 | 12/18 |
| Support | 9/12 | 12/12 |
| Contradiction | 11/12 | 11/12 |
| Neutral | 0/12 | 2/12 |

All 20 previously correct DeBERTa predictions are also correct with
Hindsight; five additional cases correct, none DeBERTa-only, eleven
neither, 27/36 exact prediction agreement. Within Hindsight 16/18
language pairs agree, 12 both correct, four shared wrong.
Ten of twelve neutral cases remain false nonneutral (three support,
seven contradiction). One contradiction classified support.
No model acceptance or truth authority follows.

Resource observation: hosted Intel Xeon 6975P-C 4 CPUs, sum request
latency 24,611,494,550 ns, init 2,531,482,400 ns, wall 29.31s,
peak process RSS 4,865,048 KiB (4.64 GiB), 4,887 input tokens,
0 generated output tokens. DeBERTa ran on a different 2-CPU VM;
no controlled speed/memory ratio. Tokenizers differ.

Disposition: better than the prior encoder on this small reused
diagnostic, but insufficient-evidence handling still fails 10/12.
Do not adopt as autonomous judgment or production dependency.
A future separate comparison can use the native multi-question
mechanism (same state, distinct typed questions) with explicit
uncertainty controls and independent held-out examples. This run
tested only one typed question per forward pass, not multi-question
accuracy/efficiency. No threshold calibration from this sample.

Reproduce offline:
python -B research/evidence-workspace/hindsight_decision_probe.py verify < research/runs/20261201-hindsight-decision/receipt.jsonl
python -B research/runs/20261201-hindsight-decision/independent.py < research/runs/20261201-hindsight-decision/receipt.jsonl
