# Paired representation comprehension (#155)

Issue: https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/155

Test whether the existing lossless columnar representation preserves a model's
ability to bind fields to the right card and source. This is a synthetic
representation stress test, not a new inference stage, RCA accuracy test,
statistical equivalence proof or justification to use an LLM for exact lookup.

Six packets / 24 manually specified answers cross-checked by a separate
deterministic selector oracle. Both arms use the existing serializer and
the same question and system text, no truncation, alternating arm order.
Treat malformed or incomplete JSON as a rejected response; compare exact
items and exact packets, including paired discordance. Null is not a
missing key. Provider-reported prompt/completion/total usage is separate
from byte and tokenizer counts. Finish other than stop is an output
rejection; missing accounting, model mismatch, nonzero reported cost or
transport failure stops the sequence.

The preregistered route is free-only Nous HY4 Flash, at most twelve
sequential attempts (six pairs), max 512 completion tokens, <=12 KiB request
bytes, 20 s deadline, temperature 0, reasoning disabled, no retries or
fallback. No real history or telemetry is transmitted. This is a bounded
synthetic experiment and catalog/usage evidence is not billing readback.

Verify frozen fixtures and scoring without network:
```
cd research/openrca && python3 -B -m unittest test_comprehension
# from repository root with the pinned compatible Node and installed dependencies
node --experimental-strip-types --test test/openrca-comprehension.test.mjs
```
The runner requires a clean Git checkout and a new JSONL basename in an
operator-selected external scratch directory. For each of the six fixture
IDs invoke `node --experimental-strip-types /absolute/checkout/research/openrca/run-comprehension.mjs --run ID ID.jsonl`
once; stop on first blocked attempt. `--verify ID file` reconstructs the
request hashes and scores from the receipt, without network.
