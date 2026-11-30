import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {performance} from 'node:perf_hooks';
import {MODEL,ALTERNATE_MODEL,BASE,sha,makePayload,orderFor,usageOf,summarize} from './comprehension.mjs';
import {assertFreePricing} from '../evidence-preparation/admission.mjs';
import {cleanExecutionSha} from '../evidence-preparation/source-custody.mjs';
import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';

const fixtureBytes=readFileSync(new URL('./comprehension-fixtures.json',import.meta.url));
const fixtures=parseStrictModelJson(fixtureBytes.toString('utf8'));
const checkout=fileURLToPath(new URL('../../',import.meta.url));
const [mode,id,file,model=MODEL]=process.argv.slice(2);
assert.ok([MODEL,ALTERNATE_MODEL].includes(model));
const index=fixtures.findIndex(c=>c.id===id);
assert.ok(index>=0&&file&&[5,6].includes(process.argv.length));
const fixture=fixtures[index],order=orderFor(index);
const fixtureSha=sha(fixtureBytes);
const blocked=a=>a.status!==200||a.model!==model||a.usage===null||a.error!==null;
const wireSha=arm=>sha(JSON.stringify(makePayload(fixture,arm,model)));

function verify(){
  const rows=readFileSync(file,'utf8').trim().split('\n').map(parseStrictModelJson);
  const header=rows.shift(),summary=rows.pop();
  assert.equal(header.id,id);
  assert.equal(header.fixtureSha,fixtureSha);
  assert.equal(header.model,model);
  assert.match(header.sourceSha,/^[0-9a-f]{40}$/);
  assertFreePricing(header.pricing);
  assert.ok(rows.length>=1&&rows.length<=2);
  for(const [i,a] of rows.entries()){
    assert.equal(a.arm,order[i]);
    assert.equal(a.wireSha,wireSha(a.arm));
    assert.ok(Number.isSafeInteger(a.latencyMs)&&a.latencyMs>=0);
    if(a.usage!==null)assert.deepEqual(a.usage,usageOf({prompt_tokens:a.usage.prompt,completion_tokens:a.usage.completion,total_tokens:a.usage.total,cost:a.usage.cost}));
    if(blocked(a))assert.equal(i,rows.length-1);
  }
  assert.ok(rows.length===2||blocked(rows[0]));
  const expected=summarize(fixture,rows,model);
  assert.deepEqual(summary,expected);
  return {sourceSha:header.sourceSha,fixtureSha,summary:expected};
}

async function attempt(arm){
  const payload=makePayload(fixture,arm,model);
  const a={arm,wireSha:wireSha(arm),status:null,model:null,finish:null,usage:null,raw:null,error:null,latencyMs:0};
  const started=performance.now();
  try{
    const response=await fetch(BASE+'/chat/completions',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(payload),redirect:'error',signal:AbortSignal.timeout(20000)});
    a.status=response.status;
    if(response.status!==200){
      a.error='HTTP_ERROR';
      try{
        const body=await response.text();
        if(Buffer.byteLength(body,'utf8')<=16384){
          const code=parseStrictModelJson(body)?.error?.code;
          if(typeof code==='string'&&/^[A-Za-z0-9_-]{1,48}$/.test(code))a.providerErrorCode=code;
          else if(Number.isSafeInteger(code))a.providerErrorCode=code;
        }
      }catch{}
      return a;
    }
    const body=await response.text();
    if(Buffer.byteLength(body,'utf8')>128*1024){a.error='RESPONSE_BOUND';return a;}
    const d=parseStrictModelJson(body);
    a.model=typeof d.model==='string'?d.model:null;
    a.finish=typeof d.choices?.[0]?.finish_reason==='string'?d.choices[0].finish_reason:null;
    a.raw=typeof d.choices?.[0]?.message?.content==='string'?d.choices[0].message.content:null;
    a.usage=usageOf(d.usage);
  }catch(e){a.error=e.name==='TimeoutError'?'TIMEOUT':'TRANSPORT_OR_JSON_ERROR';}
  finally{a.latencyMs=Math.round(performance.now()-started);}
  return a;
}

if(mode==='--verify'){
  console.log(JSON.stringify(verify()));
}else{
  assert.equal(mode,'--run');
  requireReceiptFilename(file);
  const sourceSha=cleanExecutionSha(checkout);
  const receipt=openResearchReceipt(file);
  const attempts=[];
  try{
    const catalog=await fetch(BASE+'/models',{redirect:'error',signal:AbortSignal.timeout(10000)});
    assert.equal(catalog.status,200);
    const pricing=(await catalog.json()).data.find(x=>x.id===model)?.pricing;
    assertFreePricing(pricing);
    receipt.append(JSON.stringify({id,sourceSha,fixtureSha,model,pricing}));
    for(const arm of order){
      assert.equal(cleanExecutionSha(checkout),sourceSha);
      const a=await attempt(arm);
      attempts.push(a);
      receipt.append(JSON.stringify(a));
      if(blocked(a))break;
    }
    const summary=summarize(fixture,attempts,model);
    receipt.append(JSON.stringify(summary));
    console.log(JSON.stringify(summary));
    if(!summary.complete)process.exitCode=2;
  }finally{receipt.close();}
}
