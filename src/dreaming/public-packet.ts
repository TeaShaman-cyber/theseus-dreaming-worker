import { prepareCheckpointedPilot2 } from './checkpoint-pilot2.ts';
import { fingerprintProposal, sha256Fingerprint } from './proposal-schema.ts';
import { readVerifiedCompletion, type DurablePilot2Input } from './durable-pilot2.ts';
import { preparePoolJournal, replayPoolJournal } from './pool-attempt-journal.ts';
import { buildPoolCompletion } from './pool-completion.ts';
import { runPublicBaseline, type runPooledDurablePilot2 } from './pooled-durable-pilot2.ts';
import type { Pilot1Inference } from './pilot1-runner.ts';

export type PublicStores = {
  journal: Parameters<typeof runPooledDurablePilot2>[2];
  workStore: Parameters<typeof runPooledDurablePilot2>[3];
};

const VERSION = 'history-public-dreaming-v1';
export const PUBLIC_REPOSITORIES = Object.freeze([
  'theseus-research', 'theseus-model-usage-lab', 'theseus-session-search-lab',
  'theseus-public-observatory', 'theseus-dreaming-worker',
  'theseus-repo-search-lab', 'theseus-math-research-lab',
]);
const REPOS = new Set(PUBLIC_REPOSITORIES);
const REF = /^https:\/\/github\.com\/TeaShaman-cyber\/([a-z0-9-]+)\/issues\/[1-9][0-9]{0,5}(?:#issuecomment-[0-9]+)?$/;

export function preparePublicAdmission(bytes: string, expectedDigest: string): DurablePilot2Input {
  if (typeof bytes !== 'string' || Buffer.byteLength(bytes) > 400000 ||
      sha256Fingerprint(bytes) !== expectedDigest) throw Error('CANDIDATE_DIGEST');
  const request = JSON.parse(bytes);
  if (request.scope !== 'PUBLICATION_SAFE' ||
      request.packet?.acceptedNewEvidence !== false) throw Error('UNACCEPTED_CANDIDATE_REQUIRED');
  const { evidence, coverage } = request.packet;
  if (!Array.isArray(evidence) || evidence.length > 28 ||
      coverage?.state !== 'PARTIAL' || coverage.currentness !== 'UNKNOWN')
    throw Error('PUBLIC_CANDIDATE_BOUND');
  for (const item of evidence) {
    const match = typeof item?.sourceRef === 'string' && REF.exec(item.sourceRef);
    if (!match || match[0] !== item.sourceRef || !REPOS.has(match[1])) throw Error('PUBLIC_EVIDENCE_REF');
    const cap = item.sourceRef.includes('#issuecomment-') ? 1800 : 2400;
    if (typeof item.text !== 'string' || [...item.text].length > cap ||
        sha256Fingerprint(item.text) !== item.evidenceHash) throw Error('EVIDENCE_DIGEST_OR_BOUND');
  }
  // Validate all original fields before canonicalizing equivalent content.
  const checked=prepareCheckpointedPilot2({
    request,acceptedSourceFingerprint:expectedDigest,analysisVersion:VERSION,
    checkpoint:{status:'AVAILABLE',committed:null},
  }).input.request;
  const ordered=[...checked.packet.evidence].sort((a,b)=>a.sourceRef<b.sourceRef?-1:a.sourceRef>b.sourceRef?1:0);
  const acceptedSourceFingerprint=sha256Fingerprint(JSON.stringify(ordered));
  const canonical={...checked,packet:{...checked.packet,evidence:ordered,
    packetId:'indexed-public-'+acceptedSourceFingerprint.slice(7,23),
    acceptedNewEvidence:ordered.length>0}};
  const {input}=prepareCheckpointedPilot2({
    request:canonical,acceptedSourceFingerprint,analysisVersion:VERSION,
    checkpoint:{status:'AVAILABLE',committed:null},
  });
  return {request:input.request,acceptedSourceFingerprint,analysisVersion:VERSION};
}

export function guardCatalogDeadline(infer: Pilot1Inference, deadline: number, clock=Date.now): Pilot1Inference {
  return async (...args)=>{
    if(!Number.isSafeInteger(deadline)||clock()>=deadline)throw Error('PUBLIC_CATALOG_EXPIRED');
    return infer(...args);
  };
}

export async function readPublicHypotheses(input: DurablePilot2Input,{journal,workStore}: PublicStores) {
  const prepared=prepareCheckpointedPilot2({...input,checkpoint:{status:'AVAILABLE',committed:null}});
  const base={workFingerprint:prepared.workFingerprint,externalModelCalls:0,canonicalWrites:0};
  const empty=(status: string)=>({...base,status,candidates:[],failures:[],completionFingerprint:null});
  if(prepared.skipDecision)return empty(prepared.skipDecision);
  const context=preparePoolJournal(input);
  const current=await journal.read(input);
  const completion=await readVerifiedCompletion(workStore,context.workFingerprint);
  if(current.status==='ABSENT'&&!completion)return empty('NOT_RUN');
  if(current.status!=='JOURNAL'){
    if(completion||current.status==='COMPLETION_EXISTS')throw Error('PUBLIC_READBACK_CONFLICT');
    return empty('STORAGE_UNKNOWN');
  }
  const state=replayPoolJournal(context,current.state.entries);
  if(Boolean(completion)!==current.completionExists)throw Error('PUBLIC_READBACK_CONFLICT');
  if(completion&&buildPoolCompletion(input,state.entries).projectionFingerprint!==completion.projectionFingerprint)
    throw Error('PUBLIC_READBACK_CONFLICT');
  const candidates=state.validated.flatMap(({start,result})=>result.proposalSet.proposals.map(proposal=>({
    attemptId:start.attemptId,route:start.route,receipt:result.receipt,
    proposalFingerprint:fingerprintProposal(proposal),proposal,
  })));
  const failures=state.failures.map(({start,result})=>({
    attemptId:start.attemptId,route:start.route,code:result.code,httpStatus:result.httpStatus??null,
  }));
  return {...base,status:completion?'COMPLETE':state.unresolved?'EXECUTION_UNKNOWN':'PARTIAL',
    journalTip:state.tip,remainingAttempts:state.remainingAttempts,
    attempts:state.attempts.length,validatedPerspectives:state.validated.length,
    completionFingerprint:completion?.projectionFingerprint??null,candidates,failures};
}

export type PublicBaselineRoute = Parameters<typeof runPublicBaseline>[1]['routes'][number];

/** Readback first, then at most one dispatch on never-started work. */
export async function runPublicBaselineForDiscussion(
  input: DurablePilot2Input, storage: PublicStores,
  getRoute?: () => Promise<PublicBaselineRoute | null>, clock=Date.now,
) {
  const report = await readPublicHypotheses(input, storage);
  const neverStarted = report.status === 'NOT_RUN'
    || (report.status === 'PARTIAL' && 'attempts' in report && report.attempts === 0);
  if (!getRoute || !neverStarted)
    return { decision: 'READBACK', attemptedPasses: 0, report };
  const route = await getRoute();
  if (!route) return { decision: 'INSUFFICIENT_ELIGIBILITY', attemptedPasses: 0, report };
  const run = await runPublicBaseline(input, {
    routes: [{ ...route, infer: guardCatalogDeadline(route.infer, route.catalogValidUntilMs, clock) }],
    taskClass: 'analysis', maxAttempts: 4, maxInvocations: 1,
    rotation: 0, cooldowns: [], clock,
  }, storage.journal, storage.workStore);
  return { decision: run.decision, attemptedPasses: run.attemptedPasses,
    report: await readPublicHypotheses(input, storage) };
}
