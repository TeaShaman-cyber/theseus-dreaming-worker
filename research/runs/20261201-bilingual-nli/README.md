# Bilingual engineering NLI diagnostic (#166)

Frozen source 3ae7abb4c7d506005de1ed4ff2f50ab26dd6ff21.
Same pinned cross-encoder/nli-deberta-v3-xsmall AVX2 uint8 ONNX
revision a150876415327c80daeff35ca6f68f5ed8cf5c24 and exact file hashes
as the preceding encoder diagnostic. Two CPU threads on exe.dev,
isolated CPython 3.12 and the existing hash-pinned wheel closure.
No paid API, real history, model service, production stage or new authority.

Six authored topics (time, quantified check, numeric threshold, actor,
conditional permission and revision), each with support/contradiction/
neutral evidence in English and Russian. 18 semantically matched pairs,
36 forward passes, alternating language order. Labels and translations
frozen before inference; no threshold tuning, retries or truncation.
All metadata eligible; scope within the text is a semantic question.
This is newly authored synthetic data, not independent human labels.

| Measure | English | Russian |
|---|---:|---:|
| Correct | 11/18 | 9/18 |
| Support | 5/6 | 4/6 |
| Contradiction | 6/6 | 5/6 |
| Neutral | 0/6 | 0/6 |
| Input tokens | 378 | 782 |
| Sum latency ms | 438.348 | 574.265 |

All 36 completed. Total 20/36 correct, 11/12 contradictions.
All twelve neutral examples incorrectly classified as nonneutral;
eight classified as contradiction and four as support.
Paired predictions agree on 14/18, including five shared wrong
answers; only nine pairs correct in both languages.
Agreement is not a truth criterion. The model fails on this
new engineering diagnostic in both languages, not merely Russian.

Sum tokenization+inference 1.013s, init 1.467s, wall 2.97s,
peak process RSS 503228 KiB. No controlled comparison to a different
runtime or generalizable performance estimate.

Disposition: do not qualify the English encoder for autonomous
semantic decisions. Preserve insufficient evidence explicitly.
Next candidate experiment: multilingual NLI and a separate explicit
unknown/eligibility control on new examples. No production adoption.
A multilingual model might improve language transfer but cannot be
assumed to repair the neutral-class failure on English evidence.

Original logits, exact token IDs/masks/types and pair hashes retained.
Primary verifier replays all 36 rows; independent.py separately scores
the authored labels from the fixed topic/label roster. Both agree.
Replay does not independently reproduce inference.
