# Explicit property constraints (#190)

Prospective author-labeled calibration, frozen at
0dc9af9df1ef6495c2ba748fc0df0164fef2f0fe before implementation. No independent
or blinded gold, no new model calls, no production adoption.

Separate exact typed compatibility (subject, role, full revision, ordinal)
from limited text binding. A typed constraint is conjunctive; missing
candidate field is incompatible, malformed constraints rejected. A bound
clause can filter candidates or veto a prior selection, never substitute
another key. UNBOUND selections remain provisional, not verified intent.

Fresh 24-row cohort: 14 correct bindings, 3 missed, 1 wrong, 6 correct
unbound. Of 17 author-bound constraints, 14 were recovered exactly. The
nine desired keys were present before filtering and retained afterward.
On the 17 gold-bound rows, the typed gold filter excludes eight candidate
occurrences; text binding misses one exclusion and adds no false exclusions
relative to that conditional typed oracle. The seven gold-unbound rows
are not included in the oracle comparison. C21 falsely binds the initial
lifecycle clause despite an alternative later in the sentence. This is a
real semantic error even though no desired single key is labeled. C13–C15
are missed bindings (negated contrast, suffix role constraint, ordinal
paraphrase). C20 shows that a correctly parsed scope does not resolve a
compound intent. No tuning to improve the frozen cohort score.

Retrospective replay of the archived NIM decisions, verified against the
original comparison: before 10 correct selections / 1 wrong / 2 missed /
11 correct abstentions; after 10 / 0 / 2 / 12. D20 is vetoed because its
selected artifact-content key conflicts with an explicit lifecycle role.
The same guard would empty D20's candidate set before dispatch. One of the
18 historical batch rows is excluded, not a measured model-call or token
saving. Ten remaining historical selections are UNBOUND_PROVISIONAL, not
newly verified semantic bindings. No new model result is inferred.

The narrow text binder is not an acceptance gate for unrestricted prose.
Next distinguish caller-supplied typed constraints from candidate bindings
proposed by a model, and test explicit alternatives/negation on a new
cohort before broader automation. Do not equate exact source custody or
constraint compatibility with correct interpretation.

Replay with Node 22: `node research/runs/20261204-native-property-constraints/guard.mjs`
emits the two existing verification messages then JSON identical to
report.json. Five new focused tests, 600/600 full JS tests PASS. Original
selection and disambiguation artifacts unchanged. SpecD research witness.
