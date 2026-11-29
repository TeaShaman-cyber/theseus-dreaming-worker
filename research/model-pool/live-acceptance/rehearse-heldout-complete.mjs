// Explicit offline rehearsal using a disposable local PostgreSQL and synthetic HTTP responses.
// Does not establish live model acceptance; never falls back to real fetch.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runHeldoutComplete} from './run-heldout-complete.mjs';
const db=JSON.parse(readFileSync(new URL('heldout-live-v5-readback.json',import.meta.url)));
const replies=new Map(db.journal.filter(j=>j.entry.event.kind==='VALIDATED').map(j=>[j.entry.event.receipt.model,j.entry.event.proposalSet]));
// The old synthetic response shape is reused, never attributed to a live ERNIE call.
replies.set('baidu/ernie-5.5-flash-preview:free',replies.get('stepfun/step-3.7-flash:free'));
replies.delete('stepfun/step-3.7-flash:free');
const critic='particle-ai/particle-1:free';
const models=[...replies.keys(),critic];
const requests=[];
const response=(model,text)=>Response.json({model,provider:'synthetic-rehearsal',choices:[{finish_reason:'stop',message:{content:text}}],usage:{prompt_tokens:10,completion_tokens:10,total_tokens:20,cost:0}});
const fetchImpl=async(url,options={})=>{
 if(String(url).endsWith('/models'))return Response.json({data:models.map(id=>({id,pricing:{prompt:'0',completion:'0'}}))});
 assert.ok(String(url).endsWith('/chat/completions'));
 const b=JSON.parse(options.body);requests.push(b.model);
 if(replies.has(b.model))return response(b.model,JSON.stringify(replies.get(b.model)));
 assert.equal(b.model,critic);
 const input=JSON.parse(b.messages.at(-1).content),p=input.perspectives[0],q=p.proposals[0];
 return response(b.model,JSON.stringify({schema:'theseus.dreaming-worker.critique.v1',authority:'DERIVED_ONLY',relations:[{relation:'UNRESOLVED',summary:'Synthetic rehearsal only.',proposal_refs:[{perspective_id:p.perspectiveId,proposal_fingerprint:q.proposalFingerprint}],evidence_refs:[q.proposal.source_refs[0]],requested_evidence:['Matched controls']}]}));
};
const result=await runHeldoutComplete({connectionString:process.env.LEDGER_DATABASE_URL,logFile:process.argv[2],fetchImpl});
assert.equal(result.status,'OFFLINE_COMPOSITION_VERIFIED');
assert.equal(result.physicalCalls,3);
assert.equal(result.mode,'INJECTED_TRANSPORT');
assert.equal(requests.length,3);assert.equal(requests.at(-1),critic);
assert.equal(new Set(requests).size,3);
await assert.rejects(runHeldoutComplete({connectionString:process.env.LEDGER_DATABASE_URL,logFile:process.argv[2]+'.repeat',fetchImpl:async()=>{throw Error('UNEXPECTED_NETWORK');}}),/FRESH_CHAIN_REQUIRED/);
console.log(JSON.stringify({...result,status:'SYNTHETIC_REHEARSAL_PASS',realModelCalls:0,syntheticHttpCalls:requests.length}));
