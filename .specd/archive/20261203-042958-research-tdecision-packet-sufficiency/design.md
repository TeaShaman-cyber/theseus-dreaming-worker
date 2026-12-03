# Design: research-tdecision-packet-sufficiency

## Non-goals

No production gate, candidate suppression, threshold fitting, private history, paid API, new store or scheduled service. No changes to unrelated PRs.

## Affected areas

- `research/evidence-workspace/tdecision_packets.py` — roster, bounded choice driver and replay.
- `research/evidence-workspace/tdecision_packet_fixture.json` — fresh bilingual diagnostic cases.
- `research/evidence-workspace/test_tdecision_packets.py` — protocol and negative controls.
- `.github/workflows/tdecision-cpu.yml` — explicit B2 branch opt-in, reuse pinned CPU route.
- `research/runs/20261203-tdecision-packets/README.md` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/SHA256SUMS` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/attempts.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/audit.json` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/cpu.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/disk.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/health.json` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/independent.py` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/llama-binary.sha256` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/llama-source.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/llama-version.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/memory.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/model-files.sha256` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/models.json` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/receipt.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/runtime.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/server.log` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/summary.json` — research evidence or audit.
- `research/runs/20261203-tdecision-packets/time.txt` — research evidence or audit.

- `research/evidence-workspace/test_tdecision_packets_archive.py` — exact receipt regression.

## Approach

51 retrospective packets exactly as B1, 24 new cases (four engineering scenario families × full/partial/none × RU/EN). Historical labels are coverage proxies: two/one/zero exact gold records available. Fresh questions distinguish negative answers supported by evidence, uncertain scope, conflicting observations, wrong revision and irrelevant data. Fresh packet gold assigned before inference; no model-based judging or claims of independent qualification. No gold, scenario class, previous decision or source IDs revealing class in model input. Full means enough scoped evidence to answer, including a supported negative answer; partial means relevant but incomplete/conflicting; none means no applicable evidence. Historical tasks also require two distinct evidence records. Exact empty packet yields NONE without inference; nonempty one-record packets would require semantic evaluation. Ties remain DEFER, not NONE.

Reuse A/B1 shared observation and validation; exact official pinned Q8_0 and adapter/llama.cpp, CPU four threads, single microbatch, no prompt cache, <=1024 prompt tokens, max 75 packets/67 logical model calls/134 physical forwards, one full-vocabulary retry for missing label IDs only. Preserve raw label logprobs, exact request/prompt identity and physical journal. Compare full precision/recall, false FULL, missed FULL, partial vs none, ties, confusion by cohort/language and deterministic always-nonfull/structural baseline. B1 only historical comparator for decisive vs defer, not exact three-class results. Record costs including cold setup. No use of score as authority. Subsequent matched downstream control/treatment uses same full candidate packet and adds only an advisory distribution, while independent first passes remain independent.

## Key decisions

Separate semantic sufficiency from pair enumeration. Do not equate exact gold overlap with semantic sufficiency outside the synthetic retrospective fixture. Fresh cases paired across languages; 12 independent semantic cases, not 24 independent cases. Treat current run as diagnostic, not model selection. No threshold tuning.

## Trade-offs

Small authored corpus with no independent adjudication; fixed label order; quantized backend/readout limitations from A/B1 remain unresolved. No causal benefit to downstream reasoner established.

## Spec impact

No-op deltas.

## Testing

Red/green frozen roster, fixture digest, gold isolation, empty bypass, full/partial/none and ties, exact identity and raw probability replay, partial receipt and bounded retry.
