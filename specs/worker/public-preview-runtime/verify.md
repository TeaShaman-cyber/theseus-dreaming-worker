# Verification: Public Preview Pilot Runtime

## Requirements

### Requirement: Preview-only access boundary

#### Scenario: non-Preview or non-POST request

- **GIVEN** the function is deployed outside Preview or receives a non-POST request
- **WHEN** a caller invokes the existing route
- **THEN** the request fails closed without opening the ledger or contacting a model

### Requirement: Read-only probe

#### Scenario: probe with existing Preview bindings

- **GIVEN** the existing Preview bindings are present
- **WHEN** the operator requests probe
- **THEN** runtime, region, ledger schema, candidate table, expiry and pinned-model eligibility are reported
- **AND** no candidate or journal row is written
- **AND** physical model calls equal zero

### Requirement: Bounded public discovery

#### Scenario: discovery with additive exclusions

- **GIVEN** the existing candidate table is available
- **WHEN** the operator requests discover with optional additional public issue exclusions
- **THEN** the exact 44 historical roots remain excluded
- **AND** additional roots are validated and added without replacing the historical set
- **AND** only fixed public repositories are read
- **AND** the exact unaccepted candidate is staged by SHA-256
- **AND** the response reports zero external model calls

#### Scenario: invalid discovery scope

- **GIVEN** a caller supplies repositories, private sources, model routes or candidate bytes
- **WHEN** the operator requests discover
- **THEN** the request is rejected before source acquisition or model inference

### Requirement: Exact staged readback

#### Scenario: exact candidate readback

- **GIVEN** an exact staged digest exists
- **WHEN** the operator requests readback
- **THEN** the byte-identical candidate and verified journal state are returned
- **AND** inference is not invoked

#### Scenario: missing or corrupt custody

- **GIVEN** the requested digest is absent, corrupt or the database is unavailable
- **WHEN** the operator requests readback
- **THEN** the runtime distinguishes NOT_FOUND, CORRUPT and STORAGE_UNKNOWN
- **AND** no inference is invoked

### Requirement: Explicit bounded inference

#### Scenario: missing explicit approval

- **GIVEN** the request omits operatorApproved=true or a valid digest
- **WHEN** the operator requests run
- **THEN** the request is rejected before provider eligibility or inference

#### Scenario: expired inference window

- **GIVEN** PILOT_EXPIRES_AT is missing, invalid or not in the future
- **WHEN** an otherwise valid run reaches route selection
- **THEN** the runtime returns EXPIRED
- **AND** it makes zero key/catalog requests and zero model calls

#### Scenario: unavailable or nonzero-priced route

- **GIVEN** the key is unusable, the exact model is absent or duplicated, free allowance is exhausted, or any pricing field is nonzero
- **WHEN** an otherwise valid run reaches route selection
- **THEN** the runtime rejects the route
- **AND** physical model calls equal zero

#### Scenario: eligible new run

- **GIVEN** the operator explicitly approves the exact staged digest
- **AND** the key, zero-price catalog entry and expiry are valid
- **AND** verified readback establishes that the work has never started
- **WHEN** run is invoked
- **THEN** only the pinned ERNIE route is eligible
- **AND** at most one physical model call occurs
- **AND** the existing journal is independently read back

#### Scenario: replay

- **GIVEN** the work already has a start, completion or partial result
- **WHEN** run is invoked again with the same exact digest
- **THEN** the existing readback is returned
- **AND** no route lookup or second inference occurs

### Requirement: Separation of authority

#### Scenario: candidate staging does not imply inference

- **GIVEN** discovery has staged a new candidate
- **WHEN** no explicit operator-approved run request is made
- **THEN** no model inference or canonical write occurs
- **AND** the candidate remains unaccepted

## Deferred live acceptance

The protected Preview SSO/deployment inspection and live candidate-table,
discovery and exact readback checks are deliberately not claimed by this
local implementation verification. They are tracked in the follow-up
preview-runtime-live-acceptance change and must pass before the public
Preview pilot is considered operationally accepted.
