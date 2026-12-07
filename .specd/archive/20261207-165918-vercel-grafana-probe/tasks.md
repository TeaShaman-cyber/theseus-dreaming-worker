# Tasks: vercel-grafana-probe

## 1. Implement bounded operational trace probe

- [x] 1.1 Add isolated protobuf export and explicit protected synthetic probe; verify locally.
      src/runtime/grafana-trace.ts, src/runtime/vercel-pilot.ts, package.json, pnpm-lock.yaml — fixed data, one bounded send, truthful outcomes.
      Approach: red/green tests, exact dependency lock, canonical QA.
      (Req: Failure and cost boundaries are explicit)
