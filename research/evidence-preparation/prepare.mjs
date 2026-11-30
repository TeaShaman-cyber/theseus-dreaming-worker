import {compareCodeUnits} from './ordering.mjs';
import assert from 'node:assert/strict';
export const atoms=['A','B','C'];
const status={passed:'T',failed:'F',pending:'U'};
export function prepare(context,sources){
  assert.ok(Number.isSafeInteger(context.now)&&Number.isSafeInteger(context.maxAge)&&context.maxAge>=0);
  assert.equal(new Set(sources.map(s=>s.id)).size,sources.length);
  const bound=[],unresolved=[],semantic=[],rejected=[];
  for(const s of sources){
    if(!atoms.includes(s.atom)||s.subject!==context.subject||s.revision!==context.revision||
       s.role!=='independent-'+s.atom||!Number.isSafeInteger(s.observedAt)||
       s.observedAt>context.now||context.now-s.observedAt>context.maxAge||
       !((s.kind==='receipt'&&s.schema==='receipt/1'&&Object.hasOwn(status,s.status))||
         (s.kind==='text'&&s.schema==='text/1'&&typeof s.text==='string'&&s.text.trim()))){
      rejected.push(s.id);
    }
  }
  for(const id of atoms){
    const valid=sources.filter(s=>s.atom===id&&!rejected.includes(s.id));
    if(valid.some(s=>s.kind==='text')){
      unresolved.push(id);semantic.push(...valid);continue;
    }
    const states=new Set(valid.map(s=>status[s.status]));
    bound.push({id,state:states.size===1?[...states][0]:'U',refs:valid.map(s=>s.id).sort(compareCodeUnits)});
  }
  return {bound,unresolved,semantic,rejected};
}
export function verdict(premises){
  if(premises.length!==atoms.length)return null;
  assert.deepEqual(premises.map(x=>x.id).sort(compareCodeUnits),atoms);
  assert.ok(premises.every(p=>['T','F','U'].includes(p.state)));
  return premises.some(p=>p.state==='F')?'DENIED':premises.every(p=>p.state==='T')?'ALLOW':'DEFER';
}
