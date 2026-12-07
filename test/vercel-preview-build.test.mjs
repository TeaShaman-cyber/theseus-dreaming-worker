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
    assert.equal(config.shouldAddHelpers,false);
    assert.deepEqual((await readdir(fn)).sort(),['.vc-config.json','index.cjs']);
    const result=execFileSync(process.execPath,['-e',`
      const http=require('node:http');
      const h=require('./index.cjs').default;
      if(typeof h!=='function') throw Error('HANDLER_MISSING');
      const getRes={statusCode:200,setHeader(){},end(s){this.body=s??'';}};
      (async()=>{
        await h({method:'GET',url:'/api/pilot'},getRes);
        const server=http.createServer((req,res)=>{void h(req,res);});
        await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
        try {
          const address=server.address();
          const response=await fetch('http://127.0.0.1:'+address.port+'/api/pilot?action=readback',{
            method:'POST',headers:{'content-type':'application/json'},body:'{"unexpected":true}',
          });
          const body=await response.json();
          console.log(JSON.stringify({
            get:{status:getRes.statusCode,body:JSON.parse(getRes.body)},
            post:{status:response.status,body},
          }));
        } finally {
          await new Promise((resolve,reject)=>server.close(error=>error?reject(error):resolve()));
        }
      })().catch(error=>{console.error(error);process.exitCode=1;});
    `],{cwd:fn,env:{VERCEL_ENV:'preview',LEDGER_DATABASE_URL:'fixture'},encoding:'utf8',timeout:10000});
    const resultBody=JSON.parse(result);
    assert.equal(resultBody.get.status,404);
    assert.equal(resultBody.get.body.code,'PREVIEW_ONLY');
    assert.equal(resultBody.post.status,400);
    assert.equal(resultBody.post.body.code,'PILOT_BODY_FIELDS');
    await assert.rejects(buildVercelPreview(out),{code:'EEXIST'});
  }finally{await rm(root,{recursive:true,force:true});}
});
