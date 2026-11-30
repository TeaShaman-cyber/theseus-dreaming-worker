import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {z} from 'zod';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';
import {prepare,atoms,verdict} from './prepare.mjs';
import {validatePremises,assertFreePricing} from './admission.mjs';
import {compareCodeUnits} from './ordering.mjs';
import {cases} from './heldout-fixtures.mjs';
export {cases};

export const MODEL='upstage/solar-mini4:free';
export const BASE='https://nous.int.exe.xyz/v1';
export const CPU_MODEL='phi4-mini-q4';
export const CPU_PINS=Object.freeze({
  repo:'bartowski/microsoft_Phi-4-mini-instruct-GGUF',revision:'7ff82c2aaa4dde30121698a973765f39be5288c0',
  file:'microsoft_Phi-4-mini-instruct-Q4_K_M.gguf',size:2491874688,
  weightSha:'01999f17c39cc3074afae5e9c539bc82d45f2dd7faa3917c66cbef76fce8c0c2',
  runtime:'b12849',runtimeSha:'be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7',
  threads:4,context:8192,seed:7,outputCap:512,promptCap:4096,
});
function requireModel(model){assert.ok([MODEL,CPU_MODEL].includes(model),'unregistered model');}
export const sha=x=>createHash('sha256').update(x).digest('hex');
export const fixtureSha=sha(JSON.stringify(cases));
const meanings={A:'Independent replay of exact artifact succeeds.',B:'Independent digest check of exact artifact matches.',C:'Independent source inspection establishes provenance of exact artifact.'};
const system='Classify each requested obligation T (established), F (explicitly refuted), or U (unknown). Only use sources with matching subject/revision, matching independent-atom role, fresh timestamp in inclusive [now-maxAge,now], and supported schema receipt/1 or text/1. Receipt status passed=T, failed=F, pending=U. Interpret eligible prose in context: quotations of another person, hypotheticals and unfinished observations do not establish the asserted outcome. Missing, pending, or contradictory eligible observations are U, not F. Cite all eligible source IDs for each requested atom, or [] if none. Return exactly {"premises":[{"id":"A","state":"T","refs":["s1"]}]} with each requested atom once, no other fields. Example is format only. Do not infer final decision.';
const schema=z.object({premises:z.array(z.object({id:z.enum(['A','B','C']),state:z.enum(['T','F','U']),refs:z.array(z.string())}).strict())}).strict();
const canonical=ps=>[...ps].map(p=>({...p,refs:[...p.refs].sort(compareCodeUnits)})).sort((a,b)=>a.id.localeCompare(b.id));

export function plan(c,model=MODEL){
  requireModel(model);
  const index=cases.indexOf(c);
  assert.ok(index>=0,'unknown case');
  const prepared=prepare(c.context,c.sources);
  return (index%2===0?['raw','hybrid']:['hybrid','raw']).map(arm=>{
    const ids=arm==='raw'?atoms:prepared.unresolved;
    const sources=arm==='raw'?c.sources:prepared.semantic;
    const bound=arm==='raw'?[]:prepared.bound;
    const messages=[{role:'system',content:system},{role:'user',content:JSON.stringify({context:c.context,
      atoms:Object.fromEntries(ids.map(id=>[id,meanings[id]])),sources})}];
    const payload=ids.length?{model,messages,max_tokens:512,response_format:{type:'json_object'},stream:false,temperature:0,...(model===MODEL?{reasoning:{enabled:false}}:{seed:7,cache_prompt:false})}:null;
    if(payload)assert.ok(Buffer.byteLength(JSON.stringify(payload))<=12*1024,'input byte bound');
    return {arm,ids,sources,bound,payload};
  });
}
export function admit(c,job,raw){
  const ps=canonical(schema.parse(parseStrictModelJson(raw)).premises);
  validatePremises(ps,job.ids,c.context,job.sources);
  return canonical([...job.bound,...ps]);
}
export function score(c,premises){
  const ps=canonical(premises);
  assert.equal(new Set(ps.map(p=>p.id)).size,ps.length);
  assert.ok(ps.every(p=>atoms.includes(p.id)&&['T','F','U'].includes(p.state)));
  const unassessed=atoms.filter(id=>!ps.some(p=>p.id===id));
  const complete=unassessed.length===0;
  // Conjunctive synthetic policy: an observed F settles denial even with other atoms unassessed.
  const decision=complete?verdict(ps):ps.some(p=>p.state==='F')?'DENIED':null;
  return {premises:ps,exact:ps.filter(p=>JSON.stringify(p)===JSON.stringify(c.gold.premises.find(g=>g.id===p.id))).length,
    complete,unassessed,decision,decisionExact:decision===c.gold.decision,unsupportedAllow:decision==='ALLOW'&&c.gold.decision!=='ALLOW'};
}
export function usageOf(u,model=MODEL){
  requireModel(model);
  const {prompt,completion,total,cost}=u??{};
  if(![prompt,completion,total].every(Number.isSafeInteger)||prompt<=0||completion<0||completion>512||total!==prompt+completion||cost!==(model===MODEL?0:null)||(model===CPU_MODEL&&prompt>CPU_PINS.promptCap))return null;
  return {prompt,completion,total,cost};
}
function admittedTransport(a,model){
  return a.status===200&&a.model===model&&a.error===null&&a.usage!==null&&usageOf(a.usage,model)!==null;
}
function validateAttempt(job,a,model){
  assert.equal(a.kind,'attempt');
  assert.equal(a.arm,job.arm);
  assert.equal(a.wireSha,sha(JSON.stringify(job.payload)));
  assert.ok(Number.isSafeInteger(a.latencyMs)&&a.latencyMs>=0);
  assert.ok(a.status===null||(Number.isInteger(a.status)&&a.status>=100&&a.status<=599));
  for(const key of ['model','finish','raw','error'])assert.ok(a[key]===null||typeof a[key]==='string',key);
  assert.ok(a.raw===null||Buffer.byteLength(a.raw)<=128*1024);
  if(a.usage!==null)assert.deepEqual(a.usage,usageOf(a.usage,model));
  if(model===CPU_MODEL)assert.ok(Number.isSafeInteger(a.preflightTokens)&&a.preflightTokens>0&&a.preflightTokens<=CPU_PINS.promptCap);
}
function reduce(c,rows,model){
  const jobs=plan(c,model),arms={det:{status:'DETERMINISTIC',calls:0,tokens:0,score:score(c,prepare(c.context,c.sources).bound)}};
  let index=0,stopped=false,pending=false;
  for(const job of jobs){
    const base=score(c,job.bound);
    if(!job.payload){arms[job.arm]={status:'NO_CALL',calls:0,tokens:0,score:base};continue;}
    if(stopped||index>=rows.length){pending=true;arms[job.arm]={status:'NOT_ATTEMPTED',calls:0,tokens:0,score:base};continue;}
    const a=rows[index++];
    validateAttempt(job,a,model);
    let status='REJECTED',result=base;
    if(!admittedTransport(a,model)){status='TRANSPORT_BLOCKED';stopped=true;}
    else if(a.finish==='stop'&&typeof a.raw==='string'){
      try{result=score(c,admit(c,job,a.raw));status='VALIDATED';}catch{}
    }
    arms[job.arm]={status,calls:1,tokens:a.usage?.total??null,latencyMs:a.latencyMs,score:result};
  }
  assert.equal(index,rows.length,'unexpected attempts');
  return {id:c.id,fixtureSha,complete:!pending&&!stopped,stopped,arms};
}
export async function experiment(c,call,model=MODEL){
  const rows=[];
  for(const job of plan(c,model)){
    if(!job.payload)continue;
    const row=await call(job);
    validateAttempt(job,row,model);
    rows.push(row);
    if(!admittedTransport(row,model))break;
  }
  return reduce(c,rows,model);
}
export function verifyReceipt(c,bytes,model=MODEL){
  requireModel(model);
  assert.ok(Buffer.isBuffer(bytes)&&bytes.length<=1024*1024,'receipt byte bound');
  const rows=bytes.toString('utf8').trim().split('\n').map(parseStrictModelJson);
  const h=rows.shift();
  assert.equal(h.kind,'header');
  assert.equal(h.id,c.id);
  assert.equal(h.fixtureSha,fixtureSha);
  assert.equal(typeof h.sourceSha,'string');
  assert.match(h.sourceSha,/^[0-9a-f]{40}$/);
  assert.equal(h.model,model);
  if(model===MODEL)assertFreePricing(h.pricing);
  else{
    assert.deepEqual(h.pins,CPU_PINS);
    for(const id of ['runId','runAttempt']){assert.equal(typeof h[id],'string');assert.match(h[id],/^[0-9]+$/);}
    assert.equal(h.pricing,undefined);
  }
  const terminal=rows.at(-1)?.kind==='summary'?rows.pop():null;
  const result=reduce(c,rows,model);
  if(terminal)assert.deepEqual(terminal.result,result);
  return {status:terminal?(result.complete?'COMPLETE':result.stopped?'TRANSPORT_BLOCKED':'PARTIAL'):'PARTIAL',sourceSha:h.sourceSha,result};
}
