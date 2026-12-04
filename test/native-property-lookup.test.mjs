import assert from 'node:assert/strict';
import {test} from 'node:test';
import {prepareSources,lookup,requests,report} from '../research/runs/20261204-native-property-lookup/lookup.mjs';

const source=prepareSources();
const [failure,member]=requests(source.packet);

test('recovers exact omitted journal code and member hash with distinct provenance',()=>{
  const a=lookup(source,failure), b=lookup(source,member);
  assert.equal(a.status,'FOUND');
  assert.equal(a.value,'OUTPUT_BUDGET_EXHAUSTED');
  assert.equal(b.status,'FOUND');
  assert.equal(b.value,'6239b3896380888904888bb3268e4b9b1ebcc2223cc1be4b979c7b5868701f7e');
  assert.equal(b.property,'member_sha256');
  assert.notEqual(b.value,source.packet.observations[0].value.fingerprint);
  assert.notEqual(b.value,source.packet.observations[0].value.manifest_sha256);
  for(const row of [a,b]) assert.match(row.source.sha256,/^[a-f0-9]{64}$/);
});
test('does not substitute role, revision, work identity, property or ordinal',()=>{
  const wrong=[{...member,scope:{...member.scope,role:'pr-lifecycle'}},
    {...member,scope:{...member.scope,revisions:['wrong']}},
    {...failure,scope:{...failure.scope,workFingerprint:'wrong'}},
    {...member,property:'fingerprint'}, {...member,member:'not-declared.json'},
    {...failure,ordinal:3}, {...failure,event_kind:'VALIDATED'}];
  for(const req of wrong) assert.equal(lookup(source,req).status,'UNKNOWN');
});
test('tampered or absent sources fail closed',()=>{
  for(const [req,name] of [[member,'artifact'],[failure,'manifest'],[failure,'journal']]){
    const modified={...source,[name]:Buffer.from('{}')};
    assert.equal(lookup(modified,req).status,'UNKNOWN');
    const missing={...source,[name]:undefined};
    assert.equal(lookup(missing,req).status,'UNKNOWN');
  }
});
test('ambiguous scope and unrequested property do not yield a value',()=>{
  const packet=structuredClone(source.packet);
  packet.observations.push(packet.observations[0]);
  assert.equal(lookup({...source,packet},member).status,'UNKNOWN');
  const result=lookup(source,{...member,path:'/not-a-source'});
  assert.deepEqual(result,{status:'UNKNOWN'});
});
test('report distinguishes additional evidence bytes from model usage',()=>{
  const r=report(source);
  assert.equal(r.recovered,2);
  assert.equal(r.externalModelCalls,0);
  assert.equal(r.binding,'AUTHOR_BOUND_KEYS');
  assert.ok(r.receiptBytes>0);
  assert.equal(r.receiptBytes,Buffer.byteLength(JSON.stringify(r.receipts)));
});
