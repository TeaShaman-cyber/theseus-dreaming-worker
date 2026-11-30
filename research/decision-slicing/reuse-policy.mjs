import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
// Research-only second stage. The exact observed policy graph is fixed; never
// regenerate it from evidence. Gold is used only by offline scoring.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { policyIdentity, bindRule } from './policy-identity.mjs';
import { executeOpenAIChatTransport } from '../../src/dreaming/openai-provider-adapter.ts';
import { parseStrictModelJson } from '../../src/dreaming/strict-model-json.ts';

const baseURL='https://nvidi-nim.int.exe.xyz/v1',model='nvidia/nemotron-3-ultra-550b-a55b',cap=3072,timeoutMs=60000;
const read=name=>readFileSync(new URL('./'+name,import.meta.url));
const sha=x=>createHash('sha256').update(x).digest('hex');
const bytes=read('paired-cases.json'), goldBytes=read('paired-gold.json'), prior=read('paired-observation.jsonl');
assert.equal(sha(prior),'da6a17165ee9e8413d92b40ecdbbf1f60b1aa848389f535624e1ca47c9d9c4de');
const {cases:originalCases}=JSON.parse(bytes);
const snapshots=read('reuse-cases.json'), reuseGold=read('reuse-gold.json');
const changes=JSON.parse(snapshots), gold=JSON.parse(reuseGold);
const cases=originalCases.map(c=>({...c,sources:{E1:c.sources.E1,...changes[c.id]}}));
const observations=prior.toString().trim().split('\n').map(parseStrictModelJson);
assert.equal(observations[0].fixtureSha,sha(bytes));assert.equal(observations[0].goldSha,sha(goldBytes));
const jobs=cases.map(c=>{
  const row=observations.find(r=>r.kind==='case'&&r.id===c.id&&r.mode==='rule');
  assert.equal(row.status,'VALIDATED');
  const original=originalCases.find(x=>x.id===c.id);
  const receipt={policySha:policyIdentity(original),ruleSha:sha(row.rawFinal)};
  const rule=bindRule(receipt,c,row.rawFinal);
  const ids=[...new Set(rule.supportSets.flat())].sort(compareCodeUnits);
  return {c,rule,ids,...receipt,rawRule:row.rawFinal,ruleUsage:row.usage,ruleLatencyMs:row.latencyMs};
});
import {messages,createBindingEvaluator} from './binding-contract.mjs';
const {evaluate,evalFinal}=createBindingEvaluator(gold);
if(process.argv[2]==='--check'){
  for(const j of jobs){
    const m=JSON.parse(messages(j)[1].content);
    assert.ok(!('E1' in m.sources)&&!('decision' in m)&&!('supportSets' in m));
    assert.deepEqual(evaluate(JSON.stringify({premises:gold[j.c.id].premises}),j),{premiseExact:true,decision:gold[j.c.id].decision,decisionExact:true});
  }
  for(const j of jobs){
    const c=structuredClone(j.c);
    for(const mutate of [
      x=>{x.sources.E1+=' Changed mandatory condition.'},
      x=>{x.decision+=' Changed target.'},
      x=>{x.atoms.A+=' Changed authority.'},
      x=>{x.id+='-other'}
    ]){
      const altered=structuredClone(c);mutate(altered);
      assert.throws(()=>bindRule(j,altered,j.rawRule),/POLICY_CHANGED/);
    }
    assert.throws(()=>bindRule(j,c,j.rawRule+' '),/RULE_CHANGED/);
    c.sources.E2+=' New observation.';
    assert.deepEqual(bindRule(j,c,j.rawRule),j.rule);
    c.atoms=Object.fromEntries(Object.entries(c.atoms).reverse());
    assert.deepEqual(bindRule(j,c,j.rawRule),j.rule);
  }
  console.log('REUSE_IDENTITY_PASS 10 negative, 4 positive controls');process.exit(0);
}
if(process.argv[2]==='--verify'){
  assert.equal(process.argv.length,3,'VERIFY_STDIN_ONLY');
  const recorded=readFileSync(0);
  // Verify this exact historical experiment, not arbitrary new observations.
  // Git custody of the retained bytes is not upstream billing authentication.
  assert.equal(sha(recorded),'0ecc01271c21bad67af4a9d247223e48e6954822d83de32696bffcbeda9a8185','OBSERVATION_BYTES_CHANGED');
  const rows=recorded.toString('utf8').trim().split('\n').map(parseStrictModelJson);
  assert.equal(rows[0].model,model);
  assert.equal(rows[0].kind,'catalog');assert.equal(rows[0].priorSha,sha(prior));assert.equal(rows[0].fixtureSha,sha(bytes));assert.equal(rows[0].goldSha,sha(goldBytes));assert.equal(rows[0].snapshotSha,sha(snapshots));assert.equal(rows[0].reuseGoldSha,sha(reuseGold));
  let cursor=1,attempts=0,stopped=false;
  for(const j of jobs){
    const a=rows[cursor++];
    if(stopped){assert.deepEqual(a,{kind:'case',id:j.c.id,status:'NOT_ATTEMPTED'});continue;}
    assert.equal(a.kind,'attempt');assert.equal(a.id,j.c.id);assert.equal(a.ruleSha,j.ruleSha);assert.equal(a.policySha,j.policySha);assert.equal(a.promptSha,sha(JSON.stringify(messages(j))));assert.equal(a.maxOutputTokens,cap);assert.equal(a.timeoutMs,timeoutMs);assert.equal(a.reasoningEffort,'medium');
    const expectedWire=JSON.stringify({model,messages:messages(j),max_tokens:cap,response_format:{type:'json_object'},stream:false,reasoning_effort:'medium'});
    assert.equal(a.wireSha,sha(expectedWire));attempts++;
    const r=rows[cursor++];assert.equal(r.kind,'case');assert.equal(r.id,j.c.id);
    if(r.status==='TRANSPORT_FAILED'){stopped=true;assert.equal(r.rawFinal,null);}
    else {
      assert.equal(r.transport.status,200);assert.equal(r.transport.model,model);assert.equal(r.transport.finish,'stop');
      const actual=evalFinal(r.rawFinal,j);assert.equal(r.status,actual.status);
      if(r.status==='VALIDATED')assert.deepEqual(r.evaluation,actual.evaluation);else assert.equal(r.error,actual.error);
    }
  }
  assert.equal(cursor,rows.length-1);assert.deepEqual(rows.at(-1),{kind:'end',attempts,stopped});
  const cases=rows.filter(r=>r.kind==='case');
  assert.ok(cases.every(r=>r.status==='VALIDATED'&&r.transport.cost===null));
  assert.equal(cases.reduce((sum,r)=>sum+r.usage.totalTokens,0),1893);
  assert.equal(cases.reduce((sum,r)=>sum+r.latencyMs,0),20691);
  console.log('REUSE_READBACK_PASS',attempts);process.exit(0);
}
const output=process.argv[2];assert.ok(output);
requireReceiptFilename(output);
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});assert.ok(catalog.ok);
const item=(await catalog.json()).data.find(x=>x.id===model);assert.equal(item?.id,model);
if(item.pricing)assert.ok(Object.keys(item.pricing).length&&Object.values(item.pricing).every(v=>v===0||v==='0'));
const receipt=openResearchReceipt(output);
try{
const record=(kind,x)=>{const line=JSON.stringify({kind,...x});receipt.append(line);console.log(line);};
record('catalog',{model,pricing:item.pricing??null,entitlement:'NVIDIA_DEVELOPER_RESEARCH',priorSha:sha(prior),fixtureSha:sha(bytes),goldSha:sha(goldBytes),snapshotSha:sha(snapshots),reuseGoldSha:sha(reuseGold)});
let attempts=0,active,transport=null,stopped=false;
const original=globalThis.fetch;
globalThis.fetch=async(url,opts)=>{
  assert.equal(String(url),baseURL+'/chat/completions');
  const body=JSON.parse(opts.body);assert.equal(body.model,model);assert.equal(body.max_tokens,cap);assert.ok(attempts<jobs.length);
  const wire=JSON.stringify({...body,reasoning_effort:'medium'});attempts++;
  record('attempt',{id:active.c.id,ruleSha:active.ruleSha,policySha:active.policySha,promptSha:sha(JSON.stringify(messages(active))),wireSha:sha(wire),maxOutputTokens:cap,timeoutMs,reasoningEffort:'medium'});
  const res=await original(url,{...opts,body:wire});
  const raw=await res.clone().json().catch(()=>({}));
  transport={status:res.status,model:raw.model??null,cost:raw.usage?.cost??raw.cost??null,finish:raw.choices?.[0]?.finish_reason??null,retryAfter:res.headers.get('retry-after'),requestId:res.headers.get('x-request-id')};return res;
};
for(const j of jobs){
  if(stopped){record('case',{id:j.c.id,status:'NOT_ATTEMPTED'});continue;}
  active=j;transport=null;const start=Date.now();
  try{
    const r=await executeOpenAIChatTransport({baseURL,configuredProvider:'nvidia',configuredModel:model,timeoutMs,maxOutputTokens:cap,responseFormat:'json_object',messages:messages(j)});
    assert.equal(transport?.model,model);assert.ok(transport.cost===null||transport.cost===0||transport.cost==='0');assert.equal(r.finishReason,'stop');
    record('case',{id:j.c.id,...evalFinal(r.text,j),rawFinal:r.text,usage:r.usage,transport,latencyMs:Date.now()-start});
  }catch(e){
    record('case',{id:j.c.id,status:'TRANSPORT_FAILED',error:String(e.message).slice(0,500),code:e.code??null,providerState:e.providerState??null,rawFinal:null,usage:e.usage??null,transport,latencyMs:Date.now()-start});stopped=true;
  }
}
record('end',{attempts,stopped});
}finally{receipt.close();}
