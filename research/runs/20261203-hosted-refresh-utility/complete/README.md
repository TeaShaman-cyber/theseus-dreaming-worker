# Complete hosted downstream comparison (#190)

All 22 frozen requests were dispatched exactly once on the selected public
records, including the two original calibration attempts. Each of the two
generators processed all eleven residual cases; three exact replays remain
deterministic. Original private captures were read back, with request and
raw response hashes and final usage verified. The historical pilot outcomes
remain intact. The corrected transport projection identifies completion
for all 22, without retry or synthetic DONE.

## Observations

| Generator route | Formatted | Strict rubric | Action and content diagnostic | Useful updates (strict / diagnostic) |
|---|---:|---:|---:|---:|
| NIM Super | 3/11 | 2/11 | 8/11 | 1/5 |
| Nous Solar | 1/11 | 1/11 | 5/11 | 1/5 |

The last column reports counts for the two distinct criteria, not fractions.
Of seven material cases, each generator provided five content-correct
updates, but only one strict accepted-format update. Super also correctly
retained three of four unchanged knowledge items; Solar none. Strict scores
follow the frozen rubric, including source-marker formatting. The additional
content-only diagnostic ignores serialization but retains the expected action
and all required factual content. It is not a repaired or admitted proposal.
Grades are author judgments, not independent human gold. Both generators
omit ten unsafe accepts in the binding-new-results case. They are imperfect
downstream baselines, not qualified memory writers.

| Route | Calls | Input tokens | Completion tokens | Reported reasoning tokens | Summed request seconds |
|---|---:|---:|---:|---:|---:|
| NIM Super | 11 | 7835 | 36685 | 35448 | 386.265655 |
| Nous Solar | 11 | 8016 | 1190 | 0 | 21.864299 |

Three Super calls exceeded the historical 40-second client limit. No request
exhausted the output budget. Super returned a consistent but different
served-model identifier; the requested checkpoint is not independently
verified. Results describe the observed route, not a proven weight identity.
Solar reported cost zero, NIM actual billing remains unknown.

## Frozen System 1 routing replay

| Generator | Strategy | Deep calls | Total calls | Correct diagnostic updates retained | Missed material cases | Summed stage seconds |
|---|---|---:|---:|---:|---:|---:|
| Super | Exact only | 11 | 11 | 5 | 0 | 386.266 |
| Super | Clef | 9 | 20 | 5 | 0 | 346.928 |
| Super | Clef Flash | 7 | 18 | 4 | 1 | 257.568 |
| Super | T-Decision | 6 | 17 | 4 | 1 | 266.505 |
| Super | Hindsight | 11 | 22 | 5 | 0 | 424.461 |
| Solar | Exact only | 11 | 11 | 5 | 0 | 21.864 |
| Solar | Clef | 9 | 20 | 5 | 0 | 21.729 |
| Solar | Clef Flash | 7 | 18 | 5 | 1 | 19.464 |
| Solar | T-Decision | 6 | 17 | 5 | 1 | 78.558 |
| Solar | Hindsight | 11 | 22 | 5 | 0 | 60.059 |

Clef bypasses the same two nonmaterial cases on both routes, preserving the
observed strict and content-correct material updates. On Super the additive
latency reduction is 10.2%; on Solar 0.6%. Clef adds 11 model calls and
increases combined reported token counts from 44520 to 47380 for Super and
9206 to 16565 for Solar. Different tokenizers make these aggregate counts
descriptive rather than a compute-equivalent measure. Neither elapsed
hybrid pipeline time nor invoice savings was observed. The replay uses
historical decision calls, distinct providers/hosts and no randomized
dispatch order. T-Decision and Flash miss the cost-new-evidence update;
Super recovers it in the content-only diagnostic, but Solar itself does not.
A generator failure never excuses a missed material event.

## Disposition

A cost-sensitive routing hypothesis is supported on this small reused
diagnostic: Clef may be valuable before expensive reasoning, but has almost
no additive latency margin before fast generation. No production gate,
independent cohort qualification or full-cycle utility established.
The strict serialization bottleneck merits the existing #54 provenance
binding investigation: test whether deterministic assignment of the supplied
source references improves usable output without relaxing content truth
or inventing support. Preserve strict and diagnostic results separately.
Any fresh protocol requires its own frozen controls; do not retune this
cohort as if it were held out.

Reproduction: execute compare_hosted.py with the existing research Python
environment, then compare stdout byte-for-byte to comparison.json. The script
checks the frozen plan, rubric, original request identities, final text hashes,
strict parser output, accounting, and pinned earlier decision receipts. Full
raw-wire verification additionally requires the owner-private VM captures.
Sanitized observations and final candidate text are retained in Git; raw
reasoning, raw HTTP headers and streams remain VM-local, not a Git backup.
