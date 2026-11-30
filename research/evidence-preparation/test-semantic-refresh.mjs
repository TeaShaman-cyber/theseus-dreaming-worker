import test from 'node:test';
import assert from 'node:assert/strict';
import {fixtures} from './semantic-refresh-fixtures.mjs';
import {Refresh,report} from './semantic-refresh.mjs';

const find=id=>fixtures.find(f=>f.id===id);
const interpret=(f)=>req=>structuredClone(f.gold.find(p=>p.id===req.atom));
const apply=(r,id)=>{const f=find(id);return r.apply(f,interpret(f));};

test('exact local reuse does not invalidate unrelated or typed-only changes',()=>{
  const r=new Refresh('local');
  assert.equal(apply(r,'initial').requests,2);
  assert.equal(apply(r,'unchanged').requests,0);
  assert.equal(apply(r,'unrelated-revision').requests,0);
  const x=apply(r,'typed-only-change');
  assert.equal(x.requests,0);
  assert.equal(x.decision,'DENIED');
});
test('new counterevidence invalidates even if all old source bytes match',()=>{
  const local=new Refresh('local'), cited=new Refresh('cited');
  for(const r of [local,cited]){
    apply(r,'initial');apply(r,'typed-only-change');
  }
  const exact=apply(local,'new-counterevidence'), unsafe=apply(cited,'new-counterevidence');
  assert.equal(exact.requests,1);
  assert.deepEqual(exact.premises.find(p=>p.id==='A'),{id:'A',state:'U',refs:['a1','a2']});
  assert.equal(unsafe.staleHits,1);
  assert.equal(unsafe.rejected,1);
  assert.equal(unsafe.premises.some(p=>p.id==='A'),false);
});
test('missing graph edge and noncurrent coverage cannot reuse interpretations',()=>{
  for(const id of ['missing-graph-edge','partial-coverage','stale-coverage','wrong-graph-revision']){
    const r=new Refresh('local');
    apply(r,'initial');
    const blocked=r.apply(find(id),()=>{throw Error('must not interpret');});
    assert.equal(blocked.status,'BLOCKED');
    assert.equal(blocked.requests,0);
    assert.deepEqual(blocked.premises,[]);
    assert.equal(apply(r,'initial').requests,2);
  }
});
test('exact time and every interpretation version are bound to reuse',()=>{
  const r=new Refresh('local');
  apply(r,'graph-restored');
  for(const id of ['extractor-version','prompt-version','model-version','query-version','runtime-version','freshness-inclusive-boundary']){
    assert.equal(apply(r,id).requests,2,id);
  }
  const expired=apply(r,'expired');
  assert.equal(expired.requests,0);
  assert.equal(expired.decision,'DEFER');
  assert.deepEqual(expired.premises.map(p=>p.state),['U','U','U']);
});
test('rejected responses do not enter cache; caller cannot mutate cache',()=>{
  const r=new Refresh('local'),f=find('initial');
  const rejected=r.apply(f,req=>({id:req.atom,state:'T',refs:['wrong']}));
  assert.equal(rejected.rejected,2);
  assert.equal(rejected.premises.length,1);
  const admitted=r.apply(f,interpret(f));
  assert.equal(admitted.requests,2);
  admitted.premises[0].state='F';
  const again=r.apply(f,()=>{throw Error('must reuse');});
  assert.deepEqual(again.premises,f.gold);
});
test('full and exact reuse arms match manual labels at every complete snapshot',()=>{
  const r=report();
  assert.equal(r.snapshots,26);
  assert.equal(r.arms.full.goldMismatches,0);
  assert.equal(r.arms.whole.goldMismatches,0);
  assert.equal(r.arms.local.goldMismatches,0);
  assert.equal(r.arms.local.staleHits,0);
  assert.ok(r.arms.local.requests<r.arms.whole.requests);
  assert.ok(r.arms.cited.staleHits>0);
});
test('graph scope and per-atom binding matter even when the source ID set is unchanged',()=>{
  const f=find('initial'),r=new Refresh('local');
  r.apply(f,interpret(f));
  const swapped=structuredClone(f);
  swapped.graph.links=[['A','b1'],['B','a1'],['C','c1']];
  assert.equal(r.apply(swapped,()=>{throw Error('must block');}).status,'BLOCKED');
  const wrongSubject=structuredClone(f);
  wrongSubject.graph.subject='unrelated';
  assert.equal(r.apply(wrongSubject,()=>{throw Error('must block');}).status,'BLOCKED');
  const duplicate=structuredClone(f);
  duplicate.graph.links=[['A','a1'],['A','a1'],['B','b1'],['C','c1']];
  assert.equal(r.apply(duplicate,()=>{throw Error('must block');}).status,'BLOCKED');
});
test('admission checks artifact binding, not semantic truth; gold is absent from requests',()=>{
  const r=new Refresh('local'),f=find('initial');
  const answer=r.apply(f,req=>{
    assert.deepEqual(Object.keys(req).sort(),['atom','context','identity','question','sources']);
    return {id:req.atom,state:'F',refs:req.sources.map(s=>s.id).sort()};
  });
  assert.equal(answer.rejected,0);
  assert.notDeepEqual(answer.premises,f.gold);
  assert.equal(r.apply(f,()=>{throw Error('same request');}).requests,0);
});
test('new counterevidence can revoke an allow without changing any old citation',()=>{
  const first=structuredClone(find('graph-restored'));
  first.sources.find(s=>s.id==='c1').status='passed';
  first.gold.find(p=>p.id==='C').state='T';
  const after=structuredClone(first);
  const added=find('new-counterevidence').sources.find(s=>s.id==='a2');
  after.sources.push(added);
  after.graph.refs.push('a2');
  after.graph.links.push(['A','a2']);
  after.gold[0]={id:'A',state:'U',refs:['a1','a2']};
  const r=new Refresh('local');
  assert.equal(r.apply(first,interpret(first)).decision,'ALLOW');
  const next=r.apply(after,interpret(after));
  assert.equal(next.requests,1);
  assert.equal(next.decision,'DEFER');
});
test('a different interpretation version can change a schema-valid answer with the same refs',()=>{
  const f=find('graph-restored'),after=structuredClone(f);
  after.identity.model='scripted-model/different';
  // This is a scripted behavioral change, not a new factual gold label.
  const call=req=>({id:req.atom,state:'U',refs:req.sources.map(s=>s.id).sort()});
  const local=new Refresh('local'),cited=new Refresh('cited'),full=new Refresh('full');
  for(const r of [local,cited,full])r.apply(f,interpret(f));
  const baseline=full.apply(after,call);
  assert.deepEqual(local.apply(after,call).premises,baseline.premises);
  const stale=cited.apply(after,call);
  assert.equal(stale.rejected,0);
  assert.equal(stale.staleHits,2);
  assert.notDeepEqual(stale.premises,baseline.premises);
});

test('exact frozen semantic refresh archive replays',async()=>{
  const {readFileSync}=await import('node:fs');
  const {createHash}=await import('node:crypto');
  const data=readFileSync(new URL('../runs/20261201-semantic-refresh/result.json',import.meta.url));
  assert.equal(createHash('sha256').update(data).digest('hex'),'f54c4e52e096a719f9312afdd26b260e6b2469087e893f19566845dfdcc990b0');
  assert.equal(JSON.stringify(report(),null,2)+'\n',data.toString('utf8'));
});
