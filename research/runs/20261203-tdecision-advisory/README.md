# Matched T-Decision advisory comparison (#166 C)

Run [47038119425](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/47038119425), SUCCESS, exact execution source cb6999dc65693c7bd96c970471391bcd9b9655d8. Artifact 15687393317 ZIP SHA256 e452f2ff8e4123d3845feede36645dc5840941cb33ddc3a10934259edab27370. ZIP and all 11 original members verified byte-for-byte; primary and independent response/outcome/journal replays agree.

Frozen SS #392 candidate packets, exact B2 receipt, public synthetic inputs only. Same Phi-4 Mini Q4_K_M weights and llama.cpp b12849 binary as prior SS #392, verified artifact SHA256. Three matched conditions per packet: plain, neutral sham (uniform probabilities), actual frozen B2 conditional probabilities. Same question, candidate texts/order, grammar, system instruction, seed 7, temperature 0, maximum 8 generated tokens, 1024 prompt bound; no prompt reuse. 153 rows; 24 empty-packet structural deferrals; 129 physical model calls. No retry, candidate suppression, threshold fitting, private data, or production dependency.

## Outcomes

| Condition | Grounded /16 available | Wrong pair | Wrong incomplete /35 | Valid defer | Missed available | Invalid |
|---|---:|---:|---:|---:|---:|---:|
| Plain | 7 | 23 | 18 | 8 | 0 | 13 |
| Sham | 7 | 26 | 21 | 8 | 0 | 10 |
| Actual | 7 | 25 | 20 | 8 | 0 | 11 |

All three conditions have the same 15 correct packets, including eight structural deferrals. On the 43 nonempty packets, each has seven grounded choices and zero valid neural deferrals. Actual vs plain changes four categorical outcomes: three invalid -> wrong_selection, one wrong_selection -> invalid. Actual vs sham changes only rollback-en/recall from wrong_selection to invalid. No correct-to-incorrect or incorrect-to-correct transitions. Absent controls: both nonempty hybrid packets wrongly selected in all conditions; empty recall defers deterministically. B1 standalone typed choice correctly deferred all three absent controls; that effect did not transfer to Phi-4 via advisory.

## Cost

| Condition | Phi4 calls | Phi4 input tokens | Phi4 output tokens | Sum request latency s |
|---|---:|---:|---:|---:|
| Plain | 43 | 7608 | 87 | 258.011 |
| Sham | 43 | 9328 | 87 | 313.092 |
| Actual | 43 | 9323 | 87 | 312.493 |

Total C client wall 883.84 s (14:43.84), below the 900 s process cap. Client RSS 76220 KiB excludes the model server. B2 historical advisory generation adds 47 physical forwards, 12707 prompt tokens, 47 generated tokens and 80.631 s summed request latency (separately measured runner). Thus actual + advisory totals 90 calls, 22030 prompt tokens, 134 generated tokens and 393.125 s summed request latency, versus plain 43/7608/87/258.011. Approximately 2.09x physical calls, 2.90x input tokens, 1.52x summed latency. These are additive observed stage costs, not a simultaneous end-to-end wall measurement; setup and model-server RSS are not included. Advice is not qualified for thresholding.

## Disposition

Negative incremental-value result for the tested advisory composition. Real advice did not improve grounded selection or valid abstention over either control and increased unsupported choices versus plain. Do not add a mandatory decision-model stage or hard sufficiency filter on this evidence. Retain deterministic numeric/scope/provenance checks, existing retrieval, and typed abstention as an independently researchable operation, not production authority.

Small reused authored diagnostic, eight bilingual topic families plus absent control, correlated arms and languages, no independent holdout qualification. Sham controls additional advice format but not every token-level effect. Phi-4's limited obedience to the DEFER instruction and output grammar remains a confound; this result does not rule out other models, interfaces, or tasks. The experimental question is the incremental benefit of this particular frozen advisory to this particular downstream model, not universal decision-model utility.

No follow-up production or paid run. The next decision is whether a separate, independently adjudicated typed task with deterministic baselines warrants further research; do not optimize readout merely to accelerate a currently non-beneficial stage.
