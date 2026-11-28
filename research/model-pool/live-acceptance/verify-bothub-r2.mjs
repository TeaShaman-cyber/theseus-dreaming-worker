import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {prepareCompletedCritique,verifyCompleteCustody} from './complete-custody.mjs';
import {parseCritiqueArtifact} from '../../../src/dreaming/pilot2-critique.ts';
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
 const wire=route=>{const r=one('wire-response',route);assert.equal(sha(r.body),r.sha256);assert.equal(r.status,200);return JSON.parse(r.body);};
 for(const r of data.raw){
  const w=wire(r.routeId),b=one('model-binding',r.routeId),catalog=one('catalog',r.routeId);
  assert.equal(b.catalogOwner,catalog.catalogOwner);assert.equal(b.requestedModel,catalog.model);assert.equal(b.observedModel,w.model);
  assert.ok(w.model===b.requestedModel||w.model===b.catalogOwner+'/'+b.requestedModel);
  assert.equal(r.model,b.requestedModel);assert.equal(w.choices[0].message.content,r.text);assert.equal(w.choices[0].finish_reason,r.finishReason);
 }
 const critic=wire('gemini-bothub'),catalog=one('catalog','gemini-bothub');
 assert.equal(catalog.catalogOwner,'google-gemini');assert.equal(critic.model,'google/gemini-3.1-flash-lite');
 assert.equal(critic.choices[0].finish_reason,'stop');
 const recovered=parseCritiqueArtifact(critic.choices[0].message.content,bound.input);
 return {data,replay,bound,recovered,critic,summary:{status:'RETAINED_RUN_VERIFIED',analysisValidated:2,records:records.length,critiqueRelations:recovered.relations.length,liveCritiqueStatus:one('critique').critique.outcome,originalRawCritiqueParsed:true,physicalCalls:rows.filter(x=>x.kind==='attempt').length}};
}
if(process.argv[1]?.endsWith('/verify-bothub-r2.mjs')){
 const out=await verifyRetainedRun(process.argv[2]);console.log(JSON.stringify(out.summary));
}
