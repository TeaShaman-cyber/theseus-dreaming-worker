import assert from 'node:assert/strict';
import {test} from 'node:test';
import {preparePacket} from '../research/runs/20261204-native-observation-packet/prepare.mjs';

const packet=preparePacket();
const observations=packet.observations;
const select=(subject,role)=>observations.find(o=>o.scope.subject===subject&&o.scope.role===role);

test('preserves distinct artifact and lifecycle scopes',()=>{
  assert.equal(observations.length,6);
  for(const name of ['R04','C15']){
    assert.equal(select(name,'artifact-content').value.decision,'SAME_BOUND_CONTENT');
    assert.equal(select(name,'pr-lifecycle').value.decision,'REVIEW');
    assert.equal(select(name,'pr-lifecycle').value.prior_status,'UNKNOWN');
    assert.notEqual(select(name,'artifact-content').scope.role,select(name,'pr-lifecycle').scope.role);
  }
});
test('successful verification does not make partial execution complete',()=>{
  const a=select('live-birch-124-v5','journal-execution');
  const b=select('live-birch-124-v6-raw','journal-execution');
  assert.equal(a.value.executionStatus,'ACKNOWLEDGED');
  assert.equal(a.value.validated,2);
  assert.equal(a.value.completionStored,true);
  assert.equal(b.value.executionStatus,'BUDGET_EXHAUSTED');
  assert.equal(b.value.validated,1);
  assert.equal(b.value.knownFailures,1);
  assert.equal(b.value.completionStored,false);
  assert.equal(b.value.sourceReceiptFingerprint,null);
  assert.equal(b.value.checkpointAdvanced,false);
  assert.notEqual(a.scope.subject,b.scope.subject);
});
test('retains explicit evidence limitations and source identities',()=>{
  assert.equal(packet.independentDiscovery,'REQUIRED_SEPARATELY');
  assert.equal(packet.supportStatus,'UNASSESSED');
  assert.equal(packet.externalModelCalls,0);
  assert.equal(new Set(observations.map(o=>JSON.stringify(o.scope))).size,6);
  for(const row of observations){
    assert.equal(row.verification,'ARCHIVE_REPLAY_ONLY');
    assert.ok(packet.sources[row.source]);
    assert.match(packet.sources[row.source].sha256,/^[a-f0-9]{64}$/);
    assert.ok(row.omissions.length);
  }
  assert.ok(select('live-birch-124-v5','journal-execution').omissions.includes('RAW_PROVIDER_TEXT_NOT_RETAINED'));
  assert.ok(select('live-birch-124-v6-raw','journal-execution').omissions.includes('NO_DURABLE_COMPLETION'));
});

test('packet is reproducible and proposals retain admission status',async()=>{
  const {readFileSync}=await import('node:fs');
  const {createHash}=await import('node:crypto');
  assert.deepEqual(packet,JSON.parse(readFileSync(new URL('../research/runs/20261204-native-observation-packet/packet.json',import.meta.url))));
  for(const entry of Object.values(packet.sources)){
    const bytes=readFileSync(new URL('../'+entry.path,import.meta.url));
    assert.equal(bytes.length,entry.bytes);
    assert.equal(createHash('sha256').update(bytes).digest('hex'),entry.sha256);
  }
  assert.equal(select('live-birch-124-v5','journal-execution').value.proposalDisposition,'DERIVED_ONLY_STORED');
  assert.equal(select('live-birch-124-v6-raw','journal-execution').value.proposalDisposition,'VALIDATED_NOT_COMMITTED');
});

test('offline replay does not depend on PATH-selected Python',async()=>{
  const {execFileSync}=await import('node:child_process');
  const {fileURLToPath}=await import('node:url');
  const script=fileURLToPath(new URL('../research/runs/20261204-native-observation-packet/prepare.mjs',import.meta.url));
  const output=execFileSync(process.execPath,[script],{env:{...process.env,PATH:'/nonexistent'},encoding:'utf8',timeout:15000});
  assert.deepEqual(JSON.parse(output.trim().split('\n').at(-1)),packet);
});
