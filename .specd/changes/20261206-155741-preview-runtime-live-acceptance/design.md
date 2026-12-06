# Design: preview-runtime-live-acceptance

## Affected areas

- Existing Vercel project semyon-s-nakama, Preview target only.
- Existing Preview environment bindings; names and presence are inspected without disclosing values.
- Existing Neon ledger schema dw_ledger; no DDL or grants.

## Deployment

Build the standalone function from the exact current commit using the repository's lock-pinned npm run build:vercel-preview. Inspect the Build Output API before deployment. Use the already linked Vercel project and the explicit Preview target only. Deploy the prebuilt artifact without assigning a domain or production alias. Do not create a project, environment variable, credential, integration, share link or protection bypass.

Read back the deployment ID, source commit, target, region and function metadata from the Vercel deployment record. Independently inspect the existing project's SSO protection state. If identity or protection cannot be established, stop before invoking the route.

## Live acceptance

Invoke probe first through the authenticated Preview surface. It reports whether LEDGER_DATABASE_URL is available and whether dw_ledger.public_candidates exists, along with runtime, region, expiry and pinned model eligibility. Probe performs no model inference and no candidate/journal writes.

If the candidate table is absent or storage is unknown, stop. Do not apply a migration, create a grant or alter bindings.

If the table is present, invoke discover once. It uses the fixed public repository allowlist and the versioned 44 historical exclusions, stages an unaccepted candidate and reports zero model calls. Capture the returned digest and request/source metadata. Invoke readback with that exact digest and independently compare candidate bytes, source references and journal status. Do not invoke run; inference is outside this change and requires separate explicit approval.

## Evidence and receipt

Record deployment ID, exact source SHA, target, region, SSO status, probe result, table availability, discovery digest, source references, readback equality and model-call count in the existing GitHub issue #134. Do not include secrets, database URLs, private history or authentication material.
