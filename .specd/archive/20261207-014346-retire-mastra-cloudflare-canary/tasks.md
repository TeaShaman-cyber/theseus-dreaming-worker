# Tasks: retire-mastra-cloudflare-canary

## 1. Native fixed canary

- [x] 1.1 Replace embedded framework runtime and verify bounded native HTTP composition.
      src/runtime/cloudflare-worker.ts, src/runtime/cloudflare-pilot1-boundary.ts, src/runtime/pilot1-agent.ts, src/dreaming/openai-provider-adapter.ts — preserve the fixed fixture, no tools, bounded transport and truthful evidence.
      Approach: red/green actual handler tests and transport regressions; full QA and build without deployment.
      (Req: External inference is scope-gated; A valid Pilot 1 run is bounded to one model inference; Pilot 1 performs no tool or memory operations; Runtime receipt authority remains outside model prose)
