# Design: public-cloud-discovery

## Approach

Reuse the existing public repository allowlist and canonical admission.
Select at most one eligible issue per repository from a bounded anonymous
GitHub list, excluding caller-supplied prior issue roots; preserve its
body and latest comment as bounded hashed excerpts. Repository visibility,
exact issue identity, research prefix and comment locator are verified.
Order by update timestamp and issue number, sort evidence by sourceRef.
Use fixed research task shared with the existing Python preparer.
At least two distinct repositories are required. HTTP failure, invalid
identity, malformed data or exceeded response/deadline bounds fail closed;
no partial candidate on acquisition failure, no automatic retry.
Fetch only fixed GitHub API paths with anonymous GET and no redirects.
No model or private source dependency. Candidate has acceptedNewEvidence
false and PARTIAL/UNKNOWN; exact digest is available for independent
operator admission. Caller owns persistent exclusion state; no claim of
unattended or source-level novelty/deduplication.

## Affected areas

- `src/dreaming/public-packet.ts`
- `src/dreaming/public-source-discovery.ts`
- `config/public-research-task.json`
- `tools/agent/prepare_history_public_packet.py`
- `test/public-source-discovery.test.mjs`
- `docs/history-public-selection.md`

## Testing

Loopback/injected fetch fixtures: exact public source and hash,
determinism under shuffled rows, excluded/nonresearch/PR/empty sources,
private repo, rate limit, wrong issue or comment identity, oversized
response, admission remains false and independent admission works.
Existing JS/Python, typecheck, lint and SpecD. Live anonymous read-only
probe when public API budget permits; no model inference or cloud secret.
