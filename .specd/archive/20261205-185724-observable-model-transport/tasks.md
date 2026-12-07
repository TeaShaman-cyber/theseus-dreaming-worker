# Tasks: observable-model-transport

## 1. Transport evidence

- [x] 1.1 Preserve bounded metadata and reject redirects.
      src/dreaming/openai-provider-adapter.ts, test/openai-provider-adapter.test.mjs.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.2 Preserve typed SSE failures and verify no regression.
      src/dreaming/openai-provider-adapter.ts, test/openai-provider-adapter.test.mjs.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.3 Record SDK comparison and deployment limitation.
      docs/cloudflare-runtime.md.
      (Req: Runtime, persistence, and authority remain separable)
