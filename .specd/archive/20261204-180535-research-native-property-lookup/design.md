# Design: exact native property lookup

## Approach

Reuse preparePacket and native archive/journal replay. Match full trusted
scope and explicit property selector. Two supported properties: declared
artifact member SHA256 (matching both revisions), and recorded v6 journal
KNOWN_FAILURE code at a specified ordinal. Source paths are fixed, not
request parameters. Verify exact bytes against packet source hashes and
manifest member hashes before extracting. Refuse mismatched scope, absent
property, malformed or ambiguous source; never substitute fingerprint,
manifest digest, overall execution status or inferred scientific support.
Return source digest, locator and verified scope with value. No dynamic
SQL, arbitrary paths, model calls, generic NL-to-key classifier or runtime
integration. Requests are author-bound diagnostic controls, not evidence
of automatic scope selection.

## Affected areas

- `research/runs/20261204-native-property-lookup/`
- `test/native-property-lookup.test.mjs`

## Testing

Exact R04 and Birch v6 values; wrong scope/role/revision/property/ordinal;
missing, modified and ambiguous evidence fails closed. Reconstruct packet
with existing verifiers. Measure incremental evidence bytes separately
from model tokens; no model or cost claims. Preserve original PR207 data.
