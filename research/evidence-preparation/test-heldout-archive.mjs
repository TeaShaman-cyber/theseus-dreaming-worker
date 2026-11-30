import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {cases,CPU_MODEL,sha,verifyReceipt} from './heldout.mjs';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';

test('frozen Phi4 archive replays all cases and independent aggregate controls',()=>{
  const base=new URL('../runs/20261130-heldout-premise-phi4/',import.meta.url);
  const bytes=name=>readFileSync(new URL(name,base));
  const manifest=bytes('SHA256SUMS');
  assert.equal(sha(manifest),'7bfb8c935db350482070774434933e1f007212b3696fe9b41e1275d0325ed628');
  const files=['memory.txt','disk.txt','model-runtime.sha256','time.txt','server-tail.txt',
    ...cases.flatMap(c=>[c.id+'.jsonl',c.id+'.summary.json'])];
  const lines=manifest.toString('utf8').trim().split('\n');
  assert.equal(lines.length,files.length);
  for(const name of files){
    const digest=sha(bytes(name));
    assert.ok(lines.includes(digest+'  '+name),name);
  }
  const totals=Object.fromEntries(['det','raw','hybrid'].map(a=>[a,{exact:0,decisions:0,calls:0,prompt:0,completion:0,total:0,latencyMs:0,valid:0,unsupported:0}]));
  for(const c of cases){
    const receipt=bytes(c.id+'.jsonl');
    const r=verifyReceipt(c,receipt,CPU_MODEL);
    assert.equal(r.status,'COMPLETE');
    assert.equal(r.sourceSha,'8c335672ff0464a559d10caff9fe27dcbfb8cbcd');
    assert.equal(JSON.stringify(r)+'\n',bytes(c.id+'.summary.json').toString('utf8'));
    const rows=receipt.toString('utf8').trim().split('\n').map(parseStrictModelJson);
    assert.equal(rows[0].runId,'46505067164');
    assert.equal(rows[0].runAttempt,'1');
    for(const [arm,a] of Object.entries(r.result.arms)){
      const t=totals[arm];
      t.exact+=a.score.exact;
      t.decisions+=Number(a.score.decisionExact);
      t.calls+=a.calls;
      t.valid+=Number(a.status==='VALIDATED');
      t.unsupported+=Number(a.score.unsupportedAllow);
    }
    for(const row of rows.slice(1,-1)){
      assert.equal(row.preflightTokens,row.usage.prompt);
      const t=totals[row.arm];
      for(const field of ['prompt','completion','total'])t[field]+=row.usage[field];
      t.latencyMs+=row.latencyMs;
    }
  }
  assert.deepEqual(totals,{
    det:{exact:12,decisions:1,calls:0,prompt:0,completion:0,total:0,latencyMs:0,valid:0,unsupported:0},
    raw:{exact:3,decisions:1,calls:6,prompt:2617,completion:239,total:2856,latencyMs:57056,valid:1,unsupported:0},
    hybrid:{exact:13,decisions:2,calls:5,prompt:1538,completion:1111,total:2649,latencyMs:164944,valid:1,unsupported:0},
  });
});
