import assert from 'node:assert/strict';
import test from 'node:test';
import { Readable } from 'node:stream';
import { runPublicBaseline } from '../src/dreaming/pooled-durable-pilot2.ts';
import { runPublicBaselineForDiscussion } from '../src/dreaming/public-packet.ts';
import { runCloudflarePublicBaseline } from '../src/runtime/cloudflare-public-baseline.ts';
import { spawnSync } from 'node:child_process';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';
import { preparePublicAdmission, runPublicAdmission, freeCatalogContains, readPublicHypotheses, readPublicEnvelope, guardCatalogDeadline } from '../tools/agent/run-history-public-packet.mjs';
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

test('stdin envelope retains exact candidate and rejects path arguments or oversized input',async()=>{
  const text=JSON.stringify({candidate:bytes,routes:{routes:[]}});
  const envelope=await readPublicEnvelope(Readable.from([Buffer.from(text)]));
  assert.equal(envelope.candidate,bytes);
  await assert.rejects(readPublicEnvelope(Readable.from([Buffer.from('{"candidate":"x","path":"/etc/passwd"}')])),/PUBLIC_ENVELOPE/);
  await assert.rejects(readPublicEnvelope(Readable.from([Buffer.alloc(1000001)])),/PUBLIC_ENVELOPE_BOUND/);
});

test('readback delivers one preserved partial candidate without invoking or mutating',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  const storage=stores();
  let calls=0;
  const routes=['a','b'].map(id=>({id,provider:'p-'+id,model:'m-'+id,modelFamily:id,admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:10000,
    async infer(){calls++;return {provider:'p-'+id,model:'m-'+id,finishReason:'stop',text:JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{type:'UNKNOWN',claim:'Not established',why_unknown:'Insufficient evidence',source_refs:[{source_ref:evidence.sourceRef,evidence_hash:evidence.evidenceHash}],required_evidence:['A matched experiment']}]})};}}));
  await runPublicAdmission(input,storage,async()=>routes,2,()=>100);
  const complete=await readPublicHypotheses(input,storage);
  assert.equal(complete.status,'COMPLETE');
  assert.equal(complete.candidates.length,2);
  assert.equal(calls,2);
  const original=await storage.journal.read(input);
  const prefix=original.state.entries.slice(0,3);
  const partial={journal:{read:async()=>({status:'JOURNAL',completionExists:false,state:replayPoolJournal(preparePoolJournal(input),prefix)})},
    workStore:{readCompletion:async()=>null}};
  const report=await readPublicHypotheses(input,partial);
  assert.equal(report.status,'PARTIAL');
  assert.equal(report.candidates.length,1);
  assert.equal(report.candidates[0].proposal.claim,'Not established');
  assert.equal(report.externalModelCalls,0);
  assert.equal(report.completionFingerprint,null);
  assert.equal(calls,2);
  assert.ok(!JSON.stringify(report).includes('ownerToken'));
  await assert.rejects(readPublicHypotheses(input,{...partial,workStore:storage.workStore}),/PUBLIC_READBACK_CONFLICT/);
});

test('CLI rejects path arguments and readback with positive budget before opening stdin',()=>{
  const entry=new URL('../tools/agent/run-history-public-packet.mjs',import.meta.url);
  for (const flags of [['--candidate','/etc/passwd'],['--readback','--max-invocations','1','--accept-sha256',digest]]) {
    const run=spawnSync(process.execPath,[entry.pathname,...flags],{input:'',encoding:'utf8',timeout:5000});
    assert.equal(run.status,2);
    assert.match(run.stderr,/PUBLIC_ADMISSION_FAILED/);
    assert.equal(run.stdout,'');
  }
});

test('same evidence set and task retain work and packet identity across order and labels',()=>{
  const second={...evidence,sourceRef:'https://github.com/TeaShaman-cyber/theseus-research/issues/2'};
  const a=structuredClone(request);a.packet.evidence=[evidence,second];
  const b=structuredClone(a);b.packet.packetId='different-label';
  b.packet.evidence=[{text:second.text,evidenceHash:second.evidenceHash,sourceRef:second.sourceRef},evidence];
  const admit=x=>{const raw=JSON.stringify(x);return preparePublicAdmission(raw,sha256Fingerprint(raw));};
  assert.deepEqual(admit(a),admit(b));
  assert.equal(preparePoolJournal(admit(a)).workFingerprint,preparePoolJournal(admit(b)).workFingerprint);
});

test('catalog deadline is enforced at actual dispatch without calling adapter',async()=>{
  let now=99,calls=0;
  const infer=guardCatalogDeadline(async()=>{calls++;return 'ok';},100,()=>now);
  assert.equal(await infer(),'ok');
  now=100;
  await assert.rejects(infer(),/PUBLIC_CATALOG_EXPIRED/);
  assert.equal(calls,1);
});

function baselineRoute(calls,behavior='valid'){
  return {id:'baseline',provider:'public-provider',model:'public-model',modelFamily:'public-family',
    admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:10000,
    async infer(){
      calls.push(behavior);
      if(behavior==='unknown')throw Error('transport uncertain');
      return {provider:'public-provider',model:'public-model',finishReason:'stop',
        text:behavior==='invalid'?'not JSON':JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{
          type:'HYPOTHESIS',claim:'A possible explanation',why_plausible:'Public observation',
          falsifier:'Conflicting matched observation',required_evidence:['Matched observation'],
          competing_explanations:['Alternative mechanism'],uncertainty:'HIGH',
          source_refs:[{source_ref:evidence.sourceRef,evidence_hash:evidence.evidenceHash}]
        }]})};
    }};
}
const baselinePolicy=routes=>({routes,taskClass:'analysis',maxAttempts:4,maxInvocations:1,rotation:0,cooldowns:[],clock:()=>100});
test('one eligible public model suffices; baseline never dispatches again or commits a pair',async()=>{
  const input=preparePublicAdmission(bytes,digest), storage=stores(), calls=[];
  const route=baselineRoute(calls);
  const first=await runPublicBaseline(input,baselinePolicy([route]),storage.journal,storage.workStore);
  assert.equal(first.attemptedPasses,1);
  assert.equal(first.decision,'BASELINE_VALIDATED');
  const report=await readPublicHypotheses(input,storage);
  assert.equal(report.status,'PARTIAL');assert.equal(report.candidates.length,1);
  assert.equal(report.candidates[0].proposal.type,'HYPOTHESIS');
  assert.equal(report.completionFingerprint,null);
  const again=await runPublicBaseline(input,baselinePolicy([route]),storage.journal,storage.workStore);
  assert.equal(again.attemptedPasses,0);assert.equal(again.decision,'BASELINE_VALIDATED');assert.deepEqual(calls,['valid']);
  assert.deepEqual(await readPublicHypotheses(input,storage),report);
  assert.equal(await storage.workStore.readCompletion(),null);
});
test('baseline preserves failed/unknown attempts and refuses another attempt or excess budget',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  for(const behavior of ['invalid','unknown']){
    const storage=stores(), calls=[], p=baselinePolicy([baselineRoute(calls,behavior)]);
    await runPublicBaseline(input,p,storage.journal,storage.workStore);
    const report=await readPublicHypotheses(input,storage);
    assert.equal(report.status,behavior==='unknown'?'EXECUTION_UNKNOWN':'PARTIAL');
    assert.equal(report.candidates.length,0);
    assert.equal((await runPublicBaseline(input,p,storage.journal,storage.workStore)).attemptedPasses,0);
    assert.deepEqual(calls,[behavior]);
  }
  const storage=stores(),p=baselinePolicy([baselineRoute([])]);
  await assert.rejects(runPublicBaseline(input,{...p,maxInvocations:2},storage.journal,storage.workStore),/PUBLIC_BASELINE/);
  const synthetic={...input,request:{...input.request,scope:'SYNTHETIC_FIXTURE'}};
  await assert.rejects(runPublicBaseline(synthetic,p,storage.journal,storage.workStore),/PUBLIC_BASELINE/);
});

test('optional independent continuation reuses the first baseline perspective',async()=>{
  const input=preparePublicAdmission(bytes,digest), storage=stores(), calls=[];
  await runPublicBaseline(input,baselinePolicy([baselineRoute(calls)]),storage.journal,storage.workStore);
  const first=(await readPublicHypotheses(input,storage)).candidates[0];
  const critic={...baselineRoute(calls),id:'independent',provider:'second-provider',model:'second-model',modelFamily:'second-family',
    async infer(){calls.push('second');return {provider:'second-provider',model:'second-model',finishReason:'stop',
      text:JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{
        type:'UNKNOWN',claim:'Needs more evidence',why_unknown:'Alternative mechanism',required_evidence:['Matched observation'],
        source_refs:[{source_ref:evidence.sourceRef,evidence_hash:evidence.evidenceHash}]
      }]})};}};
  const result=await runPublicAdmission(input,storage,async()=>[critic],1,()=>100);
  assert.equal(result.decision,'COMMITTED');assert.deepEqual(calls,['valid','second']);
  const report=await readPublicHypotheses(input,storage);
  assert.equal(report.status,'COMPLETE');assert.deepEqual(report.candidates[0],first);
});

test('cloud composition resumes admitted but never-started work and reads back after one call',async()=>{
  const input=preparePublicAdmission(bytes,digest), storage=stores(), calls=[];
  await storage.journal.admit(input,4,'owner');
  let routeReads=0;
  const getRoute=async()=>{routeReads++;return baselineRoute(calls);};
  const first=await runPublicBaselineForDiscussion(input,storage,getRoute,()=>100);
  assert.equal(first.decision,'BASELINE_VALIDATED');
  assert.equal(first.attemptedPasses,1);
  assert.equal(first.report.candidates.length,1);
  const again=await runPublicBaselineForDiscussion(input,storage,getRoute,()=>100);
  assert.equal(again.decision,'READBACK');
  assert.deepEqual(again.report,first.report);
  assert.equal(again.attemptedPasses,0);
  assert.equal(routeReads,1);
  assert.deepEqual(calls,['valid']);
});
test('cloud composition skips absent entitlement and empty evidence without touching inference',async()=>{
  const input=preparePublicAdmission(bytes,digest),storage=stores();
  const blocked=await runPublicBaselineForDiscussion(input,storage,async()=>null,()=>100);
  assert.equal(blocked.decision,'INSUFFICIENT_ELIGIBILITY');
  assert.equal(blocked.report.status,'NOT_RUN');
  const noRoute=await runPublicBaselineForDiscussion(input,storage);
  assert.equal(noRoute.decision,'READBACK');
  const empty=structuredClone(request);empty.packet.evidence=[];
  const raw=JSON.stringify(empty);
  const result=await runCloudflarePublicBaseline(raw,sha256Fingerprint(raw),{
    hyperdrive:{connectionString:'postgres://invalid.invalid/no-connection-expected'},
    getRoute:async()=>{throw Error('empty evidence cannot dispatch');},
  });
  assert.equal(result.report.status,'INTAKE_UNKNOWN');
  assert.equal(result.attemptedPasses,0);
});

test('public composition reports unknown after one inference when the outcome journal append fails',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  const storage=stores();
  let reads=0;
  const calls=[],appends=[];
  const journal={
    async read(value){
      reads++;
      if(reads<=2)return storage.journal.read(value);
      return {status:'UNAVAILABLE'};
    },
    async admit(...args){return storage.journal.admit(...args);},
    async append(value,tip,event){
      appends.push(event.kind);
      if(event.kind==='START')return storage.journal.append(value,tip,event);
      assert.equal(event.kind,'VALIDATED');
      throw Error('outcome append unavailable');
    },
  };
  const result=await runPublicBaselineForDiscussion(input,{journal,workStore:storage.workStore},
    async()=>baselineRoute(calls),()=>100);
  assert.equal(result.decision,'STORAGE_UNKNOWN');
  assert.equal(result.attemptedPasses,1);
  assert.equal(result.report.status,'STORAGE_UNKNOWN');
  assert.deepEqual(calls,['valid']);
  assert.deepEqual(appends,['START','VALIDATED']);
  assert.equal(reads,3);
});

test('public composition propagates a final readback exception after one successful inference',async()=>{
  const input=preparePublicAdmission(bytes,digest);
  const storage=stores();
  let reads=0;
  const calls=[];
  const journal={
    async read(value){
      reads++;
      if(reads<=2)return storage.journal.read(value);
      throw Error('FINAL_PUBLIC_READBACK_FAILURE');
    },
    async admit(...args){return storage.journal.admit(...args);},
    async append(...args){return storage.journal.append(...args);},
  };
  await assert.rejects(
    runPublicBaselineForDiscussion(input,{journal,workStore:storage.workStore},
      async()=>baselineRoute(calls),()=>100),
    /FINAL_PUBLIC_READBACK_FAILURE/,
  );
  assert.deepEqual(calls,['valid']);
  assert.equal(reads,3);
  assert.equal((await storage.journal.read(input)).state.validated.length,1);
});
