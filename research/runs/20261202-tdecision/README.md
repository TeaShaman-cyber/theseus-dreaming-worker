# T-Decision bilingual CPU diagnostic (#166)

Run [46976029340](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/46976029340), SUCCESS; exact execution source 765affeab68003d6686c6087ab2743acd6805d28. Artifact 15657919266, ZIP SHA256 fcd1ab95a96683fc20d9b0107d0d7523752b19f91591d2639c61dcf3c5038125; downloaded ZIP and all original members independently checked. First failed run is retained in failed-preflight/.

Public synthetic fixtures only: 18 matched cases each original English, Russian and frozen Azure-translated English. Two separate questions per case, same semantic criteria as #174. T-Decision 0.8B Q8_0, exact GGUF/adapter and llama.cpp revisions in receipt header. CPU-only four threads, no projector, no reuse of prompts, 2048 single microbatch and context; log confirms model and runtime causal attention 0, flash attention enabled. Pinned dependencies. No production changes or private data.

| Arm | Relation correct /18 | Contradiction /6 | Neutral /6 | Correct decisive /12 | False decisive | Valid neutral defer /6 | Policy correct /18 |
|---|---:|---:|---:|---:|---:|---:|---:|
| EN | 17 | 6 | 5 | 12 | 1 | 5 | 17 |
| RU | 14 | 6 | 2 | 11 | 3 | 3 | 14 |
| Azure | 16 | 6 | 4 | 12 | 1 | 5 | 17 |

Historical Hindsight joint EN/RU/Azure policy 16/13/16, Clef Flash 18/15/17, Clef 16/16/16. Same cases and policy, not simultaneous comparison, different framing, runtime and quantization. No controlled architecture or speed conclusion. Translation improves three T-Decision cases, regresses none, leaving one shared incorrect decision (numeric threshold interval 40–60 ms vs <50 ms). All three languages falsely classify this interval as sufficient; native RU also mishandles noon scope and revision scope and defers one actual contradiction. Explicit numeric/identity checks should remain deterministic.

108 logical questions, 142 physical forwards (34 full-vocabulary retries), 19016 physical prompt tokens, 142 physical generated tokens, 155.607 s summed request latency, 179.92 s client elapsed. Adapter reports zero output tokens for its logical interface, not zero physical generation. Client peak RSS 1089988 KiB excludes the separately running server; runtime memory projection 1517 MiB is not measured peak RSS. Cold runner build 209 s, model download 11 s. Periodic cost therefore includes startup/build; not yet a production sizing measurement.

Important probability limitation: median unnormalized requested-label mass only 0.007124 for relation and 0.001844 for sufficiency. 23/54 relation and 11/54 sufficiency questions needed full-vocabulary retry. Normalized option probabilities are conditional on the supplied label set; high normalized confidence is not evidence of high unconditional label mass or domain calibration. Cause unknown; check official readout semantics and matched BF16/backend controls before any probability threshold. No tuning on reused fixtures.

Primary verifier replay byte-identical; independent.py recomputes probabilities from raw selected logprobs, exact complete journal parity and policy metrics. audit.json preserves per-case results. Next separate bounded pair-selection experiment reuses SS #392 packets and explicit DEFER; no inference on insufficient candidate counts. Model not qualified, no mandatory stage, no production authority changes.

Review hardening: both audit CLIs read only fixed sibling archive files; no caller-supplied paths. The two exact SS #392 input files are retained locally under ss-retrieval.json and ss-agent-summary.json (source commit 182197d76c1ec22833132bdfe1a489db99171bc4), checked against the previously frozen SHA256 identities. Both audit outputs remain byte-identical.
