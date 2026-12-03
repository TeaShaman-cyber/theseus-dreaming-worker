# Partial v1 receipts (#190)

Execution source 8389dd3f989b3810ff08dc1f7e434a02a2205e53.
Hindsight run 47188743474, artifact 15765822485, ZIP SHA256
b108d253b5008de07a84ac1eae085e43f97c19938b0fc49a5e6d045803b3af27.
T-Decision run 47188743566, artifact 15767181862, ZIP SHA256
6832bf7f8206d7da62b946ecfb231e1ddbb9583c6fecbecd2462fbbc5800f3e4.
Both runs FAILURE/PARTIAL, six accepted observations each. All 9 and 15
original artifact files respectively verified byte-identical to ZIP.
Original primary verifiers replayed both partial summaries exactly.

The seventh question exceeded the research request budget of 1024
tokens (Hindsight explicitly reported 1067). T-Decision failed the
prompt token-vector bound before the seventh forward. This is a protocol
budget failure, not a model-quality result for the full roster.
Hindsight: four correct reviews, two unnecessary reviews, zero reuse.
T-Decision: three correct reviews, two safe reuses, one missed review
(postmerge status). Do not combine with later complete observations.
Preserve the negative evidence. Next protocol retains the identical
requests, fixture, labels and model pins; only the request budget changes.
