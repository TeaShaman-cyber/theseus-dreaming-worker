import assert from 'node:assert/strict';
import test from 'node:test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {prepareSourceBatchExecution,sourceReceiptFingerprint} from '../src/dreaming/source-batch-receipt.ts';
import {buildPoolCompletion} from '../src/dreaming/pool-completion.ts';
import {fingerprintProposal,sha256Fingerprint} from '../src/dreaming/proposal-schema.ts';
import {verifyCompleteCustody,prepareCompletedCritique} from '../research/model-pool/live-acceptance/complete-custody.mjs';

const base=new URL('../research/model-pool/live-acceptance/',import.meta.url);
const json=n=>JSON.parse(readFileSync(new URL(n,base)));
const fixture=json('heldout-source.json'),db=json('heldout-live-v5-readback.json');
const root=db.checkpoints.find(c=>c.previous===null);
const {prepared}=prepareSourceBatchExecution({candidate:fixture.candidate,expected:fixture.expected,entries:fixture.entries,maxSessions:1,previousCheckpoint:root.fingerprint,task:'Held-out synthetic Birch hypothesis.',analysisVersion:'live-birch-124-v5',bounds:{maxPages:4,maxChars:1000,maxMessages:10}});
const work=prepared[0].input;
const entries=db.journal.map(j=>j.entry);
const completion=buildPoolCompletion(work,entries);
const sourceReceipt=db.checkpoints.find(c=>c.previous!==null).receipt;
// Synthetic positive control ONLY: these strings are not retained live responses.
function control(){
 const raw=entries.filter(j=>j.event.kind==='VALIDATED').map(j=>{
  const event=j.event,start=entries.find(s=>s.event.kind==='START'&&s.event.attemptId===event.attemptId).event;
  const text=JSON.stringify(event.proposalSet);
  return {schema:'theseus.dw-synthetic-raw-final.v1',routeId:start.route.id,requestFingerprint:event.receipt.requestFingerprint,evidenceFingerprint:event.receipt.evidenceFingerprint,provider:event.receipt.provider,model:event.receipt.model,finishReason:'stop',text,textSha256:createHash('sha256').update(text).digest('hex')};
 });
 return structuredClone({work,entries,completion,sourceReceipt,raw});
}
test('complete custody binds two raw perspectives, completion and source receipt before critique',async()=>{
 const data=control(),bound=await prepareCompletedCritique(data);
 assert.equal(bound.completionFingerprint,completion.projectionFingerprint);
 assert.equal(bound.input.perspectives.length,2);
 const p=bound.input.perspectives[0],proposal=p.proposals[0];
 const artifact={schema:'theseus.dreaming-worker.critique.v1',authority:'DERIVED_ONLY',relations:[{relation:'UNRESOLVED',summary:'Synthetic control, not a model judgment.',proposal_refs:[{perspective_id:p.perspectiveId,proposal_fingerprint:fingerprintProposal(proposal.proposal)}],evidence_refs:[proposal.proposal.source_refs[0]],requested_evidence:['Matched controls']}]};
 const critique={completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input)),outcome:'CRITIQUED',rawModelOutput:JSON.stringify(artifact),artifact,receipt:{packetId:bound.input.packetId,evidenceFingerprint:bound.input.evidenceFingerprint,requestFingerprint:bound.input.requestFingerprint,configuredRoute:{id:'test-critic',provider:'test',model:'critic',modelFamily:'independent'},observedProvider:'test',observedModel:'critic',providerState:'RESPONDED',finishReason:'stop',externalModelCalls:1,toolsUsed:0,memoryUsed:false,canonicalWrites:0}};
 const replay={status:'ALREADY_ACKNOWLEDGED',physicalCalls:0,attemptedPasses:0,receiptFingerprint:sourceReceipt.receiptFingerprint,tipFingerprint:sourceReceipt.receiptFingerprint};
 const result=await verifyCompleteCustody({...data,critique,replay});
 assert.equal(result.status,'OFFLINE_COMPOSITION_VERIFIED');
 assert.equal(result.validated,2);
 const missing=structuredClone({...data,critique,replay});
 delete missing.critique.receipt.observedProvider;
 await assert.rejects(verifyCompleteCustody(missing));
 const wireBody=JSON.stringify({model:'critic',choices:[{finish_reason:'stop',message:{content:critique.rawModelOutput}}],usage:{cost:0}});
 missing.criticWire={route:'test-critic',status:200,body:wireBody,sha256:createHash('sha256').update(wireBody).digest('hex')};
 assert.equal((await verifyCompleteCustody(missing)).observedCriticProvider,'UNKNOWN_NOT_REPORTED');
 for(const mutateWire of [
  w=>{w.route='other';},w=>{w.sha256='bad';},
  w=>{const body=JSON.stringify({...JSON.parse(w.body),provider:'other'});w.body=body;w.sha256=createHash('sha256').update(body).digest('hex');},
  w=>{const body=JSON.stringify({...JSON.parse(w.body),model:'other'});w.body=body;w.sha256=createHash('sha256').update(body).digest('hex');}
 ]){
  const bad=structuredClone(missing);mutateWire(bad.criticWire);
  await assert.rejects(verifyCompleteCustody(bad));
 }
 for(const mutate of [
  x=>{x.raw.pop();},x=>{x.raw[1]=x.raw[0];},x=>{x.raw[0].text+=' ';},
  x=>{x.completion.projectionFingerprint='sha256:'+'0'.repeat(64);},
  x=>{x.sourceReceipt.work[0].completionFingerprint='sha256:'+'0'.repeat(64);const {receiptFingerprint,...payload}=x.sourceReceipt;x.sourceReceipt.receiptFingerprint=sourceReceiptFingerprint(payload);},
  x=>{x.critique.completionFingerprint='wrong';},x=>{x.critique.inputFingerprint='wrong';},
  x=>{x.critique.receipt.canonicalWrites=1;},x=>{x.critique.receipt.observedModel='different-model';},x=>{x.critique.receipt.configuredRoute.modelFamily=bound.input.perspectives[0].route.modelFamily;},x=>{x.critique.rawModelOutput='{}';},
  x=>{x.replay.physicalCalls=1;},x=>{x.replay.tipFingerprint='wrong';}
 ]){
  const bad=structuredClone({...data,critique,replay});mutate(bad);
  await assert.rejects(verifyCompleteCustody(bad));
 }
});
