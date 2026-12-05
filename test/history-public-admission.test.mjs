import assert from 'node:assert/strict';
import test from 'node:test';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';
import { preparePublicAdmission, runPublicAdmission, freeCatalogContains } from '../tools/agent/run-history-public-packet.mjs';
import { makePoolJournalEntry, poolJournalAdmission, preparePoolJournal, replayPoolJournal } from '../src/dreaming/pool-attempt-journal.ts';

const evidence = {sourceRef:'https://github.com/TeaShaman-cyber/theseus-research/issues/1',
  text:'An observed public result.', evidenceHash:sha256Fingerprint('An observed public result.')};
const request = {scope:'PUBLICATION_SAFE',task:'Find new hypotheses.',packet:{
  schema:'theseus-evidence-packet-v1',packetId:'test-public',acceptedNewEvidence:false,
  coverage:{state:'PARTIAL',currentness:'UNKNOWN'},evidence:[evidence]}};
const bytes=JSON.stringify(request);
const digest=sha256Fingerprint(bytes);

test('admission binds exact bytes, scope and evidence digest',()=>{
  const admitted=preparePublicAdmission(bytes,digest);
  assert.equal(admitted.request.packet.acceptedNewEvidence,true);
  assert.equal(request.packet.acceptedNewEvidence,false);
  assert.throws(()=>preparePublicAdmission(bytes+' ',digest),/CANDIDATE_DIGEST/);
  const changed=structuredClone(request);changed.packet.evidence[0].text='Changed';
  const invalid=JSON.stringify(changed);
  assert.throws(()=>preparePublicAdmission(invalid,sha256Fingerprint(invalid)),/EVIDENCE_DIGEST/);
  changed.packet.evidence[0]={...evidence,sourceRef:'private:1'};
  const privateBytes=JSON.stringify(changed);
  assert.throws(()=>preparePublicAdmission(privateBytes,sha256Fingerprint(privateBytes)),/PUBLIC_EVIDENCE_REF/);
  changed.packet.evidence=[evidence];changed.packet.acceptedNewEvidence=true;
  const old=JSON.stringify(changed);
  assert.throws(()=>preparePublicAdmission(old,sha256Fingerprint(old)),/UNACCEPTED_CANDIDATE/);
});
test('catalog rejects paid, unknown, and ambiguous pricing',()=>{
  const model='example/model:free';
  assert.equal(freeCatalogContains({data:[{id:model,pricing:{prompt:'0',completion:0}}]},model),true);
  for(const pricing of [{prompt:'0'},{prompt:'0',completion:'0',request:'1'},{prompt:null,completion:0}]){
    assert.equal(freeCatalogContains({data:[{id:model,pricing}]},model),false);
  }
  assert.equal(freeCatalogContains({data:[{id:model,pricing:{prompt:0,completion:0}},{id:model,pricing:{prompt:0,completion:0}}]},model),false);
});
function stores(){
  let entries=[],owner=null,completion=null;
  const state=input=>replayPoolJournal(preparePoolJournal(input),entries);
  const journal={async read(input){return entries.length?{status:'JOURNAL',ownerToken:owner,completionExists:completion!==null,state:state(input)}:{status:'ABSENT'};},
    async admit(input,max,token){owner=token;entries=[makePoolJournalEntry(null,poolJournalAdmission(preparePoolJournal(input),max))];return this.read(input);},
    async append(input,tip,event){assert.equal(tip,state(input).tip);entries.push(makePoolJournalEntry(entries.at(-1),event));return state(input);}};
  const workStore={async readCompletion(){return structuredClone(completion);},async complete(token,value){assert.equal(token,owner);completion=structuredClone(value);}};
  return {journal,workStore};
}
test('real pooled composition commits and replays without catalog or model calls',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  const storage=stores();
  let catalogs=0, calls=0;
  const routes=['a','b'].map(id=>({id,provider:'p-'+id,model:'m-'+id,modelFamily:id,admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:10000,
    async infer(){calls++;return {provider:'p-'+id,model:'m-'+id,finishReason:'stop',text:JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{type:'UNKNOWN',claim:'Not established',why_unknown:'Insufficient evidence',source_refs:[{source_ref:evidence.sourceRef,evidence_hash:evidence.evidenceHash}],required_evidence:['A matched experiment']}]})};}}));
  const getRoutes=async()=>{catalogs++;return routes;};
  const first=await runPublicAdmission(input,storage,getRoutes,2,()=>100);
  assert.equal(first.decision,'COMMITTED');assert.equal(calls,2);assert.equal(catalogs,1);
  const again=await runPublicAdmission(input,storage,getRoutes,2,()=>100);
  assert.equal(again.decision,'ALREADY_PROCESSED');assert.equal(again.attemptedPasses,0);
  assert.equal(calls,2);assert.equal(catalogs,1);assert.deepEqual(again.completion,first.completion);
});
test('zero invocation budget never reads catalog or calls a provider',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  const result=await runPublicAdmission(input,stores(),()=>{throw Error('catalog must not run');},0,()=>100);
  assert.equal(result.decision,'BUDGET_EXHAUSTED');assert.equal(result.attemptedPasses,0);
});
