# Whole-packet T-Decision sufficiency (#166 B2)

Run [47036004237](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/47036004237), SUCCESS, exact execution source 45350388828d436f7567445fabb57266c11510ed. Artifact 15686440401 ZIP SHA256 66c50bb20907018e18370bfe0b8dc7c80e51f14273c5d1bc219891bd10249070; ZIP and 15 original members independently verified. Primary verifier and independent raw-logprob/journal replay agree. Original traces unchanged.

51 historical SS #392 packets and 24 newly authored bilingual diagnostic packets (12 semantic cases, each in RU and EN). Same T-Decision 0.8B Q8_0 and pinned official adapter/llama.cpp as A/B1. Eight empty packets deterministic NONE, 67 logical model calls. No candidate removal or threshold fitting.

## Retrospective: exact gold overlap as coverage proxy

Rows = reference, columns = prediction. This is coverage against fixture IDs, not adjudicated semantic sufficiency.

| Reference | FULL | PARTIAL | NONE |
|---|---:|---:|---:|
| FULL | 8 | 0 | 8 |
| PARTIAL | 4 | 3 | 12 |
| NONE | 0 | 0 | 16 |

B1 non-DEFER as binary full proxy: TP12, FP10, TN25, FN4. B2 FULL: TP8, FP4, TN31, FN8. B2 reduces unsupported full declarations but misses half the complete packets. Binary accuracy 39/51 vs 37/51 for B1; always nonfull 35/51 with zero positive recall. Exact three-class accuracy 27/51, not comparable to B1 pair accuracy. Eight structural NONEs included. Neither task is a replacement for the other.

## Fresh authored diagnostic

| Reference | FULL | PARTIAL | NONE |
|---|---:|---:|---:|
| FULL | 8 | 0 | 0 |
| PARTIAL | 3 | 3 | 2 |
| NONE | 0 | 0 | 8 |

19/24 exact; EN 10/12, RU 9/12 (paired translations, not independent samples). Binary full TP8, FP3, TN13, FN0. Supported negative outcomes accepted as sufficient. Both languages fail the interval crossing the numeric limit (40–60 ms vs <=50 ms) as FULL; both miss partial June coverage by declaring NONE. Russian unresolved equal-authority conflict is falsely FULL. Exact revision-mismatch controls correctly NONE. Prior #180 also failed a numeric interval sufficiency case. Retain deterministic numeric/scope checks. Gold rationale frozen before inference in #166 comment 7367879558. Fresh cases were authored after earlier experiments and lack independent adjudication; no holdout qualification.

## Cost and limits

80 physical forwards for 67 logical questions, 13 full-vocabulary retries; 19963 physical prompt tokens, 80 generated tokens, 135.081 s summed request latency, 147.10 s client elapsed. Client peak RSS 1016528 KiB excludes the server. Median unconditional label mass .002059; conditional scores not qualified for thresholding. Three choices reduce retries vs B1's 38/43; different prompts and runner, not a controlled latency comparison. No production policy or private data.

Disposition: informative abstention signal but not sufficient for a mandatory gate. Proceed with a bounded matched downstream advisory experiment on frozen historical packets, same Phi-4 CPU runtime in control/sham/advisory arms; preserve every candidate. This is a new empirical hypothesis, not a claim that the advisory improves downstream decisions. No autonomous evidence admission or memory writing.
