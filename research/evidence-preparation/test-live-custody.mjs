import assert from 'node:assert/strict';
import {test} from 'node:test';
import {cpSync,mkdirSync,mkdtempSync,readFileSync,rmSync,symlinkSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync,spawnSync} from 'node:child_process';

const root=fileURLToPath(new URL('../../',import.meta.url));
function probe(swap){
  const dir=mkdtempSync(join(tmpdir(),'dw-evidence-live-'));
  try{
    const checkout=join(dir,'checkout'),out=join(dir,'out');
    mkdirSync(checkout);mkdirSync(out);
    for(const name of ['src','scripts','research/evidence-preparation']){
      mkdirSync(join(checkout,name,'..'),{recursive:true});
      cpSync(join(root,name),join(checkout,name),{recursive:true});
    }
    writeFileSync(join(checkout,'package.json'),'{"type":"module"}');
    writeFileSync(join(checkout,'.gitignore'),'node_modules\n');
    symlinkSync(join(root,'node_modules'),join(checkout,'node_modules'),'dir');
    const git=(...args)=>execFileSync('/usr/bin/git',args,{cwd:checkout,stdio:'pipe'});
    git('init','-q');git('add','.');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture');
    writeFileSync(join(out,'victim.jsonl'),'untouched\n');
    const preload=join(dir,'stub.mjs');
    writeFileSync(preload,`
      import {renameSync,symlinkSync} from 'node:fs';
      globalThis.fetch=async url=>{
        if(String(url).endsWith('/models'))return Response.json({data:[{id:'tencent/hy4-flash:free',pricing:{prompt:'0',completion:'0'}}]});
        if(String(url).endsWith('/chat/completions')){
          if(${swap}){renameSync('receipt.jsonl','original.jsonl');symlinkSync('victim.jsonl','receipt.jsonl');}
          Date.now=()=>1000;
          return Response.json({model:'tencent/hy4-flash:free',usage:{cost:0,total_tokens:10},choices:[{finish_reason:'stop',message:{content:JSON.stringify({premises:['A','B','C'].map((id,i)=>({id,state:'T',refs:['s'+(i+1)]}))})}}]});
        }
        throw new Error('unexpected network request');
      };
      Date.now=()=>100000;
    `);
    const r=spawnSync(process.execPath,['--experimental-strip-types','--import',preload,join(checkout,'research/evidence-preparation/pilot.mjs'),'--run','all-verified','receipt.jsonl'],{cwd:out,encoding:'utf8',timeout:15000});
    assert.ifError(r.error);
    assert.equal(r.status,0,r.stderr);
    return {victim:readFileSync(join(out,'victim.jsonl'),'utf8'),rows:readFileSync(join(out,swap?'original.jsonl':'receipt.jsonl'),'utf8').trim().split('\n').map(JSON.parse)};
  }finally{rmSync(dir,{recursive:true,force:true});}
}

test('renaming receipt during transport cannot redirect subsequent writes',()=>{
  const {victim,rows}=probe(true);
  assert.equal(victim,'untouched\n');
  assert.equal(rows.length,3);
  assert.equal(rows.at(-1).arms.raw.status,'VALIDATED');
});

test('wall clock rollback cannot make measured request duration negative',()=>{
  const {rows}=probe(false);
  assert.equal(rows.length,3);
  assert.ok(Number.isSafeInteger(rows[1].latencyMs)&&rows[1].latencyMs>=0);
  assert.equal(rows.at(-1).arms.raw.latencyMs,rows[1].latencyMs);
});
