import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {cleanExecutionSha} from './source-custody.mjs';

test('future model execution requires clean tracked and untracked source',()=>{
  const root=mkdtempSync(join(tmpdir(),'dw-source-custody-'));
  const git=(...args)=>execFileSync('/usr/bin/git',args,{cwd:root,encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim();
  const source=join(root,'source.mjs');
  try{
    git('init','-q');
    writeFileSync(source,'export const value=1;\n');
    git('add','source.mjs');
    git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture');
    const savedPath=process.env.PATH;
    try{
      process.env.PATH=root;
      assert.equal(cleanExecutionSha(root),git('rev-parse','HEAD'));
    }finally{
      if(savedPath===undefined)delete process.env.PATH;
      else process.env.PATH=savedPath;
    }
    writeFileSync(source,'export const value=2;\n');
    assert.throws(()=>cleanExecutionSha(root),/dirty execution checkout/);
    git('add','source.mjs');
    assert.throws(()=>cleanExecutionSha(root),/dirty execution checkout/);
    git('reset','--hard','HEAD');
    writeFileSync(join(root,'untracked.mjs'),'export {};\n');
    assert.throws(()=>cleanExecutionSha(root),/dirty execution checkout/);
    rmSync(join(root,'untracked.mjs'));
    assert.equal(cleanExecutionSha(root),git('rev-parse','HEAD'));
  }finally{rmSync(root,{recursive:true,force:true});}
});
