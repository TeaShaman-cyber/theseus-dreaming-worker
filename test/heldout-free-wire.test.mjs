import assert from 'node:assert/strict';
import test from 'node:test';
import {captureFreeWire} from '../research/model-pool/live-acceptance/free-wire.mjs';
const route={id:'ernie-openrouter',model:'baidu/ernie-5.5-flash-preview:free'};
test('retain wire before any identity or cost rejection',async()=>{
 for(const value of [{model:route.model,usage:{cost:0}},{model:'other',usage:{cost:0}},{model:route.model,usage:{cost:1}},{model:route.model}]){
  const rows=[],body=JSON.stringify(value),response=new Response(body);
  const run=captureFreeWire(response,route,(kind,data)=>rows.push({kind,...data}));
  if(value.model===route.model&&value.usage?.cost===0)assert.equal(await run,response);
  else await assert.rejects(run);
  assert.equal(rows[0].kind,'wire-response');assert.equal(rows[0].body,body);
 }
});
test('retain provider refusal and let the real adapter classify HTTP status',async()=>{
 const rows=[],response=Response.json({error:{message:'rate limit'}},{status:429});
 assert.equal(await captureFreeWire(response,route,(kind,data)=>rows.push({kind,...data})),response);
 assert.equal(rows[0].status,429);
});
