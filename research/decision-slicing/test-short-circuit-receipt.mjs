import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const script=fileURLToPath(new URL('./short-circuit-pilot.mjs',import.meta.url));
const run=(id,input,args=[])=>spawnSync(process.execPath,[script,'--verify',id,...args],{input,encoding:'utf8',timeout:10000});
for(const id of ['ash-original','ash-changed','birch-original','birch-changed']){
 test(id+' accepts exact historical bytes only on stdin',()=>{
  const path=new URL('./short-circuit-observations/'+id+'.jsonl',import.meta.url);
  const bytes=readFileSync(path);
  const rejected=run(id,'',[fileURLToPath(path)]);
  assert.notEqual(rejected.status,0);
  assert.match(rejected.stderr,/VERIFY_STDIN_ONLY/);
  const actual=run(id,bytes);
  assert.equal(actual.status,0,actual.stderr);
 });
}
test('archived measurements cannot be rewritten consistently and accepted',()=>{
 const id='ash-original';
 const rows=readFileSync(new URL('./short-circuit-observations/'+id+'.jsonl',import.meta.url),'utf8').trim().split('\n').map(JSON.parse);
 const row=rows.find(r=>r.kind==='call');
 row.latencyMs+=1000;
 rows.at(-1).arms[row.arm].latencyMs+=1000;
 const result=run(id,rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
 assert.notEqual(result.status,0,result.stdout);
 assert.match(result.stderr,/receipt digest mismatch/);
});
