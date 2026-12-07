# Tasks: public-source-version

## 1. Restart-safe exact version exclusion

- [x] 1.1 Derive bounded prior versions from verified candidate and journal history.
      src/dreaming/public-candidate-postgres.ts, test/public-candidate-postgres.test.mjs.
      (Req: Bounded public evidence version exclusion)
- [x] 1.2 Select next eligible changed excerpt set without exceeding network bounds.
      src/dreaming/public-source-discovery.ts, test/public-source-discovery.test.mjs, docs/history-public-selection.md.
      (Req: Bounded public evidence version exclusion)
