# Design: research-xnli-transfer

## Non-goals

No production stage, model selection authority, private history, paid overage, new service, training or external dataset redistribution.

## Affected areas

- `research/evidence-workspace/xnli_transfer.py` — deterministic source selection, bounded translation/model execution and scoring.
- `research/evidence-workspace/test_xnli_transfer.py` — selection, identity, partial receipt and paired metrics.
- `research/runs/20261201-xnli-transfer/selection.json` — frozen source IDs, labels and pair hashes.
- `research/runs/20261201-xnli-transfer/translation.json` — translation request/response and pair hashes only.
- `research/runs/20261201-xnli-transfer/clef.jsonl` — raw decision receipts without input texts.
- `research/runs/20261201-xnli-transfer/encoder.jsonl` — logits and token counts without reconstructible token sequences.
- `research/runs/20261201-xnli-transfer/encoder-runtime.json` — pinned model and runtime provenance.
- `research/runs/20261201-xnli-transfer/summary.json` — metrics.
- `research/runs/20261201-xnli-transfer/independent.py` — independent score.
- `research/runs/20261201-xnli-transfer/audit.json` — independent result.
- `research/runs/20261201-xnli-transfer/README.md` — source, attribution, limitations.
- `research/runs/20261201-xnli-transfer/SHA256SUMS` — evidence manifest.
- `research/evidence-workspace/test_xnli_archive.py` — archive integrity.

## Approach

Read pinned XNLI 1.0 test ZIP, align RU/EN by pairID, exclude mismatched labels, empty or overlong texts, choose ten distinct premises per label by SHA256 seeded ID rank. Preserve all three classes. Freeze IDs, labels and hashes before translation; one Azure F0 batch, preserve input/output hashes and freeze translated pair/request hashes before inference. Use identical prior joint questions, both existing Clef aliases, rotate language arm order, 180 requests maximum, quota guard, no retries. DeBERTa same pinned ONNX and tokenizer, 90 CPU passes, preserve logits and token counts only. Gold not sent. Use exact request checks against local text and later hash-bound replay of raw scores. No corpus/translation text in Git; reconstruct original text from source, Azure replay conditional on identical response. No calibration or selection from outcomes. Hindsight remains a separate CPU follow-up; this VM lacks verified capacity for its prior 4.8 GiB peak. NLI annotation is not real-world source sufficiency. Compare per-class metrics and paired transitions, not only total accuracy.

## Key decisions

CC BY-NC source used for noncommercial research only; no source or derived translation text redistribution. No new runtime or external write authority.

## Trade-offs

30 cases, balanced not natural prevalence, hosted revisions unknown, possible training overlap. Exact translated text not retained in Git.

## Spec impact

No-op deltas.

## Testing

Red/green, alignment/selection determinism, strict response identity and paired metrics, archived replay and independent score.
