import assert from 'node:assert/strict';
import {test} from 'node:test';
import {compareCodeUnits} from '../scripts/compare-code-units.mjs';

test('explicit string comparison preserves default UTF-16 ordering, not collation',()=>{
  const strings=['','a','A','ä','a\u0308','Z','2','10','_','-', '\uE000','\u{10000}','\u{1F600}','\uD800','\uDC00','a','\u0000'];
  const expected=[...strings].sort();
  assert.deepEqual([...strings].reverse().sort(compareCodeUnits),expected);
  for(const a of strings)for(const b of strings){
    const expectedPair=[a,b].sort();
    assert.deepEqual([a,b].sort(compareCodeUnits),expectedPair);
  }
});
