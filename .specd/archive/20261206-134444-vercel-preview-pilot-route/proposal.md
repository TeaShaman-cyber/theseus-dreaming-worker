# Proposal: vercel-preview-pilot-route

## Motivation

The existing protected Vercel Preview still runs the research pilot, but its /api/pilot handler exists only as a frozen compiled deployment bundle. The public discovery workflow now has durable candidate custody and exact digest-based execution, so the route needs tracked source that preserves the existing operator surface and composes the new infrastructure safely.

## Current behaviour

The latest Preview deployment runs Node 22.23.5 in fra1 and has the existing Neon ledger and OpenRouter bindings. Its old /api/pilot handler embeds one fixed candidate and supports probe, readback and run. The tracked repository has no api/pilot source. A separate old discovery deployment contains the 44-root exclusion list, also outside Git.

The existing SSO protection is enabled. The current PILOT_EXPIRES_AT is already expired; the existing pinned ERNIE catalog entry and key were independently observed as eligible, but expiry prevents a new inference call. The candidate custody table has only been exercised in disposable PostgreSQL/Neon CI so far; live availability must be probed, not assumed.

## Proposed solution

Restore the same /api/pilot path as tracked source. Preserve probe, readback and run; add discover using discoverNextPublicCandidate and the existing PostgreSQL candidate store. Version the exact 44 historical exclusion roots. Discovery stages unaccepted evidence and makes zero model calls. Readback recovers exact bytes by digest. Run requires operatorApproved=true, the exact staged digest, current key/catalog zero-price eligibility and a valid future expiry, and can use only the existing pinned ERNIE route after readback-first checks.

Build locally to .vercel/output and deploy only to the existing SSO-protected Preview with explicit Preview target and skip-domain. No production alias, public share link, new endpoint path, service, credential, database, scheduler or private reader. Inspect and report the staged candidate before any inference approval. If the live candidate table is absent, stop rather than applying a live migration or grant without explicit authorization.

## Specs affected

### New specs

- default:worker/public-preview-runtime: operator-controlled Preview API boundary for public discovery, candidate readback and explicitly approved bounded inference.
  - Depends on: default:worker/core-contract, default:ledger/postgres-storage, default:pilot1/bounded-inference

### Modified specs

None.

## Impact

- New api/pilot.ts route entrypoint and src/runtime/vercel-pilot.ts handler composition.
- Versioned config/public-discovery-exclusions.json preserving 44 prior public issue roots.
- Vercel function configuration for Node 22, fra1 and 300-second maximum duration.
- Existing Preview bindings: LEDGER_DATABASE_URL, OPENROUTER_API_KEY and PILOT_EXPIRES_AT. Secret values remain in Vercel and are not pulled or copied locally.
- Existing PostgreSQL candidate store, journal readback, public discovery and OpenRouter adapter.
- Tests for request bounds, action separation, explicit approval, expiry, catalog price, no-repeat and zero-inference discovery.

## Technical context

The previous /api/pilot compiled bundle was recovered from deployment dpl_6xsXsHnB5ymstRRBsLRG7VGAx6uN. It confirmed the old action names, Preview-only POST boundary, Node 22.23.5, fra1, 300-second function duration and pinned model baidu/ernie-5.5-flash-preview:free. The prior discovery bundle dpl_GpZN4pyNc9npXykJ621ocNTVfcfA contained exactly 44 historical exclusion roots; these are now recovered as explicit configuration rather than guessed.

The same-project Vercel OIDC token can access protected Preview without changing SSO or creating a share link. The CLI's vercel curl wrapper currently fails while forwarding --global-config to curl, so read-only runtime checks use the short-lived project OIDC token as the trusted-sources request header through the existing vercel env run wrapper. No token is printed or persisted to Git.

The live Preview probe confirmed database dreaming_issue23 and role dw_runtime_issue23, plus an eligible zero-priced ERNIE catalog entry with free allowance remaining. PILOT_EXPIRES_AT is expired, so no inference is authorized now. Live presence of dw_ledger.public_candidates remains unverified. Probe/discover/readback may run without inference; run remains fail-closed until expiry is valid and the operator explicitly approves the exact staged digest.

## Open questions

None for the implementation. A live candidate-table migration or grant is explicitly outside this change; if the read-only Preview probe reports it missing, obtain separate owner authorization before any live schema mutation. Inference remains unapproved until a staged candidate has been inspected.
