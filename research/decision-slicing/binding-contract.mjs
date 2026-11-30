// Shared deterministic evaluation of the unchanged observed rule.
import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
import assert from 'node:assert/strict';
import {z} from 'zod';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';
const schema=z.object({premises:z.array(z.object({id:z.enum(['A','B','C','D','E']),state:z.enum(['T','F','U']),refs:z.array(z.enum(['E2','E3','E4','E5','E6'])).min(1).max(5)}).strict()).min(1).max(5)}).strict();
const system='For each supplied atomic assertion, classify its current evidential state: T=established, F=explicitly refuted, U=neither established nor refuted. Distinguish unavailable observations from negative evidence, and independent verification from self-report. Cite exact source IDs supporting each state. Output one JSON object {"premises":[{"id":"A","state":"T","refs":["E2"]}]}. The example is format only. Include each supplied atom exactly once, no other atoms or fields. Do not infer a decision or change the atoms.';
export function messages(j){
  const {c,ids}=j;
  return [{role:'system',content:system},{role:'user',content:JSON.stringify({id:c.id,atoms:Object.fromEntries(ids.map(id=>[id,c.atoms[id]])),sources:Object.fromEntries(Object.entries(c.sources).filter(([id])=>id!=='E1'))})}];
}
const canon=p=>p.map(x=>({...x,refs:[...x.refs].sort(compareCodeUnits)})).sort((a,b)=>a.id.localeCompare(b.id));
export function createBindingEvaluator(gold){
function evaluate(raw,j){
  const {premises}=schema.parse(parseStrictModelJson(raw));
  assert.deepEqual(premises.map(p=>p.id).sort(compareCodeUnits),j.ids,'PREMISE_SET_MISMATCH');
  assert.ok(premises.every(x=>new Set(x.refs).size===x.refs.length),'DUPLICATE_REF');
  const states=Object.fromEntries(premises.map(x=>[x.id,x.state]));
  const v=j.rule.supportSets.map(s=>s.some(x=>states[x]==='F')?'F':s.every(x=>states[x]==='T')?'T':'U');
  const decision=v.includes('T')?'ALLOW':v.every(x=>x==='F')?'DENIED':'DEFER';
  const g=gold[j.c.id];
  return {premiseExact:JSON.stringify(canon(premises))===JSON.stringify(canon(g.premises)),decision,decisionExact:decision===g.decision};
}
function evalFinal(raw,j){
  try{return {status:'VALIDATED',evaluation:evaluate(raw,j)};}
  catch(e){return {status:'REJECTED',error:String(e.message).slice(0,500)};}
}
return {evaluate,evalFinal};
}
