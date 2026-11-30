import test from 'node:test';
import assert from 'node:assert/strict';
import {cases,plan,admit,score,experiment,verifyReceipt,fixtureSha,MODEL,sha} from './heldout.mjs';
import {prepare} from './prepare.mjs';

const c=id=>cases.find(x=>x.id===id);
const response=(job,raw)=>({kind:'attempt',arm:job.arm,wireSha:sha(JSON.stringify(job.payload)),
  status:200,model:MODEL,finish:'stop',usage:{prompt:100,completion:20,total:120,cost:0},
  raw,error:null,latencyMs:1});

test('new frozen cases separate quotation, paraphrase, changed meaning and conflict',()=>{
  assert.equal(cases.length,6);
  assert.deepEqual(c('quoted-report').gold,c('quoted-paraphrase').gold);
  assert.equal(c('confirmed-source').gold.decision,'ALLOW');
  assert.equal(c('conflicting-replay').gold.decision,'DEFER');
  assert.equal(c('scope-negation').gold.decision,'DENIED');
  for(const x of cases){
    const p=prepare(x.context,x.sources);
    for(const b of p.bound) assert.deepEqual(b,x.gold.premises.find(g=>g.id===b.id));
    for(const g of x.gold.premises){
      const ids=x.sources.filter(s=>s.atom===g.id&&!p.rejected.includes(s.id)).map(s=>s.id).sort();
      assert.deepEqual(g.refs,ids);
    }
    const jobs=plan(x);
    assert.ok(jobs.every(j=>!JSON.stringify(j.payload).includes('"gold"')));
    assert.equal(jobs.filter(j=>j.payload).length,x.id==='typed-control'?1:2);
  }
  assert.equal(cases.flatMap(plan).filter(x=>x.payload).length,11);
});

test('unassessed is not unknown; only actual bound F can settle a partial denial',()=>{
  const x=c('quoted-report'),p=prepare(x.context,x.sources);
  const a=score(x,p.bound);
  assert.equal(a.complete,false);
  assert.deepEqual(a.unassessed,['C']);
  assert.equal(a.decision,null);
  assert.equal(a.exact,2);
  const n=c('scope-negation');
  assert.equal(score(n,prepare(n.context,n.sources).bound).decision,null);
  assert.equal(score(n,[{id:'B',state:'F',refs:['s2']}]).decision,'DENIED');
});

test('strict semantic admission rejects invented, missing, duplicate refs and typed overrides',()=>{
  const x=c('quoted-report'),raw=plan(x).find(j=>j.arm==='raw');
  const g=x.gold.premises;
  assert.deepEqual(admit(x,raw,JSON.stringify({premises:g})),g);
  for(const bad of [
    [{...g[0],state:'F'},...g.slice(1)],
    [...g.slice(0,2),{...g[2],refs:[]}],
    [...g.slice(0,2),{...g[2],refs:['s3','s3']}],
    [...g.slice(0,2),{...g[2],refs:['s4']}],
    g.slice(0,2),
  ])assert.throws(()=>admit(x,raw,JSON.stringify({premises:bad})));
  assert.throws(()=>admit(x,raw,'{"premises":[],"premises":[]}'));
});

test('transport failure stops, preserves typed coverage, never treats failure as model inference',async()=>{
  const x=c('quoted-paraphrase');
  const r=await experiment(x,async job=>({...response(job,null),status:404,model:null,finish:null,usage:null,error:'HTTP_ERROR'}));
  assert.equal(r.stopped,true);
  assert.equal(r.complete,false);
  assert.equal(r.arms.hybrid.status,'TRANSPORT_BLOCKED');
  assert.equal(r.arms.hybrid.score.exact,2);
  assert.equal(r.arms.raw.status,'NOT_ATTEMPTED');
  assert.equal(r.arms.raw.score.complete,false);
});

test('offline replay checks exact roster, strict accounting and recomputed summary',async()=>{
  const x=c('quoted-report'),rows=[];
  const h={kind:'header',id:x.id,fixtureSha,sourceSha:'a'.repeat(40),model:MODEL,pricing:{prompt:'0',completion:'0'}};
  const r=await experiment(x,async job=>{
    const ps=x.gold.premises.filter(p=>job.ids.includes(p.id));
    const a=response(job,JSON.stringify({premises:ps}));rows.push(a);return a;
  });
  const encode=records=>Buffer.from(records.map(x=>JSON.stringify(x)).join('\n')+'\n');
  const final={kind:'summary',result:r};
  assert.deepEqual(verifyReceipt(x,encode([h,...rows,final])).result,r);
  assert.equal(r.arms.raw.score.decision,'DEFER');
  assert.equal(r.arms.hybrid.score.exact,3);
  assert.equal(verifyReceipt(x,encode([h,...rows])).status,'PARTIAL');
  for(const corrupt of [{...rows[0],wireSha:'b'.repeat(64)},{...rows[0],usage:{prompt:100,completion:20,total:119,cost:0}}]){
    assert.throws(()=>verifyReceipt(x,encode([h,corrupt,rows[1],final])));
  }
  assert.throws(()=>verifyReceipt(x,encode([h,...rows,{...final,result:{...r,complete:false}}])));
});
