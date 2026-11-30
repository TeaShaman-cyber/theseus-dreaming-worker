import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
// Bounded research replay only. Model interpretations never establish authority.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {z} from 'zod';
import {planner} from './short-circuit.mjs';
import {policyIdentity,bindRule} from './policy-identity.mjs';
import {executeOpenAIChatTransport} from '../../src/dreaming/openai-provider-adapter.ts';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';

const read=n=>readFileSync(new URL('./'+n,import.meta.url));
const sha=x=>createHash('sha256').update(x).digest('hex');
const names=['paired-cases.json','paired-gold.json','paired-observation.jsonl','reuse-cases.json','reuse-gold.json'];
const bytes=Object.fromEntries(names.map(n=>[n,read(n)]));
const hashes=Object.fromEntries(names.map(n=>[n,sha(bytes[n])]));
assert.equal(hashes['paired-observation.jsonl'],'da6a17165ee9e8413d92b40ecdbbf1f60b1aa848389f535624e1ca47c9d9c4de');
const prior=bytes['paired-observation.jsonl'].toString().trim().split('\n').map(parseStrictModelJson);
assert.equal(prior[0].fixtureSha,hashes['paired-cases.json']);
assert.equal(prior[0].goldSha,hashes['paired-gold.json']);
const original=JSON.parse(bytes['paired-cases.json']).cases;
const changed=JSON.parse(bytes['reuse-cases.json']);
const jobs=original.flatMap(c=>['original','changed'].map(snapshot=>{
  const observed=prior.find(r=>r.kind==='case'&&r.id===c.id&&r.mode==='rule');
  assert.equal(observed.status,'VALIDATED');
  const current=snapshot==='original'?c:{...c,sources:{E1:c.sources.E1,...changed[c.id]}};
  const receipt={policySha:policyIdentity(c),ruleSha:sha(observed.rawFinal)};
  const rule=bindRule(receipt,current,observed.rawFinal);
  return {id:c.id+'-'+snapshot,c:current,snapshot,receipt,p:planner(rule.supportSets)};
}));
const model='tencent/hy4-flash:free',baseURL='https://nous.int.exe.xyz/v1',cap=512,timeoutMs=20000;
const system='For each supplied atomic assertion, classify its current evidential state: T=established, F=explicitly refuted, U=neither established nor refuted. Distinguish unavailable observations from negative evidence, and independent verification from self-report. Cite exact source IDs supporting each state. Output one JSON object {"premises":[{"id":"A","state":"T","refs":["E2"]}]}. The example is format only. Include each supplied atom exactly once, no other atoms or fields. Do not infer a decision or change the atoms.';
function messages(j,ids){
  return [{role:'system',content:system},{role:'user',content:JSON.stringify({id:j.c.id,atoms:Object.fromEntries(ids.map(id=>[id,j.c.atoms[id]])),sources:Object.fromEntries(Object.entries(j.c.sources).filter(([id])=>id!=='E1'))})}];
}
const schema=z.object({premises:z.array(z.object({id:z.string(),state:z.enum(['T','F','U']),refs:z.array(z.string()).min(1).max(5)}).strict()).min(1).max(4)}).strict();
function parse(raw,j,ids){
  const {premises}=schema.parse(parseStrictModelJson(raw));
  assert.deepEqual(premises.map(x=>x.id).sort(compareCodeUnits),[...ids].sort(compareCodeUnits));
  assert.ok(premises.every(x=>new Set(x.refs).size===x.refs.length&&x.refs.every(r=>r!=='E1'&&Object.hasOwn(j.c.sources,r))));
  return premises;
}
const canon=x=>JSON.stringify({...x,refs:[...x.refs].sort(compareCodeUnits)});
function score(j,premises){
  const gold=JSON.parse(bytes[j.snapshot==='original'?'paired-gold.json':'reuse-gold.json'])[j.c.id];
  const known=Object.fromEntries(premises.map(p=>[p.id,p.state]));
  const decision=j.p.next(known).decision;
  return {decision,correct:decision===gold.decision,queried:premises.length,
    exact:premises.filter(x=>canon(x)===canon(gold.premises.find(y=>y.id===x.id))).length,
    unassessed:j.p.atoms.filter(a=>!Object.hasOwn(known,a))};
}
function wire(j,ids){return {model,messages:messages(j,ids),max_tokens:cap,response_format:{type:'json_object'},stream:false,temperature:0,reasoning:{enabled:false}};}
async function experiment(j,call){
  const order=(j.c.id==='ash')===(j.snapshot==='original')?['batch','short']:['short','batch'];
  const arms={};let stopped=false;
  for(const mode of order){
    const premises=[];let calls=0,usage=0,latency=0,status='VALIDATED';
    if(stopped){arms[mode]={status:'NOT_ATTEMPTED'};continue;}
    while(true){
      const known=Object.fromEntries(premises.map(x=>[x.id,x.state]));
      const step=j.p.next(known);
      if(mode==='short'&&step.decision||mode==='batch'&&calls>0)break;
      const ids=mode==='batch'?j.p.atoms:[step.atom];
      assert.ok(ids.every(Boolean)&&calls<j.p.atoms.length);
      const row=await call(mode,ids);calls++;
      usage+=row.usage?.totalTokens??0;latency+=row.latencyMs;
      if(row.transport?.status!==200||row.transport?.cost!==0||row.transport?.model!==model){status='TRANSPORT_BLOCKED';stopped=true;break;}
      if(row.error||row.transport.finish!=='stop'){status='REJECTED';break;}
      try{premises.push(...parse(row.raw,j,ids));}catch{status='REJECTED';break;}
    }
    arms[mode]={status,calls,usage,latencyMs:latency,premises,...score(j,premises)};
  }
  return {arms,stopped};
}
function oracle(j){
  const gold=JSON.parse(bytes[j.snapshot==='original'?'paired-gold.json':'reuse-gold.json'])[j.c.id];
  const known={};const order=[];
  for(;;){
    const step=j.p.next(known);
    if(step.decision){assert.equal(step.decision,gold.decision);return {id:j.id,queries:order,decision:step.decision};}
    order.push(step.atom);known[step.atom]=gold.premises.find(x=>x.id===step.atom).state;
  }
}
const [mode,id,file]=process.argv.slice(2);
if(mode==='--oracle'){console.log(JSON.stringify(jobs.map(oracle),null,2));process.exit(0);}
const j=jobs.find(x=>x.id===id);assert.ok(j);
const header={kind:'header',id,model,cap,timeoutMs,hashes,...j.receipt};
if(mode==='--verify'){
  assert.equal(process.argv.length,4,'VERIFY_STDIN_ONLY');
  const pinned={
  "ash-changed": "0e4e506681eaf42335460f0a5b147c49c1a34c027f390f360979dacd10e37148",
  "ash-original": "fabe857aeba127be3f63cd9ac3a7b7003029bc86abeca9e5c3f9473fd6444d99",
  "birch-changed": "f7a69d1d41e39bcefad968d3405052373a350f5612d6d27d522634d9c8ddc8f0",
  "birch-original": "5104b30d30af1e45f7bfc0ff6e99a088a95665654bb48c3e700db5ca9b6a8d64"
};
  const receipt=readFileSync(0);
  assert.equal(sha(receipt),pinned[id],'receipt digest mismatch');
  const rows=receipt.toString('utf8').trim().split('\n').map(parseStrictModelJson);
  const actual=rows.shift();assert.deepEqual({...actual,sourceSha:undefined},{...header,sourceSha:undefined});
  assert.equal(actual.sourceSha,"0653e483aaf8a8591d8d629bc8a55d078aa318ab");
  let cursor=0;
  const result=await experiment(j,async(arm,ids)=>{
    const row=rows[cursor++];assert.equal(row.kind,'call');
    assert.equal(row.arm,arm);assert.deepEqual(row.ids,ids);
    assert.equal(row.wireSha,sha(JSON.stringify(wire(j,ids))));
    assert.ok(Number.isFinite(row.latencyMs)&&row.latencyMs>=0);
    return row;
  });
  assert.deepEqual(rows[cursor++],{kind:'end',...result});assert.equal(cursor,rows.length);
  console.log(JSON.stringify({id,...result}));process.exit(0);
}
assert.equal(mode,'--run');
assert.equal(process.argv.length,5);
requireReceiptFilename(file);
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const entry=(await catalog.json()).data.find(x=>x.id===model);
assert.ok(entry?.pricing&&Object.values(entry.pricing).every(v=>Number(v)===0));
const sourceSha=execFileSync('/usr/bin/git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
const receipt=openResearchReceipt(file);
try{
const emit=row=>receipt.append(JSON.stringify(row));
emit({...header,sourceSha});
const nativeFetch=globalThis.fetch;
const result=await experiment(j,async(arm,ids)=>{
  const payload=wire(j,ids);let transport=null;const start=Date.now();let raw=null,usage=null,error=null;
  globalThis.fetch=async(url,opts)=>{
    assert.equal(String(url),baseURL+'/chat/completions');
    assert.equal(JSON.parse(opts.body).model,model);
    const res=await nativeFetch(url,{...opts,body:JSON.stringify(payload)});
    const d=await res.clone().json().catch(()=>({}));
    transport={status:res.status,model:d.model??null,cost:d.usage?.cost??null,finish:d.choices?.[0]?.finish_reason??null};
    return res;
  };
  try{
    const r=await executeOpenAIChatTransport({baseURL,configuredProvider:'nous',configuredModel:model,timeoutMs,maxOutputTokens:cap,responseFormat:'json_object',messages:messages(j,ids)});
    raw=r.text;usage=r.usage??null;
  }catch(e){error={code:e.code??'ERROR',status:e.status??null};usage=e.usage??null;}
  finally{globalThis.fetch=nativeFetch;}
  const row={kind:'call',arm,ids,wireSha:sha(JSON.stringify(payload)),transport,raw,usage,error,latencyMs:Date.now()-start};
  emit(row);console.log(JSON.stringify({id,arm,ids,transport,usage,error}),{depth:1});return row;
});
emit({kind:'end',...result});console.log(JSON.stringify({id,...result}));if(result.stopped)process.exitCode=2;
}finally{receipt.close();}
