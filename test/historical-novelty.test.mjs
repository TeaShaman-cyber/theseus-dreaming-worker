import assert from 'node:assert/strict';
import test from 'node:test';
import {
  findExactClaimMatches,
  prepareHistoricalNoveltyAssessment,
} from '../src/dreaming/historical-novelty.ts';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';

const hash = value => sha256Fingerprint(value);
const proposal = {
  type: 'HYPOTHESIS',
  claim: 'A compact-prompt advantage disappears after label balancing.',
  why_plausible: 'The observed fixture is label-skewed.',
  source_refs: [{ source_ref: 'https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25', evidence_hash: hash('proposal evidence') }],
  falsifier: 'A replicated balanced paired run retains the advantage.',
  required_evidence: ['Identical paired fixtures', 'Independent correctness scoring'],
  competing_explanations: ['Sampling variance', 'Label imbalance'],
  uncertainty: 'MEDIUM',
};
const publicEvidence = [
  { sourceRef: 'https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25', evidenceHash: hash('public evidence 25') },
  { sourceRef: 'https://github.com/TeaShaman-cyber/theseus-research/issues/154', evidenceHash: hash('public evidence 154') },
];
function publicScope(overrides = {}) {
  return {
    scopeId: 'public-project-window',
    sourceClass: 'PUBLIC_PROJECT',
    scopeDescription: 'Bounded recent research issues from the allowlisted public project repositories.',
    requestFingerprint: hash('public query'),
    requestedMode: 'PUBLIC_GITHUB',
    effectiveMode: 'PUBLIC_GITHUB',
    status: 'FOUND',
    coverage: 'BOUNDED_PUBLIC_WINDOW',
    currentness: 'CURRENT',
    queriedShards: [],
    unavailableShards: [],
    inspectedEvidence: publicEvidence,
    ...overrides,
  };
}
function sessionScope(overrides = {}) {
  return {
    scopeId: 'operator-session-search',
    sourceClass: 'SESSION_SEARCH',
    scopeDescription: 'Operator-selected Session Search projection for historical overlap.',
    requestFingerprint: hash('session query'),
    requestRef: 'request-fixture-1',
    requestedMode: 'RECALL',
    effectiveMode: 'RECALL',
    status: 'FOUND',
    coverage: 'PARTIAL_PROJECTION',
    currentness: 'UNKNOWN',
    queriedShards: ['chatgpt-0001'],
    unavailableShards: [],
    inspectedEvidence: [{
      sourceRef: 'session://fixture/shard/chatgpt-0001/generation/g1/ordinal/10',
      evidenceHash: hash('private history evidence'),
      sessionId: 'fixture',
      shardId: 'chatgpt-0001',
      generationId: 'g1',
      ordinal: 10,
      sessionCoverage: 'PARTIAL_SESSION_SLICE',
    }],
    ...overrides,
  };
}
function facet(overrides = {}) {
  return {
    facetId: 'core-claim',
    facetKind: 'CORE_CLAIM',
    text: 'A compact-prompt advantage disappears after label balancing.',
    disposition: 'ALREADY_DOCUMENTED',
    basis: 'OPERATOR_SEMANTIC_REVIEW',
    matches: [{
      scopeId: 'public-project-window',
      sourceClass: 'PUBLIC_PROJECT',
      sourceRef: publicEvidence[0].sourceRef,
      evidenceHash: publicEvidence[0].evidenceHash,
      relation: 'SAME_CLAIM',
    }],
    rationale: 'The inspected source already records the label bias and the inconclusive correctness result.',
    limitations: ['This is a historical-overlap assessment, not scientific novelty validation.'],
    ...overrides,
  };
}
function prepare(overrides = {}) {
  return prepareHistoricalNoveltyAssessment({
    workFingerprint: hash('work'),
    proposal,
    createdAt: '2026-12-06T00:00:00.000Z',
    visibility: 'PUBLIC_SAFE',
    scopes: [publicScope()],
    facets: [facet()],
    ...overrides,
  });
}

test('deterministic baseline finds normalized exact claims and preserves source provenance', () => {
  const result = findExactClaimMatches(
    '  A COMPACT-PROMPT advantage disappears after label balancing. ',
    [{
      scopeId: 'public-project-window',
      sourceClass: 'PUBLIC_PROJECT',
      sourceRef: publicEvidence[0].sourceRef,
      evidenceHash: publicEvidence[0].evidenceHash,
      claim: 'A compact-prompt advantage disappears after label balancing.',
    }],
  );
  assert.equal(result.status, 'EXACT_MATCH');
  assert.equal(result.matches.length, 1);
  assert.equal(result.matches[0].relation, 'SAME_CLAIM');
  assert.equal(result.matches[0].evidenceHash, publicEvidence[0].evidenceHash);
});

test('an exact-match miss is not promoted to semantic novelty', () => {
  const result = findExactClaimMatches('A new relation between thermal extraction and prompt evaluation.', []);
  assert.equal(result.status, 'NO_EXACT_MATCH');
  assert.deepEqual(result.matches, []);
  assert.equal('disposition' in result, false);
});

test('already documented facets require a matched inspected source', () => {
  const result = prepare();
  assert.equal(result.assessment.facets[0].disposition, 'ALREADY_DOCUMENTED');
  assert.equal(result.assessment.scientificNovelty, 'NOT_ASSESSED');
  assert.equal(result.assessment.factualValidity, 'NOT_ASSESSED');
  assert.equal(result.assessment.usefulness, 'NOT_ASSESSED');
  assert.match(result.assessmentFingerprint, /^sha256:[a-f0-9]{64}$/);
  assert.throws(() => prepare({
    facets: [facet({ matches: [] })],
  }), /NOVELTY_ALREADY_DOCUMENTED_REQUIRES_MATCH/);
});

test('known components and a new relation require two distinct sourced components and operator review', () => {
  const relation = facet({
    facetId: 'cross-domain-relation',
    facetKind: 'RELATION',
    text: 'Net heat extraction accounting may be a useful analogy for net epistemic utility.',
    disposition: 'KNOWN_COMPONENTS_NEW_RELATION',
    basis: 'OPERATOR_SEMANTIC_REVIEW',
    matches: [
      { scopeId: 'public-project-window', sourceClass: 'PUBLIC_PROJECT', sourceRef: publicEvidence[0].sourceRef, evidenceHash: publicEvidence[0].evidenceHash, relation: 'SAME_COMPONENT' },
      { scopeId: 'public-project-window', sourceClass: 'PUBLIC_PROJECT', sourceRef: publicEvidence[1].sourceRef, evidenceHash: publicEvidence[1].evidenceHash, relation: 'SAME_COMPONENT' },
    ],
  });
  const result = prepare({ facets: [relation] });
  assert.equal(result.assessment.facets[0].disposition, 'KNOWN_COMPONENTS_NEW_RELATION');
  assert.throws(() => prepare({ facets: [relation], scopes: [publicScope({ unavailableShards: [{ shardId: 'chatgpt-0001', reason: 'TIMEOUT' }] })] }), /NOVELTY_SCOPE_INCOMPLETE/);
  assert.throws(() => prepare({ facets: [facet({ ...relation, basis: 'DETERMINISTIC_EXACT_MATCH' })] }), /NOVELTY_RELATION_REQUIRES_OPERATOR_REVIEW/);
});

test('no semantic match is scoped to a usable explicit retrieval receipt', () => {
  const result = prepare({
    facets: [facet({
      disposition: 'NO_MATCH_IN_COVERED_SCOPE',
      basis: 'OPERATOR_SEMANTIC_REVIEW',
      matches: [],
      rationale: 'No semantically related prior record was found within this bounded public issue window.',
    })],
  });
  assert.equal(result.assessment.facets[0].disposition, 'NO_MATCH_IN_COVERED_SCOPE');
  assert.throws(() => prepare({
    facets: [facet({ disposition: 'NO_MATCH_IN_COVERED_SCOPE', basis: 'DETERMINISTIC_EXACT_MATCH', matches: [] })],
  }), /NOVELTY_NO_MATCH_REQUIRES_OPERATOR_REVIEW/);
  assert.throws(() => prepare({
    scopes: [publicScope({ coverage: 'UNKNOWN' })],
    facets: [facet({ disposition: 'NO_MATCH_IN_COVERED_SCOPE', matches: [] })],
  }), /NOVELTY_SCOPE_INCOMPLETE/);
});

test('partial, blocked or unavailable retrieval cannot support no-match or new-relation claims', () => {
  for (const scope of [
    publicScope({ status: 'PARTIAL' }),
    publicScope({ status: 'BLOCKED' }),
    publicScope({ unavailableShards: [{ shardId: 'chatgpt-0002', reason: 'TIMEOUT' }] }),
    publicScope({ coverage: 'UNKNOWN' }),
  ]) {
    assert.throws(() => prepare({
      scopes: [scope],
      facets: [facet({ disposition: 'NO_MATCH_IN_COVERED_SCOPE', matches: [] })],
    }), /NOVELTY_SCOPE_INCOMPLETE/);
  }
  const uncertain = prepare({
    scopes: [publicScope({ status: 'PARTIAL', coverage: 'UNKNOWN', unavailableShards: [{ shardId: 'x', reason: 'TIMEOUT' }] })],
    facets: [facet({ disposition: 'INDETERMINATE', matches: [], rationale: 'Retrieval coverage is incomplete.' })],
  });
  assert.equal(uncertain.assessment.facets[0].disposition, 'INDETERMINATE');
});

test('Session Search provenance forces private visibility and exact source binding', () => {
  const s = sessionScope();
  const sessionMatch = {
    scopeId: s.scopeId,
    sourceClass: 'SESSION_SEARCH',
    sourceRef: s.inspectedEvidence[0].sourceRef,
    evidenceHash: s.inspectedEvidence[0].evidenceHash,
    relation: 'SAME_COMPONENT',
  };
  const result = prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [publicScope(), s],
    facets: [facet({
      facetId: 'private-history-component',
      disposition: 'KNOWN_COMPONENTS_NEW_RELATION',
      facetKind: 'RELATION',
      matches: [
        { scopeId: 'public-project-window', sourceClass: 'PUBLIC_PROJECT', sourceRef: publicEvidence[0].sourceRef, evidenceHash: publicEvidence[0].evidenceHash, relation: 'SAME_COMPONENT' },
        sessionMatch,
      ],
    })],
  });
  assert.equal(result.assessment.visibility, 'PRIVATE_ONLY');
  assert.throws(() => prepare({
    visibility: 'PUBLIC_SAFE',
    scopes: [publicScope(), s],
    facets: [facet()],
  }), /NOVELTY_PRIVATE_SOURCE_VISIBILITY/);
  assert.throws(() => prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [publicScope(), s],
    facets: [facet({ matches: [{ ...sessionMatch, evidenceHash: hash('wrong') }] })],
  }), /NOVELTY_MATCH_PROVENANCE/);
});


test('deterministic exact-match basis must bind the normalized candidate fingerprint', () => {
  const exact = findExactClaimMatches(proposal.claim, [{
    scopeId: 'public-project-window',
    sourceClass: 'PUBLIC_PROJECT',
    sourceRef: publicEvidence[0].sourceRef,
    evidenceHash: publicEvidence[0].evidenceHash,
    claim: proposal.claim.toUpperCase(),
  }]);
  const result = prepare({
    facets: [facet({
      basis: 'DETERMINISTIC_EXACT_MATCH',
      matches: exact.matches,
    })],
  });
  assert.equal(result.assessment.facets[0].basis, 'DETERMINISTIC_EXACT_MATCH');
  assert.throws(() => prepare({
    facets: [facet({
      basis: 'DETERMINISTIC_EXACT_MATCH',
      matches: [{ ...exact.matches[0], claimFingerprint: hash('different claim') }],
    })],
  }), /NOVELTY_EXACT_MATCH_FINGERPRINT/);
});

test('Session Search evidence requires exact session, shard, generation and message provenance', () => {
  const scope = sessionScope();
  scope.inspectedEvidence[0].generationId = undefined;
  assert.throws(() => prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [scope],
    facets: [facet({ disposition: 'INDETERMINATE', matches: [], rationale: 'Missing generation provenance.' })],
  }), /NOVELTY_SESSION_SEARCH_EVIDENCE_PROVENANCE/);
});

test('Session Search query receipts must preserve request and shard provenance', () => {
  assert.throws(() => prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [sessionScope({ requestRef: undefined })],
    facets: [facet({ disposition: 'INDETERMINATE', matches: [], rationale: 'Missing request receipt.' })],
  }), /NOVELTY_SESSION_SEARCH_RECEIPT/);
  assert.throws(() => prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [sessionScope({ queriedShards: [] })],
    facets: [facet({ disposition: 'INDETERMINATE', matches: [], rationale: 'Missing shard provenance.' })],
  }), /NOVELTY_SESSION_SEARCH_RECEIPT/);
});

test('duplicate scope evidence and duplicate match entries are rejected', () => {
  assert.throws(() => prepare({
    scopes: [publicScope({ inspectedEvidence: [...publicEvidence, publicEvidence[0]] })],
  }), /NOVELTY_DUPLICATE_SCOPE_EVIDENCE/);
  const one = facet();
  assert.throws(() => prepare({
    facets: [facet({ matches: [one.matches[0], one.matches[0]] })],
  }), /NOVELTY_DUPLICATE_MATCH/);
});

test('proposal shape is validated before its fingerprint is recorded', () => {
  assert.throws(() => prepare({ proposal: { type: 'HYPOTHESIS', claim: 'missing required fields' } }));
});


test('an incomplete Session Search browse slice remains indeterminate', () => {
  const partial = sessionScope({
    requestRef: undefined,
    status: 'PARTIAL',
    coverage: 'PARTIAL_SESSION_SLICE',
    inspectedEvidence: [{
      sourceRef: 'session://fixture/shard/chatgpt-0001/generation/g1/ordinal/10',
      evidenceHash: hash('partial historical slice'),
      sessionId: 'fixture',
      shardId: 'chatgpt-0001',
      generationId: 'g1',
      ordinal: 10,
      sessionCoverage: 'PARTIAL_SESSION_SLICE',
    }],
  });
  const result = prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [publicScope(), partial],
    facets: [facet({
      facetId: 'history-relation',
      disposition: 'INDETERMINATE',
      matches: [],
      rationale: 'The exposed conversation slice is incomplete; historical absence cannot be assessed.',
    })],
  });
  assert.equal(result.assessment.facets[0].disposition, 'INDETERMINATE');
  assert.throws(() => prepare({
    visibility: 'PRIVATE_ONLY',
    scopes: [publicScope(), partial],
    facets: [facet({ disposition: 'NO_MATCH_IN_COVERED_SCOPE', matches: [] })],
  }), /NOVELTY_SCOPE_INCOMPLETE/);
});


test('the #218 calibration separates an already-recorded result from a cross-domain relation', () => {
  const calibrationProposal = {
    type: 'HYPOTHESIS',
    claim: 'A signed net-epistemic balance, analogous to net heat flux rather than gross optical emission, will reclassify the compact-versus-verbose result as a label-prior artifact after balancing and validity accounting.',
    why_plausible: 'The compact-prompt record reports label bias and the thermal research defines net heat extraction as the relevant quantity.',
    source_refs: [
      { source_ref: 'https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25#issuecomment-7260885730', evidence_hash: 'sha256:91e7076fbebaed9229719eb484f7d6943aaf43ccc82c0bc76a126ceed6de8dc9' },
      { source_ref: 'https://github.com/TeaShaman-cyber/theseus-research/issues/154', evidence_hash: 'sha256:22ca55c2217940b8e9835192df334f61cfc440f3378fbf57bd9898680881fd68' },
    ],
    falsifier: 'A preregistered balanced paired run retains a correctness advantage beyond sampling uncertainty.',
    required_evidence: ['Balanced paired fixtures', 'Independent scoring'],
    competing_explanations: ['Sampling variance', 'Label bias'],
    uncertainty: 'MEDIUM',
  };
  const evidence = [
    { sourceRef: calibrationProposal.source_refs[0].source_ref, evidenceHash: calibrationProposal.source_refs[0].evidence_hash },
    { sourceRef: calibrationProposal.source_refs[1].source_ref, evidenceHash: calibrationProposal.source_refs[1].evidence_hash },
  ];
  const result = prepareHistoricalNoveltyAssessment({
    workFingerprint: 'sha256:206db8b5c979bf5e8425942bdb9d3f62074e41d045d59607825428cc4119ee0b',
    proposal: calibrationProposal,
    createdAt: '2026-12-06T00:00:00.000Z',
    visibility: 'PUBLIC_SAFE',
    scopes: [publicScope({ inspectedEvidence: evidence })],
    facets: [
      facet({
        facetId: 'label-bias-core',
        text: 'The compact-versus-verbose run is label-biased and does not establish a correctness advantage.',
        disposition: 'ALREADY_DOCUMENTED',
        basis: 'OPERATOR_SEMANTIC_REVIEW',
        matches: [{
          scopeId: 'public-project-window',
          sourceClass: 'PUBLIC_PROJECT',
          sourceRef: evidence[0].sourceRef,
          evidenceHash: evidence[0].evidenceHash,
          relation: 'SAME_CLAIM',
        }],
      }),
      facet({
        facetId: 'thermal-epistemic-analogy',
        facetKind: 'RELATION',
        text: 'Net heat-extraction accounting may inspire net epistemic-utility accounting.',
        disposition: 'KNOWN_COMPONENTS_NEW_RELATION',
        basis: 'OPERATOR_SEMANTIC_REVIEW',
        matches: evidence.map(item => ({
          scopeId: 'public-project-window',
          sourceClass: 'PUBLIC_PROJECT',
          ...item,
          relation: 'SAME_COMPONENT',
        })),
        rationale: 'The two components are separately documented; this relation is a candidate recombination within the inspected public scope.',
        limitations: ['This is not a scientific novelty or validity finding.', 'Session Search conversation coverage is not represented by this public-only receipt.'],
      }),
    ],
  });
  assert.deepEqual(result.assessment.facets.map(item => [item.facetId, item.disposition]), [
    ['label-bias-core', 'ALREADY_DOCUMENTED'],
    ['thermal-epistemic-analogy', 'KNOWN_COMPONENTS_NEW_RELATION'],
  ]);
  assert.equal(result.assessment.scientificNovelty, 'NOT_ASSESSED');
  assert.equal(result.assessment.visibility, 'PUBLIC_SAFE');
});

test('receipt canonicalization and fingerprints are stable under input ordering', () => {
  const a = prepare();
  const b = prepare({
    scopes: [publicScope({ inspectedEvidence: [...publicEvidence].reverse() })],
    facets: [facet()],
  });
  assert.equal(a.assessmentFingerprint, b.assessmentFingerprint);
  assert.equal(a.assessment.proposalFingerprint, b.assessment.proposalFingerprint);
});
