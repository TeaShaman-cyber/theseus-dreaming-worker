import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources} from '../research/runs/20261204-native-property-lookup/lookup.mjs';
import {catalogue} from '../research/runs/20261204-native-property-selection/select.mjs';
import {filter,bind,postSelect,report} from '../research/runs/20261204-native-property-constraints/guard.mjs';
const source=prepareSources();const keys=catalogue(source);
const ids=rows=>rows.map(k=>k.id);
const revision='4112ae82e253703f78d00090f4f12c10b25228d4';
test('typed constraints are conjunctive and require exact subject, role and revision',()=>{
  const original=structuredClone(keys);
  assert.deepEqual(ids(filter(keys,{subject:'R04',role:'artifact-content',revision})),ids(keys.filter(k=>k.request.scope.subject==='R04')));
  assert.deepEqual(filter(keys,{subject:'C15',revision}),[]);
  assert.deepEqual(filter(keys,{role:'pr-lifecycle'}),[]);
  assert.deepEqual(keys,original);
});
test('ordinal constraint checks exact recorded event and rejects missing fields',()=>{
  assert.deepEqual(ids(filter(keys,{ordinal:4})),['live-birch-124-v6-raw/failure_code/4']);
  assert.deepEqual(filter(keys,{ordinal:3}),[]);
  assert.deepEqual(filter(keys,{subject:'R04',ordinal:4}),[]);
  for(const bad of [{ordinal:'4'},{ordinal:-1},{revision:'4112'},{role:'other'},{unknown:'x'},null,{}])assert.throws(()=>filter(keys,bad),/constraint/);
});
test('bounded binder recognizes explicit role, revision and ordinal with literal prefix',()=>{
  const role=bind(source.packet,'In the lifecycle scope of C15, what is the hash?');
  assert.deepEqual(role.constraint,{subject:'C15',role:'pr-lifecycle'});
  assert.equal(role.prefix,'In the lifecycle scope of C15,');
  assert.equal(role.remainder,'what is the hash?');
  assert.deepEqual(bind(source.packet,`At revision ${revision} for R04, return hash.`).constraint,{subject:'R04',revision});
  assert.deepEqual(bind(source.packet,'For Birch v6, at ordinal 4, return code.').constraint,{subject:'live-birch-124-v6-raw',ordinal:4});
  for(const text of ['Do not use the lifecycle scope of R04; return hash.','At revision 4112 for R04, give hash.','In the lifecycle scope of R040, return hash.','For Birch v6, at ordinal -1, return code.'])assert.equal(bind(source.packet,text).status,'UNBOUND');
});
test('post selection veto never replaces a conflicting choice or invents intent',()=>{
  const selected='C15/member_sha256/result.json';
  const rejected=postSelect(keys,selected,bind(source.packet,'In the lifecycle scope of C15, give result.json hash.'));
  assert.equal(rejected.selected,null);assert.equal(rejected.status,'VETOED');
  assert.equal(postSelect(keys,selected,bind(source.packet,'In the artifact-content scope of C15, give result.json hash.')).status,'COMPATIBLE');
  assert.equal(postSelect(keys,selected,bind(source.packet,'give result.json hash')).status,'UNBOUND_PROVISIONAL');
  assert.equal(postSelect(keys,'foreign',bind(source.packet,'give result.json hash')).status,'VETOED');
});
test('fresh cohort and archived replay account for every row, no live inference',()=>{
  const r=report(source);
  assert.equal(r.fresh.rows.length,24);assert.equal(r.historical.rows.length,24);
  assert.equal(r.externalModelCalls,0);
  const d20=r.historical.rows.find(r=>r.id==='d20');
  assert.equal(d20.before,'C15/member_sha256/result.json');assert.equal(d20.after,null);
  assert.equal(r.historical.summary.before.wrongSelection,1);
  assert.equal(r.historical.summary.after.wrongSelection,0);
});
