# Tasks: vercel-langfuse-probe

## 1. Correlated synthetic probe

- [x] 1.1 Implement and verify dual-backend synthetic transport.
      src/runtime/grafana-trace.ts, src/runtime/vercel-pilot.ts — fixed safe span, explicit consent, bounded independent outcomes.
      Approach: red/green regression, canonical QA, existing mutation contours.
      (Req: Failure and cost boundaries are explicit)
