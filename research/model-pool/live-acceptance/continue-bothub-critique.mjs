// Read-only continuation of a retained completed synthetic run, never repeat analysis.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,openSync,appendFileSync,fsyncSync,closeSync} from 'node:fs';
import {join} from 'node:path';
import {verifyRetainedRun} from './verify-bothub-r2.mjs';
import {captureBothubResponse} from './bothub-wire.mjs';
import {verifyCompleteCustody} from './complete-custody.mjs';
import {sha256Fingerprint} from '../../../src/dreaming/proposal-schema.ts';
import {runLiveCritique} from '../../../src/dreaming/pilot2-critique-live.ts';
assert.equal(process.argv[2],'--paid-critique-once');
const dir=process.argv[3],log=join(dir,'continue.jsonl');
const {data,replay,bound,summary}=await verifyRetainedRun(dir);
assert.equal(summary.physicalCalls,3);
const route={id:'gemini-bothub',provider:'bothub',model:'gemini-3.1-flash-lite',modelFamily:'gemini',baseURL:'https://bothub-api.int.exe.xyz/v1',maxOutputTokens:8192,timeoutMs:90000};
writeFileSync(log,'',{flag:'wx',mode:0o600});
const record=(kind,payload)=>{const fd=openSync(log,'a');try{appendFileSync(fd,JSON.stringify({kind,...payload})+'\n');fsyncSync(fd);}finally{closeSync(fd);}};
const original=globalThis.fetch;
const catalog=await original(route.baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const model=(await catalog.json()).data.find(r=>r.id===route.model);
assert.equal(model?.owned_by,'google-gemini');
const tariffResponse=await original('https://bothub.chat/api/v2/pricing/models?platform=API_COMPLETIONS&modelId='+route.model,{signal:AbortSignal.timeout(10000)});
assert.ok(tariffResponse.ok);
const tariff=await tariffResponse.json();
assert.equal(tariff.platform,'API_COMPLETIONS');assert.equal(tariff.models.length,1);
const row=tariff.models[0];assert.equal(row.id,route.model);
const all=[row.prices,...(row.schedule??[]).map(s=>s.prices)].flat();
assert.ok(all.length&&all.every(p=>p.unit==='per_1m_tokens'&&Number.isFinite(p.rub)&&p.rub>=0));
const inputRate=Math.max(...all.filter(p=>['input','cache_read','cache_write'].includes(p.key)).map(p=>p.rub));
const outputRate=Math.max(...all.filter(p=>p.key==='output').map(p=>p.rub));
assert.ok(Number.isFinite(inputRate)&&Number.isFinite(outputRate)&&inputRate>0&&outputRate>0);
const previousRows=readFileSync(join(dir,'live.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
const priorReserve=previousRows.filter(x=>x.kind==='attempt').reduce((a,x)=>a+x.reserveRub,0);
record('continuation',{completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input)),priorCalls:3,priorReserveRub:priorReserve,catalogOwner:model.owned_by,tariff:row});
let calls=0;
globalThis.fetch=async(url,opts={})=>{
 assert.equal(calls,0,'ONE_CRITIC_CALL');
 assert.equal(String(url),route.baseURL+'/chat/completions');
 const body=JSON.parse(String(opts.body));
 assert.equal(body.model,route.model);assert.equal(body.max_tokens,route.maxOutputTokens);
 assert.equal(body.messages.at(-1).content,JSON.stringify(bound.input));
 const maxInput=Buffer.byteLength(String(opts.body),'utf8')+2048;
 assert.ok(maxInput<=65536);
 const reserve=(maxInput*inputRate+route.maxOutputTokens*outputRate)/1e6;
 assert.ok(priorReserve+reserve<=15,'PAID_ESTIMATE_BOUND');
 calls++;record('attempt',{route:route.id,reserveRub:reserve,requestSha256:sha256Fingerprint(String(opts.body))});
 const response=await original(url,opts);
 const captured=await captureBothubResponse(response,{...route,owner:model.owned_by},record);
 const raw=captured.raw,u=raw?.usage;
 if(response.ok){
  assert.ok(Number.isSafeInteger(u?.prompt_tokens)&&u.prompt_tokens>=0&&u.prompt_tokens<=maxInput);
  assert.ok(Number.isSafeInteger(u?.completion_tokens)&&u.completion_tokens>=0&&u.completion_tokens<=route.maxOutputTokens);
  record('cost-estimate',{route:route.id,estimateRub:(u.prompt_tokens*inputRate+u.completion_tokens*outputRate)/1e6,reportedCost:u.cost??raw.cost??null});
 }
 return captured.response;
};
try{
 const critique={...await runLiveCritique(bound.input,route),completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input))};
 record('critique',{critique});
 assert.equal(calls,1);
 const verified=await verifyCompleteCustody({...data,replay,critique});
 record('verified',verified);
 console.log(JSON.stringify({status:'LIVE_CRITIQUE_CONTINUATION_VERIFIED',calls,verified,relations:critique.artifact.relations.length}));
}finally{globalThis.fetch=original;}
