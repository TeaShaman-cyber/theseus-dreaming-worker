# Historical novelty assessment

## Purpose and boundary

A valid evidence-linked HYPOTHESIS is not automatically new, useful, scientifically novel, or true. Historical overlap is recorded as a separate derived receipt; it does not rewrite the proposal or promote it into canonical memory.

The first implementation is an operator-assisted, pure-core validator. It does not search Session Search, query GitHub, call a model, persist a report, schedule work, or grant private-history access.

## Facet-level dispositions

One proposal may combine several claims. Assess facets independently:

- ALREADY_DOCUMENTED: inspected evidence supports the same claim or relation.
- KNOWN_COMPONENTS_NEW_RELATION: at least two separately sourced components are known, while an operator semantic review did not find the proposed relation in the explicitly examined scope.
- NO_MATCH_IN_COVERED_SCOPE: an operator semantic review found no relevant match in the explicit usable search scope. This is not global absence.
- INDETERMINATE: retrieval, coverage, currentness, source identity, or semantic comparison is insufficient or conflicting.

A facet receipt preserves rationale and limitations. The report always keeps scientific novelty, factual validity, and usefulness as NOT_ASSESSED unless a separate authority later evaluates them.

## Deterministic baseline

findExactClaimMatches applies conservative NFKC, lowercase and whitespace normalization, then exact comparison. Punctuation and word order remain significant. It returns only EXACT_MATCH or NO_EXACT_MATCH.

NO_EXACT_MATCH is deliberately not a novelty disposition. A paraphrase, a new relation, or an unseen idea requires semantic assessment; a string miss cannot establish any of them.

prepareHistoricalNoveltyAssessment validates:
- the existing proposal schema and exact proposal/work fingerprints;
- facet and source-scope identities;
- each match against the exact inspected source reference and evidence hash;
- positive evidence required for ALREADY_DOCUMENTED;
- two distinct source references and operator review for KNOWN_COMPONENTS_NEW_RELATION;
- usable explicit retrieval receipts for negative/no-relation assessments;
- private visibility whenever Session Search sources are present.

## Retrieval scope and privacy

Source classes remain distinct:

- PUBLIC_PROJECT: bounded public GitHub evidence, with exact issue/comment references.
- SESSION_SEARCH: an operator-selected accepted-history projection, with exact request/shard/generation/occurrence provenance.

The receipt stores hashes and references, not source bodies or query text. A Session Search scope forces PRIVATE_ONLY visibility. Such a receipt must not be committed to this public repository or sent to OpenRouter. The existing #134 intake boundary remains authoritative: no ChatGPT App OAuth reuse, broad SQL credential, unattended private reader, or external private-data egress without separate explicit approval.

A bounded public issue window, partial Session Search projection, partial session slice, unknown currentness, unavailable shard, or blocked request cannot justify a global absence claim. The report preserves these limits. A partial projection can support a scoped operator observation only when the retrieval receipt is otherwise usable; unavailable or blocked retrieval forces INDETERMINATE.

## #218 calibration

The ERNIE hypothesis was generated from public GitHub evidence, not from Session Search.

- theseus-model-usage-lab#25 already records the 24 matched generations, 4/12 vs 5/12 correctness, 12/12 valid JSON in both arms, label bias, and lack of a quality qualification. The candidate's central warning is therefore already documented by its own source.
- theseus-research#154 supplies the net heat-extraction / thermodynamic-accounting component.
- The proposed net-heat / net-epistemic analogy is a candidate cross-domain relation, not a new empirical result. It may be classified as a new relation only within an explicitly inspected scope; it is not a scientific novelty claim.

The operator-side Session Search check surfaced an earlier discussion of compact representations, but the exposed conversation slice was partial. That is enough to record a related historical component, not enough to establish absence of the exact relation from all prior discussions. Overall conversation-history novelty therefore remains INDETERMINATE.

No additional model judge is added. Any future semantic model stage must demonstrate incremental value over this deterministic and operator baseline on comparable cases, including paraphrases, false matches, misses, partial coverage and abstention.
