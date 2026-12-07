import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources} from '../research/runs/20261204-native-property-lookup/lookup.mjs';
import {catalogue} from '../research/runs/20261204-native-property-selection/select.mjs';
import {candidates,prepare,compare} from '../research/runs/20261204-native-property-disambiguation/prepare.mjs';
const source=prepareSources();
const keys=catalogue(source);
const ids=text=>candidates(keys,text).map(x=>x.id);
test('candidate sets retain both ambiguous members and do not confuse file suffixes',()=>{
  assert.deepEqual(ids('Return SHA256 for result.json'),['R04/member_sha256/result.json','C15/member_sha256/result.json']);
  assert.deepEqual(ids('Give SHA256 of R04 test_r04.py'),['R04/member_sha256/test_r04.py']);
  assert.deepEqual(ids('C15 main experiment script'),keys.filter(k=>k.request.scope.subject==='C15').map(k=>k.id));
});
test('no anchors, conflicting anchors and excessive candidate set abstain',()=>{
  assert.deepEqual(ids('the sixth Birch run'),[]);
  assert.deepEqual(ids('R04 c15.py'),[]);
  assert.deepEqual(ids('R04 C15'),[]);
  assert.deepEqual(ids('R040'),[]);
});
test('frozen request has no gold, fact values or deterministic successes',()=>{
  const p=prepare(source);
  assert.equal(p.rows.length,24);
  assert.ok(p.batch.length>0&&p.batch.length<=24);
  for(const row of p.batch){
    assert.deepEqual(Object.keys(row).sort(),['candidates','id','text']);
    assert.ok(row.candidates.length<=5);
    for(const c of row.candidates){assert.equal(Object.hasOwn(c,'value'),false);assert.ok(c.id);}
    assert.equal(p.rows.find(r=>r.id===row.id).strict,null);
  }
  assert.ok(p.rows.find(r=>r.id==='d01').strict);
  assert.ok(!p.batch.some(r=>r.id==='d12'));
});
test('comparison separates missing candidates from model decisions and verifies each selected key',()=>{
  const p=prepare(source);
  const decisions=p.batch.map(r=>({id:r.id,key:'UNKNOWN',reason:'control'}));
  const r=compare(source,p,decisions);
  assert.equal(r.rows.length,24);
  assert.equal(r.candidateCoverage.totalPositive,12);
  assert.ok(r.candidateCoverage.missingPositive>=1);
  assert.equal(r.summary.hybrid.wrongSelection,0);
  assert.throws(()=>compare(source,p,decisions.slice(1)),/roster/);
  const foreign=structuredClone(decisions);foreign[0].key='other';
  assert.throws(()=>compare(source,p,foreign),/candidate/);
});
