// Experiment-local catalog-bound model alias adapter; retain wire before any acceptance check.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
export async function captureBothubResponse(response,route,record){
 const body=await response.clone().text();
 assert.ok(Buffer.byteLength(body)<=1048576,'PAID_WIRE_LIMIT');
 record('wire-response',{route:route.id,status:response.status,body,sha256:createHash('sha256').update(body).digest('hex')});
 let raw;
 try{raw=JSON.parse(body);}catch{return {response,raw:null};}
 if(!response.ok)return {response,raw};
 assert.ok(typeof route.owner==='string'&&route.owner.length>0,'PAID_CATALOG_OWNER');
 const googleAlias=route.owner==='google-gemini'&&route.model==='gemini-3.1-flash-lite'&&raw.model==='google/gemini-3.1-flash-lite';
 assert.ok(raw.model===route.model||raw.model===route.owner+'/'+route.model||googleAlias,'PAID_MODEL_IDENTITY');
 record('model-binding',{route:route.id,requestedModel:route.model,catalogOwner:route.owner,observedModel:raw.model});
 const normalized=new Response(JSON.stringify({...raw,model:route.model}),{status:response.status,headers:{'content-type':'application/json'}});
 return {response:normalized,raw};
}
