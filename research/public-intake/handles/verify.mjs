import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {makeContext,strictParse} from '../../model-pool/quality/packet-handles.mjs';
import {parseProposalSet} from '../../../src/dreaming/proposal-schema.ts';
const read=(n)=>readFileSync(new URL(n,import.meta.url));
const bytes=read('../v2/work.json'),manifest=JSON.parse(read('../v2/source-manifest.json'));
const sha=b=>createHash('sha256').update(b).digest('hex');
assert.equal(sha(bytes),manifest.packetSha256);
const work=JSON.parse(bytes);
const ctx=makeContext(work.request,{allowPublicationSafe:true});
const dir=process.argv[2];
const rows=readFileSync(join(dir,'live.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
const base=read('../v2/run-02/live.jsonl').toString().trim().split('\n').map(JSON.parse);
const one=(list,kind,route)=>{const r=list.filter(x=>x.kind===kind&&(route===undefined||route===x.route));assert.equal(r.length,1,kind+':'+route);return r[0];};
const c=one(rows,'context');
assert.deepEqual(c,{kind:'context',requestFingerprint:ctx.fingerprint,evidenceFingerprint:ctx.evidenceFingerprint,wireFingerprint:ctx.wireFingerprint,packetSha256:manifest.packetSha256,messages:ctx.messages});
assert.equal(one(rows,'end').physicalCalls,3);
assert.equal(rows.filter(x=>x.kind==='attempt').length,3);
assert.equal(rows.filter(x=>x.kind==='case').length,3);
const result=[];
for(const route of ['ernie-openrouter','solar-nous','hy4-nous']){
 const catalog=one(rows,'catalog',route),attempt=one(rows,'attempt',route),wire=one(rows,'wire-response',route),test=one(rows,'case',route);
 assert.ok(catalog.model.endsWith(':free'));
 assert.ok(Object.values(catalog.pricing).every(v=>v===0||v==='0'));
 const body={model:catalog.model,messages:ctx.messages,max_tokens:8192,response_format:{type:'json_object'},stream:false};
 const request=JSON.stringify(route.endsWith('-nous')?{...body,tags:['user=theseus-review']}:{...body,provider:{allow_fallbacks:false,max_price:{prompt:0,completion:0}}});
 assert.equal(sha(request),attempt.wireBodySha256);assert.equal(Buffer.byteLength(request),attempt.bodyBytes);
 assert.equal(sha(wire.body),wire.sha256);
 const orig=JSON.parse(one(base,'wire-response',route).body),raw=JSON.parse(wire.body);
 assert.equal(orig.model,catalog.model);
 if(route==='ernie-openrouter'){
  assert.equal(wire.status,429);assert.equal(test.failureCode,'RATE_LIMITED');assert.equal(test.status,'FAILED');assert.equal(test.result,null);
  result.push({route,baseline:orig.usage.total_tokens,compact:null,status:'RATE_LIMITED'});continue;
 }
 assert.equal(wire.status,200);assert.equal(raw.model,catalog.model);
 assert.equal(raw.usage.cost,0);assert.equal(raw.choices[0].finish_reason,'stop');
 assert.equal(raw.choices[0].message.content,test.result.text);
 assert.equal(test.result.usage.totalTokens,raw.usage.total_tokens);
 const compact=strictParse(test.result.text);
 if(route==='solar-nous'){
  assert.equal(test.status,'FAILED');assert.throws(()=>ctx.resolve(test.result.text,'stop',ctx.fingerprint));
  assert.equal(compact.proposals.filter(p=>p.source_refs===undefined).length,2);
 }else{
  assert.equal(test.status,'VALIDATED');
  assert.deepEqual(ctx.resolve(test.result.text,'stop',ctx.fingerprint),test.proposals);
  assert.deepEqual(parseProposalSet(JSON.stringify(test.proposals),work.request.packet),test.proposals);
  assert.equal(test.proposals.proposals.length,4);
 }
 result.push({route,status:test.status,baselineInput:orig.usage.prompt_tokens,compactInput:raw.usage.prompt_tokens,baselineOutput:orig.usage.completion_tokens,compactOutput:raw.usage.completion_tokens,baselineTotal:orig.usage.total_tokens,compactTotal:raw.usage.total_tokens,reportedCost:0,...(test.status==='VALIDATED'?{compactBytes:Buffer.byteLength(JSON.stringify(compact)),canonicalBytes:Buffer.byteLength(JSON.stringify(test.proposals)),refs:test.proposals.proposals.reduce((n,p)=>n+p.source_refs.length,0)}:{})});
}
console.log(JSON.stringify({status:'COMPARISON_VERIFIED',physicalCalls:3,ledgerWrites:0,results:result}));
