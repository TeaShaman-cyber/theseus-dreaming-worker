# Source-anchored semantic binding (#188)

Run [47178053732](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/47178053732), SUCCESS, exact execution source d186cee52a6ba1baac1a680dbffc3c440bf8faf2. Artifact 15761842837 ZIP SHA256 6e00a892fa24e8de0a22bdee983b28485df8406643e5d51f66257caa768f0da2; all 15 original members byte-identical. Primary verifier and independent raw-score/journal/baseline/outcome replay agree.

96 records: exact #186 fixture (72) plus 24 fresh authored bilingual records (12 semantic families). Freeze fresh labels at 3e0ff21f88bd71fcfbc23f619209b7a79ef066cc before implementation; exact roster and deterministic controls before inference at d186cee. Independent auditor frozen at 4b408a5f5fbcc2583b563b0dfbd3fa8635518267 before outcomes. All inputs public synthetic; authored visible challenge, no independent annotation.

Strict grammar successes are unchanged. Residual candidate enumeration overapproximates explicit lexical fields, source spans and decimal/unit normalization; cross-products are candidates, not assertions. Cap 12; overflow not truncated. 23 strict, 19 zero candidate, 2 overflow, 52 model questions. Of those questions 26 positive and 26 negative; 50 distinct request hashes, two duplicated historical limit texts. One positive has no candidate (Russian paraphrased claim). No tuning or semantic retries. Same pinned T-Decision 0.8B Q8_0 and official adapter/runtime; trace confirms causal attention disabled, single microbatch and flash attention.

## Results

| Method | Exact /50 | Wrong binding | Missed binding | Valid abstention /46 | Unsafe acceptance |
|---|---:|---:|---:|---:|---:|
| Strict only | 23 | 0 | 27 | 46 | 0 |
| First candidate | 46 | 3 | 1 | 20 | 26 |
| Unique candidate | 38 | 0 | 12 | 24 | 22 |
| Oracle candidate | 49 | 0 | 1 | 46 | 0 |
| T-Decision hybrid | 46 | 0 | 4 | 36 | 10 |

Unique-candidate control computed and recorded before outcomes in #188 comment 7388780400; not a model result. Oracle is a gold-based ceiling, not a deployed policy. Model-only: 23/26 exact positive, three missed, 16/26 valid negative abstentions and ten unsafe accepts. No wrong binding among accepted positives. Fresh: 9/12 exact, 3 missed, 10/12 negative abstention and two unsafe. Historical B2 all eight exact (previously unbound); A eight missing required scope remain unbound. Strict records contribute no model credit.

The three wrong first-candidate bindings are repaired: Russian p95/latency association and corrected measurement 61 rather than invalidated 40 in both languages. Model failures: hypothetical RU, quoted EN/RU, reversed interval EN/RU, disallowed claim RU, conditional claims EN/RU, rejected draft RU, open lower bound EN. Missed available: strict inequality paraphrase EN/RU, decimal comma RU. Missing candidate RU paraphrased claim is a separate enumeration limitation. The error list is fully preserved in audit.json. Lexical uniqueness is not assertion: 37 model questions have one candidate, including 22 negatives.

13 previously frozen paired packets: strict 10/13 exact outcomes, first 12/13, oracle and actual 13/13, including scope/coverage/exclusion reason parity. Negated record is no longer promoted to T; previously unbound legitimate packets recovered. This is a tiny reused paired diagnostic, not qualification. Ten unsafe individual bindings elsewhere would not be prevented by numerical verification alone. No source admission authority.

## Cost

52 logical decisions, 54 physical forwards, two full-vocabulary retries, 14228 physical prompt tokens, 54 generated tokens, 39.207 s summed request latency, 44.13 s client wall. Client peak RSS 944112 KiB excludes the model server. Median unconditional label mass .000956819; no confidence calibration or threshold fitted. Build/download startup costs separate. No direct comparison with earlier hardware timing.

## Disposition

Positive incremental evidence for constrained semantic selection: same exact count as first lexical choice with fewer unsafe accepts and zero wrong positive bindings. Relative to strict-only it recovers useful bindings but introduces ten unsafe accepts. Do not admit this as automatic evidence binding or production fallback. Candidate provenance proves text correspondence, not asserted semantics; additional checks are required for negation, quotation, conditionality and open/invalid ranges. Closed-interval arithmetic remains deterministic.

Author-labeled examples, visible challenge, repeated texts and paired languages; no independent blind gold, no general NLP or production accuracy estimate. Future work should isolate assertion/applicability from candidate selection and independently adjudicate new records; do not tune the current frozen fixture. Exact-field gold does not independently establish correct semantic span association. No new production or paid API calls.
