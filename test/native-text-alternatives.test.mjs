import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources} from '../research/runs/20261204-native-property-lookup/lookup.mjs';
import {propose,report} from '../research/runs/20261204-native-text-alternatives/propose.mjs';
const source=prepareSources();
const query='In the lifecycle scope of R04, or alternatively in the artifact-content scope of R04, give the member hash of r04.py.';
test('retains explicit alternatives with exact source witnesses and unknown completeness',()=>{
  const p=propose(source.packet,query);
  assert.equal(p.envelope.roster,'UNKNOWN');assert.equal(p.envelope.origin,'PROPOSED');
  assert.deepEqual(p.envelope.branches.map(b=>b.constraint.role),['pr-lifecycle','artifact-content']);
  for(const s of p.spans)assert.equal(query.slice(s.start,s.end),s.text);
});
test('a malformed alternative remains unresolved rather than disappearing',()=>{
  const p=propose(source.packet,'In the lifecycle scope of R04, or alternatively the artifact scope, give the member hash of r04.py.');
  assert.deepEqual(p.envelope.branches.map(b=>b.kind),['BOUND','UNRESOLVED']);
});
test('never extracts a positive branch from negated or compound property tails',()=>{
  for(const t of ['In the artifact-content scope of R04, do not give the member hash of result.json.','In the artifact-content scope of R04, give the member hash of r04.py and result.json.'])assert.equal(propose(source.packet,t).envelope.branches[0].kind,'UNRESOLVED');
});
test('preserves exact ordinal alternatives and repeated occurrences',()=>{
  const p=propose(source.packet,'For Birch v6, at ordinal 3, or for Birch v6, at ordinal 4, return the failure code.');
  assert.deepEqual(p.envelope.branches.map(b=>b.constraint.ordinal),[3,4]);
  const q=propose(source.packet,'In the lifecycle scope of R04, or in the lifecycle scope of R04, give the member hash of r04.py.');
  assert.equal(q.envelope.branches.length,2);assert.notEqual(q.spans[0].start,q.spans[1].start);
});
test('unsupported, oversize and excessive alternatives stay unresolved',()=>{
  for(const t of [null,'x'.repeat(513),'In the lifecycle scope of R04,\nor in the artifact scope of R04, give the member hash of result.json.',Array(9).fill('For Birch v6, at ordinal 4').join(', or ')+', return the failure code.']){
    const p=propose(source.packet,t);assert.equal(p.envelope.branches.length,1);assert.equal(p.envelope.branches[0].kind,'UNRESOLVED');
  }
});
test('report scores every frozen row and never promotes a generated roster',()=>{
  const r=report(source);assert.equal(r.rows.length,20);assert.equal(r.externalModelCalls,0);
  assert.equal(r.summary.promoted,0);assert.ok(r.summary.proposed.matched>r.summary.firstClause.matched);
  assert.ok(r.summary.proposed.missing>0);assert.ok(r.summary.unresolvedRows>0);
});
