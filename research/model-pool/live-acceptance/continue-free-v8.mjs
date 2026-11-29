// Continue only the critique of frozen, independently verified synthetic SQL evidence.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,openSync,appendFileSync,fsyncSync,closeSync} from 'node:fs';
import {join} from 'node:path';
import {verifyRetainedRun} from './verify-free-v8.mjs';
import {captureFreeWire} from './free-wire.mjs';
import {verifyCompleteCustody} from './complete-custody.mjs';
import {sha256Fingerprint} from '../../../src/dreaming/proposal-schema.ts';
import {runLiveCritique} from '../../../src/dreaming/pilot2-critique-live.ts';
assert.equal(process.argv[2],'--free-critique-once');
const dir=process.argv[3],log=join(dir,'continue.jsonl');
const {data,replay,bound,summary}=await verifyRetainedRun(dir);
assert.equal(summary.physicalCalls,3);
const route={id:'hy4-critique',provider:'nous',model:'tencent/hy4-flash:free',modelFamily:'hy4',baseURL:'https://nous.int.exe.xyz/v1',maxOutputTokens:16384,timeoutMs:90000};
writeFileSync(log,'',{flag:'wx',mode:0o600});
const record=(kind,payload)=>{const fd=openSync(log,'a');try{appendFileSync(fd,JSON.stringify({kind,...payload})+'\n');fsyncSync(fd);}finally{closeSync(fd);}};
const original=globalThis.fetch;
const catalog=await original(route.baseURL+'/models',{signal:AbortSignal.timeout(10000)});
assert.ok(catalog.ok);
const model=(await catalog.json()).data.find(r=>r.id===route.model);
assert.ok(model?.pricing&&['prompt','completion'].every(k=>model.pricing[k]===0||model.pricing[k]==='0'));
assert.ok(Object.values(model.pricing).every(v=>v===0||v==='0'));
assert.ok(model.top_provider.max_completion_tokens>=route.maxOutputTokens);
record('continuation',{completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input)),priorCalls:3,route:route.id,model:route.model,pricing:model.pricing});
let calls=0;
globalThis.fetch=async(url,opts={})=>{
 assert.equal(calls,0,'ONE_CRITIC_CALL');
 assert.equal(String(url),route.baseURL+'/chat/completions');
 const body=JSON.parse(String(opts.body));
 assert.equal(body.model,route.model);assert.equal(body.max_tokens,route.maxOutputTokens);
 assert.equal(body.messages.at(-1).content,JSON.stringify(bound.input));
 calls++;record('attempt',{route:route.id,requestSha256:sha256Fingerprint(String(opts.body))});
 const response=await original(url,{...opts,body:JSON.stringify({...body,tags:['user=theseus-review']})});
 await captureFreeWire(response,route,record);
 const raw=await response.clone().json().catch(()=>({}));
 record('transport',{route:route.id,status:response.status,model:raw.model??null,finish:raw.choices?.[0]?.finish_reason??null,usage:raw.usage??null,cost:raw.usage?.cost??raw.cost??null});
 return response;
};
try{
 const critique={...await runLiveCritique(bound.input,route),completionFingerprint:bound.completionFingerprint,inputFingerprint:sha256Fingerprint(JSON.stringify(bound.input))};
 record('critique',{critique});
 assert.equal(calls,1);
 if(critique.outcome!=='CRITIQUED'){console.log(JSON.stringify({status:'CRITIQUE_CONTINUATION_FAILED',calls,failure:critique.failure}));process.exitCode=2;}
 else{const criticWire=readFileSync(log,'utf8').trim().split('\n').map(JSON.parse).find(x=>x.kind==='wire-response');const verified=await verifyCompleteCustody({...data,replay,critique,criticWire});record('verified',verified);console.log(JSON.stringify({status:'LIVE_FREE_CRITIQUE_CONTINUATION_VERIFIED',calls,verified,relations:critique.artifact.relations.length}));}
}finally{globalThis.fetch=original;}
