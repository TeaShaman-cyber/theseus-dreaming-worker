import assert from 'node:assert/strict';
import test from 'node:test';
import { createPostgresPublicCandidateStore, discoverAndStagePublicCandidate } from '../src/dreaming/public-candidate-postgres.ts';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';

const ref='https://github.com/TeaShaman-cyber/theseus-research/issues/1';
const body='Public observation: α and β.';
const candidate=JSON.stringify({scope:'PUBLICATION_SAFE',task:'Find new hypotheses.',packet:{
  schema:'theseus-evidence-packet-v1',packetId:'test-public',acceptedNewEvidence:false,
  coverage:{state:'PARTIAL',currentness:'UNKNOWN'},evidence:[{sourceRef:ref,text:body,evidenceHash:sha256Fingerprint(body)}]}});
const digest=sha256Fingerprint(candidate);

function fixture(){
  const rows=new Map();
  const state={opens:0,closes:0,inserts:0,readFails:false,writeFails:false,ambiguous:false};
  const clientFactory=()=>({
    async connect(){state.opens++;},
    async end(){state.closes++;},
    async query(sql,args){
      if(sql.startsWith('INSERT')){
        state.inserts++;
        if(state.writeFails)throw Error('write failed');
        if(!rows.has(args[0]))rows.set(args[0],args[1]);
        if(state.ambiguous)throw Error('connection lost after commit');
        return {rows:[]};
      }
      assert.match(sql,/^SELECT /);
      if(state.readFails)throw Error('read failed');
      return {rows:rows.has(args[0])?[{candidate:rows.get(args[0])}]:[]};
    },
  });
  const store=()=>createPostgresPublicCandidateStore({connectionString:'fixture',clientFactory});
  return {rows,state,store};
}

test('exact public candidate survives a separate instance; duplicate staging is idempotent',async()=>{
  const f=fixture();
  await f.store().stage(candidate,digest);
  await f.store().stage(candidate,digest);
  assert.equal(f.rows.size,1);
  const restored=await f.store().read(digest);
  assert.equal(restored,candidate);
  assert.equal(JSON.parse(restored).packet.acceptedNewEvidence,false);
  assert.equal(f.state.opens,f.state.closes);
  assert.ok(f.state.opens>=5);
});

test('invalid digest and already admitted candidate cannot be staged',async()=>{
  const f=fixture();
  await assert.rejects(f.store().stage(candidate+' ',digest),/CANDIDATE_DIGEST/);
  const admitted=JSON.parse(candidate);admitted.packet.acceptedNewEvidence=true;
  const bytes=JSON.stringify(admitted);
  await assert.rejects(f.store().stage(bytes,sha256Fingerprint(bytes)),/UNACCEPTED_CANDIDATE/);
  assert.equal(f.state.inserts,0);
});

test('missing is distinct from corrupt or unavailable readback',async()=>{
  const f=fixture();
  assert.equal(await f.store().read(digest),null);
  f.rows.set(digest,candidate+' ');
  await assert.rejects(f.store().read(digest),/PUBLIC_CANDIDATE_CORRUPT/);
  f.state.readFails=true;
  await assert.rejects(f.store().read(digest),/PUBLIC_CANDIDATE_STORAGE_UNKNOWN/);
});

test('ambiguous write is verified by independent readback or remains unknown',async()=>{
  const f=fixture();f.state.ambiguous=true;
  await f.store().stage(candidate,digest);
  assert.equal(await f.store().read(digest),candidate);
  const missing=fixture();missing.state.writeFails=true;
  await assert.rejects(missing.store().stage(candidate,digest),/PUBLIC_CANDIDATE_WRITE_UNKNOWN/);
  assert.equal(missing.rows.size,0);
  const unavailable=fixture();unavailable.state.readFails=true;
  await assert.rejects(unavailable.store().stage(candidate,digest),/PUBLIC_CANDIDATE_STORAGE_UNKNOWN/);
});

test('discovery persists only successful candidate bytes, never infers or admits',async()=>{
  const f=fixture(),repos=['theseus-research','theseus-model-usage-lab'];
  const fetchImpl=async(url)=>{
    const path=new URL(url).pathname;
    const repo=path.split('/')[3];
    if(path.endsWith('/issues'))return Response.json([{number:1,html_url:'https://github.com/TeaShaman-cyber/'+repo+'/issues/1',
      title:'Research: fixture',body,updated_at:'2026-12-05T12:00:00Z',comments:0}]);
    return Response.json({full_name:'TeaShaman-cyber/'+repo,private:false});
  };
  const opts={repositories:repos,excludeRefs:[]};
  const result=await discoverAndStagePublicCandidate(opts,f.store(),fetchImpl);
  assert.equal(result.status,'CANDIDATE');
  assert.equal(await f.store().read(result.digest),result.candidate);
  assert.equal(JSON.parse(result.candidate).packet.acceptedNewEvidence,false);
  const fail=await discoverAndStagePublicCandidate(opts,f.store(),async()=>new Response('',{status:429}));
  assert.equal(fail.status,'ACQUISITION_FAILED');
  assert.equal(f.rows.size,1);
});
