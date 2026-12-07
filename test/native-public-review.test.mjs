import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {runPilot0} from '../src/dreaming/dry-run.ts';
import {prepareCheckpointedPilot2} from '../src/dreaming/checkpoint-pilot2.ts';
import {prepareNativeReview} from '../tools/agent/prepare-native-review.mjs';

test('native evidence reaches existing worker with exact hashes and separate scopes',()=>{
  const request=prepareNativeReview();
  assert.equal(request.scope,'PUBLICATION_SAFE');
  assert.deepEqual(request.packet.coverage,{state:'PARTIAL',currentness:'UNKNOWN'});
  assert.equal(request.packet.evidence.length,8);
  assert.equal(new Set(request.packet.evidence.map(x=>x.sourceRef)).size,8);
  const rows=request.packet.evidence.map(x=>{assert.equal(x.evidenceHash,'sha256:'+createHash('sha256').update(x.text).digest('hex'));return JSON.parse(x.text);});
  assert.deepEqual(rows.slice(0,6).map(x=>x.observation.scope.role),['artifact-content','pr-lifecycle','artifact-content','pr-lifecycle','journal-execution','journal-execution']);
  assert.ok(rows.slice(0,6).every(x=>x.observation.omissions.length&&x.source.sha256&&x.supportStatus==='UNASSESSED'));
  assert.equal(rows[6].receipt.value,'OUTPUT_BUDGET_EXHAUSTED');
  assert.equal(rows[7].receipt.property,'member_sha256');
  const gate=runPilot0(request.packet);assert.equal(gate.outcome,'PROCESSED');assert.equal(gate.receipt.externalModelCalls,0);assert.ok(gate.proposals.some(x=>x.type==='UNKNOWN'));
});
test('preparation deterministic; checkpoint absence cannot be upgraded into permission',()=>{
  const request=prepareNativeReview();assert.deepEqual(request,prepareNativeReview());
  assert.equal(JSON.stringify(request,null,2)+'\n',readFileSync(new URL('../artifacts/acceptance/native-public-review/request.json',import.meta.url),'utf8'));
  const admission=prepareCheckpointedPilot2({request,acceptedSourceFingerprint:runPilot0(request.packet).receipt.inputFingerprint,analysisVersion:'native-public-review-v1',checkpoint:{status:'UNAVAILABLE'}});
  assert.equal(admission.skipDecision,'CHECKPOINT_UNAVAILABLE');
});
