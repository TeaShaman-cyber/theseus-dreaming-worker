// Offline evidence composition only; never establishes provider authenticity or deploy authority.
import assert from 'node:assert/strict';
import {preparePoolJournal,replayPoolJournal} from '../../../src/dreaming/pool-attempt-journal.ts';
import {buildPoolCompletion} from '../../../src/dreaming/pool-completion.ts';
import {sourceReceiptFingerprint} from '../../../src/dreaming/source-batch-receipt.ts';
import {fingerprintProposal,sha256Fingerprint} from '../../../src/dreaming/proposal-schema.ts';
import {parseCritiqueArtifact} from '../../../src/dreaming/pilot2-critique.ts';
import {verifyCapturedPerspective} from './raw-custody.mjs';

export async function prepareCompletedCritique({work,entries,completion,sourceReceipt,raw}){
 assert.equal(work.request.scope,'SYNTHETIC_FIXTURE','COMPLETE_SCOPE');
 const state=replayPoolJournal(preparePoolJournal(work),entries);
 assert.equal(state.unresolved,false,'COMPLETE_UNRESOLVED');
 assert.equal(state.validated.length,2,'COMPLETE_PERSPECTIVES');
 assert.deepEqual(buildPoolCompletion(work,entries),completion,'COMPLETE_PROJECTION');
 assert.equal(sourceReceipt.schema,'theseus.dreaming-worker.source-batch-receipt.v2');
 assert.equal(sourceReceipt.analysisVersion,work.analysisVersion);
 assert.equal(sourceReceipt.task,work.request.task);
 const {receiptFingerprint,...payload}=sourceReceipt;
 assert.equal(sourceReceiptFingerprint(payload),receiptFingerprint,'COMPLETE_SOURCE_DIGEST');
 assert.equal(sourceReceipt.work.length,1,'COMPLETE_SOURCE_WORK');
 assert.equal(sourceReceipt.work[0].workFingerprint,completion.checkpoint.workFingerprint);
 assert.equal(sourceReceipt.work[0].completionFingerprint,completion.projectionFingerprint);
 assert.equal(sourceReceipt.work[0].originalPacketId,state.validated[0].result.receipt.packetId);
 assert.equal(raw.length,2,'COMPLETE_RAW_COUNT');
 for(const {start,result} of state.validated){
  const rows=raw.filter(r=>r.routeId===start.route.id);
  assert.equal(rows.length,1,'COMPLETE_RAW_ROUTE');
  await verifyCapturedPerspective(work.request,start.route.id,rows[0],result);
 }
 const input={
  schema:'theseus.dreaming-worker.critique-input.v1',pilot2Outcome:'COMPLETE',
  packetId:state.validated[0].result.receipt.packetId,
  evidenceFingerprint:state.validated[0].result.receipt.evidenceFingerprint,
  requestFingerprint:state.validated[0].result.receipt.requestFingerprint,
  perspectives:state.validated.map(({start,result})=>({
   perspectiveId:start.route.id,route:start.route,
   proposals:result.proposalSet.proposals.map(proposal=>({proposalFingerprint:fingerprintProposal(proposal),proposal})),
  })),
  failedPerspectives:[],
 };
 return {completionFingerprint:completion.projectionFingerprint,input};
}

export async function verifyCompleteCustody(data){
 const {completionFingerprint,input}=await prepareCompletedCritique(data);
 const {critique,replay,sourceReceipt}=data;
 assert.equal(replay.status,'ALREADY_ACKNOWLEDGED');
 assert.equal(replay.physicalCalls,0);
 assert.equal(replay.attemptedPasses,0);
 assert.equal(replay.receiptFingerprint,sourceReceipt.receiptFingerprint);
 assert.equal(replay.tipFingerprint,sourceReceipt.receiptFingerprint);
 assert.equal(critique.completionFingerprint,completionFingerprint,'COMPLETE_CRITIQUE_BINDING');
 assert.equal(critique.inputFingerprint,sha256Fingerprint(JSON.stringify(input)),'COMPLETE_CRITIQUE_INPUT');
 assert.equal(critique.outcome,'CRITIQUED');
 const r=critique.receipt;
 for(const key of ['packetId','evidenceFingerprint','requestFingerprint'])assert.equal(r[key],input[key]);
 assert.equal(r.providerState,'RESPONDED');
 assert.equal(r.finishReason,'stop');
 assert.equal(r.externalModelCalls,1);
 assert.equal(r.toolsUsed,0);
 assert.equal(r.memoryUsed,false);
 assert.equal(r.canonicalWrites,0);
 const route=r.configuredRoute;
 assert.ok(route.modelFamily&&r.observedModel&&r.observedProvider);
 assert.equal(r.observedModel,route.model,'COMPLETE_CRITIC_MODEL');
 for(const p of input.perspectives){
  assert.notEqual(route.modelFamily.toLowerCase(),p.route.modelFamily.toLowerCase(),'COMPLETE_CRITIC_FAMILY');
  assert.ok(route.provider!==p.route.provider||route.model!==p.route.model,'COMPLETE_CRITIC_ROUTE');
 }
 assert.deepEqual(parseCritiqueArtifact(critique.rawModelOutput,input),critique.artifact,'COMPLETE_CRITIQUE_ARTIFACT');
 return {status:'OFFLINE_COMPOSITION_VERIFIED',validated:2,completionFingerprint,sourceReceiptFingerprint:sourceReceipt.receiptFingerprint};
}
