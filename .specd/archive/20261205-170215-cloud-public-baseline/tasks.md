# Tasks: cloud-public-baseline

## 1. Portable public baseline

- [x] 1.1 Explicit single-perspective selection and durable execution, paired behavior preserved.
      src/dreaming/model-pool.ts, src/dreaming/pooled-durable-pilot2.ts.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.2 Reuse exact public admission and readback in Cloudflare composition.
      src/dreaming/public-packet.ts, src/runtime/cloudflare-public-baseline.ts, tools/agent/run-history-public-packet.mjs.
      (Req: Runtime, persistence, and authority remain separable)
- [x] 1.3 Verify first-pass replay and existing real journal; document current cloud boundary.
      test/history-public-admission.test.mjs, docs/cloudflare-runtime.md.
      (Req: Every derived proposal is typed and provenance-bearing)
