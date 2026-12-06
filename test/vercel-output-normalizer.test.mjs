import assert from 'node:assert/strict';
import test from 'node:test';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { normalizeVercelOutput } from '../tools/build/normalize-vercel-output.mjs';

async function fixture(runtime='nodejs22.x'){
  const root=await mkdtemp(join(tmpdir(),'vercel-output-'));
  const fn=join(root,'functions','api','pilot.ts.func');
  await mkdir(join(fn,'api'),{recursive:true});
  await writeFile(join(fn,'api','pilot.js'),'export default function handler() {}');
  await writeFile(join(fn,'.vc-config.json'),JSON.stringify({
    handler:'api/pilot.js',runtime,launcherType:'Nodejs',shouldAddHelpers:true,maxDuration:300,
  }));
  await writeFile(join(root,'config.json'),JSON.stringify({version:3,framework:{slug:'vite'}}));
  await writeFile(join(root,'builds.json'),'diagnostic only');
  await mkdir(join(root,'diagnostics'));
  await writeFile(join(root,'diagnostics','project.json'),'diagnostic only');
  return root;
}

test('normalizer preserves only the established /api/pilot Build Output API function',async()=>{
  const root=await fixture();
  try{
    const result=await normalizeVercelOutput(root);
    assert.deepEqual(result,{
      functionPath:'functions/api/pilot.func',
      handler:'api/pilot.js',
      runtime:'nodejs22.x',
      regions:['fra1'],
      maxDuration:300,
    });
    const config=JSON.parse(await readFile(join(root,'config.json'),'utf8'));
    assert.deepEqual(config,{version:3});
    const functionConfig=JSON.parse(await readFile(join(root,'functions/api/pilot.func/.vc-config.json'),'utf8'));
    assert.deepEqual(functionConfig.regions,['fra1']);
    assert.equal(await readFile(join(root,'functions/api/pilot.func/api/pilot.js'),'utf8'),'export default function handler() {}');
    await assert.rejects(readFile(join(root,'builds.json')),/ENOENT/);
    await assert.rejects(readFile(join(root,'diagnostics/project.json')),/ENOENT/);
  }finally{await rm(root,{recursive:true,force:true});}
});

test('normalizer rejects an unexpected runtime before moving the function',async()=>{
  const root=await fixture('nodejs26.x');
  try{
    await assert.rejects(normalizeVercelOutput(root),/VERCEL_PILOT_FUNCTION_CONFIG/);
    await readFile(join(root,'functions/api/pilot.ts.func/.vc-config.json'),'utf8');
  }finally{await rm(root,{recursive:true,force:true});}
});

test('normalizer refuses a missing handler rather than deploying a broken route',async()=>{
  const root=await fixture();
  try{
    const path=join(root,'functions/api/pilot.ts.func/.vc-config.json');
    const config=JSON.parse(await readFile(path,'utf8'));
    config.handler='api/missing.js';
    await writeFile(path,JSON.stringify(config));
    await assert.rejects(normalizeVercelOutput(root),/VERCEL_PILOT_HANDLER_MISSING/);
  }finally{await rm(root,{recursive:true,force:true});}
});
