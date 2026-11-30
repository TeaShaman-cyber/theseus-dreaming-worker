# Design: research-nli-encoder

## Non-goals

No agent, production stage, real history, paid inference, model selection or authority change.

## Affected areas

- research/evidence-workspace/nli_encoder.py: frozen model and sample identity, pair tokenization, bounded local CPU execution and offline scoring.
- research/evidence-workspace/test_nli_encoder.py: receipt and score controls.
- research/evidence-workspace/nli-encoder-requirements.txt: isolated exact wheel lock.
- research/runs/20261201-nli-encoder/: original outputs, independent audit and replay.

## Approach

Use public cross-encoder/nli-deberta-v3-xsmall pinned revision a150876415327c80daeff35ca6f68f5ed8cf5c24, AVX2 uint8 ONNX, exact weights/tokenizer/config hashes and CPUExecutionProvider with two threads. Isolated CPython3.12 linux x86_64 environment, pinned wheel hashes. No server, no remote model code. Use tokenizer.json pair postprocessor, enforce CLS premise SEP hypothesis SEP, reject overlength rather than truncate. Validate model I/O and exact C/S/N output map from config. Use 30 frozen SNLI and two authored 12-case sets, 54 single-pair forward passes maximum, raw argmax (ties unresolved), no thresholds/tuning/retries. Separate role/scope gate uses only explicit ineligible metadata on authored fixtures. Score raw and overlay including per-class, exact receipts, input IDs/masks, logits and latency; independent scorer from source labels. Report process peak RSS and cold initialization; historical Phi4 uses different hosted CPU, so no controlled speed ratio or comparable memory claim. Freeze code/data/dependency/model identity before inference. Use scratch owned by this experiment, retire after receipt readback.

## Key decisions

Direct local CPU is sufficient for 87 MB weights; no new runner/service or production dependency. Both authored and SNLI samples previously inspected, diagnostics only. Encoder trained on SNLI/MultiNLI, no contamination-free claim. Tokenizer and model files are third-party, not republished in Git.

## Trade-offs

Class logits are not calibrated truth probabilities; fixed label order and sentence direction matter. Scope gate conditional on trusted supplied metadata, not source authentication. No language-general or deployment claims.

## Spec impact

No-op deltas; preserve bounded execution, evidence provenance and candidate status.

## Testing

Red/green on label order, receipt identity, finite logits, ties, exact scope/role overlay, partial roster, independent replay and existing workspace QA.
