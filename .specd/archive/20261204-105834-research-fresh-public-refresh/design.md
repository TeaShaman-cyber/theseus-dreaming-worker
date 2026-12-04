# Design: fresh public refresh transfer

## Non-goals

No production gate, memory promotion, paid fallback, private source,
threshold tuning, mathematical-specialist benchmark or new runtime.

## Affected areas

- `research/runs/20261204-fresh-public-refresh/`: complete source comments,
  frozen scoped cases, exact requests and receipts.
- `research/evidence-workspace/fresh_public_refresh.py`: thin reuse of
  existing decision question, validation, quota guard and metrics.

## Approach

Twelve source comments from public Model Usage Lab, Cloud Shell and Public
Observatory, twelve scoped tasks (seven material, three semantic reuse, two
constructed exact replays). Three pairs have two scopes each. The same incoming
event may matter for one scope and not for another. Full source bodies,
locators and hashes are frozen before inference. No overlapping previous
fixture source hashes. Author labels and downstream required facts are frozen,
not independent human adjudication. Existing Clef question, model and response
validator unchanged; no gold in model input. Exact replays bypass inference.
Ten requests, bounded guarded Workers AI free allocation. Preserve original
rows and pending reservations; stop on refusal or ambiguous dispatch. No retry.
Compare material misses and marginal safe reuse before downstream phase.
If no safe marginal gain or a material miss, record counterexample and evaluate
whether another costly downstream run would change the adoption decision.
No automatic promotion. Reuse packet-v1 if downstream is warranted.

## Key decisions

Selection of new records and scopes is purposive and correlated; not a
random population or blinded independent gold. Lifecycle change and scientific
claim change are distinct. All incoming events remain retained.

## Trade-offs

Small diagnostic, model checkpoint unknown, no representative rate estimate.

## Spec impact

No-op deltas.

## Testing

Source/hash/chronology identity, replay bypass, scope contrast, unchanged
question and gold exclusion, validated receipt and full research QA.

## Observed disposition

Fresh Clef arm complete: one additional safe reuse, all seven material
reviews retained, two unnecessary reviews. Proceeded with the predeclared
matched Super control because marginal safe reuse was positive. Reused the
existing packet protocol, model parameters and transport; added an explicit
frozen-cohort selector only. All ten calls complete with correct format,
four substantive rubric passes including three material updates. Replay
retains these three and skips the correct R04 RETAIN, additive request
time 168.962 to 152.938 seconds. No observed live hybrid time or billing
savings, no gate admission. Author grading, independent adjudication
remains outstanding. Source/readback and archive tests verify exact records.
