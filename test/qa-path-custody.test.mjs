import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdtempSync,writeFileSync,rmSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const root=fileURLToPath(new URL('../',import.meta.url));
function witness(command,script,args=[]){
 const dir=mkdtempSync(join(tmpdir(),'dw-qa-path-'));
 try{
  const marker=join(dir,'unexpected-execution');
  writeFileSync(join(dir,command),'#!/bin/sh\nprintf executed > "$DW_PATH_WITNESS"\nexit 9\n',{mode:0o700});
  const r=spawnSync(process.execPath,['--experimental-strip-types',join(root,script),...args],{
   cwd:root,encoding:'utf8',timeout:15000,env:{...process.env,PATH:dir+':'+process.env.PATH,DW_PATH_WITNESS:marker},
  });
  assert.ifError(r.error);
  assert.equal(existsSync(marker),false,'untrusted PATH executable invoked');
  assert.equal(r.status,0,r.stderr);
 }finally{rmSync(dir,{recursive:true,force:true});}
}

test('repo inventory never executes a git executable from an injected PATH',()=>{
 witness('git','scripts/verify-repo.mjs');
});
test('research JSON guard never executes a Python executable from an injected PATH',()=>{
 witness('python3','research/model-pool/quality/test-handles.mjs');
});
test('JSON conformance tool rejects caller-selected corpus paths',()=>{
 const r=spawnSync(process.execPath,['--experimental-strip-types',join(root,'tools/dev/json-conformance.mjs'),'not-the-pinned-corpus'],{cwd:root,encoding:'utf8',timeout:10000});
 assert.notEqual(r.status,0);
 assert.match(r.stderr,/PINNED_CORPUS_ONLY/);
});
