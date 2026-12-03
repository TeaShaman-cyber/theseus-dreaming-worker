# Revised prompt control (#190)

Run 47211616407 SUCCESS, source df7c8f07fa6745066e651bdb605ed1bcbc3fba69.
Artifact 15777360997, ZIP SHA256
4491f47a7621c1d0ab8516226110ab36388ad83d7ba621f87a9400f387355a5a.
Eleven original files byte-identical. Primary receipt and independent
journal/cost accounting replay PASS. The same pinned Phi-4 CPU runtime,
user state, output grammar, 192-token output budget, frozen rubric and
routing receipts as v1; only the system prompt changed.

V2: 11 calls, 6424 prompt tokens, 779 output tokens, 183.403424 s summed
request latency. Six literal placeholder copies in v1 become zero in v2;
length stops 3 -> 2. Strict substantive rubric 0/11 -> 1/11; the successful
case is binding-new-results. That candidate exceeds requested brevity
but meets the frozen content rubric. Several partially correct responses
remain incomplete, stale or wrongly framed as UPDATE. Grades are
researcher judgments against a pre-outcome rubric, not independent
human adjudication. This is post-outcome prompt repair, not held-out
validation.

Clef replay preserves the one fully useful update and skips two
non-material cases: 11 decision calls plus 9 generation calls,
14283 reported input tokens across tokenizers, 727 output tokens,
168.079869 s additive request latency, versus 11 calls, 6424 input,
779 output and 183.403424 s exact-only. The estimated saving is 15.323555 s
(8.35%), not measured end-to-end wall time or monetary savings.
Flash and T-Decision still miss a material update regardless of the
generator's failure on that record. Hindsight adds overhead without reuse.

No production admission. The weak generative baseline prevents a credible
general utility claim. Do not tune Phi-4 further on this reused cohort;
a capable downstream generator and independently evaluated fresh records
are the appropriate next research control. No paid inference or private
history egress. See ../paired-comparison.json and ../paired_audit.py.
