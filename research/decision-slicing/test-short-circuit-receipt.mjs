import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';

test('archived measurements cannot be rewritten consistently and accepted',()=>{
  const dir=mkdtempSync(join(tmpdir(),'receipt-'));
  try {
    const id='ash-original';
    const path=new URL('./short-circuit-observations/'+id+'.jsonl',import.meta.url);
    const run=file=>spawnSync(process.execPath,[new URL('./short-circuit-pilot.mjs',import.meta.url).pathname,'--verify',id,file],{encoding:'utf8'});
    assert.equal(run(path.pathname).status,0);
    const rows=readFileSync(path,'utf8').trim().split('\n').map(JSON.parse);
    const row=rows.find(r=>r.kind==='call');
    row.latencyMs+=1000;
    rows.at(-1).arms[row.arm].latencyMs+=1000;
    const forged=join(dir,'forged.jsonl');
    writeFileSync(forged,rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
    const result=run(forged);
    assert.notEqual(result.status,0,result.stdout);
    assert.match(result.stderr,/receipt digest mismatch/);
  } finally {rmSync(dir,{recursive:true,force:true});}
});
