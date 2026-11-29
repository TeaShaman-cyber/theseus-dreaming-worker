// Comparative research only: one attempt per route, no ledger mutation.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,openSync,appendFileSync,fsyncSync,closeSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {executeOpenAIChatTransport} from '../../../src/dreaming/openai-provider-adapter.ts';
import {makeContext} from '../../model-pool/quality/packet-handles.mjs';
import {captureFreeWire} from '../../model-pool/live-acceptance/free-wire.mjs';
assert.equal(process.argv[2],'--compare-free-once');
const bytes=readFileSync(new URL('../v2/work.json',import.meta.url));
const manifest=JSON.parse(readFileSync(new URL('../v2/source-manifest.json',import.meta.url)));
const sha=b=>createHash('sha256').update(b).digest('hex');
assert.equal(sha(bytes),manifest.packetSha256);
const work=JSON.parse(bytes);assert.equal(work.request.scope,'PUBLICATION_SAFE');
assert.equal(work.request.packet.evidence.length,4);
for(const e of work.request.packet.evidence)assert.ok(e.sourceRef.startsWith('https://github.com/TeaShaman-cyber/theseus-session-search-lab/'));
const ctx=makeContext(work.request,{allowPublicationSafe:true});
const configs=[
 {id:'ernie-openrouter',provider:'openrouter',model:'baidu/ernie-5.5-flash-preview:free',baseURL:'https://openrouter.int.exe.xyz/api/v1'},
 {id:'solar-nous',provider:'nous',model:'upstage/solar-mini4:free',baseURL:'https://nous.int.exe.xyz/v1'},
 {id:'hy4-nous',provider:'nous',model:'tencent/hy4-flash:free',baseURL:'https://nous.int.exe.xyz/v1'}
];
const log=process.argv[3];writeFileSync(log,'',{flag:'wx',mode:0o600});
const record=(kind,payload)=>{const fd=openSync(log,'a');try{appendFileSync(fd,JSON.stringify({kind,...payload})+'\n');fsyncSync(fd);}finally{closeSync(fd);}};
record('context',{requestFingerprint:ctx.fingerprint,evidenceFingerprint:ctx.evidenceFingerprint,wireFingerprint:ctx.wireFingerprint,packetSha256:manifest.packetSha256,messages:ctx.messages});
const ready=new Set();
for(const c of configs){
 try{
  const response=await fetch(c.baseURL+'/models',{signal:AbortSignal.timeout(10000)});assert.ok(response.ok);
  const m=(await response.json()).data.find(r=>r.id===c.model);
  assert.ok(c.model.endsWith(':free')&&m?.pricing&&['prompt','completion'].every(k=>m.pricing[k]===0||m.pricing[k]==='0'));
  assert.ok(Object.values(m.pricing).every(v=>v===0||v==='0'));
  record('catalog',{route:c.id,model:c.model,pricing:m.pricing});ready.add(c.id);
 }catch(e){record('catalog-failure',{route:c.id,error:String(e.message).slice(0,200)});}
}
const native=globalThis.fetch,calls=new Set();
globalThis.fetch=async(url,opts={})=>{
 const b=JSON.parse(String(opts.body)),c=configs.find(r=>r.model===b.model);
 assert.ok(c&&ready.has(c.id)&&!calls.has(c.id)&&String(url)===c.baseURL+'/chat/completions');
 assert.equal(b.max_tokens,8192);assert.deepEqual(b.messages,ctx.messages);
 const body=c.provider==='nous'?{...b,tags:['user=theseus-review']}:{...b,provider:{allow_fallbacks:false,max_price:{prompt:0,completion:0}}};
 const wire=JSON.stringify(body);
 calls.add(c.id);record('attempt',{route:c.id,wireBodySha256:sha(wire),bodyBytes:Buffer.byteLength(wire)});
 const res=await native(url,{...opts,body:wire});
 await captureFreeWire(res,c,record);
 return res;
};
async function run(c){
 if(!ready.has(c.id))return;
 let result;
 const start=Date.now();
 try{
  result=await executeOpenAIChatTransport({baseURL:c.baseURL,configuredProvider:c.provider,configuredModel:c.model,timeoutMs:90000,maxOutputTokens:8192,responseFormat:'json_object',messages:ctx.messages});
  const proposals=ctx.resolve(result.text,result.finishReason,ctx.fingerprint);
  record('case',{route:c.id,status:'VALIDATED',latencyMs:Date.now()-start,result,proposals,compactBytes:Buffer.byteLength(result.text),expandedBytes:Buffer.byteLength(JSON.stringify(proposals))});
 }catch(e){record('case',{route:c.id,status:'FAILED',latencyMs:Date.now()-start,result:result??null,error:String(e.message).slice(0,1000),failureCode:e.code??null,providerState:e.providerState??null});}
}
try{await Promise.all([run(configs[0]),(async()=>{await run(configs[1]);await run(configs[2]);})()]);}
finally{globalThis.fetch=native;}
record('end',{physicalCalls:calls.size});
