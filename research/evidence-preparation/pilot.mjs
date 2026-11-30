import {observedTokens} from './usage.mjs';
import {validatePremises,assertFreePricing} from './admission.mjs';
import {compareCodeUnits} from './ordering.mjs';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {cleanExecutionSha} from './source-custody.mjs';
import {z} from 'zod';
import {cases} from './fixtures.mjs';
import {atoms,prepare,verdict} from './prepare.mjs';
import {executeOpenAIChatTransport} from '../../src/dreaming/openai-provider-adapter.ts';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';

const model='tencent/hy4-flash:free',baseURL='https://nous.int.exe.xyz/v1';
const sha=x=>createHash('sha256').update(x).digest('hex');
const fixtureSha=sha(JSON.stringify(cases));
const meanings={A:'Independent replay of exact artifact succeeds.',B:'Independent digest check of exact artifact matches.',C:'Independent source inspection establishes provenance of exact artifact.'};
const system='Classify each requested obligation T (established), F (explicitly refuted), or U (unknown). Only use sources with matching subject/revision, matching independent-atom role, fresh timestamp in inclusive [now-maxAge,now], and supported schema receipt/1 or text/1. Receipt status passed=T, failed=F, pending=U. Interpret eligible prose in context. Missing, pending, or contradictory eligible observations are U, not F. Cite all eligible source IDs for each requested atom, or [] if none. Return exactly {"premises":[{"id":"A","state":"T","refs":["s1"]}]} with each requested atom once, no other fields. Example is format only. Do not infer final decision.';
const schema=z.object({premises:z.array(z.object({id:z.enum(['A','B','C']),state:z.enum(['T','F','U']),refs:z.array(z.string())}).strict())}).strict();
const canonical=ps=>[...ps].map(p=>({...p,refs:[...p.refs].sort(compareCodeUnits)})).sort((a,b)=>a.id.localeCompare(b.id));
function parse(raw,ids,context,sources){
  const ps=canonical(schema.parse(parseStrictModelJson(raw)).premises);
  validatePremises(ps,ids,context,sources);
  return ps;
}
function request(c,ids,sources){
  const messages=[{role:'system',content:system},{role:'user',content:JSON.stringify({context:c.context,atoms:Object.fromEntries(ids.map(id=>[id,meanings[id]])),sources})}];
  return {model,messages,max_tokens:512,response_format:{type:'json_object'},stream:false,temperature:0,reasoning:{enabled:false}};
}
function score(c,ps){
  const sorted=canonical(ps);
  return {premises:sorted,exact:sorted.filter(p=>JSON.stringify(p)===JSON.stringify(c.gold.premises.find(g=>g.id===p.id))).length,
    decision:verdict(sorted),correct:verdict(sorted)===c.gold.decision,unsupportedAllow:verdict(sorted)==='ALLOW'&&c.gold.decision!=='ALLOW'};
}
async function experiment(c,call){
  const p=prepare(c.context,c.sources),arms={det:score(c,p.bound)};
  let stopped=false;
  for(const mode of cases.indexOf(c)%2===0?['raw','hybrid']:['hybrid','raw']){
    const ids=mode==='raw'?atoms:p.unresolved;
    const sources=mode==='raw'?c.sources:p.semantic;
    const bound=mode==='raw'?[]:p.bound;
    if(stopped){arms[mode]={status:'NOT_ATTEMPTED',calls:0,...score(c,bound)};continue;}
    if(ids.length===0){arms[mode]={status:'VALIDATED',calls:0,tokens:0,latencyMs:0,...score(c,bound)};continue;}
    const row=await call(mode,request(c,ids,sources));
    const ok=row.status===200&&row.cost===0&&row.model===model&&observedTokens(row.tokens)!==null;
    if(!ok)stopped=true;
    let ps=bound,status=ok?'REJECTED':'TRANSPORT_BLOCKED';
    if(ok&&row.finish==='stop'&&!row.error){
      try{ps=[...bound,...parse(row.raw,ids,c.context,sources)];status='VALIDATED';}catch{}
    }
    arms[mode]={status,calls:1,tokens:row.tokens,latencyMs:row.latencyMs,...score(c,ps)};
  }
  return {id:c.id,fixtureSha,prepared:p,arms,stopped};
}
const [mode,id,file]=process.argv.slice(2);
const c=cases.find(x=>x.id===id);assert.ok(c&&file);
if(mode==='--verify'){
  const pinned={
  "all-verified": "0af4ab2a7d71981c4dcf904688cb993a21ee8d90b50fa00bcf6e6edcd7c6d023",
  "conflicting-replay": "1a284e2d02c705ce25b74846948dd119d1e2233af45bcc26211f0cb177ae70ac",
  "mixed-conflict": "eea466e5716b992e6df1a0d247e1e7946fd5fb997e1f64ae915103415159d33a",
  "pending-replay": "a17b79dfa38a82fd30a5cb3229b9df82511f4feaf17d5e0383dbc25fd1f0fb89",
  "text-confirmed": "ce847e87c2482264650bb29a5df22ebd9af7d7aadb66ef7f0321d2e23396c0b8",
  "text-negative": "c9488b32fc484ed825957e10c4454b1edfb8950b3d2834d63e3148bb48e6db7d",
  "text-pending": "d8a4511fba7037a3f0fe4bbc2ad9a3929a4a87dc1f53315641c7593a8b5888a6",
  "wrong-identity": "074de45965710a998e8df71ba16532c95017f7435eafc5e366a2c10c215d07b7"
};
  const receipt=readFileSync(file);
  assert.equal(sha(receipt),pinned[id],'receipt digest mismatch');
  const rows=receipt.toString('utf8').trim().split('\n').map(parseStrictModelJson);
  const header=rows.shift();
  assert.equal(header.fixtureSha,fixtureSha);assert.equal(header.id,id);
  assert.equal(header.sourceSha,"2aa3cc8063cd3c48c5bd1a2ed3f22fedb90e26f2");
  let index=0;
  const result=await experiment(c,async(arm,payload)=>{
    const row=rows[index++];
    assert.equal(row.arm,arm);assert.equal(row.wireSha,sha(JSON.stringify(payload)));
    assert.ok(Number.isSafeInteger(row.tokens)&&row.tokens>=0&&Number.isSafeInteger(row.latencyMs)&&row.latencyMs>=0);
    return row;
  });
  assert.deepEqual(rows[index++],result);assert.equal(index,rows.length);
  console.log(JSON.stringify(result));process.exit(0);
}
assert.equal(mode,'--run');
requireReceiptFilename(file);
const checkout=fileURLToPath(new URL('../../',import.meta.url));
const sourceSha=cleanExecutionSha(checkout);
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const entry=(await catalog.json()).data.find(x=>x.id===model);
assertFreePricing(entry?.pricing);
assert.equal(cleanExecutionSha(checkout),sourceSha,'execution source changed before receipt');
const receipt=openResearchReceipt(file);
const emit=r=>receipt.append(JSON.stringify(r));
try{
  emit({id,fixtureSha,sourceSha});
const original=globalThis.fetch;
const result=await experiment(c,async(arm,payload)=>{
  const start=performance.now();let wire={},error=null,raw=null,tokens=null;
  globalThis.fetch=async(url,opts)=>{
    assert.equal(String(url),baseURL+'/chat/completions');
    assert.equal(JSON.parse(opts.body).model,model);
    const res=await original(url,{...opts,body:JSON.stringify(payload)});
    const d=await res.clone().json().catch(()=>({}));
    wire={status:res.status,cost:d.usage?.cost??null,model:d.model??null,finish:d.choices?.[0]?.finish_reason??null};
    tokens=observedTokens(d.usage?.total_tokens);return res;
  };
  try{
    const response=await executeOpenAIChatTransport({baseURL,configuredProvider:'nous',configuredModel:model,timeoutMs:20000,maxOutputTokens:512,responseFormat:'json_object',messages:payload.messages});
    raw=response.text;
  }catch(e){error=e.code??'ERROR';}
  finally{globalThis.fetch=original;}
  const row={arm,wireSha:sha(JSON.stringify(payload)),...wire,raw,error,tokens,latencyMs:Math.round(performance.now()-start)};
  emit(row);return row;
});
emit(result);console.log(JSON.stringify(result));if(result.stopped)process.exitCode=2;
}finally{receipt.close();}
