# Deterministic text-to-property selection calibration (#190)

Prospective author-labeled cohort frozen at e683d42b8619de444968612dba366fd63f6451c9 before the selector implementation. The two original Q10/Q11 formulations are reported separately, not counted as new samples. The sources and property families are already known; this is a calibration, not an independent or blinded holdout.

The catalogue contains ten exact keys, nine declared artifact members and one verified Birch v6 failure event. No answer value is a matching feature. Existing exact lookup validates every candidate and each selected key again; no provider, dynamic file path or runtime authority. Strict selection uses a bounded full-string English grammar. The comparison keyword method only requires a unique candidate with matching subject, member/event and hash/code tokens anywhere in the text.

| Method | Correct selection (12 intent) | Wrong selection (14 negatives) | Missed intent | Correct abstention |
|---|---:|---:|---:|---:|
| Strict grammar | 8 | 0 | 4 | 14 |
| Keyword | 12 | 6 | 0 | 8 |

Keyword failures: negation n13, question about scientific inference n14, wrong journal ordinal n19, negated event code n21, wrong lifecycle role n22, different revision n23. The exact lookup does not repair selection errors: it returns a valid property for the wrong intent. The strict grammar abstains on four clear paraphrases n09–n12 and both original questions Q10/Q11; these are misses, not quality successes. No rule tuning after seeing the cohort results. No general NL coverage claim, no production adoption or model-token measurement. Next compare a bounded candidate-disambiguation stage on a separately frozen cohort, keeping unresolved intent as UNKNOWN; exact deterministic facts remain outside model authority.

Node 22 replay: `node research/runs/20261204-native-property-selection/select.mjs` emits two verifier lines then JSON identical to report.json. Five new focused tests and 591/591 full JS tests pass. Zero external model calls. The branch depends on PR208, not yet accepted when this study was run.
