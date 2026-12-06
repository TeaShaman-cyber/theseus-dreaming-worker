import assert from 'node:assert/strict';
import test from 'node:test';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { buildVercelPreview } from '../tools/build/build-vercel-preview.mjs';

test('the actual bundled pilot starts outside the repository without installed dependencies',async()=>{
  const root=await mkdtemp(join(tmpdir(),'dw-preview-'));
  try{
    const out=join(root,'output');
    await buildVercelPreview(out);
    assert.deepEqual(JSON.parse(await readFile(join(out,'config.json'),'utf8')),{version:3});
    assert.deepEqual(await readdir(join(out,'functions/api')),['pilot.func']);
    const fn=join(out,'functions/api/pilot.func');
    const config=JSON.parse(await readFile(join(fn,'.vc-config.json'),'utf8'));
    assert.equal(config.runtime,'nodejs22.x');
    assert.equal(config.maxDuration,300);
    assert.deepEqual(config.regions,['fra1']);
    assert.equal(config.handler,'index.cjs');
    assert.deepEqual((await readdir(fn)).sort(),['.vc-config.json','index.cjs']);
    const result=execFileSync(process.execPath,['-e',`
      const h=require('./index.cjs').default;
      if(typeof h!=='function') throw Error('HANDLER_MISSING');
      const res={setHeader(){},end(s){console.log(JSON.stringify({status:this.statusCode,body:JSON.parse(s)}))}};
      h({method:'GET',url:'/api/pilot'},res);
    `],{cwd:fn,env:{VERCEL_ENV:'preview'},encoding:'utf8',timeout:5000});
    assert.equal(JSON.parse(result).status,404);
    assert.equal(JSON.parse(result).body.code,'PREVIEW_ONLY');
    await assert.rejects(buildVercelPreview(out),{code:'EEXIST'});
  }finally{await rm(root,{recursive:true,force:true});}
});
