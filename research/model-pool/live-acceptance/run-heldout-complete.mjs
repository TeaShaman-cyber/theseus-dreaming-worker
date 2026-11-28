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
import {captureBothubResponse} from './bothub-wire.mjs';
import {captureInference} from './raw-custody.mjs';
import {prepareCompletedCritique,verifyCompleteCustody} from './complete-custody.mjs';

const FIXTURE_SHA='a933a58167902c34dfa36c150bb37d3836fdafe494901829f0fc026767e0de39';
const TASK='Held-out synthetic Birch hypothesis.';
const VERSION='live-birch-124-v7-bothub-exception-r2';
const BASE='https://bothub-api.int.exe.xyz/v1';
const ANALYSIS=[
 ['deepseek-bothub','deepseek-v4.1-flash','deepseek'],
 ['qwen-bothub','qwen3.8-flash','qwen'],
].map(([id,model,modelFamily])=>({id,provider:'bothub',model,modelFamily,baseURL:BASE,maxOutputTokens:8192,timeoutMs:90000}));
const CRITIC={id:'gemini-bothub',provider:'bothub',model:'gemini-3.1-flash-lite',modelFamily:'gemini',baseURL:BASE,maxOutputTokens:8192,timeoutMs:90000};
const BUDGET_RUB=15;
const rates=new Map();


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
 record('experiment',{mode,analysisVersion:VERSION,fixtureSha256:FIXTURE_SHA,authorization:'ONE_RUN_MAINTAINER_PAID_EXCEPTION',estimatedBudgetRub:BUDGET_RUB});
 const options={connectionString};
 const store=createPostgresSourceBatchStore(options);
 const intent={candidate:f.candidate,expected:f.expected,task:TASK,analysisVersion:VERSION};
 assert.equal(await store.readTip(intent),null,'FRESH_CHAIN_REQUIRED');
 for(const route of [...ANALYSIS,CRITIC]){
  const response=await fetchImpl(route.baseURL+'/models',{signal:AbortSignal.timeout(10000)});
  assert.ok(response.ok);
  const model=(await response.json()).data.find(m=>m.id===route.model);
  assert.equal(model?.id,route.model);
  assert.ok(typeof model.owned_by==='string'&&model.owned_by.length>0);
  route.owner=model.owned_by;
  const pricing=await fetchImpl('https://bothub.chat/api/v2/pricing/models?platform=API_COMPLETIONS&modelId='+encodeURIComponent(route.model),{signal:AbortSignal.timeout(10000)});
  assert.ok(pricing.ok);
  const tariff=await pricing.json();
  assert.equal(tariff.platform,'API_COMPLETIONS');
  assert.equal(tariff.models.length,1);
  const row=tariff.models[0];assert.equal(row.id,route.model);
  const all=[row.prices,...(row.schedule??[]).map(s=>s.prices)].flat();
  assert.ok(all.length&&all.every(p=>p.unit==='per_1m_tokens'&&Number.isFinite(p.rub)&&p.rub>=0));
  const input=Math.max(...all.filter(p=>['input','cache_read','cache_write'].includes(p.key)).map(p=>p.rub));
  const output=Math.max(...all.filter(p=>p.key==='output').map(p=>p.rub));
  assert.ok(Number.isFinite(input)&&Number.isFinite(output)&&input>0&&output>0);
  rates.set(route.model,{input,output});
  record('catalog',{route:route.id,model:route.model,catalogOwner:route.owner,tariff:row,rates:{input,output}});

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
 let reservedRub=0,estimatedRub=0,stopPaid=false;
 let phase='analysis',blockedDispatches=0;
 const original=globalThis.fetch;
 globalThis.fetch=async(url,opts={})=>{
  const body=JSON.parse(String(opts.body)),route=allowed.get(body.model);
  const permitted=phase==='analysis'?ANALYSIS:phase==='critique'?[CRITIC]:[];
  if(!route||!permitted.includes(route)||calls.includes(route.id)||String(url)!==route.baseURL+'/chat/completions'||body.max_tokens!==route.maxOutputTokens){
   blockedDispatches++;throw Error('COMPLETE_DISPATCH_BOUND');
  }
  assert.equal(stopPaid,false,'PAID_STOP');
  const rate=rates.get(route.model);
  const maxInput=Buffer.byteLength(String(opts.body),'utf8')+2048;
  assert.ok(maxInput<=65536,'PAID_INPUT_BOUND');
  const reserve=(maxInput*rate.input+route.maxOutputTokens*rate.output)/1e6;
  assert.ok(reservedRub+reserve<=BUDGET_RUB,'PAID_ESTIMATE_BOUND');
  reservedRub+=reserve;
  calls.push(route.id);record('attempt',{phase,route:route.id,n:calls.length,reserveRub:reserve});
  stopPaid=true;
  const request=route.provider==='nous'?{...opts,body:JSON.stringify({...body,tags:['user=theseus-review']})}:opts;
  const response=await fetchImpl(url,request);
  const captured=await captureBothubResponse(response,route,record);
  const raw=captured.raw??{};
  const cost=raw.usage?.cost??raw.cost??null;
  record('transport',{phase,route:route.id,status:response.status,model:raw.model??null,provider:raw.provider??null,finish:raw.choices?.[0]?.finish_reason??null,cost,usage:raw.usage??null});
  const u=raw.usage;
  if(response.ok){
   assert.ok(Number.isSafeInteger(u?.prompt_tokens)&&u.prompt_tokens>=0&&u.prompt_tokens<=maxInput,'PAID_INPUT_USAGE');
   assert.ok(Number.isSafeInteger(u?.completion_tokens)&&u.completion_tokens>=0&&u.completion_tokens<=route.maxOutputTokens,'PAID_OUTPUT_USAGE');
   const estimate=(u.prompt_tokens*rate.input+u.completion_tokens*rate.output)/1e6;
   estimatedRub+=estimate;
   record('cost-estimate',{route:route.id,estimateRub:estimate,cumulativeRub:estimatedRub,reportedCost:cost});
   stopPaid=false;
  }
  return captured.response;
 };
 try{
  const routes=ANALYSIS.map(({baseURL,maxOutputTokens,timeoutMs,owner,...route})=>({...route,admission:'PAID_BIRCH_V7_EXCEPTION',qualifiedTasks:['birch-v7-paid-exception'],catalog:'PRESENT',catalogValidUntilMs:Date.now()+300000,
   infer:captureInference(route.id,createOpenAIChatInference({baseURL,maxOutputTokens,timeoutMs,configuredProvider:route.provider,configuredModel:route.model,configuredModelFamily:route.modelFamily,responseFormat:'json_object'}),row=>record('raw-final',{row})),
  }));
  const policy={routes,taskClass:'birch-v7-paid-exception',maxAttempts:2,maxInvocations:2,rotation:0,cooldowns:[],clock:Date.now};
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
  const critique={...await runLiveCritique(bound.input,Object.fromEntries(Object.entries(CRITIC).filter(([k])=>k!=='owner'))),completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input))};
  record('critique',{critique});
  assert.equal(calls.length,3);assert.equal(blockedDispatches,0);
  assert.deepEqual(await readback(),observed,'CRITIQUE_STORAGE_UNCHANGED');
  if(critique.outcome!=='CRITIQUED')return {status:'CRITIQUE_FAILED',physicalCalls:calls.length};
  const verified=await verifyCompleteCustody({...data,replay,critique});
  record('verified',verified);
  return {...verified,mode,physicalCalls:calls.length,estimatedRub,reservedRub};
 }finally{globalThis.fetch=original;}
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 assert.equal(process.argv[2],'--paid-bothub-once','explicit paid exception required');
 const result=await runHeldoutComplete({connectionString:process.env.LEDGER_DATABASE_URL,logFile:process.argv[3]});
 console.log(JSON.stringify(result));
 if(result.status!=='OFFLINE_COMPOSITION_VERIFIED')process.exitCode=2;
}
