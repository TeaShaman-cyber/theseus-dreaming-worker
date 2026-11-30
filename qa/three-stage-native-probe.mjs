import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createNativeRuntime } from './native-probe-runtime.mjs';
// Use the npm CLI shipped with the explicitly selected Node distribution.
const npmCli=resolve(dirname(process.execPath),'../lib/node_modules/npm/bin/npm-cli.js');
const pinned='94279cd75cc00ca356d237e9451f647e92cb7b15';
assert.equal(process.argv[2],'.qa-session-search-native','NATIVE_CHECKOUT_ONLY');
assert.equal(process.argv.length,4);
const fixturePath=resolve(process.argv[3]);
const fixture=JSON.parse(readFileSync(fixturePath,'utf8'));
assert.equal(fixture.producer_commit,'3b7b5360050cc2ecdcb60f485a657f2b763751e4');
const {store,run,makeInput,getCalls}=createNativeRuntime('three-stage-native-v1');
const source=fileURLToPath(new URL('../.qa-session-search-native',import.meta.url));
assert.equal(realpathSync(source),source,'NATIVE_CHECKOUT_SYMLINK');
assert.equal(execFileSync('/usr/bin/git',['rev-parse','HEAD'],{cwd:source,encoding:'utf8'}).trim(),pinned);
// Archive tracked bytes only. Never import from an existing dependency symlink.
const root=mkdtempSync(join(tmpdir(),'dw-native-handlers-'));
try{
 const archive=execFileSync('/usr/bin/git',['archive',pinned],{cwd:source,maxBuffer:128*1024*1024});
 execFileSync('/usr/bin/tar',['-x','-C',root],{input:archive});
 const functions=join(root,'functions');
 const lock=readFileSync(join(functions,'package-lock.json'));
 execFileSync(process.execPath,[npmCli,'ci','--ignore-scripts','--offline','--no-audit','--no-fund'],{cwd:functions,stdio:['ignore','ignore','pipe'],timeout:120000});
 assert.deepEqual(readFileSync(join(functions,'package-lock.json')),lock);
 execFileSync(process.execPath,[npmCli,'ls','--all','--json'],{cwd:functions,maxBuffer:8*1024*1024});
 // Only the parent constructs this entrypoint, inside its private pinned archive.
 // The child imports fixed sibling modules and receives JSON data, never a module path.
 const childFile=join(root,'dw-native-child.mjs');
 const runtimeUrl=new URL('./native-probe-runtime.mjs',import.meta.url).href;
 writeFileSync(childFile,[
  "import {readFileSync} from 'node:fs';",
  "import {makeRouterHandler} from './functions/router/handler.mjs';",
  "import {makeShardHandler} from './functions/shard/handler.mjs';",
  'import {runNativeChild} from '+JSON.stringify(runtimeUrl)+';',
  'console.log(JSON.stringify(await runNativeChild(JSON.parse(readFileSync(0,"utf8")),makeRouterHandler,makeShardHandler)));',
 ].join('\n'),{flag:'wx',mode:0o600});
 const pids=new Set([process.pid]);
 function isolated(input,stage,budget,expectedCalls){
  const child=spawnSync(process.execPath,[childFile],{input:JSON.stringify({input,stage,budget,fixture:fixture[stage]}),encoding:'utf8',timeout:45000,maxBuffer:4*1024*1024});
  assert.ifError(child.error);
  assert.equal(child.status,0,child.stderr+child.stdout);
  const result=JSON.parse(child.stdout);
  assert.ok(!pids.has(result.pid),'expected fresh process');
  pids.add(result.pid);
  assert.equal(result.calls,expectedCalls);
  return result.result;
 }
 const first=makeInput(fixture.first),empty=makeInput(fixture.empty),last=makeInput(fixture.last);
 const rootReceipt=await store.initialize(first);
 assert.equal(rootReceipt.status,'ACKNOWLEDGED');
 first.previousCheckpoint=rootReceipt.receipt.receiptFingerprint;
 const firstDone=isolated(first,'first',4,4);
 assert.equal(firstDone.status,'ACKNOWLEDGED');
 empty.previousCheckpoint=firstDone.run.receipt.receiptFingerprint;
 const deny=async()=>{throw Error('No work expected');};
 const noWorkCycle=await run(empty,deny,store,0);
 assert.equal(noWorkCycle.status,'NO_SELECTED_WORK');
 assert.equal(getCalls(),0);
 assert.deepEqual(await store.readTip(empty),firstDone.run.receipt);
 const emptyDone=await store.acknowledgeNoWork(empty);
 assert.equal(emptyDone.status,'ACKNOWLEDGED');
 assert.equal(emptyDone.receipt.attemptedPasses,0);
 assert.deepEqual(await store.readTip(empty),emptyDone.receipt);
 assert.equal((await store.acknowledgeNoWork(empty)).status,'ALREADY_ACKNOWLEDGED');
 last.previousCheckpoint=firstDone.run.receipt.receiptFingerprint;
 assert.equal(isolated(last,'last',4,0).status,'CONFLICT');
 last.previousCheckpoint=emptyDone.receipt.receiptFingerprint;
 assert.equal(isolated(last,'last',2,2).status,'BUDGET_EXHAUSTED');
 assert.deepEqual(await store.readTip(last),emptyDone.receipt);
 const lastDone=isolated(last,'last',2,2);
 assert.equal(lastDone.status,'ACKNOWLEDGED');
 assert.equal(lastDone.run.receipt.previousCheckpoint,emptyDone.receipt.receiptFingerprint);
 assert.deepEqual(await store.readTip(last),lastDone.run.receipt);
 const replay=isolated(last,'last',0,0);
 assert.equal(replay.status,'ALREADY_ACKNOWLEDGED');
 assert.deepEqual(replay.run.receipt,lastDone.run.receipt);
 assert.equal(pids.size,6);
 console.log('THREE_STAGE_NATIVE_PG_PASS first=2 empty=0 last=2 synthetic_calls=4+0+4 fresh_children=5 locked_dependencies=clean_archive_npm_ci stale_parent=blocked replay_calls=0 external_inference=0');
}finally{
 rmSync(root,{recursive:true,force:true});
}
