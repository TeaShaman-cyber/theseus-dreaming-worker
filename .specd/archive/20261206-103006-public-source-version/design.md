# Design: public-source-version

## Approach

Derive each issue version from the sorted exact sourceRef/evidenceHash pairs of the issue and its included comment in one candidate, not from root alone or across unrelated candidates. Read at most 64 staged candidates (65th signals over-bound); validate every row and exact digest. Reuse readPublicHypotheses to establish a validated perspective, not a mere reservation or failed attempt; unknown history stops. Only the fixed research task contributes. No inference during history read. Discovery checks versions after collecting excerpts and can try another ranked issue, at most three comment-bearing issues per repository (five GETs including metadata/list). Keep existing three-GET path when no versions supplied. Candidate still unaccepted. No claim of full-body or full-history completeness, no cross-packet atomic source admission or scheduling.

## Affected areas

- `src/dreaming/public-source-discovery.ts`
- `src/dreaming/public-candidate-postgres.ts`
- `test/public-source-discovery.test.mjs`
- `test/public-candidate-postgres.test.mjs`
- `docs/history-public-selection.md`

## Testing

Existing discovery fixtures with unchanged and changed issue/comment excerpts; bounded comment requests; history status distinctions and same task; unavailable/over-bound storage; restart composition. Existing QA and typecheck.
