# Tasks: retire-mastra-studio

## 1. Retire the development surface

- [x] 1.1 Preserve the exact fixed synthetic receipt in a native test and remove Studio-only composition, commands and dependencies.
      src/mastra/index.ts, src/mastra/workflows/source-batch-preview.ts, package.json, pnpm-lock.yaml, tools/ci/build-check — replace only the obsolete development surface; retain actual Cloudflare build and dry-run.
      Approach: compare before/after receipt, verify zero external calls, remove old build and stored-agent entrypoints and update current reverse-trace evidence.
      (Req: Runtime, persistence, and authority remain separable; Independent first passes remain independent)
