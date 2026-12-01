# Azure Translator preprocessing control (#166)

User proposed reusing the existing Azure Translator from Session Search
for smaller decision models that have Russian-language difficulties.
Historical context: Session Search #120 and #182, existing
experiments/005-translation-provider-selection/azure_benchmark_runner.py.
Session Search read-only historical search FOUND with all five shards
available, generation 5004e3c94709be89ed25e1fe51ada6e8bd691a493fecf86e13b0712378ed0e8a,
request 1c45a37494424180acd48b9ca8a3eb8a; historical conversation coverage
PARTIAL_SESSION_SLICE. Runtime authorization verified separately.

## Protocol

Existing Azure TextTranslation resource SKU F0, provisioning Succeeded,
verified through governed az-owner. Explicit RU to EN, Text Translation
API 3.0, single batch of 24 deduplicated synthetic texts (18 premises
and 6 repeated hypotheses), 1219 source characters. No real history,
private text, labels or identifiers sent to Azure. Exact unedited
response and request texts retained in translation.json. Translator
execution source 613b572; full source SHA in receipt.
HTTP request elapsed 1712154595 ns, excluding token acquisition.
Azure hosted weight revision unknown.

Translation response frozen in Git before decision calls.
Decision source f5eae0ae4d5c246609370824ec06633166749b8d.
Same 18 Russian engineering cases from #172 and their authored
English counterparts. Three fresh arms: RU original, Azure-translated
premise and hypothesis, and authored EN. Identical joint Choice/Score
questions and policy from #175; unique full sufficiency and decisive
relation yield a candidate, otherwise DEFER. Rotate arm order per case.
Clef-flash first, then Clef, 18 calls per model/arm, 108 total; no retries,
threshold tuning or changes to translations. Hosted aliases are not
pinned weights. All 108 requests returned valid responses; primary
offline replay checks request hashes and fixture mapping, independent
audit recomputes classifications and paired correctness from raw
probabilities. No deployment, new token, production dependency or
authority change.

## Results

| Model | Input | Correct policy outcomes | Correct decisive | Neutral deferred | False decisive | Relation correct | Input tokens | Sum REST s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Clef-flash | RU | 15/18 | 12 | 3/6 | 3 | 14/18 | 6088 | 3.843286192 |
| Clef-flash | Azure EN | 17/18 | 12 | 5/6 | 1 | 15/18 | 5971 | 4.616606689 |
| Clef-flash | Authored EN | 18/18 | 12 | 6/6 | 0 | 14/18 | 5963 | 3.686903163 |
| Clef | RU | 16/18 | 12 | 4/6 | 2 | 15/18 | 6088 | 7.101272703 |
| Clef | Azure EN | 16/18 | 12 | 4/6 | 2 | 15/18 | 5971 | 5.246276833 |
| Clef | Authored EN | 16/18 | 12 | 4/6 | 2 | 16/18 | 5963 | 6.664543164 |

Correct policy outcomes = correct decisive + neutral deferred; DEFER
is not a proof of semantic neutrality. All arms retain all 12 correct
decisive cases and six contradictions. Flash RU->Azure paired:
14 both correct, 3 improved (time, quantified health check, revision),
1 regressed (actor, unrecorded database action), zero neither.
The regression translation reads "The operator restarted the web
server; no action with the database was recorded." This preserves the
explicit absence of a record, not proof of no action. Model nevertheless
returned contradiction and full sufficiency. Causal source of the
regression is not established by this one paraphrase. Authored EN
correctly deferred. Clef's two neutral failures (quantified health
check, revision) persist in every language arm. Translation does not
resolve these. Language processing and substantive sufficiency are
distinct failure modes; no general gain from mandatory translation.

Translator overhead measured as one batch request (1.712s),
not one call per case; credential acquisition and other orchestration
excluded. Model REST times include transport; no controlled
provider-compute comparison. Both hosted models report 18022 input
tokens each, no generated tokens. At previously observed published
rates USD 0.038/M and 0.24/M, nominal undiscounted Cloudflare usage
cost USD 0.005010116; intended within free daily allocation.
GraphQL before/after showed 72 calls and 304.2837896 neurons, from
earlier work; no increment visible yet. Actual charge and delayed
analytics reconciliation unknown. Azure F0 observed, actual monthly
consumption not verified. No paid overage intended.

## Disposition

Translation is a promising optional preprocessing route for
Clef-flash, not a required stage. Keep original evidence, translated
representation, source references and independent sufficiency decision
distinct. Do not equate fluent translation with source equivalence.
Same reused authored dataset, translations not independently
human-reviewed, 18 pairs per arm, no statistical or held-out
qualification. Further useful test: the already evaluated English-only
DeBERTa and Hindsight on these frozen translations, then external
held-out bilingual sufficiency data before production adoption.

Offline replay:
python -B research/evidence-workspace/azure_translation.py verify < research/runs/20261201-azure-translation/receipt.jsonl
python -B research/runs/20261201-azure-translation/independent.py < research/runs/20261201-azure-translation/receipt.jsonl
