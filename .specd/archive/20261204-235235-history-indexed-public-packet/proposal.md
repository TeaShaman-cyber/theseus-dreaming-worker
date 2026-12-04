# Proposal: indexed public research packet

## Motivation

#134: recent and random bounded pages produced thematically narrow public
references. An indexed exploratory read found 21 additional references across
seven project repositories in 80,114 locally read characters; the preceding
48-session time-stratified page sample found five in 1,019,357 characters.
The samples are descriptive, not a controlled relevance benchmark.

## Proposed solution

Preserve the accepted local reader and recent selector. Add opt-in indexed
selection using existing Session Search FTS, bounded per-project/month/root
sampling and optional explicit URL exclusion for exploratory diversity. Prepare
a public-evidence request for the existing Pilot2 CLI using a separate URL-only
boundary and independently verified public issue sources.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence/interpretation separation; no normative change.
  - Depends on (added): none

## Impact

Operator tools only. No private message egress, new source authority,
scheduler, storage, deployment, model routing change or canonical-memory write.
