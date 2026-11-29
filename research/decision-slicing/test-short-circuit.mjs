import assert from 'node:assert/strict';
import {test} from 'node:test';
import {planner} from './short-circuit.mjs';

const ash=[['A','B'],['A','C','D']];
const birch=[['A','B','C'],['D']];
for(const [name,sets,oracle] of [
  ['ash',ash,({A,B,C,D})=>A==='F'||(B==='F'&&(C==='F'||D==='F'))?'DENIED':A==='T'&&(B==='T'||C==='T'&&D==='T')?'ALLOW':'DEFER'],
  ['birch',birch,({A,B,C,D})=>D==='T'||[A,B,C].every(x=>x==='T')?'ALLOW':D==='F'&&[A,B,C].includes('F')?'DENIED':'DEFER']
]){
  test(name+' exhaustive 81 assignments: decision parity and no duplicate queries',()=>{
    const p=planner(sets);
    for(const A of 'TFU')for(const B of 'TFU')for(const C of 'TFU')for(const D of 'TFU'){
      const gold={A,B,C,D}, known={};
      while(true){
        const step=p.next(known);
        if(step.decision){assert.equal(step.decision,oracle(gold));break;}
        assert.ok(!Object.hasOwn(known,step.atom));
        known[step.atom]=gold[step.atom];
      }
      assert.ok(Object.keys(known).length<=4);
    }
  });
}
test('unassessed is not unknown',()=>{
  const p=planner(ash);
  assert.equal(p.next({A:'F'}).decision,'DENIED');
  assert.equal(p.next({A:'U'}).decision,null);
  assert.throws(()=>p.next({A:'UNASSESSED'}));
  assert.throws(()=>p.next({E:'T'}));
});
test('one independent attestation suffices',()=>{
  assert.equal(planner(birch).next({D:'T'}).decision,'ALLOW');
});
test('invalid rules rejected',()=>{
  for(const x of [[],[[]],[['A','A']],[['bad key']]])assert.throws(()=>planner(x));
});
