# Proposal: retire-mastra-pilot1-cli

## Motivation

Owner retired Mastra Dev and its MCP integration on 2026-12-07 (#223). The Pilot 1 executable still calls the deleted service. The existing native OpenAI-compatible adapter already implements bounded transport and provider evidence.

## Current behaviour

Pilot 1 CLI calls the Mastra agent generate endpoint and reads trace spans. The portable runner accepts an injected inference adapter and already distinguishes CALLER_OBSERVED from TRACE_VERIFIED.

## Proposed solution

Replace only the CLI composition with the existing native adapter. Require an explicit provider route file, positive request deadline and output budget. Credentials are environment references only. Retain the outer scope/admission/proposal contract and expose provider evidence without fabricating a trace. No actual provider call is needed for local acceptance.

## Specs affected

### New specs

None.

### Modified specs

- `default:pilot1/bounded-inference`: existing bounded inference requirements unchanged.
  - Depends on (added): none

## Impact

CLI invocation now requires an explicit route file. Existing portable runner and transport remain unchanged. Preserve historical Mastra trace evidence; this CLI no longer claims independent trace verification.

## Technical context

Use existing createOpenAIChatInference and runPilot1. Test through a local synthetic HTTP server and actual CLI subprocess. Cloudflare and Studio dependencies are a separate removal slice under #223.

## Open questions

Remaining Cloudflare/Studio and schema dependencies are not removed here.
