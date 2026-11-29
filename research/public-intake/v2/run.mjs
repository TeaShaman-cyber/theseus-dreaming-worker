// Bounded experiment on frozen PUBLICATION_SAFE project records, not a history reader.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,openSync,appendFileSync,fsyncSync,closeSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {runPooledDurablePilot2} from '../../../src/dreaming/pooled-durable-pilot2.ts';
import {createPostgresPoolJournalStore,createPostgresPooledCompletionStore} from '../../../src/dreaming/proposal-ledger-postgres.ts';
import {createOpenAIChatInference} from '../../../src/dreaming/openai-provider-adapter.ts';
import {preparePoolJournal,replayPoolJournal} from '../../../src/dreaming/pool-attempt-journal.ts';
import {buildPoolCompletion} from '../../../src/dreaming/pool-completion.ts';
import {runPilot1} from '../../../src/dreaming/pilot1-runner.ts';
import {captureFreeWire} from '../../model-pool/live-acceptance/free-wire.mjs';
assert.equal(process.argv[2],'--live-public-once');
const bytes=readFileSync(new URL('work.json',import.meta.url)),manifest=JSON.parse(readFileSync(new URL('source-manifest.json',import.meta.url)));
const sha=b=>createHash('sha256').update(b).digest('hex');
assert.equal(sha(bytes),manifest.packetSha256);
const work=JSON.parse(bytes);
assert.equal(work.request.scope,'PUBLICATION_SAFE');assert.equal(work.request.packet.evidence.length,4);
for(const e of work.request.packet.evidence){assert.ok(e.sourceRef.startsWith('https://github.com/TeaShaman-cyber/theseus-session-search-lab/'));assert.equal(e.evidenceHash,'sha256:'+sha(e.text));}
const db=process.env.LEDGER_DATABASE_URL,target=new URL(db);
assert.equal(target.hostname,'127.0.0.1');assert.equal(target.pathname,'/dreaming_worker_contract');
const log=process.argv[3];writeFileSync(log,'',{flag:'wx',mode:0o600});
const record=(kind,payload)=>{const fd=openSync(log,'a');try{appendFileSync(fd,JSON.stringify({kind,...payload})+'\n');fsyncSync(fd);}finally{closeSync(fd);}};
const configs=[
 {id:'ernie-openrouter',provider:'openrouter',model:'baidu/ernie-5.5-flash-preview:free',modelFamily:'ernie5',baseURL:'https://openrouter.int.exe.xyz/api/v1'},
 {id:'solar-nous',provider:'nous',model:'upstage/solar-mini4:free',modelFamily:'solar4',baseURL:'https://nous.int.exe.xyz/v1'},
 {id:'hy4-nous',provider:'nous',model:'tencent/hy4-flash:free',modelFamily:'hy4',baseURL:'https://nous.int.exe.xyz/v1'}
];
const maxOutputTokens=8192,timeoutMs=90000;
const journal=createPostgresPoolJournalStore({connectionString:db}),store=createPostgresPooledCompletionStore({connectionString:db},work);
assert.equal((await journal.read(work)).status,'ABSENT');
for(const c of configs){
 const res=await fetch(c.baseURL+'/models',{signal:AbortSignal.timeout(10000)});assert.ok(res.ok);
 const m=(await res.json()).data.find(r=>r.id===c.model);
 assert.ok(m?.pricing&&['prompt','completion'].every(k=>m.pricing[k]===0||m.pricing[k]==='0'));
 assert.ok(Object.values(m.pricing).every(x=>x===0||x==='0'));
 assert.ok(c.model.endsWith(':free'));
 record('catalog',{route:c.id,model:c.model,pricing:m.pricing});
}
const orig=globalThis.fetch,calls=[];
let blocked=0;
globalThis.fetch=async(url,opts={})=>{
 const b=JSON.parse(String(opts.body)),c=configs.find(r=>r.model===b.model);
 if(!c||calls.includes(c.id)||String(url)!==c.baseURL+'/chat/completions'||b.max_tokens!==maxOutputTokens||calls.length>=3){blocked++;throw Error('PUBLIC_CALL_BOUND');}
 calls.push(c.id);record('attempt',{route:c.id,n:calls.length});
 const body=c.provider==='nous'?{...b,tags:['user=theseus-review']}:{...b,provider:{allow_fallbacks:false,max_price:{prompt:0,completion:0}}};
 const response=await orig(url,{...opts,body:JSON.stringify(body)});
 await captureFreeWire(response,c,record);
 return response;
};
try{
 const routes=configs.map(({baseURL,...c})=>{
  const infer=createOpenAIChatInference({baseURL,configuredProvider:c.provider,configuredModel:c.model,configuredModelFamily:c.modelFamily,maxOutputTokens,timeoutMs,responseFormat:'json_object'});
  return {...c,admission:'FREE_RESEARCH',catalog:'PRESENT',catalogValidUntilMs:Date.now()+420000,qualifiedTasks:['analysis'],infer:async(request,correlation)=>{
   assert.deepEqual(request,work.request);
   const result=await infer(request,correlation);
   record('adapter-final',{route:c.id,result});
   return result;
  }};
 });
 const policy={routes,taskClass:'analysis',maxAttempts:3,maxInvocations:3,rotation:0,cooldowns:[],clock:Date.now};
 const result=await runPooledDurablePilot2(work,policy,journal,store);record('result',{result,physicalCalls:calls.length});
 const read=await journal.read(work);record('journal',{status:read.status,entries:read.state?.entries??[]});
 if(result.decision!=='COMMITTED'){console.log(JSON.stringify({status:result.decision,calls:calls.length}));process.exitCode=2;}
 else{
  assert.equal(blocked,0);assert.ok(calls.length>=2&&calls.length<=3);assert.equal(read.status,'JOURNAL');assert.ok(read.completionExists);
  const stored=await store.readCompletion(result.workFingerprint);assert.deepEqual(stored,result.completion);
  assert.deepEqual(buildPoolCompletion(work,read.state.entries),stored);
  const state=replayPoolJournal(preparePoolJournal(work),read.state.entries);
  const logs=readFileSync(log,'utf8').trim().split('\n').map(JSON.parse);
  for(const {start,result:r} of state.validated){
   const finals=logs.filter(x=>x.kind==='adapter-final'&&x.route===start.route.id);assert.equal(finals.length,1);
   const actual=await runPilot1(work.request,async()=>finals[0].result);
   assert.deepEqual(actual.proposalSet,r.proposalSet);assert.deepEqual(Object.fromEntries(Object.keys(r.receipt).map(k=>[k,actual.receipt[k]])),r.receipt);
  }
  const callsBeforeReplay=calls.length;
  const again=await runPooledDurablePilot2(work,{...policy,maxInvocations:0,routes:routes.map(r=>({...r,infer:async()=>{throw Error('UNEXPECTED_REPLAY_INFERENCE');}}))},journal,store);
  assert.equal(again.decision,'ALREADY_PROCESSED');assert.equal(again.attemptedPasses,0);assert.equal(calls.length,callsBeforeReplay);assert.equal(blocked,0);assert.deepEqual(again.completion,stored);
  record('replay',{decision:again.decision,attemptedPasses:again.attemptedPasses,physicalCalls:0,completionFingerprint:stored.projectionFingerprint});
  console.log(JSON.stringify({status:'PUBLIC_DURABLE_ANALYSIS_VERIFIED',proposals:stored.records.length,physicalCalls:calls.length,replayCalls:0,completion:stored.projectionFingerprint}));
 }
}finally{globalThis.fetch=orig;}
