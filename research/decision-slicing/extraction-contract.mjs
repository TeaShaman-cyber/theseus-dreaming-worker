// Shared deterministic extraction contract; no provider work.
import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {z} from 'zod';
import {verifyExtraction} from './verify-extraction.mjs';
const bytes=readFileSync(new URL('./new-cases.json',import.meta.url));
const goldBytes=readFileSync(new URL('./new-cases-gold.json',import.meta.url));
const sha=x=>createHash('sha256').update(x).digest('hex');
const {cases}=JSON.parse(bytes);
const gold=JSON.parse(goldBytes);
const schema=z.object({policyRef:z.literal('E1'),
  supportSets:z.array(z.array(z.enum(['A','B','C','D','E'])).min(1).max(5)).min(1).max(8),
  premises:z.array(z.object({id:z.enum(['A','B','C','D','E']),state:z.enum(['T','F','U']),refs:z.array(z.enum(['E2','E3','E4','E5','E6'])).min(1).max(5)}).strict()).min(1).max(5)
}).strict();
const system='Extract a minimal positive AND/OR dependency rule for the stated decision using only the supplied candidate atom IDs and owner policy E1. Output a single JSON object {policyRef:"E1",supportSets:[["A","B"],["C"]],premises:[{id:"A",state:"T",refs:["E2"]},...]}. The example is format only, not the answer. Each inner support set requires ALL its atoms; ANY support set suffices. List only subset-minimal sufficient sets. Each atom used must have one premise record. T=established, F=explicitly refuted, U=not established or refuted; distinguish unavailable observation from explicit refutation and source authority from self-report. Cite exact source IDs supporting each state, not the policy. Do not include irrelevant atoms, additional fields, or a prose verdict.';
const canonicalSets=sets=>sets.map(s=>[...s].sort(compareCodeUnits).join(',')).sort(compareCodeUnits);
function evaluate(result,c){
  const p=schema.parse(result);
  const ids=new Set(p.premises.map(x=>x.id));
  assert.equal(ids.size,p.premises.length);
  assert.ok(p.supportSets.every(s=>new Set(s).size===s.length&&s.every(x=>ids.has(x))));
  const ss=canonicalSets(p.supportSets);
  assert.equal(new Set(ss).size,ss.length);
  assert.ok(p.premises.every(x=>p.supportSets.some(s=>s.includes(x.id))&&new Set(x.refs).size===x.refs.length));
  assert.ok(!p.supportSets.some((a,i)=>p.supportSets.some((b,j)=>i!==j&&b.length<a.length&&b.every(x=>a.includes(x)))));
  const g=gold[c.id], states=new Map(p.premises.map(x=>[x.id,x.state]));
  const outcomes=p.supportSets.map(s=>s.some(x=>states.get(x)==='F')?'F':s.every(x=>states.get(x)==='T')?'T':'U');
  const decision=outcomes.includes('T')?'ALLOW':outcomes.every(x=>x==='F')?'DENIED':'DEFER';
  const prem=a=>a.map(x=>({id:x.id,state:x.state,refs:[...x.refs].sort(compareCodeUnits)})).sort((a,b)=>a.id.localeCompare(b.id));
  return {ruleExact:JSON.stringify(ss)===JSON.stringify(canonicalSets(g.supportSets)),
    premiseExact:JSON.stringify(prem(p.premises))===JSON.stringify(prem(g.premises)),
    decision,decisionExact:decision===g.decision};
}
export function runOfflineExtraction(args){
if(args[0]==='--check'){
  for(const c of cases)assert.deepEqual(evaluate({policyRef:'E1',supportSets:gold[c.id].supportSets,premises:gold[c.id].premises},c),
    {ruleExact:true,premiseExact:true,decision:gold[c.id].decision,decisionExact:true});
  console.log('EXTRACTION_FIXTURE_PASS',sha(bytes),sha(goldBytes));
  return true;
}
if(args[0]==='--verify'){
  assert.equal(args.length,1,'VERIFY_STDIN_ONLY');
  const rows=readFileSync(0,'utf8').trim().split('\n').map(line=>JSON.parse(line));
  verifyExtraction(rows, cases, sha(bytes), sha(goldBytes), evaluate);
  console.log('EXTRACTION_READBACK_PASS');return true;
}
return false;
}
export {bytes,goldBytes,sha,cases,system,evaluate};
