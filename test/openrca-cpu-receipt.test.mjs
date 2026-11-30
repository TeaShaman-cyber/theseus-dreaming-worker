import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {score,makePayload,sha,orderFor} from '../research/openrca/comprehension.mjs';

test('hosted CPU answers independently replay against frozen JS oracle',()=>{
  const base=new URL('../research/runs/20261130-openrca-comprehension-cpu/',import.meta.url);
  const bytes=readFileSync(new URL('receipt.jsonl',base));
  assert.equal(sha(bytes),'14cb6878a995fe3ccccdf0093c6b7ef739731757c73a81f20083ab46f5ac84f7');
  const records=bytes.toString('utf8').trim().split('\n').map(JSON.parse);
  assert.equal(records[0].source_sha,'218dc2d67ddb5efd8a1adc6a7568ae6f2619864c');
  const cases=JSON.parse(readFileSync(new URL('../research/openrca/comprehension-fixtures.json',import.meta.url),'utf8'));
  const expected=cases.flatMap((f,i)=>orderFor(i).map(arm=>({f,arm})));
  const rows=records.slice(1,-1);
  assert.equal(rows.length,expected.length);
  const totals={verbose:{correct:0,exact:0,valid:0},compact:{correct:0,exact:0,valid:0}};
  for(const [i,row] of rows.entries()){
    const {f,arm}=expected[i];
    assert.equal(row.id,f.id);
    assert.equal(row.arm,arm);
    assert.equal(row.request_sha256,sha(JSON.stringify(makePayload(f,arm).messages)));
    const grade=score(f,row.finish==='stop'?row.raw:null);
    totals[arm].correct+=grade.correct;
    totals[arm].exact+=Number(grade.exact);
    totals[arm].valid+=Number(grade.status==='VALID');
  }
  const summary=JSON.parse(readFileSync(new URL('summary.json',base),'utf8')).result;
  for(const arm of Object.keys(totals)){
    for(const k of Object.keys(totals[arm])) assert.equal(totals[arm][k],summary.arms[arm][k]);
  }
});
