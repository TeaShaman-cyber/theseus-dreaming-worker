import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {sha256Fingerprint} from '../../../src/dreaming/proposal-schema.ts';
import {createHash} from 'node:crypto';
import {prepareCompletedCritique,verifyCompleteCustody} from './complete-custody.mjs';
const sha=x=>createHash('sha256').update(x).digest('hex');
export async function verifyRetainedRun(dir){
 const rows=readFileSync(join(dir,'live.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
 const one=(kind,route)=>{const matches=rows.filter(r=>r.kind===kind&&(route===undefined||r.route===route));assert.equal(matches.length,1,kind);return matches[0];};
 const sql=table=>JSON.parse(readFileSync(join(dir,'sql-'+table+'.json'),'utf8'));
 const data=one('readback'),replay=one('replay'),bound=await prepareCompletedCritique(data);
 const {completion:c,sourceReceipt:s}=data;
 const ck=c.checkpoint;
 const [stored]=sql('work_completions');
 assert.equal(sql('work_completions').length,1);
 assert.deepEqual([stored.work_fingerprint,stored.request_fingerprint,stored.result_fingerprint,stored.projection_fingerprint,stored.observed],[ck.workFingerprint,ck.requestFingerprint,ck.resultFingerprint,c.projectionFingerprint,c.observed]);
 const journal=sql('work_pool_journal').sort((a,b)=>a.ordinal-b.ordinal);
 assert.deepEqual(journal.map(x=>x.entry),data.entries);
 assert.ok(journal.every((x,i)=>x.ordinal===i&&x.owner_token===stored.owner_token&&x.work_fingerprint===ck.workFingerprint));
 assert.deepEqual(sql('work_reservations'),[{owner_token:stored.owner_token,work_fingerprint:ck.workFingerprint}]);
 const membership=sql('work_membership').sort((a,b)=>a.ordinal-b.ordinal);
 const records=sql('proposal_records');
 assert.equal(records.length,c.records.length);
 assert.deepEqual(membership,c.records.map((r,i)=>({ordinal:i,record_id:r.recordId,work_fingerprint:ck.workFingerprint})));
 for(const r of c.records){
  const row=records.find(x=>x.record_id===r.recordId),o=r.origin;
  assert.ok(row);
  for(const [k,v] of Object.entries({authority:r.authority,schema_name:r.schema,proposal:r.proposal,proposal_fingerprint:r.proposalFingerprint,proposal_type:r.proposal.type,packet_id:o.packetId,evidence_fingerprint:o.evidenceFingerprint,request_fingerprint:o.requestFingerprint,perspective_id:o.perspectiveId,route_id:o.route.id,route_model:o.route.model,route_model_family:o.route.modelFamily,route_provider:o.route.provider}))assert.deepEqual(row[k],v,k);
 }
 const checkpoints=sql('source_checkpoints');
 assert.equal(checkpoints.length,2);
 const tip=checkpoints.find(x=>x.checkpoint_fingerprint===s.receiptFingerprint);
 assert.deepEqual(tip.receipt,s);
 assert.equal(tip.previous_checkpoint,s.previousCheckpoint);
 const root=checkpoints.find(x=>x.checkpoint_fingerprint===s.previousCheckpoint);
 assert.equal(root.previous_checkpoint,null);
 assert.equal(root.chain_id,tip.chain_id);
 const plans=sql('source_plans');assert.equal(plans.length,1);
 assert.equal(plans[0].chain_id,tip.chain_id);assert.equal(plans[0].plan_fingerprint,s.currentPlanFingerprint);assert.equal(plans[0].previous_checkpoint,s.previousCheckpoint);
 assert.deepEqual(sql('source_work_origins'),s.origins.map(o=>({chain_id:tip.chain_id,plan_fingerprint:o.planFingerprint,work_fingerprint:o.workFingerprint,previous_checkpoint:o.previousCheckpoint})));
 assert.equal(sql('supersession_events').length,0);
 assert.equal(replay.status,'ALREADY_ACKNOWLEDGED');assert.equal(replay.physicalCalls,0);assert.equal(replay.attemptedPasses,0);assert.equal(replay.receiptFingerprint,s.receiptFingerprint);assert.equal(replay.tipFingerprint,s.receiptFingerprint);

 const wire=route=>{const r=one('wire-response',route);assert.equal(sha(r.body),r.sha256);assert.equal(r.status,200);const w=JSON.parse(r.body);const cost=w.usage?.cost??w.cost;assert.ok((typeof cost==='number'||typeof cost==='string')&&String(cost).trim()!==''&&Number(cost)===0);return w;};
 for(const r of data.raw){
  const w=wire(r.routeId),catalog=one('catalog',r.routeId);
  assert.equal(w.model,catalog.model);assert.equal(r.model,w.model);
  assert.equal(w.choices[0].message.content,r.text);assert.equal(w.choices[0].finish_reason,r.finishReason);
 }
 const first=one('critique').critique;
 const w=wire('particle-critique');
 assert.equal(w.model,'particle-ai/particle-1:free');
 assert.equal(w.choices[0].finish_reason,'length');
 assert.equal(first.outcome,'FAILED');
 assert.equal(first.rawModelOutput,w.choices[0].message.content);
 const summary={status:'FREE_ANALYSIS_VERIFIED',analysisValidated:2,records:records.length,initialCritique:first.outcome,physicalCalls:rows.filter(x=>x.kind==='attempt').length};
 if(rows.some(r=>r.kind==='verified'))throw Error('Unexpected initial full success');
 return {data,replay,bound,summary};
}
export async function verifyContinuation(dir){
 const {data,replay,bound,summary}=await verifyRetainedRun(dir);
 const rows=readFileSync(join(dir,'continue.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
 const one=kind=>{const matches=rows.filter(x=>x.kind===kind);assert.equal(matches.length,1,kind);return matches[0];};
 const start=one('continuation'),attempt=one('attempt'),wire=one('wire-response'),transport=one('transport'),critique=one('critique').critique;
 assert.equal(start.completionFingerprint,bound.completionFingerprint);
 assert.equal(start.inputFingerprint,sha256Fingerprint(JSON.stringify(bound.input)));
 assert.equal(start.priorCalls,summary.physicalCalls);
 assert.equal(start.model,'tencent/hy4-flash:free');assert.equal(start.route,'hy4-critique');
 assert.ok(['prompt','completion'].every(k=>Number(start.pricing[k])===0));
 assert.ok(Object.values(start.pricing).every(v=>Number(v)===0));
 assert.equal(attempt.route,start.route);assert.equal(wire.route,start.route);assert.equal(transport.route,start.route);
 assert.equal(transport.status,200);assert.equal(transport.model,start.model);assert.equal(transport.finish,'stop');assert.equal(transport.cost,0);
 const checked=await verifyCompleteCustody({...data,replay,critique,criticWire:wire});
 return {summary,checked,relations:critique.artifact.relations.length,physicalCalls:4,reportedCost:0};
}
if(process.argv[1]?.endsWith('/verify-free-v8.mjs')){
 const out=process.argv[3]==='--with-continuation'?await verifyContinuation(process.argv[2]):(await verifyRetainedRun(process.argv[2])).summary;
 console.log(JSON.stringify(out));
}
