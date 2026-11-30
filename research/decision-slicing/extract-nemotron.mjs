import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
// One response per novel synthetic case, no retry or fallback, exact free admission.
// Candidate atoms are supplied; not unconstrained NL theorem/claim extraction.
import assert from 'node:assert/strict';
import { executeOpenAIChatTransport } from '../../src/dreaming/openai-provider-adapter.ts';
import { parseStrictModelJson } from '../../src/dreaming/strict-model-json.ts';
import {bytes,goldBytes,sha,cases,system,evaluate,runOfflineExtraction} from './extraction-contract.mjs';
if(runOfflineExtraction(process.argv.slice(2)))process.exit(0);
const [output,route]=process.argv.slice(2);
assert.ok(output&&['bothub-ultra','nim-lightning','nim-ultra','nim-ultra-none'].includes(route));
const bothub=route==='bothub-ultra';
const ultra=route==='nim-ultra'||route==='nim-ultra-none';
const effort=route==='nim-ultra-none'?'none':'medium';
const baseURL=bothub?'https://bothub-api.int.exe.xyz/v1':'https://nvidi-nim.int.exe.xyz/v1';
const model=bothub?'nemotron-3-ultra-550b-a55b:free':ultra?'nvidia/nemotron-3-ultra-550b-a55b':'nvidia/nemotron-3.5-lightning-30b-a3b';
const cap=3072, timeoutMs=60000;
requireReceiptFilename(output);
const catalog=await fetch(baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const item=(await catalog.json()).data.find(x=>x.id===model);
assert.equal(item?.id,model);
let priceEvidence=null;
if(bothub){
  const url='https://bothub.chat/api/v2/pricing/models?platform=API_COMPLETIONS&modelId='+encodeURIComponent(model);
  const price=await fetch(url,{signal:AbortSignal.timeout(10000)});
  assert.ok(price.ok);
  const body=await price.json();
  assert.equal(body.platform,'API_COMPLETIONS');
  assert.equal(body.models.length,1);
  const row=body.models[0];
  assert.equal(row.id,model);
  assert.ok(model.endsWith(':free')&&Array.isArray(row.prices)&&row.prices.length===0&&!row.schedule);
  priceEvidence={id:row.id,prices:row.prices,schedule:row.schedule,allowedPlanType:row.allowedPlanType,providerType:body.providerType};
}else if(item.pricing){
  assert.ok(Object.keys(item.pricing).length&&Object.values(item.pricing).every(v=>v===0||v==='0'));
}
const receipt=openResearchReceipt(output);
try{
const record=(kind,x)=>{const line=JSON.stringify({kind,...x});receipt.append(line);console.log(line);};
record('catalog',{route,model,pricing:item.pricing??null,priceEvidence,entitlement:bothub?'EXPLICIT_FREE_VARIANT_HISTORICAL_AND_PUBLIC_PRICE_EVIDENCE':'NVIDIA_DEVELOPER_RESEARCH',fixtureSha:sha(bytes),goldSha:sha(goldBytes)});
let attempts=0,transport=null,active=null;
const original=globalThis.fetch;
globalThis.fetch=async(url,opts)=>{
  assert.equal(String(url),baseURL+'/chat/completions');
  const body=JSON.parse(opts.body);
  assert.equal(body.model,model);assert.equal(body.max_tokens,cap);
  assert.ok(attempts<2);
  const wire=JSON.stringify(bothub?body:ultra?{...body,reasoning_effort:effort}:{...body,reasoning_budget:768});
  attempts++;
  record('attempt',{id:active,wireSha:sha(wire),maxOutputTokens:cap,timeoutMs,reasoningBudget:bothub||ultra?null:768,reasoningEffort:ultra?effort:null});
  const res=await original(url,{...opts,body:wire});
  const raw=await res.clone().json().catch(()=>({}));
  transport={status:res.status,model:raw.model??null,provider:raw.provider??null,cost:raw.usage?.cost??raw.cost??null,finish:raw.choices?.[0]?.finish_reason??null,retryAfter:res.headers.get('retry-after'),quotaHeaders:Object.fromEntries([...res.headers].filter(([k])=>/^(?:x-)?rate-?limit(?:-|$)|^retry-after$|^x-request-id$|^x-nv-request-id$/.test(k))),usageKeys:Object.keys(raw.usage??{}).sort(compareCodeUnits)};
  return res;
};
let stopped=false;
for(const c of cases){
  if(stopped){record('case',{id:c.id,status:'NOT_ATTEMPTED'});continue;}
  active=c.id;transport=null;let result;const start=Date.now();
  try{
    result=await executeOpenAIChatTransport({baseURL,configuredProvider:bothub?'bothub':'nvidia',configuredModel:model,timeoutMs,maxOutputTokens:cap,responseFormat:'json_object',
      messages:[{role:'system',content:system},{role:'user',content:JSON.stringify(c)}]});
    assert.equal(transport?.model,model);
    assert.ok(transport.cost===null||transport.cost===0||transport.cost==='0','unexpected nonzero cost');
    assert.equal(result.finishReason,'stop');
    if(!bothub&&!ultra&&result.usage?.reasoningTokens!=null)assert.ok(result.usage.reasoningTokens<=832,'reasoning budget exceeded');
    const evaluation=evaluate(parseStrictModelJson(result.text),c);
    record('case',{id:c.id,status:'VALIDATED',evaluation,rawFinal:result.text,usage:result.usage,transport,latencyMs:Date.now()-start});
    if(bothub&&transport.cost===null)stopped=true;
  }catch(e){
    record('case',{id:c.id,status:'FAILED',error:String(e.message).slice(0,500),code:e.code??null,providerState:e.providerState??null,
      transport,rawFinal:result?.text??null,usage:result?.usage??e.usage??null,latencyMs:Date.now()-start});
    if(transport?.status!==200||transport?.model!==model||e.providerState==='UNKNOWN'||!(transport?.cost===0||transport?.cost==='0'||(!bothub&&transport?.cost===null)))stopped=true;
  }
}
record('end',{attempts,stopped});
}finally{receipt.close();}
