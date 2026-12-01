# External XNLI language-transfer diagnostic (#166)

## Source and protocol

XNLI 1.0, Conneau et al. (2018), *XNLI: Evaluating Cross-lingual
Sentence Representations*, EMNLP, https://aclanthology.org/D18-1269/.
Official source https://github.com/facebookresearch/XNLI at
9624695001060244cf8d5d893b5236093a21a42c; license CC BY-NC 4.0
(https://creativecommons.org/licenses/by-nc/4.0/).
https://dl.fbaipublicfiles.com/XNLI/XNLI-1.0.zip, SHA256
4ba1d5e1afdb7161f0f23c66dc787802ccfa8a25a3ddd3b165a35e50df346ab1.
Noncommercial research. No corpus sentences or machine-translated text
redistributed here; dataset license is not superseded by project license.

Official test JSONL had 5010 aligned EN/RU pairIDs; two cross-language
gold-label mismatches excluded. Freeze hash-ranked IDs before inference:
SHA256("theseus-xnli-v1:"+pairID), 10 per gold label, nonempty texts
<=600 characters, distinct bilingual premise tuples within each class.
No performance-based sampling. Selection frozen at a013cf8, before Azure.
English reference is the original XNLI English text, not an independently
relabelled translation. XNLI is external to our authored engineering
cases; models may have encountered it during training. DeBERTa is trained
on SNLI/MultiNLI, so training independence is not established.
Balanced 30-case diagnostic, not population performance or engineering
domain qualification.

Existing Azure F0 RU->EN: 60 unique strings, 4862 source characters,
one batch, 390493441 ns HTTP latency (token acquisition excluded).
Selection and exact request/response/translated-pair hashes retained,
with no text in Git. Freeze translation manifest before model work at
execution source dc3dd62081ffea3fb3ce009fc2d80d41b6aee41b.
Existing Cloudflare proxy, same joint relation Choice and sufficiency Score
as #175, Clef-flash then Clef, language arm order rotated across cases.
Raw probabilities and exact request hashes preserved, no gold egress,
no retries, threshold tuning, new service, paid overage intended or
actual history. Hosted weight revisions UNKNOWN.
Pinned DeBERTa AVX2 ONNX, exact model/tokenizer hashes and hash-locked
dependency closure, 90 forward passes on exe.dev; validated original
full receipt locally before retaining logits and token counts only.
Original model input texts and reconstructible token sequences are not
included in the public archive. Exact raw prediction replay is possible
from archived scores; exact original input replay requires the official
ZIP and a translation response matching the frozen hashes. Azure response
text and complete token receipt are not retained after scratch retirement.
No claim of unconditional byte-identical inference reproducibility.

## Results

All 180 Cloudflare and 90 CPU observations complete. Raw relation
classification and final policy outcomes must not be conflated. For
Clef models, the policy emits S/C only when a unique full sufficiency
score and decisive relation agree with the admission rule; otherwise
DEFER. For DeBERTa, the raw S/C/N classification is the result.
NLI neutral labels proxy unresolved relation, not ground truth about
real-world source completeness.

| Model | Input | Raw relation correct /30 | Policy correct /30 | False decisive | Correct decisive /20 | Neutral correct or deferred /10 | Decisive deferred |
|---|---|---:|---:|---:|---:|---:|---:|
| Clef-flash | RU | 19 | 16 | 5 | 10 | 6 | 9 |
| Clef-flash | Azure EN | 24 | 19 | 3 | 12 | 7 | 8 |
| Clef-flash | Reference EN | 25 | 22 | 3 | 15 | 7 | 5 |
| Clef | RU | 22 | 18 | 3 | 11 | 7 | 9 |
| Clef | Azure EN | 22 | 20 | 0 | 10 | 10 | 10 |
| Clef | Reference EN | 27 | 26 | 1 | 17 | 9 | 3 |
| DeBERTa | RU | 18 | 18 | 9 | 12 | 6 | 0 |
| DeBERTa | Azure EN | 26 | 26 | 3 | 18 | 8 | 0 |
| DeBERTa | Reference EN | 28 | 28 | 1 | 18 | 10 | 0 |

Matched RU->Azure gains/regressions (same gold examples):
Flash +5/-2; Clef +4/-2; DeBERTa +11/-3. Clef's raw accuracy is unchanged
by translation, but the gate changes candidate coverage; zero false
decisive is only observed for these 30 examples. No reliability bound
for future inputs. Clef with Azure defers 10/20 genuinely decisive cases.
DeBERTa's task-specific training may explain much of its advantage;
it does not perform a separate sufficiency assessment. Exact string
equality baseline finds zero eligible equal-text pairs in all arms.
No evidence to promote the translation or any model into production.

Clef-flash and Clef each report 31479 input and zero generated tokens.
At previously observed published prices USD 0.038/M and 0.24/M,
nominal undiscounted Cloudflare usage USD 0.008751162. Daily free
allocation 10000 Neurons; subscription list empty, analytics before
and immediately after 759.65929132 Neurons / 180 earlier calls.
No newly reported increment yet; delayed analytics and actual charge
unknown. Azure monthly consumption not verified. No paid overage intended.
Summed request latency includes network: Flash 15.902287493 s,
Clef 21.106404384 s. DeBERTa summed tokenization/inference 1.477296774 s,
4524 tokens, init 1.172252118 s, wall 3.10 s, peak RSS 504000 KiB.
Different runtimes; no controlled provider compute speed ratio.

## Disposition

Translation benefit persists for Flash and particularly DeBERTa on this
external NLI sample, but reference EN still performs better. Neither
raw relation accuracy nor a separate sufficiency score qualifies
autonomous hypothesis acceptance. Preserve uncertainty and original
evidence; focus future testing on externally labelled, decision-critical
text and domain transfer. Hindsight external comparison remains pending:
prior 4.8 GiB peak does not fit the verified local VM capacity and the
public CPU runner cannot obtain these exact private scratch translations
through the existing authorization path. Do not silently drop Hindsight
or publish translations to bridge this. No model selection, production
change, or training.

Offline score replay:
python -B research/evidence-workspace/xnli_transfer.py verify
python -B research/runs/20261201-xnli-transfer/independent.py
