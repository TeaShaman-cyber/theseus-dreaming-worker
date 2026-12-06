import { z } from 'zod';

import { fingerprintProposal, proposalSchema, sha256Fingerprint } from './proposal-schema.ts';

const nonempty = z.string().trim().min(1);
const fingerprint = z.string().regex(/^sha256:[a-f0-9]{64}$/);
const sourceClass = z.enum(['PUBLIC_PROJECT', 'SESSION_SEARCH']);
const relation = z.enum(['SAME_CLAIM', 'SAME_RELATION', 'SAME_COMPONENT', 'RELATED', 'COUNTEREVIDENCE']);
const disposition = z.enum([
  'ALREADY_DOCUMENTED',
  'KNOWN_COMPONENTS_NEW_RELATION',
  'NO_MATCH_IN_COVERED_SCOPE',
  'INDETERMINATE',
]);
const basis = z.enum(['DETERMINISTIC_EXACT_MATCH', 'OPERATOR_SEMANTIC_REVIEW']);

const evidenceSchema = z.object({
  sourceRef: nonempty.max(2048),
  evidenceHash: fingerprint,
  sessionId: nonempty.optional(),
  shardId: nonempty.optional(),
  generationId: nonempty.optional(),
  ordinal: z.number().int().nonnegative().optional(),
  sessionCoverage: z.enum(['PARTIAL_SESSION_SLICE', 'COMPLETE_EXPOSED_CONVERSATION']).optional(),
}).strict();

const unavailableShardSchema = z.object({
  shardId: nonempty,
  reason: nonempty,
}).strict();

const scopeInputSchema = z.object({
  scopeId: nonempty,
  sourceClass,
  scopeDescription: nonempty.max(1000),
  requestFingerprint: fingerprint,
  requestRef: nonempty.optional(),
  requestedMode: z.enum(['PUBLIC_GITHUB', 'STRICT', 'RECALL', 'AUTO', 'SEMANTIC']),
  effectiveMode: z.enum(['PUBLIC_GITHUB', 'STRICT', 'RECALL', 'AUTO', 'SEMANTIC']),
  status: z.enum(['FOUND', 'NO_SIGNAL', 'PARTIAL', 'BLOCKED']),
  coverage: z.enum([
    'BOUNDED_PUBLIC_WINDOW',
    'PARTIAL_PROJECTION',
    'PARTIAL_SESSION_SLICE',
    'COMPLETE_EXPOSED_CONVERSATION',
    'UNKNOWN',
  ]),
  currentness: z.enum(['CURRENT', 'UNKNOWN']),
  queriedShards: z.array(nonempty).max(100),
  unavailableShards: z.array(unavailableShardSchema).max(100),
  inspectedEvidence: z.array(evidenceSchema).max(500),
}).strict();

const matchInputSchema = z.object({
  scopeId: nonempty,
  sourceClass,
  sourceRef: nonempty.max(2048),
  evidenceHash: fingerprint,
  relation,
  claimFingerprint: fingerprint.optional(),
}).strict();

const facetInputSchema = z.object({
  facetId: nonempty,
  facetKind: z.enum(['CORE_CLAIM', 'COMPONENT', 'RELATION', 'PREDICTION', 'METHOD', 'FALSIFIER']),
  text: nonempty.max(4000),
  disposition,
  basis,
  matches: z.array(matchInputSchema).max(100),
  rationale: nonempty.max(4000),
  limitations: z.array(nonempty.max(1000)).min(1).max(20),
}).strict();

const inputSchema = z.object({
  workFingerprint: fingerprint,
  proposal: z.unknown(),
  createdAt: z.string().datetime({ offset: true }),
  visibility: z.enum(['PUBLIC_SAFE', 'PRIVATE_ONLY']),
  scopes: z.array(scopeInputSchema).min(1).max(20),
  facets: z.array(facetInputSchema).min(1).max(40),
}).strict();

const priorClaimSchema = z.object({
  scopeId: nonempty,
  sourceClass,
  sourceRef: nonempty.max(2048),
  evidenceHash: fingerprint,
  claim: nonempty.max(4000),
}).strict();

type ScopeInput = z.infer<typeof scopeInputSchema>;
type MatchInput = z.infer<typeof matchInputSchema>;
type FacetInput = z.infer<typeof facetInputSchema>;

function compareText(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/** Conservative exact comparison: normalize Unicode, case and whitespace only. */
export function normalizeHistoricalClaim(value: string): string {
  return value.normalize('NFKC').toLowerCase().trim().replace(/\s+/gu, ' ');
}

export function findExactClaimMatches(candidateClaim: string, priorClaims: unknown) {
  const normalized = normalizeHistoricalClaim(nonempty.parse(candidateClaim));
  const candidateClaimFingerprint = sha256Fingerprint(normalized);
  const claims = z.array(priorClaimSchema).max(5000).parse(priorClaims);
  const seen = new Set<string>();
  const matches = claims.flatMap(claim => {
    const key = JSON.stringify([claim.scopeId, claim.sourceClass, claim.sourceRef]);
    if (seen.has(key)) throw new Error('NOVELTY_DUPLICATE_PRIOR_CLAIM');
    seen.add(key);
    if (normalizeHistoricalClaim(claim.claim) !== normalized) return [];
    return [{
      scopeId: claim.scopeId,
      sourceClass: claim.sourceClass,
      sourceRef: claim.sourceRef,
      evidenceHash: claim.evidenceHash,
      relation: 'SAME_CLAIM' as const,
      claimFingerprint: candidateClaimFingerprint,
    }];
  }).sort((a, b) => compareText(a.scopeId, b.scopeId)
    || compareText(a.sourceRef, b.sourceRef));

  return {
    status: matches.length > 0 ? 'EXACT_MATCH' as const : 'NO_EXACT_MATCH' as const,
    candidateClaimFingerprint,
    matches,
  };
}

function scopeFingerprint(scope: ScopeInput): string {
  const canonical = {
    ...scope,
    queriedShards: [...scope.queriedShards].sort(compareText),
    unavailableShards: [...scope.unavailableShards].sort((a, b) =>
      compareText(a.shardId, b.shardId) || compareText(a.reason, b.reason)),
    inspectedEvidence: [...scope.inspectedEvidence].sort((a, b) =>
      compareText(a.sourceRef, b.sourceRef) || compareText(a.evidenceHash, b.evidenceHash)),
  };
  return sha256Fingerprint(JSON.stringify(canonical));
}

function validateScope(scope: ScopeInput): void {
  if (new Set(scope.queriedShards).size !== scope.queriedShards.length
      || new Set(scope.unavailableShards.map(item => item.shardId)).size !== scope.unavailableShards.length
      || new Set(scope.inspectedEvidence.map(item => item.sourceRef)).size !== scope.inspectedEvidence.length) {
    throw new Error('NOVELTY_DUPLICATE_SCOPE_EVIDENCE');
  }
  if (scope.sourceClass === 'PUBLIC_PROJECT') {
    if (scope.requestedMode !== 'PUBLIC_GITHUB' || scope.effectiveMode !== 'PUBLIC_GITHUB'
        || (scope.coverage !== 'BOUNDED_PUBLIC_WINDOW' && scope.coverage !== 'UNKNOWN')) {
      throw new Error('NOVELTY_PUBLIC_SCOPE_MODE');
    }
    return;
  }
  if (scope.requestedMode === 'PUBLIC_GITHUB' || scope.effectiveMode === 'PUBLIC_GITHUB'
      || scope.coverage === 'BOUNDED_PUBLIC_WINDOW') {
    throw new Error('NOVELTY_SESSION_SEARCH_SCOPE_MODE');
  }
  if ((scope.status === 'FOUND' || scope.status === 'NO_SIGNAL')
      && (!scope.requestRef || scope.queriedShards.length === 0)) {
    throw new Error('NOVELTY_SESSION_SEARCH_RECEIPT');
  }
  for (const evidence of scope.inspectedEvidence) {
    if (!evidence.sessionId || !evidence.shardId || !evidence.generationId
        || evidence.ordinal === undefined || !evidence.sessionCoverage) {
      throw new Error('NOVELTY_SESSION_SEARCH_EVIDENCE_PROVENANCE');
    }
  }
}

function scopeSupportsNegativeAssessment(scope: ScopeInput): boolean {
  return (scope.status === 'FOUND' || scope.status === 'NO_SIGNAL')
    && scope.coverage !== 'UNKNOWN'
    && scope.unavailableShards.length === 0;
}

function validateFacet(facet: FacetInput, scopes: Map<string, ScopeInput>): void {
  const matches = facet.matches;
  if (new Set(matches.map(match => JSON.stringify([
    match.scopeId, match.sourceClass, match.sourceRef, match.relation,
  ]))).size !== matches.length) {
    throw new Error('NOVELTY_DUPLICATE_MATCH');
  }
  for (const match of matches) {
    const scope = scopes.get(match.scopeId);
    if (!scope || scope.sourceClass !== match.sourceClass || !scope.inspectedEvidence.some(item =>
      item.sourceRef === match.sourceRef && item.evidenceHash === match.evidenceHash)) {
      throw new Error('NOVELTY_MATCH_PROVENANCE');
    }
  }

  if (facet.disposition === 'ALREADY_DOCUMENTED') {
    const supporting = matches.filter(match =>
      match.relation === 'SAME_CLAIM' || match.relation === 'SAME_RELATION');
    if (!supporting.length) throw new Error('NOVELTY_ALREADY_DOCUMENTED_REQUIRES_MATCH');
    if (facet.basis === 'DETERMINISTIC_EXACT_MATCH'
        && !supporting.some(match => match.relation === 'SAME_CLAIM'
          && match.claimFingerprint === sha256Fingerprint(normalizeHistoricalClaim(facet.text)))) {
      throw new Error('NOVELTY_EXACT_MATCH_FINGERPRINT');
    }
  }

  if (facet.disposition === 'KNOWN_COMPONENTS_NEW_RELATION') {
    const components = matches.filter(match => match.relation === 'SAME_COMPONENT');
    if (facet.basis !== 'OPERATOR_SEMANTIC_REVIEW') {
      throw new Error('NOVELTY_RELATION_REQUIRES_OPERATOR_REVIEW');
    }
    if (new Set(components.map(match => JSON.stringify([match.sourceClass, match.sourceRef]))).size < 2) {
      throw new Error('NOVELTY_RELATION_REQUIRES_TWO_COMPONENTS');
    }
    if (matches.some(match => match.relation === 'SAME_RELATION' || match.relation === 'SAME_CLAIM')) {
      throw new Error('NOVELTY_RELATION_ALREADY_PRESENT');
    }
    if ([...scopes.values()].some(scope => !scopeSupportsNegativeAssessment(scope))) {
      throw new Error('NOVELTY_SCOPE_INCOMPLETE');
    }
  }

  if (facet.disposition === 'NO_MATCH_IN_COVERED_SCOPE') {
    if (facet.basis !== 'OPERATOR_SEMANTIC_REVIEW') {
      throw new Error('NOVELTY_NO_MATCH_REQUIRES_OPERATOR_REVIEW');
    }
    if (matches.length > 0) throw new Error('NOVELTY_NO_MATCH_HAS_EVIDENCE');
    if (![...scopes.values()].every(scopeSupportsNegativeAssessment)) {
      throw new Error('NOVELTY_SCOPE_INCOMPLETE');
    }
  }
}

/**
 * Prepare a facet-level, derived-only historical novelty receipt.
 * It validates provenance and scope; it does not perform semantic retrieval or persist data.
 */
export function prepareHistoricalNoveltyAssessment(input: unknown) {
  const parsed = inputSchema.parse(input);
  const proposal = proposalSchema.parse(parsed.proposal);
  const proposalFingerprint = fingerprintProposal(proposal);
  const scopes = new Map(parsed.scopes.map(scope => [scope.scopeId, scope]));
  if (scopes.size !== parsed.scopes.length) throw new Error('NOVELTY_DUPLICATE_SCOPE_ID');
  for (const scope of parsed.scopes) validateScope(scope);
  if (new Set(parsed.facets.map(facet => facet.facetId)).size !== parsed.facets.length) {
    throw new Error('NOVELTY_DUPLICATE_FACET_ID');
  }

  const hasSessionSearch = parsed.scopes.some(scope => scope.sourceClass === 'SESSION_SEARCH');
  if (hasSessionSearch && parsed.visibility !== 'PRIVATE_ONLY') {
    throw new Error('NOVELTY_PRIVATE_SOURCE_VISIBILITY');
  }

  const preparedScopes = parsed.scopes.map(scope => ({
    ...scope,
    queriedShards: [...scope.queriedShards].sort(compareText),
    unavailableShards: [...scope.unavailableShards].sort((a, b) =>
      compareText(a.shardId, b.shardId) || compareText(a.reason, b.reason)),
    inspectedEvidence: [...scope.inspectedEvidence].sort((a, b) =>
      compareText(a.sourceRef, b.sourceRef) || compareText(a.evidenceHash, b.evidenceHash)),
    scopeFingerprint: scopeFingerprint(scope),
  })).sort((a, b) => compareText(a.scopeId, b.scopeId));

  const preparedFacets = parsed.facets.map(facet => {
    validateFacet(facet, scopes);
    const normalizedClaim = normalizeHistoricalClaim(facet.text);
    return {
      ...facet,
      claimFingerprint: sha256Fingerprint(normalizedClaim),
      matches: [...facet.matches].sort((a, b) => compareText(a.scopeId, b.scopeId)
        || compareText(a.sourceRef, b.sourceRef) || compareText(a.relation, b.relation)),
    };
  }).sort((a, b) => compareText(a.facetId, b.facetId));

  const assessment = {
    schema: 'theseus.dreaming-worker.historical-novelty.v1' as const,
    authority: 'DERIVED_ONLY' as const,
    visibility: parsed.visibility,
    workFingerprint: parsed.workFingerprint,
    proposalFingerprint,
    createdAt: new Date(parsed.createdAt).toISOString(),
    scopes: preparedScopes,
    facets: preparedFacets,
    scientificNovelty: 'NOT_ASSESSED' as const,
    factualValidity: 'NOT_ASSESSED' as const,
    usefulness: 'NOT_ASSESSED' as const,
  };
  return { assessment, assessmentFingerprint: sha256Fingerprint(JSON.stringify(assessment)) };
}
