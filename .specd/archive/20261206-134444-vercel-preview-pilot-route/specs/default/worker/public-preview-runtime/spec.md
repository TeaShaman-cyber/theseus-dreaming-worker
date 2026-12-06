# Public Preview Pilot Runtime

## Purpose

This spec exists so the public research pilot can be operated and recovered through one auditable runtime instead of a frozen, untracked deployment bundle. It defines the existing SSO-protected Vercel Preview route that composes bounded public discovery, exact candidate custody, verified readback and explicit operator-controlled inference.

## Requirements

### Requirement: Preview-only access boundary

The runtime MUST serve only POST requests when VERCEL_ENV is exactly preview. Other environments and methods MUST fail closed. Existing Vercel Preview SSO protection MUST remain enabled. The runtime MUST NOT create public share links, protection bypasses, production aliases or another authentication surface.

The function MUST use the existing Preview environment bindings, Node 22 runtime and Frankfurt region. It MUST NOT add a service, credential, database, endpoint path, scheduler, private Session Search reader or canonical write.

### Requirement: Read-only probe

The probe action MUST report runtime version, region, ledger schema and candidate-table availability, inference expiry, and current eligibility of the pinned model key/catalog.

Probe MUST NOT write candidate or journal state and MUST make zero model inference calls.

### Requirement: Bounded public discovery

The discover action MUST use the fixed public repository allowlist and the exact versioned historical exclusion roots recovered from the prior discovery deployment. Optional caller exclusions MUST be additive, validated against the same allowlist and bounded.

Discovery MUST use discoverNextPublicCandidate and the existing PostgreSQL candidate store. It MUST stage only exact validated PUBLICATION_SAFE candidate bytes under their SHA-256 digest, leaving acceptedNewEvidence false.

Discovery MUST make zero model calls. It MUST NOT accept arbitrary repository lists, private sources, model routes or caller-supplied candidate bytes. Discovery and read-only operations MAY continue after inference expiry; expiry MUST prevent model invocation, not safe candidate inspection.

### Requirement: Exact staged readback

The readback action MUST require an exact staged SHA-256 digest, retrieve the stored candidate and use the existing verified journal readback.

Missing, corrupt or unavailable custody MUST remain distinguishable and MUST NOT be reported as empty history. Readback MUST make zero model calls and MUST NOT change candidate admission or canonical state.

### Requirement: Explicit bounded inference

The run action MUST require both operatorApproved=true and an exact staged SHA-256 digest. It MUST load and validate candidate bytes from PostgreSQL; caller-supplied candidate bytes are forbidden.

Readback MUST precede route selection. A completed or already-started work item MUST NOT trigger a duplicate inference call.

The only permitted route is the existing pinned baidu/ernie-5.5-flash-preview:free OpenRouter route. Before a new inference call, the runtime MUST verify that the existing key is usable, the exact catalog entry is unique and zero-priced for every pricing field, and PILOT_EXPIRES_AT is a valid future timestamp.

The runtime MUST make at most one invocation for one explicit operator-approved request. Missing key, unavailable catalog, nonzero price or expiry MUST fail closed with zero inference calls. Provider evidence, physical call count and existing journal readback MUST remain observable. Model output MUST remain a derived proposal, never canonical truth.

## Constraints

- Candidate staging is not operator admission.
- Discovery is not inference.
- A digest identifies exact content; it is not an authorization credential.
- The pilot is Preview-only and must not be represented as an operating production service.

## Spec Dependencies

- default:worker/core-contract — preserves the evidence, provenance and derived-interpretation boundary.
- default:ledger/postgres-storage — supplies the existing append-only PostgreSQL custody and verified readback boundary.
- default:pilot1/bounded-inference — supplies the bounded typed inference contract and route semantics.
