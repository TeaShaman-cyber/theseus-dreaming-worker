import {compareCodeUnits} from '../../../scripts/compare-code-units.mjs';
// Independent network-free replay of the actual v6 partial result.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {prepareSourceBatchExecution,sourceReceiptFingerprint} from '../../../src/dreaming/source-batch-receipt.ts';
import {decodeSourceHandoff} from '../../../src/dreaming/source-handoff.ts';
import {preparePoolJournal,replayPoolJournal} from '../../../src/dreaming/pool-attempt-journal.ts';
import {verifyCapturedPerspective} from './raw-custody.mjs';
const base=new URL('./',import.meta.url);
const read=n=>readFileSync(new URL(n,base));
const json=n=>JSON.parse(read(n));
const manifestBytes=read('heldout-live-v6-raw-manifest.json');
const manifest=JSON.parse(manifestBytes);
assert.equal(manifest.schema,'theseus.dw-heldout-raw-custody.v1');
assert.equal(manifest.status,'PARTIAL_RAW_TO_JOURNAL');
assert.deepEqual(Object.keys(manifest.files).sort(compareCodeUnits),['heldout-source.json','raw-custody.mjs','run-heldout-raw.mjs','heldout-live-v6-raw-observations.jsonl','heldout-live-v6-raw-readback.json'].sort(compareCodeUnits));
for(const [name,m] of Object.entries(manifest.files)){
 const b=read(name);assert.equal(createHash('sha256').update(b).digest('hex'),m.sha256,name);assert.equal(b.length,m.bytes,name);
}
const f=json('heldout-source.json');
const db=json('heldout-live-v6-raw-readback.json');
const log=read('heldout-live-v6-raw-observations.jsonl').toString().trim().split('\n').map(line=>JSON.parse(line));
assert.equal(db.checkpoints.length,1);
const root=db.checkpoints[0];
const task='Held-out synthetic Birch hypothesis.',analysisVersion='live-birch-124-v6-raw';
assert.equal(manifest.analysisVersion,analysisVersion);
const handoff=decodeSourceHandoff(f.candidate,f.expected);
const rootPayload={schema:'theseus.dreaming-worker.source-root.v1',provider:handoff.provider,scope:handoff.scope,task,analysisVersion,membership:handoff.previous_membership,previousCheckpoint:null};
assert.deepEqual(root.receipt,{...rootPayload,receiptFingerprint:sourceReceiptFingerprint(rootPayload)});
assert.equal(root.checkpoint_fingerprint,root.receipt.receiptFingerprint);
const chain=sourceReceiptFingerprint(['source-chain-v1',handoff.provider,handoff.scope,task,analysisVersion]);
assert.equal(root.chain_id,chain);
const {plan,prepared}=prepareSourceBatchExecution({candidate:f.candidate,expected:f.expected,entries:f.entries,maxSessions:1,previousCheckpoint:root.checkpoint_fingerprint,task,analysisVersion,bounds:{maxPages:4,maxChars:1000,maxMessages:10}});
assert.equal(prepared.length,1);
assert.equal(db.plans.length,1);
assert.equal(db.plans[0].chain_id,chain);
assert.equal(db.plans[0].plan_fingerprint,plan.planFingerprint);
assert.deepEqual(db.plans[0].plan,plan);
assert.equal(db.origins.length,1);
assert.equal(db.origins[0].chain_id,chain);
assert.equal(db.origins[0].work_fingerprint,prepared[0].workFingerprint);
assert.equal(db.origins[0].previous_checkpoint,root.checkpoint_fingerprint);
assert.equal(db.origins[0].plan_fingerprint,plan.planFingerprint);
assert.equal(db.journal.length,5);
db.journal.forEach((j,i)=>{
 assert.equal(j.ordinal,i);
 assert.equal(j.owner_token,db.journal[0].owner_token);
 assert.equal(j.work_fingerprint,prepared[0].workFingerprint);
});
const state=replayPoolJournal(preparePoolJournal(prepared[0].input),db.journal.map(j=>j.entry));
assert.deepEqual(state.entries.map(j=>j.event.kind),['ADMIT','START','VALIDATED','START','KNOWN_FAILURE']);
assert.equal(state.validated.length,1);assert.equal(state.unresolved,false);assert.equal(state.remainingAttempts,0);
assert.equal(state.failures[0].start.route.id,'step-nous');
assert.equal(state.failures[0].result.code,'OUTPUT_BUDGET_EXHAUSTED');
const raw=log.filter(x=>x.kind==='raw-final');
assert.equal(raw.length,1);
const v=state.validated[0];
assert.equal(v.start.route.id,'solar-nous');
await verifyCapturedPerspective(prepared[0].input.request,v.start.route.id,raw[0],v.result);
assert.equal(v.result.proposalSet.proposals.length,3);
assert.deepEqual(log.filter(r=>r.kind==='attempt').map(r=>[r.n,r.route]),[[1,'solar-nous'],[2,'step-nous']]);
assert.deepEqual(log.filter(r=>r.kind==='transport').map(r=>[r.route,r.status,r.finish,r.cost,r.usage.total_tokens]),[['solar-nous',200,'stop',0,2706],['step-nous',200,'length',0,9667]]);
assert.equal(db.completions,null);assert.equal(db.proposals,null);assert.equal(db.memberships,null);
const result=log.at(-1);
assert.equal(result.kind,'result');assert.equal(result.status,'BUDGET_EXHAUSTED');
assert.equal(result.physicalCalls,2);assert.equal(result.attemptedPasses,2);assert.equal(result.fixtureReads,1);
assert.equal(result.receiptFingerprint,null);
assert.equal(result.tipFingerprint,root.checkpoint_fingerprint);
console.log('HELDOUT_RAW_PARTIAL_PASS validated=1 proposals=3 completion=0 checkpoint_unchanged=true');

export const verifiedObservation={
 analysisVersion,workFingerprint:prepared[0].workFingerprint,
 journalTip:state.tip,executionStatus:result.status,attempts:state.attempts.length,
 validated:state.validated.length,knownFailures:state.failures.length,
 unresolved:state.unresolved,completionStored:false,proposalDisposition:'VALIDATED_NOT_COMMITTED',proposalCount:v.result.proposalSet.proposals.length,
 sourceReceiptFingerprint:result.receiptFingerprint,checkpointAdvanced:false,replayCalls:null,
};

export const verifiedManifest=Object.freeze({sha256:createHash('sha256').update(manifestBytes).digest('hex'),bytes:manifestBytes.length});
