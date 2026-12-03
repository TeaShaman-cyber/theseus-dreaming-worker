# Design: research-public-knowledge-refresh

## Non-goals

No private conversation access, event deletion, source authority change, automatic memory writing, production gate, paid API, new database or runtime deployment.

## Affected areas

- `research/runs/20261203-public-knowledge-refresh/fixture.json` — public source excerpts, scoped gold and provenance.
- `research/evidence-workspace/public_knowledge_refresh.py` — paired bounded decision protocol.
- `research/evidence-workspace/tdecision_probe.py` — opt-in request budget; unchanged defaults for prior protocols.
- `research/evidence-workspace/test_public_knowledge_refresh.py` — exact reuse, source identity, frozen request and accounting controls.
- `.github/workflows/tdecision-cpu.yml` — existing T-Decision route.
- `.github/workflows/hindsight-decision-cpu.yml` — existing Hindsight route.
- `research/runs/20261203-public-knowledge-refresh/` — eventual receipts and replay.

## Approach

Selected real public issue comments with exact character excerpts, body digests, timestamps and URLs, and actual derived proposal claims from the archived #134 public run. Explicit replay controls reuse the identical source record, never discard an incoming source. Each task is scoped to one tracked knowledge item; REUSE does not mean ignore the event globally. New evidence or status transition calls for REVIEW even if values repeat. UNCERTAIN routes to REVIEW. Gold author-assigned before model invocation; no independent annotation, representativeness or full history claim. Compare always-review, exact identity only, and residual three-choice System 1. Same state, criteria and instructions for T-Decision and Hindsight; distinct pinned runtimes and tokenization. No threshold fitting. Exact source identity bypass only. Count safe avoided review and missed material updates, preserve all source references. Downstream full-analysis baseline on same records, score actual useful update artifacts and replay each routing decision; separate further implementation under this issue, not claimed by initial decision comparison. Compare additive costs, not counterfactual wall latency. Do not modify the existing first-pass independence contract.

## Key decisions

Focus the economics on one repeated operation. Do not rank all available models before verifying marginal usefulness. Initial labels are research controls, not admission authority.

## Trade-offs

Small purposively selected real public records, excerpts not full history, some correlated events and questions, known labels visible to implementer. No production or general accuracy claim.

## Spec impact

No-op deltas.

## Testing

Exact input digest, source-span identity, gold isolation, exact replay bypass, conservative uncertain policy, complete/partial receipts, usage and route-specific accounting.

## Protocol v2 budget correction

The first two runs stopped before question seven at the 1024-token limit. Preserve partial-v1 receipts. Increase only the shared public-refresh request budget to 1792 tokens within the existing 2048-token CPU runtime; Hindsight model configuration permits the larger input. No question, gold label, source text, model pin or routing policy changes. Prior protocols retain their original bounds. Re-run the same roster; do not aggregate partial-v1 observations with v2.
