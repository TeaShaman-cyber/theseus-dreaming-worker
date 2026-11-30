import {compareCodeUnits} from '../../scripts/compare-code-units.mjs';
// Research only: logical completion over T/F/U, not a truth/authority gate.
import assert from 'node:assert/strict';
const states=['T','F','U'];
export function planner(supportSets){
  assert.ok(Array.isArray(supportSets)&&supportSets.length&&supportSets.every(s=>Array.isArray(s)&&s.length&&s.every(x=>/^[A-Z]$/.test(x))&&new Set(s).size===s.length));
  const atoms=[...new Set(supportSets.flat())].sort(compareCodeUnits);
  assert.ok(atoms.length<=6,'bounded research planner');
  const rows=[];
  function enumerate(values,i){
    if(i===atoms.length){
      const paths=supportSets.map(s=>s.some(a=>values[a]==='F')?'F':s.every(a=>values[a]==='T')?'T':'U');
      rows.push({values,decision:paths.includes('T')?'ALLOW':paths.every(x=>x==='F')?'DENIED':'DEFER'});
      return;
    }
    for(const state of states)enumerate({...values,[atoms[i]]:state},i+1);
  }
  enumerate({},0);
  const cache=new Map();
  function solve(known){
    const key=atoms.map(a=>known[a]??'-').join('');
    if(cache.has(key))return cache.get(key);
    const matching=rows.filter(r=>Object.entries(known).every(([a,v])=>r.values[a]===v));
    const possible=[...new Set(matching.map(r=>r.decision))].sort(compareCodeUnits);
    let result;
    if(possible.length===1)result={decision:possible[0],atom:null,worst:0,possible};
    else{
      for(const atom of atoms.filter(a=>!Object.hasOwn(known,a))){
        const worst=1+Math.max(...states.map(v=>solve({...known,[atom]:v}).worst));
        if(!result||worst<result.worst)result={decision:null,atom,worst,possible};
      }
    }
    cache.set(key,result);return result;
  }
  return {atoms,next(known){
    assert.ok(Object.entries(known).every(([a,v])=>atoms.includes(a)&&states.includes(v)));
    return structuredClone(solve(known));
  }};
}
