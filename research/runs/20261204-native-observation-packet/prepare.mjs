/** Fixed research composition of existing offline verifier results. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {verifiedObservation as v5,verifiedManifest as m5} from '../../model-pool/live-acceptance/verify-heldout-live-v5.mjs';
import {verifiedObservation as v6,verifiedManifest as m6} from '../../model-pool/live-acceptance/verify-heldout-raw.mjs';

const root=new URL('../../../',import.meta.url);
const artifacts='research/runs/20261204-native-receipt-projection/';
const journals='research/model-pool/live-acceptance/';
const sha=b=>createHash('sha256').update(b).digest('hex');
const read=path=>readFileSync(new URL(path,root));
const source=(path,bytes)=>({path,sha256:sha(bytes),bytes:bytes.length});

export function preparePacket(){
  const artifactPath=artifacts+'observations.json';
  const raw=read(artifactPath);
  assert.equal(sha(raw),'04472579b1d0a8f5b80ee51dc9fcad2e6c6cbff43d0eebce501f18f4bd10c920');
  const verified=execFileSync('/usr/bin/python3',['-B',fileURLToPath(new URL('../20261204-native-receipt-projection/verify_archive.py',import.meta.url))],{timeout:15000,env:{PATH:'/usr/bin:/bin',LANG:'C.UTF-8'}});
  assert.deepEqual(JSON.parse(verified),JSON.parse(read(artifacts+'comparison.json')));
  const sources={artifact:source(artifactPath,raw)};
  const observations=[];
  for(const entry of JSON.parse(raw).cases){
    const {content,lifecycle}=entry.packet;
    const binding=content.prior.scope;
    const scope={subject:entry.case,repository:binding.repository,directory:binding.directory,
      revisions:[content.prior.revision,content.incoming.revision]};
    observations.push({
      scope:{...scope,role:'artifact-content',binding},source:'artifact',
      verification:'ARCHIVE_REPLAY_ONLY',coverage:'DECLARED_MEMBERS',
      value:{decision:content.decision,fingerprint:content.prior.fingerprint,
        manifest_sha256:content.prior.manifest_sha256},
      omissions:['UNDECLARED_DEPENDENCIES','SCIENTIFIC_SUPPORT_UNASSESSED'],
    },{
      scope:{...scope,role:'pr-lifecycle'},source:'artifact',
      verification:'ARCHIVE_REPLAY_ONLY',coverage:'BOUND_MERGE_OBSERVATION',
      value:lifecycle,omissions:['EARLIER_LIFECYCLE_UNKNOWN'],
    });
  }
  for(const [id,path,manifest,value,omissions] of [
    ['v5',journals+'heldout-live-v5-manifest.json',m5,v5,['RAW_PROVIDER_TEXT_NOT_RETAINED']],
    ['v6',journals+'heldout-live-v6-raw-manifest.json',m6,v6,['NO_DURABLE_COMPLETION','REPLAY_NOT_OBSERVED']],
  ]){
    sources[id]={path,...manifest};
    observations.push({
      scope:{subject:value.analysisVersion,role:'journal-execution',workFingerprint:value.workFingerprint},
      source:id,verification:'ARCHIVE_REPLAY_ONLY',coverage:'RECORDED_EXECUTION',
      value:{...value},omissions,
    });
  }
  return {schema:'native-observation-packet-v1',sources,observations,
    supportStatus:'UNASSESSED',independentDiscovery:'REQUIRED_SEPARATELY',externalModelCalls:0};
}

if(process.argv[1]===fileURLToPath(import.meta.url)) console.log(JSON.stringify(preparePacket()));
