import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

for(const [script,archive] of [['extract.mjs','extraction-observation.jsonl'],['extract-nemotron.mjs','nim-ultra-observation.jsonl']]){
  const path=name=>fileURLToPath(new URL('../research/decision-slicing/'+name,import.meta.url));
  test(script+' accepts receipt bytes on stdin, not arbitrary file paths',()=>{
    const run=(args,input)=>spawnSync(process.execPath,[path(script),'--verify',...args],{input,encoding:'utf8',timeout:10000});
    const rejected=run([path(archive)],'');
    assert.notEqual(rejected.status,0);
    assert.match(rejected.stderr,/VERIFY_STDIN_ONLY/);
    const valid=run([],readFileSync(path(archive)));
    assert.equal(valid.status,0,valid.stderr);
    assert.match(valid.stdout,/EXTRACTION_READBACK_PASS/);
  });
}
