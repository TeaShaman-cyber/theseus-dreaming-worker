import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
// One response per novel synthetic case, no retry or fallback, exact free admission.
// Candidate atoms are supplied; not unconstrained NL theorem/claim extraction.
import assert from 'node:assert/strict';
import { executeOpenAIChatTransport } from '../../src/dreaming/openai-provider-adapter.ts';
import { parseStrictModelJson } from '../../src/dreaming/strict-model-json.ts';
import {bytes,goldBytes,sha,cases,system,evaluate,runOfflineExtraction} from './extraction-contract.mjs';
if(runOfflineExtraction(process.argv.slice(2)))process.exit(0);
const output=process.argv[2];
assert.ok(output);
const baseURL='https://nous.int.exe.xyz/v1', model='upstage/solar-mini4:free';
requireReceiptFilename(output);
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const item=(await catalog.json()).data.find(x=>x.id===model);
assert.ok(item?.id.endsWith(':free')&&item.pricing&&Object.keys(item.pricing).length&&Object.values(item.pricing).every(v=>v===0||v==='0'));
const receipt=openResearchReceipt(output);
try{
const record=(kind,x)=>{const line=JSON.stringify({kind,...x});receipt.append(line);console.log(line);};
record('catalog',{model,pricing:item.pricing,fixtureSha:sha(bytes),goldSha:sha(goldBytes)});
let attempts=0,transport=null,active=null;
const original=globalThis.fetch;
globalThis.fetch=async(url,opts)=>{
  assert.equal(String(url),baseURL+'/chat/completions');
  const body=JSON.parse(opts.body);
  assert.equal(body.model,model);assert.equal(body.max_tokens,1024);
  assert.ok(attempts<2);
  const wire=JSON.stringify({...body,tags:['user=theseus-review']});
  attempts++;
  record('attempt',{id:active,wireSha:sha(wire),maxOutputTokens:1024,timeoutMs:40000});
  const res=await original(url,{...opts,body:wire});
  const raw=await res.clone().json().catch(()=>({}));
  transport={status:res.status,model:raw.model??null,provider:raw.provider??null,cost:raw.usage?.cost??raw.cost??null,finish:raw.choices?.[0]?.finish_reason??null};
  return res;
};
let stopped=false;
for(const c of cases){
  if(stopped){record('case',{id:c.id,status:'NOT_ATTEMPTED'});continue;}
  active=c.id;transport=null;let result;const start=Date.now();
  try{
    result=await executeOpenAIChatTransport({baseURL,configuredProvider:'nous',configuredModel:model,timeoutMs:40000,maxOutputTokens:1024,responseFormat:'json_object',
      messages:[{role:'system',content:system},{role:'user',content:JSON.stringify(c)}]});
    assert.equal(transport?.model,model);
    assert.ok(transport.cost===0||transport.cost==='0','cost not established zero');
    assert.equal(result.finishReason,'stop');
    const evaluation=evaluate(parseStrictModelJson(result.text),c);
    record('case',{id:c.id,status:'VALIDATED',evaluation,rawFinal:result.text,usage:result.usage,transport,latencyMs:Date.now()-start});
  }catch(e){
    record('case',{id:c.id,status:'FAILED',error:String(e.message).slice(0,500),code:e.code??null,providerState:e.providerState??null,
      transport,rawFinal:result?.text??null,usage:result?.usage??e.usage??null,latencyMs:Date.now()-start});
    if(transport?.status!==200||transport?.model!==model||e.providerState==='UNKNOWN'||!(transport?.cost===0||transport?.cost==='0'))stopped=true;
  }
}
record('end',{attempts,stopped});
}finally{receipt.close();}
