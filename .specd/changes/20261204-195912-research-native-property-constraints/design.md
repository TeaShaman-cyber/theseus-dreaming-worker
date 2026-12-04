# Design: explicit constraint guard

## Approach

Typed subject, role, revision and ordinal checks on the verified candidate
catalogue. All specified fields conjunctive; malformed/unknown field is
rejected, absent fields are not evidence of unconstrained intent. Exact
scope role, exact subject, revision membership, numeric ordinal equality;
missing candidate field is incompatible. Filter before model selection and
veto a selected candidate afterward, never substitute another candidate.
No arbitrary path, new authority or execution behavior.

Separately evaluate a deliberately narrow text binder. Recognize only
anchored single explicit scope/revision/ordinal clauses followed by comma
and a nonempty question. Map known role names and subject aliases from
fixed packet scope roster (including lifecycle without lookup support).
Exact canonical identifiers, full lowercase 40-hex revision, bounded
integer ordinal. No general negation or discourse interpretation; unknown
syntax/subject/role is UNBOUND, not evidence of absent constraints. Preserve
literal prefix and typed key; remainder unchanged. Do not equate UNBOUND
with a verified compatible intent. No promotion of model decisions.

Freeze fresh author-labeled contrastive examples before implementation;
positive and incompatible scope clauses, revisions and ordinals, malformed
and paraphrased clauses, negation and contrasts. Measure extraction fidelity
and candidate compatibility separately; compare original candidate sets,
explicit typed gold filter and text-bound filter. Preserve old 24-row
model study and replay its archived choices with post-selection veto as a
retrospective control, not a new independent model result. Report false
exclusions and unbound constraints; no live inference or token savings claim.

## Affected areas

- `research/runs/20261204-native-property-constraints/`
- `test/native-property-constraints.test.mjs`

## Testing

Exact typed field checks, malformed constraint rejection, no mutation,
unknown binding, incompatible role/revision/ordinal, preservation of
compatible candidates, historical D20 replay, complete fixture and hashes.
