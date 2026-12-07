# Proposal: retire-mastra-studio

## Motivation

Owner retired Mastra Studio/Builder/MCP (#223). The active source and build gate still start and bundle the obsolete UI stack.

## Current behaviour

Studio wraps the portable source batch kernel in a fixed synthetic workflow. Its last observed result has receipt sha256:10467d39696627a6102b8091be6853c989f82f7136034438f75a30c87531cbab, two work items, four synthetic calls, zero external calls, and no checkpoint advancement. The Cloudflare candidate still has separate Mastra dependencies.

## Proposed solution

Replace Studio's synthetic workflow test with a direct native composition test preserving the exact receipt and bounds. Remove Studio/Builder-only source, dependency declarations, launch and synchronization commands and obsolete plugin skill overlay. Retain historical records. Make the actual Cloudflare candidate build the canonical build gate and keep its existing dry-run separate from deployment. No new framework or runtime service.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing portable execution requirements unchanged.
  - Depends on (added): none

## Impact

Retired development surface, QA build composition, dependency lock, historical/current documentation distinction. No change to public Preview, provider transport, ledger or live resources.

## Technical context

Existing source-batch fixture and core, Node 22, pnpm lockfile, existing cf build/dry-run. Git remains desired-state authority; historical Studio sync is no longer an active witness.

## Open questions

Cloudflare Mastra HTTP/trace/storage adapters are a separate remaining removal slice.
