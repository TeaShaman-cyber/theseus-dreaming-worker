# Design: research-azure-translation

## Non-goals

No production stage, real history, new service, credential or authority change.

## Affected areas

- research/evidence-workspace/azure_translation.py: bounded translation and paired diagnostic.
- research/evidence-workspace/test_azure_translation.py: deterministic receipt and scoring controls.
- research/runs/20261201-azure-translation/: frozen translations and results.

## Approach

Use existing exact bilingual fixture, 18 Russian cases and corresponding English cases. Deduplicate original premise and claim strings in deterministic order. One Azure F0 batch RU->EN using governed az-owner token and fixed translator endpoint; no gold egress. Validate cardinality and target language; preserve raw response, character count, exact source strings and elapsed time. Freeze translations in Git before decision calls. Compare fresh original Russian, machine-translated English and authored English with identical joint relation and sufficiency questions, both existing Clef aliases, rotate order by case. At most 108 requests, fixed REST proxy, existing quota guard, 4096-byte/1024-token limits, no retries, stop on malformed response. Track per-arm class/policy outcomes and matched transitions, tokens and latency. Translation changes only text; original retained. No claim independent labels, exact hosted weights or billing proof.

## Key decisions

Translation is a candidate preprocessing step, not an accepted production stage. Reuse shared request and scoring helpers.

## Trade-offs

Reused synthetic sample; author translations are reference texts, not certified human gold. Azure can alter meaning.

## Spec impact

No-op deltas.

## Testing

Red/green on mapping, request identity, policy scoring and archive replay.
