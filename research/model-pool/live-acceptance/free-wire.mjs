import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
// Synthetic experiment boundary only. Preserve response before acceptance.
export async function captureFreeWire(response,route,record){
 const body=await response.clone().text();
 assert.ok(Buffer.byteLength(body)<=1048576,'FREE_WIRE_LIMIT');
 record('wire-response',{route:route.id,status:response.status,body,sha256:createHash('sha256').update(body).digest('hex')});
 if(!response.ok)return response;
 const raw=JSON.parse(body);
 assert.equal(raw.model,route.model,'FREE_MODEL_IDENTITY');
 const cost=raw.usage?.cost??raw.cost;
 assert.ok((typeof cost==='number'||typeof cost==='string')&&String(cost).trim()!==''&&Number(cost)===0,'ZERO_COST_NOT_CONFIRMED');
 return response;
}
