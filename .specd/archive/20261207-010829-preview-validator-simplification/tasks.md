# Tasks: preview-validator-simplification

## 1. Simplify equivalent guards

- [x] 1.1 Remove redundant checks and verify local regression and types.
      src/runtime/vercel-pilot.ts, test/vercel-pilot.test.mjs — retain all response semantics without artificial test hooks.
      Approach: check local behavior against existing regression suite, exact digest boundaries and failed eligibility codes.
      (Req: Explicit bounded inference; Exact staged readback; Preview-only access boundary)
