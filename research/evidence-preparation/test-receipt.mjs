import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

test('archive rejects coordinated usage and latency tampering',()=>{
  const dir=mkdtempSync(join(tmpdir(),'evidence-'));
  try {
    const id='all-verified';
    const path=new URL('./observations/'+id+'.jsonl',import.meta.url);
    const run=file=>spawnSync(process.execPath,['--experimental-strip-types',fileURLToPath(new URL('./pilot.mjs',import.meta.url)),'--verify',id,file],{encoding:'utf8'});
    assert.equal(run(fileURLToPath(path)).status,0);
    const rows=readFileSync(path,'utf8').trim().split('\n').map(JSON.parse);
    const row=rows.find(r=>r.arm==='raw');
    row.tokens+=100;row.latencyMs+=1000;
    rows.at(-1).arms.raw.tokens+=100;rows.at(-1).arms.raw.latencyMs+=1000;
    const forged=join(dir,'forged.jsonl');
    writeFileSync(forged,rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
    const result=run(forged);
    assert.notEqual(result.status,0,result.stdout);
    assert.match(result.stderr,/receipt digest mismatch/);
  } finally {rmSync(dir,{recursive:true,force:true});}
});
