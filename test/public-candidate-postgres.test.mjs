import assert from 'node:assert/strict';
import test from 'node:test';
import { spawnSync } from 'node:child_process';
import { createPostgresPublicCandidateStore, discoverAndStagePublicCandidate, discoverNextPublicCandidate, runStoredPublicBaseline } from '../src/dreaming/public-candidate-postgres.ts';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';
import { publicIssueVersions } from "../src/dreaming/public-source-discovery.ts";
import taskConfig from "../config/public-research-task.json" with {type:"json"};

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
      if(sql.includes("ORDER BY digest"))return {rows:[...rows.entries()].slice(0,65).map(([digest,candidate])=>({digest,candidate}))};
      return {rows:rows.has(args[0])?[{candidate:rows.get(args[0])}]:[]};
    },
  });
  const store=()=>createPostgresPublicCandidateStore({connectionString:'fixture',clientFactory});
  return {rows,state,store,clientFactory};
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
  await assert.rejects(f.store().listCandidates(),/PUBLIC_CANDIDATE_CORRUPT/);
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

test('only verified prior analysis for the fixed research task contributes exact versions',async()=>{
  const f=fixture();
  const make=(n,task=taskConfig.task)=>JSON.stringify({...JSON.parse(candidate),task,packet:{...JSON.parse(candidate).packet,
    evidence:[{sourceRef:ref.replace(/1$/,String(n)),text:body,evidenceHash:sha256Fingerprint(body)}]}});
  for(const [n,task] of [[1],[2],[3],[4,'Other task']]){
    const bytes=make(n,task);
    await f.store().stage(bytes,sha256Fingerprint(bytes));
  }
  const reports={
    1:{status:'PARTIAL',validatedPerspectives:1},
    2:{status:'NOT_RUN'},
    3:{status:'PARTIAL',validatedPerspectives:0},
  };
  const checked=[];
  const versions=await f.store().readAnalyzedVersions(async input=>{
    const n=Number(input.request.packet.evidence[0].sourceRef.split('/').at(-1));
    checked.push(n);
    return reports[n];
  });
  assert.deepEqual(checked.sort(),[1,2,3]);
  assert.deepEqual(versions,publicIssueVersions(JSON.parse(make(1)).packet.evidence));
  await assert.rejects(f.store().readAnalyzedVersions(async()=>({status:'STORAGE_UNKNOWN'})),/PUBLIC_HISTORY_UNKNOWN/);
  f.state.readFails=true;
  await assert.rejects(f.store().readAnalyzedVersions(async()=>({status:'NOT_RUN'})),/PUBLIC_HISTORY_UNKNOWN/);
});

test('history exceeding the explicit pilot bound does not masquerade as empty',async()=>{
  const f=fixture();
  for(let n=1;n<=65;n++){
    const bytes=JSON.stringify({...JSON.parse(candidate),task:taskConfig.task,packet:{...JSON.parse(candidate).packet,packetId:'test-'+n}});
    f.rows.set(sha256Fingerprint(bytes),bytes);
  }
  await assert.rejects(f.store().readAnalyzedVersions(async()=>({status:'NOT_RUN'})),/PUBLIC_HISTORY_BOUND/);
  await assert.rejects(f.store().listCandidates(),/PUBLIC_CANDIDATE_RECOVERY_BOUND/);
});

test('history failure blocks discovery before public network access',async()=>{
  const f=fixture();f.state.readFails=true;
  let calls=0;
  await assert.rejects(discoverNextPublicCandidate({excludeRefs:[]},f.store(),async()=>{
    calls++;throw Error('unexpected request');
  }),/PUBLIC_HISTORY_UNKNOWN/);
  assert.equal(calls,0);
});


test('stored baseline requires verified candidate custody before route selection',async()=>{
  const f=fixture();
  let routes=0;
  const options={connectionString:'fixture',clientFactory:f.clientFactory};
  const route=async()=>{routes++;throw new Error('unexpected route');};
  const missing=await runStoredPublicBaseline(digest,options,route);
  assert.deepEqual(missing,{decision:'NOT_FOUND',attemptedPasses:0,report:null});
  f.rows.set(digest,candidate+' ');
  await assert.rejects(runStoredPublicBaseline(digest,options,route),/PUBLIC_CANDIDATE_CORRUPT/);
  f.state.readFails=true;
  await assert.rejects(runStoredPublicBaseline(digest,options,route),/PUBLIC_CANDIDATE_STORAGE_UNKNOWN/);
  assert.equal(routes,0);
  assert.equal(f.state.inserts,0);
});

test('committed candidate remains recoverable when staging readback fails',async()=>{
  const f=fixture();
  f.state.ambiguous=true;
  f.state.readFails=true;
  await assert.rejects(f.store().stage(candidate,digest),/PUBLIC_CANDIDATE_STORAGE_UNKNOWN/);
  f.state.readFails=false;
  assert.deepEqual(await f.store().listCandidates(),[{digest,candidate}]);
});

test('recovery CLI uses Node 22 type stripping and rejects an explicitly empty digest',()=>{
  const script='tools/agent/recover-public-candidates.mjs';
  const help=spawnSync(process.execPath,['--experimental-strip-types',script,'--help'],{
    env:{},encoding:'utf8',timeout:15000,
  });
  assert.equal(help.error,undefined);
  assert.equal(help.status,0);
  assert.match(help.stdout,/node --experimental-strip-types tools\/agent\/recover-public-candidates\.mjs/);
  for (const args of [['--digest='],['--digest','']]) {
    const result=spawnSync(process.execPath,['--experimental-strip-types',script,...args],{
      env:{LEDGER_DATABASE_URL:'postgresql://fixture:fixture@127.0.0.1:1/fixture'},
      encoding:'utf8',timeout:15000,
    });
    assert.equal(result.error,undefined);
    assert.equal(result.status,2);
    assert.equal(result.stdout,'');
    assert.match(result.stderr,/PUBLIC_CANDIDATE_RECOVERY_FAILED: CANDIDATE_DIGEST/);
  }
});
