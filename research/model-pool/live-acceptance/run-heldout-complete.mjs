// Fresh synthetic experiment. Historical v5/v6 runners and hashed receipts stay unchanged.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {appendFileSync,readFileSync,writeFileSync,openSync,fsyncSync,closeSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {runPooledSourceCycle} from '../../../src/dreaming/source-cycle.ts';
import {prepareSourceBatchExecution} from '../../../src/dreaming/source-batch-receipt.ts';
import {createPostgresSourceBatchStore} from '../../../src/dreaming/source-batch-postgres.ts';
import {createPostgresPoolJournalStore,createPostgresWorkStore} from '../../../src/dreaming/proposal-ledger-postgres.ts';
import {createOpenAIChatInference} from '../../../src/dreaming/openai-provider-adapter.ts';
import {sha256Fingerprint} from '../../../src/dreaming/proposal-schema.ts';
import {runLiveCritique} from '../../../src/dreaming/pilot2-critique-live.ts';
import {heldoutCritiqueRoute} from './run-heldout-critique.mjs';
import {captureFreeWire} from './free-wire.mjs';
import {captureInference} from './raw-custody.mjs';
import {prepareCompletedCritique,verifyCompleteCustody} from './complete-custody.mjs';

const FIXTURE_SHA='a933a58167902c34dfa36c150bb37d3836fdafe494901829f0fc026767e0de39';
const TASK='Held-out synthetic Birch hypothesis.';
const VERSION='live-birch-124-v8-free';
const ANALYSIS=[
 ['solar-nous','nous','upstage/solar-mini4:free','solar4','https://nous.int.exe.xyz/v1'],
 ['ernie-openrouter','openrouter','baidu/ernie-5.5-flash-preview:free','ernie5','https://openrouter.int.exe.xyz/api/v1'],
].map(([id,provider,model,modelFamily,baseURL])=>({id,provider,model,modelFamily,baseURL,maxOutputTokens:8192,timeoutMs:90000}));
const CRITIC=heldoutCritiqueRoute(8192);

export async function runHeldoutComplete({connectionString,logFile,fetchImpl}){
 const mode=fetchImpl===undefined?'LIVE_PROVIDER':'INJECTED_TRANSPORT';
 fetchImpl??=globalThis.fetch;
 const target=new URL(connectionString);
 assert.equal(target.hostname,'127.0.0.1');
 assert.equal(target.pathname,'/dreaming_worker_contract');
 assert.ok(logFile,'explicit fresh log required');
 const bytes=readFileSync(new URL('heldout-source.json',import.meta.url));
 assert.equal(createHash('sha256').update(bytes).digest('hex'),FIXTURE_SHA);
 const f=JSON.parse(bytes);
 assert.equal(f.candidate.scope,'synthetic:chatgpt');
 assert.equal(f.serving,'verified_bundle_rows_simulated_pages');
 assert.equal(f.entries.length,1);
 writeFileSync(logFile,'',{flag:'wx',mode:0o600});
 const record=(kind,payload)=>{
  const fd=openSync(logFile,'a');
  try{appendFileSync(fd,JSON.stringify({kind,...payload})+'\n');fsyncSync(fd);}finally{closeSync(fd);}
 };
 record('experiment',{mode,analysisVersion:VERSION,fixtureSha256:FIXTURE_SHA});
 const options={connectionString};
 const store=createPostgresSourceBatchStore(options);
 const intent={candidate:f.candidate,expected:f.expected,task:TASK,analysisVersion:VERSION};
 assert.equal(await store.readTip(intent),null,'FRESH_CHAIN_REQUIRED');
 for(const route of [...ANALYSIS,CRITIC]){
  const response=await fetchImpl(route.baseURL+'/models',{signal:AbortSignal.timeout(10000)});
  assert.ok(response.ok);
  const model=(await response.json()).data.find(m=>m.id===route.model);
  assert.ok(model?.pricing&&['prompt','completion'].every(k=>model.pricing[k]===0||model.pricing[k]==='0'));
  assert.ok(Object.values(model.pricing).every(v=>v===0||v==='0'));
  record('catalog',{route:route.id,model:route.model,pricing:model.pricing});
 }
 const root=await store.initialize(intent);
 assert.equal(root.status,'ACKNOWLEDGED');
 assert.ok(root.receipt);
 const entry=f.entries[0];
 const bounds={maxPages:4,maxChars:1000,maxMessages:10};
 const input={...intent,indexes:[{sessionId:entry.sessionId,index:entry.index}],previousCheckpoint:root.receipt.receiptFingerprint,maxSessions:1,bounds};
 const {plan,prepared}=prepareSourceBatchExecution({...intent,entries:f.entries,previousCheckpoint:input.previousCheckpoint,maxSessions:1,bounds});
 assert.equal(prepared.length,1);
 const work=prepared[0].input;
 const allowed=new Map([...ANALYSIS,CRITIC].map(r=>[r.model,r]));
 const calls=[];
 let phase='analysis',blockedDispatches=0;
 const original=globalThis.fetch;
 globalThis.fetch=async(url,opts={})=>{
  const body=JSON.parse(String(opts.body)),route=allowed.get(body.model);
  const permitted=phase==='analysis'?ANALYSIS:phase==='critique'?[CRITIC]:[];
  if(!route||!permitted.includes(route)||calls.includes(route.id)||String(url)!==route.baseURL+'/chat/completions'||body.max_tokens!==route.maxOutputTokens){
   blockedDispatches++;throw Error('COMPLETE_DISPATCH_BOUND');
  }
  calls.push(route.id);record('attempt',{phase,route:route.id,n:calls.length});
  assert.ok(route.model.endsWith(':free'));
  const request={...opts,body:JSON.stringify(route.provider==='nous'?{...body,tags:['user=theseus-review']}:{...body,provider:{allow_fallbacks:false,max_price:{prompt:0,completion:0}}})};
  const response=await fetchImpl(url,request);
  await captureFreeWire(response,route,record);
  const raw=await response.clone().json().catch(()=>({}));
  const cost=raw.usage?.cost??raw.cost??null;
  record('transport',{phase,route:route.id,status:response.status,model:raw.model??null,provider:raw.provider??null,finish:raw.choices?.[0]?.finish_reason??null,cost,usage:raw.usage??null});
  return response;
 };
 try{
  const routes=ANALYSIS.map(({baseURL,maxOutputTokens,timeoutMs,...route})=>({...route,admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:Date.now()+300000,
   infer:captureInference(route.id,createOpenAIChatInference({baseURL,maxOutputTokens,timeoutMs,configuredProvider:route.provider,configuredModel:route.model,configuredModelFamily:route.modelFamily,responseFormat:'json_object'}),row=>record('raw-final',{row})),
  }));
  const policy={routes,taskClass:'analysis',maxAttempts:2,maxInvocations:2,rotation:0,cooldowns:[],clock:Date.now};
  const transport=async request=>{
   assert.equal(request.session_id,entry.sessionId);assert.equal(request.shard_id,entry.index.shard_id);
   assert.equal(request.generation_id,entry.index.generation_id);assert.equal(request.cursor,undefined);
   return Response.json(entry.pages[0]);
  };
  const cycle={limits:{maxRequests:4,maxPageBytes:12000,maxTotalBytes:24000,timeoutMs:1000,pageMessages:10,pageChars:1000},transport,store,policy};
  const result=await runPooledSourceCycle(input,cycle);
  record('analysis-result',{status:result.status,attemptedPasses:result.attemptedPasses,physicalCalls:calls.length});
  if(result.status!=='ACKNOWLEDGED')return {status:result.status,physicalCalls:calls.length};
  assert.equal(calls.length,2);assert.equal(result.attemptedPasses,2);assert.equal(blockedDispatches,0);
  const readback=async()=>{
   const sourceReceipt=await store.readTip(intent);
   assert.equal(sourceReceipt?.currentPlanFingerprint,plan.planFingerprint);
   const journal=await createPostgresPoolJournalStore(options).read(work);
   assert.equal(journal.status,'JOURNAL');assert.equal(journal.completionExists,true);
   const completion=await createPostgresWorkStore(options).readCompletion(prepared[0].workFingerprint);
   assert.ok(completion);
   return {entries:journal.state.entries,completion,sourceReceipt};
  };
  const observed=await readback();
  assert.deepEqual(observed.sourceReceipt,result.run.receipt);
  const raw=readFileSync(logFile,'utf8').trim().split('\n').map(JSON.parse).filter(r=>r.kind==='raw-final').map(r=>r.row);
  const data={work,...observed,raw};
  record('readback',data);
  const bound=await prepareCompletedCritique(data);
  phase='replay';
  const again=await runPooledSourceCycle(input,{...cycle,policy:{...policy,maxInvocations:0,routes:routes.map(r=>({...r,infer:async()=>{blockedDispatches++;throw Error('REPLAY_DISPATCH');}}))}});
  const replay={status:again.status,attemptedPasses:again.attemptedPasses,physicalCalls:calls.length-2,receiptFingerprint:again.run?.receipt?.receiptFingerprint,tipFingerprint:(await store.readTip(intent))?.receiptFingerprint};
  record('replay',replay);
  assert.equal(replay.status,'ALREADY_ACKNOWLEDGED');assert.equal(replay.physicalCalls,0);assert.equal(replay.attemptedPasses,0);
  assert.equal(blockedDispatches,0);assert.equal(replay.receiptFingerprint,observed.sourceReceipt.receiptFingerprint);assert.equal(replay.tipFingerprint,replay.receiptFingerprint);
  assert.deepEqual(await readback(),observed);
  phase='critique';
  const critique={...await runLiveCritique(bound.input,CRITIC),completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input))};
  record('critique',{critique});
  assert.equal(calls.length,3);assert.equal(blockedDispatches,0);
  assert.deepEqual(await readback(),observed,'CRITIQUE_STORAGE_UNCHANGED');
  if(critique.outcome!=='CRITIQUED')return {status:'CRITIQUE_FAILED',physicalCalls:calls.length};
  const criticWire=readFileSync(logFile,'utf8').trim().split('\n').map(JSON.parse).find(x=>x.kind==='wire-response'&&x.route===CRITIC.id);
 const verified=await verifyCompleteCustody({...data,replay,critique,criticWire});
  record('verified',verified);
  return {...verified,mode,physicalCalls:calls.length};
 }finally{globalThis.fetch=original;}
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 assert.equal(process.argv[2],'--live','explicit live invocation required');
 const result=await runHeldoutComplete({connectionString:process.env.LEDGER_DATABASE_URL,logFile:process.argv[3]});
 console.log(JSON.stringify(result));
 if(result.status!=='OFFLINE_COMPOSITION_VERIFIED')process.exitCode=2;
}
