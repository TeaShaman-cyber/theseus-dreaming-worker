import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,appendFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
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
const canonical=ps=>[...ps].map(p=>({...p,refs:[...p.refs].sort()})).sort((a,b)=>a.id.localeCompare(b.id));
function parse(raw,ids,sources){
  const ps=canonical(schema.parse(parseStrictModelJson(raw)).premises);
  assert.deepEqual(ps.map(p=>p.id),[...ids].sort());
  for(const p of ps)assert.ok(new Set(p.refs).size===p.refs.length&&p.refs.every(id=>sources.some(s=>s.id===id&&s.atom===p.id)));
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
    const ok=row.status===200&&row.cost===0&&row.model===model;
    if(!ok)stopped=true;
    let ps=bound,status=ok?'REJECTED':'TRANSPORT_BLOCKED';
    if(ok&&row.finish==='stop'&&!row.error){
      try{ps=[...bound,...parse(row.raw,ids,sources)];status='VALIDATED';}catch{}
    }
    arms[mode]={status,calls:1,tokens:row.tokens,latencyMs:row.latencyMs,...score(c,ps)};
  }
  return {id:c.id,fixtureSha,prepared:p,arms,stopped};
}
const [mode,id,file]=process.argv.slice(2);
const c=cases.find(x=>x.id===id);assert.ok(c&&file);
if(mode==='--verify'){
  const rows=readFileSync(file,'utf8').trim().split('\n').map(parseStrictModelJson);
  const header=rows.shift();
  assert.equal(header.fixtureSha,fixtureSha);assert.equal(header.id,id);
  assert.match(header.sourceSha,/^[0-9a-f]{40}$/);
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
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const entry=(await catalog.json()).data.find(x=>x.id===model);
assert.ok(entry?.pricing&&Object.values(entry.pricing).every(v=>Number(v)===0));
const sourceSha=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
writeFileSync(file,JSON.stringify({id,fixtureSha,sourceSha})+'\n',{flag:'wx',mode:0o600});
const emit=r=>appendFileSync(file,JSON.stringify(r)+'\n');
const original=globalThis.fetch;
const result=await experiment(c,async(arm,payload)=>{
  const start=Date.now();let wire={},error=null,raw=null,tokens=0;
  globalThis.fetch=async(url,opts)=>{
    assert.equal(String(url),baseURL+'/chat/completions');
    assert.equal(JSON.parse(opts.body).model,model);
    const res=await original(url,{...opts,body:JSON.stringify(payload)});
    const d=await res.clone().json().catch(()=>({}));
    wire={status:res.status,cost:d.usage?.cost??null,model:d.model??null,finish:d.choices?.[0]?.finish_reason??null};
    tokens=d.usage?.total_tokens??0;return res;
  };
  try{
    const response=await executeOpenAIChatTransport({baseURL,configuredProvider:'nous',configuredModel:model,timeoutMs:20000,maxOutputTokens:512,responseFormat:'json_object',messages:payload.messages});
    raw=response.text;
  }catch(e){error=e.code??'ERROR';}
  finally{globalThis.fetch=original;}
  const row={arm,wireSha:sha(JSON.stringify(payload)),...wire,raw,error,tokens,latencyMs:Date.now()-start};
  emit(row);return row;
});
emit(result);console.log(JSON.stringify(result));if(result.stopped)process.exitCode=2;
