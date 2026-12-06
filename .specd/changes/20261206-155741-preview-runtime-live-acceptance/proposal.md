# Proposal: preview-runtime-live-acceptance

## Motivation

The tracked Preview runtime and standalone function artifact are now locally verified. The remaining uncertainty is operational: whether the existing protected Vercel Preview can run this exact revision against its already-provisioned candidate ledger without expanding authority or invoking a model.

## Current behaviour

The source-controlled route and local Build Output API are ready, but the new bundle has not yet been deployed. Live SSO protection, deployment identity, existing Preview bindings, candidate-table availability and exact candidate readback have not been independently checked for this revision.

## Proposed solution

Deploy the exact committed prebuilt artifact to the existing Vercel Preview only. Read back the deployment identity and protection settings. Call the read-only probe first. If the existing candidate table is present, perform bounded public discovery, stage one candidate, and read it back by its exact digest. Do not call the run action or perform any inference.

If the candidate table is absent, storage is unavailable, or custody cannot be verified, stop without migration, grants, new bindings or retries that change work identity.

## Specs affected

### New specs

_none_

### Modified specs

- default:worker/public-preview-runtime: add live Preview deployment, protection, probe, candidate staging and exact readback verification scenarios.
  Depends on (added): none

## Impact

Existing Vercel project and Preview deployment surface; existing Preview environment bindings; existing Neon candidate ledger. No source-code change, new service, credential, database, migration, grant, scheduler, public URL or production alias is in scope.

## Technical context

The implementation already uses /api/pilot with probe, discover, readback and run. The standalone Build Output API contains only functions/api/pilot.func, uses Node 22, fra1 and a 300-second function limit. Discovery and readback are zero-inference operations. The exact candidate digest is the readback key. Inference remains separately gated by explicit operator approval and PILOT_EXPIRES_AT; this change does not authorize or perform it.

## Open questions

The live Preview may or may not already expose LEDGER_DATABASE_URL and dw_ledger.public_candidates. Probe establishes that. Absence is a stop condition, not permission to migrate or grant.
