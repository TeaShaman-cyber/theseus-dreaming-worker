import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources,lookup} from '../research/runs/20261204-native-property-lookup/lookup.mjs';
import {catalogue} from '../research/runs/20261204-native-property-selection/select.mjs';
import {resolve,report} from '../research/runs/20261204-native-property-alternatives/resolve.mjs';
const source=prepareSources();const keys=catalogue(source);
const branch=(id,subject,member='result.json',role='artifact-content')=>({id,kind:'BOUND',constraint:{subject,role},property:'member_sha256',member});
const envelope=(branches,origin='CALLER_TYPED',roster='DECLARED_COMPLETE')=>({origin,roster,branches});

test('different interpretations sharing the same exact key yield only conditional agreement',()=>{
  const e=envelope([branch('a','R04'),branch('b','R04')]);const copy=structuredClone(e);const r=resolve(source,e);
  assert.equal(r.commonKey,'R04/member_sha256/result.json');assert.equal(r.authority,'NONE_RESEARCH_ONLY');
  assert.equal(r.commonReceipt.status,'FOUND');assert.deepEqual(e,copy);
  assert.equal(resolve(source,{...e,origin:'PROPOSED'}).authority,'NONE_RESEARCH_ONLY');
  assert.equal(resolve(source,{...e,roster:'UNKNOWN'}).commonKey,null);
});
test('unsupported, unresolved and multiple branches remain visible and prevent collapse',()=>{
  const unknown={id:'u',kind:'UNRESOLVED',reason:'unbound scope'};
  const broad=branch('m','R04');delete broad.member;
  const r=resolve(source,envelope([branch('n','R04','result.json','pr-lifecycle'),unknown,broad,branch('s','R04')]));
  assert.deepEqual(r.branches.map(b=>b.state),['NO_SUPPORTED_KEY','UNRESOLVED','MULTIPLE_SUPPORTED_KEYS','SINGLE_SUPPORTED_KEY']);
  assert.equal(r.commonKey,null);assert.ok(r.possibleKeys.includes('R04/member_sha256/result.json'));
  assert.equal(r.firstSingleton,'R04/member_sha256/result.json');
});
test('equal hash values from distinct subjects do not collapse key identity',()=>{
  const a=keys.find(k=>k.id==='R04/member_sha256/requirements.lock');const b=keys.find(k=>k.id==='C15/member_sha256/requirements.lock');
  assert.equal(lookup(source,a.request).value,lookup(source,b.request).value);
  const branches=[branch('r','R04','requirements.lock'),branch('c','C15','requirements.lock')];
  const r=resolve(source,envelope(branches));const reversed=resolve(source,envelope([...branches].reverse()));
  assert.equal(r.commonKey,null);assert.equal(reversed.commonKey,null);assert.deepEqual(r.possibleKeys,reversed.possibleKeys);
  assert.notEqual(r.firstSingleton,reversed.firstSingleton);
});
test('malformed or duplicate branches do not silently become abstentions or permissive matches',()=>{
  const b=branch('a','R04');
  for(const e of [envelope([]),envelope([b,b]),envelope([{...b,extra:true}]),envelope([{...b,constraint:{role:'invalid'}}]),envelope([{...b,member:42}]),envelope([{id:'u',kind:'UNRESOLVED',reason:'',constraint:{subject:'R04'}}]),{...envelope([b]),authority:'GRANTED'},envelope([b],'MODEL_APPROVED')])assert.throws(()=>resolve(source,e),/envelope|branch|constraint/);
});
test('candidate coverage degradation cannot yield a common key in the fixed verified catalogue',()=>{
  const damaged={...source,artifact:Buffer.from('{}')};
  assert.throws(()=>resolve(damaged,envelope([branch('a','R04')])),/catalogue/);
});
test('frozen cohort, branch order and retrospective control are accounted for',()=>{
  const r=report(source);assert.equal(r.rows.length,18);assert.equal(r.externalModelCalls,0);
  assert.equal(r.summary.branchStateMismatches,0);assert.equal(r.summary.commonKeyMismatches,0);
  assert.equal(r.summary.commonKeyOrderChanges,0);assert.equal(r.retrospective.result.commonKey,null);
  assert.equal(r.retrospective.result.branches[0].state,'NO_SUPPORTED_KEY');
  assert.equal(r.retrospective.result.branches[1].state,'SINGLE_SUPPORTED_KEY');
  assert.ok(r.summary.firstSingleton.wrongSelection>0);assert.ok(r.summary.intersection.wrongSelection>0);
});
