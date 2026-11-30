import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {score, orderFor, usageOf, makePayload} from '../research/openrca/comprehension.mjs';

const fixture={id:'one',questions:[{id:'q1',text:'Value?'},{id:'q2',text:'Absent?'}],gold:{q1:0,q2:null},verbose:'[]',compact:'{"cards":[]}'};
test('scores strict JSON without treating absent as null or false as zero',()=>{
  assert.equal(score(fixture,'{"q1":0,"q2":null}').correct,2);
  assert.equal(score(fixture,'{"q1":false,"q2":null}').correct,1);
  assert.equal(score(fixture,'{"q1":0}').correct,0);
  assert.equal(score(fixture,'{"q1":1,"q1":0,"q2":null}').correct,0);
  assert.equal(score(fixture,'{"q1":0,"q2":null,"q3":0}').correct,0);
});
test('alternates independent format order and never sends gold',()=>{
  assert.deepEqual(orderFor(0),['verbose','compact']);
  assert.deepEqual(orderFor(1),['compact','verbose']);
  const a=makePayload(fixture,'verbose'),b=makePayload(fixture,'compact');
  assert.deepEqual(a.messages[0],b.messages[0]);
  assert.equal(a.max_tokens,512);
  assert.equal(a.stream,false);
  assert.equal(a.temperature,0);
  assert.ok(!JSON.stringify(a).includes('"gold"'));
  assert.ok(!JSON.stringify(b).includes('"gold"'));
});
test('rejects unknown, inconsistent or nonzero accounting',()=>{
  assert.deepEqual(usageOf({prompt_tokens:2,completion_tokens:3,total_tokens:5,cost:0}),{prompt:2,completion:3,total:5,cost:0});
  for(const u of [{prompt_tokens:2,completion_tokens:3,total_tokens:5},{prompt_tokens:2,completion_tokens:3,total_tokens:4,cost:0},{prompt_tokens:2,completion_tokens:3,total_tokens:5,cost:0.1},{prompt_tokens:false,completion_tokens:3,total_tokens:3,cost:0}]){
    assert.equal(usageOf(u),null);
  }
});

test('incomplete and rejected arms remain distinguishable',async()=>{
  const {summarize,MODEL}=await import('../research/openrca/comprehension.mjs');
  const attempt={arm:'verbose',status:200,model:MODEL,usage:{prompt:2,completion:3,total:5,cost:0},error:null,finish:'stop',raw:'{"q1":0,"q2":null}',latencyMs:1};
  const partial=summarize(fixture,[attempt]);
  assert.equal(partial.complete,false);
  assert.equal(partial.arms.verbose.score.exact,true);
  const rejected=summarize(fixture,[attempt,{...attempt,arm:'compact',finish:'length'}]);
  assert.equal(rejected.complete,true);
  assert.equal(rejected.arms.compact.status,'OUTPUT_REJECTED');
  assert.equal(rejected.arms.compact.score.correct,0);
  const blocked=summarize(fixture,[attempt,{...attempt,arm:'compact',usage:null}]);
  assert.equal(blocked.complete,false);
  assert.equal(blocked.arms.compact.status,'TRANSPORT_BLOCKED');
});

test('alternate model is explicit and original frozen requests are unchanged',async()=>{
  const {MODEL,ALTERNATE_MODEL,makePayload,summarize}=await import('../research/openrca/comprehension.mjs');
  const a=makePayload(fixture,'verbose'),b=makePayload(fixture,'verbose',ALTERNATE_MODEL);
  assert.equal(a.model,MODEL);
  assert.equal(b.model,'stepfun/step-3.7-flash:free');
  assert.deepEqual({...b,model:MODEL},a);
  assert.throws(()=>makePayload(fixture,'verbose','unapproved-paid-model'));
  const attempt={arm:'verbose',status:200,model:ALTERNATE_MODEL,usage:{prompt:2,completion:3,total:5,cost:0},error:null,finish:'stop',raw:'{"q1":0,"q2":null}',latencyMs:1};
  assert.equal(summarize(fixture,[attempt],ALTERNATE_MODEL).arms.verbose.score.exact,true);
  assert.equal(summarize(fixture,[attempt],MODEL).arms.verbose.status,'TRANSPORT_BLOCKED');
});

test('CPU and API requests preserve the exact same messages for all twelve arms',()=>{
  const root=new URL('../research/openrca/',import.meta.url);
  const cases=JSON.parse(readFileSync(new URL('comprehension-fixtures.json',root),'utf8'));
  const rows=JSON.parse(execFileSync('python3',['-B','-c','import json; from cpu_comprehension import fixtures, requests; print(json.dumps(requests(fixtures())))'],{cwd:root,encoding:'utf8'}));
  assert.equal(rows.length,12);
  for(const [i,c] of cases.entries()){
    for(const [j,arm] of orderFor(i).entries()){
      const row=rows[2*i+j];
      assert.equal(row.id,c.id);
      assert.equal(row.arm,arm);
      assert.deepEqual(row.messages,makePayload(c,arm).messages);
    }
  }
});
