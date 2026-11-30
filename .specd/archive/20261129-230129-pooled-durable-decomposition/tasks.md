# Tasks: pooled-durable-decomposition

## 1. Preserve behavior

- [x] 1.1 Establish observable journal and callback order witnesses.
      test/pooled-durable-pilot2.test.mjs — exact boundary and failure checks.
      (Req: Explicit resumable pooled execution)
- [x] 1.2 Extract private cohesive operations without altering authority.
      src/dreaming/pooled-durable-pilot2.ts — preserve admission, START, outcome and completion ordering.
      (Req: Explicit resumable pooled execution)
- [x] 1.3 Verify focused suite, typecheck and native diff gate; hosted acceptance remains separate.
      test/pooled-durable-pilot2.test.mjs — behavior witnesses.
      (Req: Pooled completion custody)
