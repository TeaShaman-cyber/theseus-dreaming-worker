import assert from 'node:assert/strict';
import {prepare} from './prepare.mjs';
import {compareCodeUnits} from './ordering.mjs';

export function validatePremises(ps,ids,context,sources){
 const prepared=prepare(context,sources);
 assert.deepEqual(ps.map(p=>p.id),[...ids].sort(compareCodeUnits));
 for(const p of ps){
  const bound=prepared.bound.find(x=>x.id===p.id);
  if(bound){
   assert.deepEqual(p,bound);
   continue;
  }
  assert.ok(prepared.unresolved.includes(p.id));
  const expected=prepared.semantic.filter(s=>s.atom===p.id).map(s=>s.id).sort(compareCodeUnits);
  assert.deepEqual(p.refs,expected);
 }
}

export function assertFreePricing(pricing){
 assert.ok(pricing&&typeof pricing==='object'&&!Array.isArray(pricing));
 assert.ok(Object.hasOwn(pricing,'prompt')&&Object.hasOwn(pricing,'completion'));
 for(const value of Object.values(pricing)){
  assert.ok((typeof value==='number'&&value===0)||(typeof value==='string'&&/^0+(?:\.0+)?$/.test(value)),'unknown or nonzero catalog price');
 }
}
