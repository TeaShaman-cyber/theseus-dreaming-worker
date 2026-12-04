import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources,lookup} from '../research/runs/20261204-native-property-lookup/lookup.mjs';
import {catalogue,select,report} from '../research/runs/20261204-native-property-selection/select.mjs';
const source=prepareSources();
const keys=catalogue(source);
const pick=text=>select(keys,text)?.id??null;
test('catalogue contains only verified typed keys without answer values',()=>{
  assert.equal(keys.length,10);
  for(const key of keys){assert.equal(lookup(source,key.request).status,'FOUND');assert.equal(Object.hasOwn(key,'value'),false);}
});
test('selects new members and unique recorded failure',()=>{
  assert.equal(pick('Give the SHA-256 of C15 c15.py.'),'C15/member_sha256/c15.py');
  assert.equal(pick('Return the journal KNOWN_FAILURE code for Birch v6.'),'live-birch-124-v6-raw/failure_code/4');
});
test('abstains on compound, negated, out-of-scope and wrong ordinal requests',()=>{
  for(const text of ['Do not return the SHA-256 of R04 result.json.','Give the SHA-256 of R04 result.json and C15 result.json.','Show the SHA-256 of R04 SHA256SUMS.','What is the KNOWN_FAILURE code in Birch v6 at ordinal 3?','Show the SHA-256 of C15 result.json in PR lifecycle scope.'])assert.equal(pick(text),null);
});
test('catalogue cannot select an ambiguous or missing witness',()=>{
  const key=keys.find(k=>k.id==='R04/member_sha256/result.json');
  assert.equal(select([key,key],'Give the SHA256 of R04 result.json.'),null);
  assert.equal(catalogue({...source,journal:Buffer.from('{}')}).some(k=>k.request.property==='failure_code'),false);
});
test('reports every frozen row and distinguishes missed intent from safe abstention',()=>{
  const r=report(source);
  assert.equal(r.rows.length,26);
  assert.equal(r.original_calibration.length,2);
  for(const method of ['strict','keyword']){
    const counts=r.summary[method];
    assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),26);
  }
  assert.equal(r.externalModelCalls,0);
});
