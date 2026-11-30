import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

for(const script of ['source-native-browse-probe','pooled-native-refresh-probe','three-stage-native-probe']){
 test(script+' rejects a caller-selected handler checkout',()=>{
  const file=fileURLToPath(new URL('../qa/'+script+'.mjs',import.meta.url));
  const r=spawnSync(process.execPath,[file,'../other-checkout','nonexistent.json'],{encoding:'utf8',timeout:10000});
  assert.ifError(r.error);
  assert.notEqual(r.status,0);
  assert.match(r.stderr,/NATIVE_CHECKOUT_ONLY/);
 });
}
