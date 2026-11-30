import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createHash} from 'node:crypto';
import {sourceReceiptFingerprint} from '../src/dreaming/source-batch-receipt.ts';
import {runPilot0} from '../src/dreaming/dry-run.ts';
import {parseModelIds} from '../src/mastra/gateways/provider-config.ts';

const keys=['A','a','10','2','é','e\u0301','\uE000','\u{10000}','\uD800','\uDC00'];
function legacy(value){
 if(Array.isArray(value))return '['+value.map(v=>legacy(v)).join(',')+']';
 if(value!==null&&typeof value==='object')return '{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+legacy(value[k])).join(',')+'}';
 return JSON.stringify(value);
}
const fingerprint=v=>'sha256:'+createHash('sha256').update(legacy(v)).digest('hex');

test('canonical receipt and Pilot0 hashes preserve original UTF-16 key order',()=>{
 const extra=Object.fromEntries(keys.map((key,i)=>[key,i]));
 for(const order of [keys,[...keys].reverse()]){
  const data=Object.fromEntries(order.map(key=>[key,extra[key]]));
  const receipt={nested:[data,extra],value:true};
  assert.equal(sourceReceiptFingerprint(receipt),fingerprint(receipt));
  const packet={schema:'theseus-evidence-packet-v1',packetId:'ordering',acceptedNewEvidence:false,coverage:{state:'COMPLETE',currentness:'CURRENT'},evidence:[],extra:data};
  assert.equal(runPilot0(packet).receipt.inputFingerprint,fingerprint(packet));
 }
});
test('model IDs retain original order independent of locale',()=>{
 assert.deepEqual(parseModelIds({data:[...keys,...keys].reverse().map(id=>({id}))}),[...keys].sort());
});
