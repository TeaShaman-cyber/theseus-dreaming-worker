import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
import {runPilot1} from '../../../src/dreaming/pilot1-runner.ts';
import {preparePoolJournal,replayPoolJournal} from '../../../src/dreaming/pool-attempt-journal.ts';
import {buildPoolCompletion} from '../../../src/dreaming/pool-completion.ts';
import {runPooledDurablePilot2} from '../../../src/dreaming/pooled-durable-pilot2.ts';
import {createPostgresPoolJournalStore,createPostgresPooledCompletionStore} from '../../../src/dreaming/proposal-ledger-postgres.ts';
const dir=process.argv[2],work=JSON.parse(readFileSync(new URL('work.json',import.meta.url)));
const rows=readFileSync(join(dir,'live.jsonl'),'utf8').trim().split('\n').map(JSON.parse);
const one=(kind,route)=>{const a=rows.filter(r=>r.kind===kind&&(route===undefined||r.route===route));assert.equal(a.length,1,kind);return a[0];};
const sql=t=>JSON.parse(readFileSync(join(dir,'sql-'+t+'.json')));
const result=one('result');assert.equal(result.result.decision,'COMMITTED');
const completion=result.result.completion,ck=completion.checkpoint;
const journal=sql('work_pool_journal').sort((a,b)=>a.ordinal-b.ordinal);
assert.deepEqual(journal.map(x=>x.entry),one('journal').entries);
const state=replayPoolJournal(preparePoolJournal(work),journal.map(x=>x.entry));
assert.deepEqual(state.entries.map(x=>x.event.kind),['ADMIT','START','VALIDATED','START','KNOWN_FAILURE','START','VALIDATED']);
assert.equal(state.validated.length,2);assert.equal(state.unresolved,false);
assert.equal(state.failures[0].result.code,'PROVENANCE_REJECTED');
assert.deepEqual(buildPoolCompletion(work,state.entries),completion);
const [stored]=sql('work_completions');assert.equal(sql('work_completions').length,1);
assert.deepEqual([stored.work_fingerprint,stored.request_fingerprint,stored.result_fingerprint,stored.projection_fingerprint,stored.observed],[ck.workFingerprint,ck.requestFingerprint,ck.resultFingerprint,completion.projectionFingerprint,completion.observed]);
assert.ok(journal.every((x,i)=>x.ordinal===i&&x.owner_token===stored.owner_token&&x.work_fingerprint===ck.workFingerprint));
assert.deepEqual(sql('work_reservations'),[{owner_token:stored.owner_token,work_fingerprint:ck.workFingerprint}]);
assert.deepEqual(sql('work_membership').sort((a,b)=>a.ordinal-b.ordinal),completion.records.map((r,i)=>({ordinal:i,record_id:r.recordId,work_fingerprint:ck.workFingerprint})));
const records=sql('proposal_records');assert.equal(records.length,completion.records.length);
for(const r of completion.records){
 const s=records.find(x=>x.record_id===r.recordId),o=r.origin;assert.ok(s);
 for(const [k,v] of Object.entries({authority:r.authority,schema_name:r.schema,proposal:r.proposal,proposal_fingerprint:r.proposalFingerprint,proposal_type:r.proposal.type,packet_id:o.packetId,evidence_fingerprint:o.evidenceFingerprint,request_fingerprint:o.requestFingerprint,perspective_id:o.perspectiveId,route_id:o.route.id,route_model:o.route.model,route_model_family:o.route.modelFamily,route_provider:o.route.provider}))assert.deepEqual(s[k],v,k);
}
for(const t of ['source_checkpoints','source_plans','source_work_origins','supersession_events'])assert.equal(sql(t).length,0);
let tokens=0;
for(const route of ['ernie-openrouter','solar-nous','hy4-nous']){
 const w=one('wire-response',route),raw=JSON.parse(w.body),a=one('adapter-final',route);
 assert.equal(w.status,200);assert.equal(createHash('sha256').update(w.body).digest('hex'),w.sha256);
 assert.equal(raw.usage.cost,0);assert.equal(raw.model,a.result.model);
 assert.equal(raw.choices[0].message.content,a.result.text);assert.equal(raw.choices[0].finish_reason,'stop');
 tokens+=raw.usage.total_tokens;
 const v=state.validated.find(x=>x.start.route.id===route);
 if(v){const p=await runPilot1(work.request,async()=>a.result);assert.deepEqual(p.proposalSet,v.result.proposalSet);assert.deepEqual(Object.fromEntries(Object.keys(v.result.receipt).map(k=>[k,p.receipt[k]])),v.result.receipt);}
 else await assert.rejects(runPilot1(work.request,async()=>a.result),/PILOT1_PROVENANCE_REJECTED/);
}
assert.equal(rows.filter(r=>r.kind==='attempt').length,3);
const summary={status:'PUBLIC_SQL_AND_RAW_VERIFIED',records:records.length,physicalCalls:3,tokens,reportedCost:0,completionFingerprint:completion.projectionFingerprint};
if(process.argv[3]==='--restored-replay'){
 const db=process.env.LEDGER_DATABASE_URL,u=new URL(db);assert.equal(u.hostname,'127.0.0.1');assert.equal(u.pathname,'/dreaming_worker_contract');
 let attempted=0;
 const reject=async()=>{attempted++;throw Error('UNEXPECTED_INFERENCE');};
 globalThis.fetch=reject;
 const routes=state.validated.map(({start:{route}})=>({...route,admission:'FREE_RESEARCH',catalog:'PRESENT',catalogValidUntilMs:Date.now()+60000,qualifiedTasks:['analysis'],infer:reject}));
 const j=createPostgresPoolJournalStore({connectionString:db}),s=createPostgresPooledCompletionStore({connectionString:db},work);
 const replay=await runPooledDurablePilot2(work,{routes,taskClass:'analysis',maxAttempts:3,maxInvocations:0,rotation:0,cooldowns:[],clock:Date.now},j,s);
 assert.equal(replay.decision,'ALREADY_PROCESSED');assert.equal(replay.attemptedPasses,0);assert.equal(attempted,0);assert.deepEqual(replay.completion,completion);
 summary.restoredReplay={decision:replay.decision,physicalCalls:0};
}
console.log(JSON.stringify(summary));
