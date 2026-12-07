# Design: retire-mastra-studio

## Affected areas

- `src/mastra/index.ts` — remove Studio composition.
- `src/mastra/env.ts` — remove Builder environment helpers.
- `src/mastra/workspace.ts` — remove Builder workspace.
- `src/mastra/gateways/exe-gateway.ts` — remove Builder gateway.
- `src/mastra/workflows/source-batch-preview.ts` — replace framework projection with native test.
- `tools/agent/sync-pilot1.mjs` — retire stored-agent synchronization.
- `tools/patch_mcp_gate_path.py` — retire dedicated gateway compatibility patch.
- `package.json` — remove Studio-only scripts and direct dependencies; build the remaining candidate.
- `pnpm-lock.yaml` — regenerate from changed direct dependencies.

## Approach

Keep the original synthetic fixture, task/version and proposal content to compare its receipt byte-for-byte. The native test composes the actual portable handoff, plan, durable analysis and receipt APIs in order and has no provider or database access. The old Studio/MCP entrypoint is not replaced. Keep Cloudflare-only Mastra, AI SDK and observability dependencies until their consumers are migrated. Retain pure provider parsing tests for now. Build QA uses the existing cf build and readiness path once; canonical cloudflare check then dry-runs the prebuilt artifact. No deploy. Preserve old desired-config and trace evidence as historical and retain current bounded Git config tests.

## Testing

Add an exact native synthetic receipt test and a retirement regression before removing files. Run full JS, typecheck, lint, reverse trace, native SpecD and the actual Cloudflare build/dry-run. Hosted exact-head review remains required.
