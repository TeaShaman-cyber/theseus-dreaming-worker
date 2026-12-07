# Repeated compression diagnostic (#190)

Baseline #197 is the fresh cohort, now reused deliberately for diagnosis,
not held-out qualification. The six baseline failures have exact source
witness spans in source-audit.json; all ten baseline claims contain at
most 50 whitespace-separated words. Missing facts were available to the
generator. This does not establish that the brevity instruction caused
the errors.

Frozen source 4ef624d0a36f8defc83f95bc12ab9f33e557fbe9. Same ten input
packets and Super native profile, unchanged 2000-character output parser
and 131072-token generation ceiling. Only the 1–2-sentence/50-word
instruction was replaced with "State the actual result and relevant
uncertainty." All ten actual calls complete, stop/DONE, original raw and
request/final hashes verified. No retry or paid fallback.

| Metric | Baseline | Compression instruction removed |
|---|---:|---:|
| Complete | 10 | 10 |
| Content correct under frozen rubric | 4 | 8 |
| Exact format | 10 | 8 |
| Both | 4 | 6 |
| Material updates, both | 3 | 4 |
| Input tokens | 6593 | 6453 |
| Completion tokens | 17384 | 17666 |
| Reported reasoning tokens | 16234 | 14850 |
| Summed request seconds | 168.962398 | 148.894797 |

Four content failures became passes, none of four prior content passes
regressed. Three prior combined failures became passes, one prior combined
pass lost delimiter spacing. Numeric-completion also became content-correct
but lacks delimiter spacing. Round5 completion still lacks an explicit
correctness assertion and confuses a commit with a checksum; round5 scope
still wrongly updates unchanged research disposition. The content rubric
is not exhaustive support validation: unnecessary uncertainty and confusing
comparisons between separate archival artifacts remain, as noted in grades.
No silent format repair or memory admission. Every packet support is UNASSESSED.

Different sequential hosted realizations, unknown model weights/load; reduced
reasoning and summed time are observed associations, not causal estimates.
No new provider charges asserted. NIM developer testing entitlement remains
the established research route. No production changes.

blind-review.json contains the original paired input records and answer texts
without arm labels, author grades or expected actions. The separate
blind-key.json maps presentation IDs to arms; do not reveal it until independent
judgments are frozen. Presentation is deterministic and answer lengths may
reveal the treatment. Independent adjudication has not occurred.

Reproduce with compare.py in the existing research Python environment. It
checks source spans, all request hashes, unchanged packet projection, paired
scores, usage accounting and blind packet reconstruction. This is not an
independent semantic judge. Raw streams remain owner-private on the VM;
sanitized observations are archived in Git, not a backup of raw streams.
