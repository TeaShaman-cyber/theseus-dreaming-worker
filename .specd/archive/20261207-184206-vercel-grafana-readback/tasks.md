# Tasks: vercel-grafana-readback

## 1. Instrument existing readback

- [x] 1.1 Add opt-in readback operational trace and preserve HTTP rejection.
      src/runtime/grafana-trace.ts, src/runtime/vercel-pilot.ts — narrow trace evidence and unchanged readback semantics.
      Approach: red/green regression, canonical QA, existing mutation contours.
      (Req: Failure and cost boundaries are explicit)
