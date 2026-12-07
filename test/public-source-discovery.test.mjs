import assert from 'node:assert/strict';
import test from 'node:test';
import { discoverPublicPacket, publicIssueVersions } from '../src/dreaming/public-source-discovery.ts';
import { preparePublicAdmission } from '../src/dreaming/public-packet.ts';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';

const repos=['theseus-research','theseus-model-usage-lab'];
const ref=(repo,n)=>'https://github.com/TeaShaman-cyber/'+repo+'/issues/'+n;
function row(repo,n,extra={}){
  return {number:n,html_url:ref(repo,n),title:'Research: fixture',body:'Public observation '+n,updated_at:'2026-12-05T12:00:00Z',comments:0,...extra};
}
function fixture({reverse=false,override,privateRepo=false}={}){
  const calls=[];
  const fetchImpl=async(url,init)=>{
    calls.push(url);
    assert.equal(new URL(url).origin,'https://api.github.com');
    assert.equal(init.method,'GET');assert.equal(init.redirect,'error');
    assert.equal(new Headers(init.headers).has('authorization'),false);
    const {pathname,searchParams}=new URL(url);
    const repo=pathname.split('/')[3];
    assert.ok(repos.includes(repo));
    const result=override?.(pathname,repo);
    if(result)return result;
    let body;
    if(pathname.endsWith('/comments')){
      assert.equal(searchParams.get('per_page'),'1');
      body=[{html_url:ref(repo,2)+'#issuecomment-41',body:'Follow-up evidence',updated_at:'2026-12-05T12:00:00Z'}];
    }else if(pathname.endsWith('/issues')){
      body=[row(repo,9,{html_url:ref(repo,9).replace('/issues/','/pull/'),pull_request:{}}),row(repo,8,{title:'Maintenance'}),row(repo,7,{body:' '}),row(repo,3),row(repo,2,{comments:1})];
      if(reverse)body.reverse();
    }else body={full_name:'TeaShaman-cyber/'+repo,private:privateRepo&&repo===repos[0]};
    return Response.json(body);
  };
  return {calls,fetchImpl};
}
test('bounded discovery deterministically emits unaccepted diverse hashed public evidence',async()=>{
  const a=fixture(),b=fixture({reverse:true});
  const options={repositories:repos,excludeRefs:[]};
  const x=await discoverPublicPacket(options,a.fetchImpl);
  const y=await discoverPublicPacket({...options,repositories:[...repos].reverse()},b.fetchImpl);
  assert.equal(x.status,'CANDIDATE');assert.equal(x.candidate,y.candidate);assert.equal(x.digest,y.digest);
  assert.equal(x.requests,6);assert.equal(a.calls.length,6);
  const raw=JSON.parse(x.candidate);
  assert.equal(raw.packet.acceptedNewEvidence,false);
  assert.deepEqual(raw.packet.coverage,{state:'PARTIAL',currentness:'UNKNOWN'});
  assert.equal(raw.packet.evidence.length,4);
  assert.equal(x.digest,sha256Fingerprint(x.candidate));
  for(const item of raw.packet.evidence)assert.equal(item.evidenceHash,sha256Fingerprint(item.text));
  assert.equal(preparePublicAdmission(x.candidate,x.digest).request.packet.acceptedNewEvidence,true);
});
test('explicit prior roots are excluded; private repository cannot contribute',async()=>{
  const f=fixture();
  const x=await discoverPublicPacket({repositories:repos,excludeRefs:repos.map(r=>ref(r,2))},f.fetchImpl);
  assert.equal(x.status,'CANDIDATE');assert.equal(x.requests,4);
  assert.ok(JSON.parse(x.candidate).packet.evidence.every(e=>e.sourceRef.endsWith('/3')));
  const p=fixture({privateRepo:true});
  const y=await discoverPublicPacket({repositories:repos,excludeRefs:[]},p.fetchImpl);
  assert.equal(y.status,'INSUFFICIENT');assert.equal(y.candidate,undefined);
  assert.ok(!p.calls.some(s=>s.includes(repos[0]+'/issues')));
});
test('failed acquisition is not an accepted partial packet and never retries',async()=>{
  for(const mode of ['rate','wrong-issue','wrong-comment','oversize']){
    const f=fixture({override:(path,repo)=>{
      if(mode==='rate'&&path.endsWith('/issues'))return new Response('',{status:429});
      if(mode==='wrong-issue'&&path.endsWith('/issues'))return Response.json([row(repo,2,{html_url:ref('unrelated',2)})]);
      if(mode==='wrong-comment'&&path.endsWith('/comments'))return Response.json([{html_url:ref(repo,3)+'#issuecomment-41',body:'wrong'}]);
      if(mode==='oversize'&&path.endsWith('/issues'))return new Response('x'.repeat(1000001));
    }});
    const r=await discoverPublicPacket({repositories:repos,excludeRefs:[]},f.fetchImpl);
    assert.equal(r.status,'ACQUISITION_FAILED',mode);assert.equal(r.candidate,undefined);
    assert.equal(new Set(f.calls).size,f.calls.length);
  }
});
test('untrusted repository or exclusion locator rejected before network',async()=>{
  const f=fixture();
  for(const options of [{repositories:['unrelated'],excludeRefs:[]},{repositories:repos,excludeRefs:['https://example.com/1']},{repositories:repos,excludeRefs:[ref(repos[0],2)+'\n']},{repositories:repos[0],excludeRefs:[]}])
    await assert.rejects(discoverPublicPacket(options,f.fetchImpl),/PUBLIC_DISCOVERY_CONFIG/);
  assert.equal(f.calls.length,0);
});

test('exact analyzed excerpt versions are skipped, but changed comments remain eligible',async()=>{
  const opts={repositories:repos,excludeRefs:[]};
  const first=await discoverPublicPacket(opts,fixture().fetchImpl);
  const knownVersions=publicIssueVersions(JSON.parse(first.candidate).packet.evidence);
  assert.equal(knownVersions.length,2);
  const next=await discoverPublicPacket({...opts,knownVersions},fixture().fetchImpl);
  assert.equal(next.status,'CANDIDATE');
  assert.ok(JSON.parse(next.candidate).packet.evidence.every(e=>e.sourceRef.endsWith('/3')));
  const changed=fixture({override:(path,repo)=>path.endsWith('/comments')?
    Response.json([{html_url:ref(repo,2)+'#issuecomment-41',body:'Changed public evidence',updated_at:'2026-12-06T12:00:00Z'}]):undefined});
  const updated=await discoverPublicPacket({...opts,knownVersions},changed.fetchImpl);
  assert.equal(updated.status,'CANDIDATE');
  assert.ok(JSON.parse(updated.candidate).packet.evidence.some(e=>e.text==='Changed public evidence'));
});

test('known version scan bounds comment requests even when all available items were analyzed',async()=>{
  const opts={repositories:repos,excludeRefs:[]};
  const rows=repo=>Array.from({length:5},(_,i)=>row(repo,i+1,{comments:1}));
  const evidence=repos.flatMap(repo=>rows(repo).flatMap(r=>[
    {sourceRef:r.html_url,text:r.body,evidenceHash:sha256Fingerprint(r.body)},
    {sourceRef:r.html_url+'#issuecomment-41',text:'Follow-up evidence',evidenceHash:sha256Fingerprint('Follow-up evidence')},
  ]));
  const f=fixture({override:(path,repo)=>path.endsWith('/issues')?Response.json(rows(repo)):
    path.endsWith('/comments')?Response.json([{html_url:ref(repo,Number(path.split('/').at(-2)))+'#issuecomment-41',body:'Follow-up evidence',updated_at:'2026-12-05T12:00:00Z'}]):undefined});
  const r=await discoverPublicPacket({...opts,knownVersions:publicIssueVersions(evidence)},f.fetchImpl);
  assert.equal(r.status,'INSUFFICIENT');
  assert.equal(r.requests,10);
});

test('exhausted comment budget still permits an unseen comment-free issue',async()=>{
  const rows=repo=>Array.from({length:5},(_,i)=>row(repo,i+1,{comments:i<4?1:0}));
  const knownVersions=publicIssueVersions(repos.flatMap(repo=>rows(repo).slice(0,3).flatMap(r=>[
    {sourceRef:r.html_url,evidenceHash:sha256Fingerprint(r.body)},
    {sourceRef:r.html_url+'#issuecomment-41',evidenceHash:sha256Fingerprint('Follow-up evidence')},
  ])));
  const f=fixture({override:(path,repo)=>path.endsWith('/issues')?Response.json(rows(repo)):
    path.endsWith('/comments')?Response.json([{html_url:ref(repo,Number(path.split('/').at(-2)))+'#issuecomment-41',body:'Follow-up evidence',updated_at:'2026-12-05T12:00:00Z'}]):undefined});
  const result=await discoverPublicPacket({repositories:repos,excludeRefs:[],knownVersions},f.fetchImpl);
  assert.equal(result.status,'CANDIDATE');
  assert.equal(result.requests,10);
  assert.ok(JSON.parse(result.candidate).packet.evidence.every(e=>e.sourceRef.endsWith('/5')));
});
