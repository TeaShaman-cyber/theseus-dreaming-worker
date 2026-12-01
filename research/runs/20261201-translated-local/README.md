# Frozen Azure translations on DeBERTa and Hindsight (#166)

## Evidence

Execution source 421e33df9287acec86a74e80c31da154ace45163.
Exact prior Azure translation SHA256
3bd6a167341e9efbcddc612d746ed36af6c23494464eec8affe95b8908bdab43.
No retranslation, no new private text, no threshold tuning.
18 translated pairs per model, matching historical RU and authored EN
cases, preserving original case IDs and labels. Historical controls
are not fresh simultaneous reruns. Authored labels, tiny reused sample,
no independent qualification.

DeBERTa uses the same pinned quantized AVX2 ONNX and hash-pinned
dependencies as #171/#172; 2 CPU threads on exe.dev. All 18 passes
complete, exact receipt replay. 309023587 ns summed tokenization and
inference, 2.02 s wall, peak RSS 503068 KiB, 386 input tokens.
Raw classification accuracy RU 9/18, Azure EN 12/18, authored EN
11/18. Against RU, 3 improved, 0 regressed, 6 both wrong.
Translated S 5/6, C 6/6, N 1/6. Five false nonneutral remain.

Hindsight 1127 uses the same pinned checkpoint and official
Transformers CPU path as #174, four threads and joint Choice/Score.
GitHub run 46573320118 attempt 1 SUCCESS, artifact 15451251693,
ZIP SHA256 b4dcd59f90ead290fad0cd484dbf0a8b055c5ed656a758099ced07cc4fb5e3d7.
Model-file manifest and runtime version list matched previous run.
Transitive wheel closure not hash-locked. 18 responses complete,
exact replay, 3901 input and zero generated tokens, 28045250670 ns
summed latency, wall 32.82s, peak RSS 4864480 KiB.
Policy outcomes RU 13/18, Azure EN 16/18, authored EN 16/18.
Against RU, 4 improved, 1 regressed, 1 both wrong.
Translated 11 correct decisive, 5/6 neutral deferred, 1 false decisive,
1 decisive deferred (all/C). All 6 contradiction relations correctly
classified, but one gated out. DEFER is not truth or semantic neutrality.
Against authored EN all policy outcomes have the same correctness
status, not necessarily identical underlying judgments.
Different runtime/hardware from DeBERTa; no controlled speed ratio.

## Azure terminology control

Separate bounded dynamic dictionary control: frozen dictionary-input.json
at 4bed6bf before request, six synthetic sentences, three proper/product
names. Standard and explicitly marked variants in one batch, 12 strings.
Original response and request mapping retained in dictionary.json.
HTTP elapsed 234937439 ns excluding credential acquisition.
Exact whole-term matches (not substring matches): 3/6 plain, 6/6 marked.
Negation/unknown distinctions appear retained on manual inspection,
but nearby check terminology shifts to scan/verification in several
marked sentences. No decision-model inference on this new small set,
no proof of downstream accuracy improvement, no model training.

Microsoft documents dynamic dictionary as safe for compound/proper
names, not logical negation or scope:
https://learn.microsoft.com/en-gb/azure/ai-services/translator/text-translation/how-to/use-dynamic-dictionary
Dictionary-only custom training has no minimum parallel-sentence count:
https://learn.microsoft.com/en-ca/azure/ai-services/translator/custom-translator/concepts/dictionaries
Neural dictionary requires custom model retraining:
https://learn.microsoft.com/en-us/azure/ai-services/translator/text-translation/how-to/use-neural-dictionary
F0 resource Succeeded observed. Training billing entitlement unclear
(conflicting Microsoft documentation/Q&A), custom deployment described
as requiring paid tier:
https://learn.microsoft.com/en-us/answers/questions/2127267/unable-to-publish-custom-model-even-though-transla
https://learn.microsoft.com/en-us/answers/questions/5792064/the-billing-policy-for-azure-ai-translator-custom
No training, deployment, tier upgrade or new resource. Actual monthly
usage/billing not independently confirmed.

## Disposition

Translation helps both tested local models on this reused sample, but
does not qualify either or establish a mandatory preprocessing stage.
Dictionary preserves names, not necessarily neighboring semantics.
Retain original text and translation provenance; evaluate terminology
and semantic decision quality separately. Do not silently rewrite
missing evidence into negative evidence. Next use independent
held-out bilingual examples, not tuning on these 18.
No production, canonical authority, external publication or paid
inference change.

Offline replay:
python -B research/evidence-workspace/translated_local.py encoder-verify < research/runs/20261201-translated-local/encoder-receipt.jsonl
python -B research/evidence-workspace/translated_local.py verify < research/runs/20261201-translated-local/hindsight-receipt.jsonl
python -B research/runs/20261201-translated-local/independent.py
