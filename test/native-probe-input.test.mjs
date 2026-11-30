import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

for(const script of ['source-native-browse-probe','pooled-native-refresh-probe','three-stage-native-probe']){
 test(script+' rejects a caller-selected handler checkout',()=>{
  const file=fileURLToPath(new URL('../qa/'+script+'.mjs',import.meta.url));
  const r=spawnSync(process.execPath,[file,'../other-checkout','nonexistent.json'],{encoding:'utf8',timeout:10000});
  assert.ifError(r.error);
  assert.notEqual(r.status,0);
  assert.match(r.stderr,/NATIVE_CHECKOUT_ONLY/);
 });
}

test('direct child invocation never imports a caller-selected module',async()=>{
 const {mkdtempSync,mkdirSync,writeFileSync,existsSync,rmSync}=await import('node:fs');
 const {join}=await import('node:path');
 const {tmpdir}=await import('node:os');
 const dir=mkdtempSync(join(tmpdir(),'dw-native-child-test-'));
 try{
  const fixture=join(dir,'fixture.json');
  const marker=join(dir,'imported');
  writeFileSync(fixture,JSON.stringify({producer_commit:'3b7b5360050cc2ecdcb60f485a657f2b763751e4'}));
  mkdirSync(join(dir,'functions/router'),{recursive:true});
  writeFileSync(join(dir,'functions/router/handler.mjs'),'import {writeFileSync} from "node:fs"; writeFileSync('+JSON.stringify(marker)+',"imported"); throw new Error("synthetic import witness");');
  const script=fileURLToPath(new URL('../qa/three-stage-native-probe.mjs',import.meta.url));
  const r=spawnSync(process.execPath,[script,'child',fixture,dir],{encoding:'utf8',timeout:10000,env:{...process.env,LEDGER_DATABASE_URL:'postgresql://127.0.0.1:1/dreaming_worker_contract'}});
  assert.ifError(r.error);
  assert.notEqual(r.status,0);
  assert.equal(existsSync(marker),false,'untrusted module executed');
  assert.match(r.stderr,/NATIVE_CHECKOUT_ONLY/);
 }finally{rmSync(dir,{recursive:true,force:true});}
});

for(const script of ['pooled-native-refresh-probe','three-stage-native-probe']){
 test(script+' rejects fixture file arguments before opening any checkout',()=>{
  const file=fileURLToPath(new URL('../qa/'+script+'.mjs',import.meta.url));
  const r=spawnSync(process.execPath,[file,'.qa-session-search-native','nonexistent.json'],{input:'{}',encoding:'utf8',timeout:10000});
  assert.ifError(r.error);
  assert.notEqual(r.status,0);
  assert.match(r.stderr,/FIXTURE_STDIN_ONLY/);
 });
}

test('three-stage fixture is validated from stdin before opening any checkout',()=>{
 const file=fileURLToPath(new URL('../qa/three-stage-native-probe.mjs',import.meta.url));
 const r=spawnSync(process.execPath,[file,'.qa-session-search-native'],{input:'{"producer_commit":"not-the-pinned-producer"}',encoding:'utf8',timeout:10000});
 assert.ifError(r.error);
 assert.notEqual(r.status,0);
 assert.match(r.stderr,/3b7b5360050cc2ecdcb60f485a657f2b763751e4/);
});

test('sequential fixture is parsed from stdin before opening any checkout',()=>{
 const file=fileURLToPath(new URL('../qa/pooled-native-refresh-probe.mjs',import.meta.url));
 const r=spawnSync(process.execPath,[file,'.qa-session-search-native','--sequential'],{input:'not-json',encoding:'utf8',timeout:10000});
 assert.ifError(r.error);
 assert.notEqual(r.status,0);
 assert.match(r.stderr,/SyntaxError/);
});
