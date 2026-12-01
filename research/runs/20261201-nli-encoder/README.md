# Dedicated NLI encoder diagnostic (#166)

Frozen execution source 0f6d86c417855e784d6bf7e9b2ad5c56c218ea58.
Public cross-encoder/nli-deberta-v3-xsmall, Apache-2.0, model revision
a150876415327c80daeff35ca6f68f5ed8cf5c24. AVX2 uint8 ONNX
(onnx/model_quint8_avx2.onnx, 87,377,068 bytes) plus exact tokenizer/config
files, hashes in model-files.sha256. Source: https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall.
No weights or tokenizer redistributed. Isolated hash-pinned CPython3.12
wheel closure in research/evidence-workspace/nli-encoder-requirements.txt;
ONNX Runtime 1.23.2, tokenizers 0.22.1, numpy 2.2.6. CPUExecutionProvider,
two threads, AMD EPYC 9554P VM. No model-serving process or paid API.

54 previously used pairs: 30 SNLI (human labels, source attribution and
license in research/evidence-workspace/snli), 12 relation and 12 insufficiency
authored pairs. Evidence is the premise and claim the hypothesis; raw
pair tokenization verified against separate encodings with CLS and SEP.
No truncation, generation, retries, or threshold tuning. Model config
maps logits 0/1/2 to contradiction/entailment/neutral. Raw argmax (ties
unresolved) and separate explicit scope/role eligibility overlay on four
ineligible authored pairs. These metadata exclusions are conditional on
provided fixture metadata, not authentication. All 54 forward passes
were executed; overlay is not an observed reduction in calls.

| Suite | Raw correct | With eligibility overlay | Contradictions found |
|---|---:|---:|---:|
| SNLI | 26/30 | 26/30 | 10/10 |
| Relation | 10/12 | 11/12 | 4/4 |
| Insufficient evidence | 8/12 | 9/12 | 3/3 |
| Total | 44/54 | 46/54 | 17/17 |

SNLI raw per class S7/10, C10/10, N9/10. Prior Phi4 results on the
same rows were 17,15,18,15 correct out of 30, with contradiction counts
10,0,5,3 respectively. This is a historical matched-data comparison,
not simultaneous execution. On authored pairs the encoder overlay
scores 20/24 versus historical unified 8/12 and guarded 11/12 (19/24);
the protocols differ, so no general superiority claim. Four false
nonneutral and four other classification errors remain after overlay.
The encoder is not a truth or acceptance authority.

54 forward passes including tokenization total 818,438,046 ns, median
14,001,573 ns, max 33,276,830 ns. Verified file read/hash, tokenizer and
session initialization 1,329,956,951 ns (after imports); whole process
2.65s wall, max RSS 503332 KiB (491.5 MiB). 1383 encoder input tokens,
not comparable to generative token counts. Historical Phi4 used a
different CPU/runtime, no controlled speed or memory ratio claimed.

The model card states training on SNLI/MultiNLI. This is a repeated
diagnostic on a training-domain benchmark and previously inspected
authored data, not independent generalization or contamination-free
qualification. Real engineering-language/Russian transfer, calibration
and operating thresholds unknown. Logits are not calibrated truth
probabilities. No production model selection, authority or pipeline change.

The original receipt preserves logits, exact token IDs/masks/types and
pair-text hashes, input fixture identity and dependency/model pins.
Replay verifies receipt structure and scores, not actual inference anew.
Independent scorer independently loads gold labels and recalculates
confusions and resource summaries. Offline verifier hardened after
execution against duplicate keys and fixture drift without changing
the original receipt.

Offline reproduction:
python -B research/evidence-workspace/nli_encoder.py verify < research/runs/20261201-nli-encoder/receipt.jsonl
python -B research/runs/20261201-nli-encoder/independent.py < research/runs/20261201-nli-encoder/receipt.jsonl

To repeat inference, install exact isolated requirements, fetch pinned
model/tokenizer/config files into a scratch directory with model file
named model.onnx, verify model-files.sha256, and execute the absolute clean-checkout script path with argument run
from a private /tmp/dw166-* directory (mode 0700), containing model/.
The fixed output is receipt.jsonl. New timings/outputs are a new receipt.
