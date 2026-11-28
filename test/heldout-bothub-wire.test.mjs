import assert from 'node:assert/strict';
import test from 'node:test';
import {captureBothubResponse} from '../research/model-pool/live-acceptance/bothub-wire.mjs';
const route={id:'deepseek-bothub',model:'deepseek-v4.1-flash',owner:'deepseek'};
const payload={model:'deepseek/deepseek-v4.1-flash',provider:'Bothub',choices:[{finish_reason:'stop',message:{content:'{"example":1}'}}],usage:{prompt_tokens:3,completion_tokens:5,cost:0.001}};
test('retains exact response before normalizing only catalog-bound alias',async()=>{
 const body=JSON.stringify(payload,null,2),rows=[];
 const out=await captureBothubResponse(new Response(body),route,(kind,value)=>rows.push({kind,...value}));
 assert.equal(rows[0].kind,'wire-response');
 assert.equal(rows[0].body,body);
 assert.equal(rows[1].observedModel,payload.model);
 assert.deepEqual(await out.response.json(),{...payload,model:route.model});
});
test('unexpected alias is retained but cannot enter parser as requested model',async()=>{
 for(const model of ['other/deepseek-v4.1-flash','deepseek/deepseek-v4.1-pro',undefined]){
  const rows=[],body=JSON.stringify({...payload,model});
  await assert.rejects(captureBothubResponse(new Response(body),route,(kind,value)=>rows.push({kind,...value})),/PAID_MODEL_IDENTITY/);
  assert.equal(rows[0].body,body);
 }
});

test('observed Gemini namespace exception is exact, not a wildcard',async()=>{
 const gemini={id:'gemini-bothub',model:'gemini-3.1-flash-lite',owner:'google-gemini'};
 const body=JSON.stringify({...payload,model:'google/gemini-3.1-flash-lite'});
 const out=await captureBothubResponse(new Response(body),gemini,()=>{});
 assert.equal((await out.response.json()).model,gemini.model);
 await assert.rejects(captureBothubResponse(new Response(JSON.stringify({...payload,model:'google/gemini-3.1-pro'})),gemini,()=>{}),/PAID_MODEL_IDENTITY/);
 await assert.rejects(captureBothubResponse(new Response(body),{...gemini,owner:'other'},()=>{}),/PAID_MODEL_IDENTITY/);
});
