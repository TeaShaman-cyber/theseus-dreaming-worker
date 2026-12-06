import assert from 'node:assert/strict';
import test from 'node:test';
import { Readable } from 'node:stream';
import { createVercelPilotHandler, DEFAULT_EXCLUDE_REFS, PINNED_PUBLIC_MODEL } from '../src/runtime/vercel-pilot.ts';

const digest='sha256:'+'a'.repeat(64);
const candidate=JSON.stringify({scope:'PUBLICATION_SAFE',packet:{acceptedNewEvidence:false}});
const ref='https://github.com/TeaShaman-cyber/theseus-research/issues/200';

function response(){
  return {statusCode:200,headers:{},body:'',setHeader(k,v){this.headers[k]=v;},end(v){this.body=v??'';}};
}
function makeRequest(action,body={},options={}){
  const req=Readable.from([Buffer.from(JSON.stringify(body))]);
  req.method=options.method??'POST';
  req.url='/api/pilot?action='+action;
  req.headers={'content-type':'application/json'};
  return req;
}
function harness(overrides={}){
  const state={fetch:[],discover:[],run:[],inference:0,db:0,storeReads:[]};
  const env={VERCEL_ENV:'preview',VERCEL_REGION:'fra1',LEDGER_DATABASE_URL:'fixture',OPENROUTER_API_KEY:'opaque',PILOT_EXPIRES_AT:'5000',SOURCE_HEAD:'fixture-head',...overrides.env};
  const fetchImpl=overrides.fetchImpl??(async url=>{
    state.fetch.push(String(url));
    if(String(url).endsWith('/key'))return Response.json({data:{
      limit:null,limit_remaining:null,is_free_tier:false,free_model_daily_requests:{remaining:1000}
    }});
    if(String(url).endsWith('/models'))return Response.json({data:[{
      id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}
    }]});
    return Response.json({});
  });
  const clientFactory=overrides.clientFactory??(()=>({
    async connect(){},async end(){},
    async query(){state.db++;return {rows:[{
      database:'fixture_db',role:'dw_runtime_issue23',ledger_schema:true,public_candidates:true
    }]};}
  }));
  const storeFactory=overrides.storeFactory??(()=>({
    async read(value){state.storeReads.push(value);return candidate;}
  }));
  const discover=overrides.discover??(async(options)=>{
    state.discover.push(options);
    return {status:'CANDIDATE',candidate,digest,requests:8,sources:[{sourceRef:ref,excerptChars:20}]};
  });
  const runStored=overrides.runStored??(async(value,_options,getRoute)=>{
    state.run.push({value,hasRoute:typeof getRoute==='function'});
    if(getRoute){
      const route=await getRoute();
      if(route){
        await route.infer({messages:[]});
        return {decision:'BASELINE_VALIDATED',attemptedPasses:1,report:{status:'PARTIAL'}};
      }
      return {decision:'INSUFFICIENT_ELIGIBILITY',attemptedPasses:0,report:{status:'NOT_RUN'}};
    }
    return {decision:'READBACK',attemptedPasses:0,report:{status:'PARTIAL'}};
  });
  const createInference=overrides.createInference??(options=>async()=>{
    state.inference++;
    options.onEvidence?.({requestId:'fixture-request'});
    return {provider:'Baidu',model:PINNED_PUBLIC_MODEL,finishReason:'stop',text:'{}'};
  });
  const handler=createVercelPilotHandler({
    env,fetchImpl,clientFactory,storeFactory,discover,runStored,createInference,
    clock:overrides.clock??(()=>1000),
  });
  return {handler,state,env};
}
async function invoke(h,action,body={},options={}){
  const res=response();
  await h.handler(makeRequest(action,body,options),res);
  return {status:res.statusCode,headers:res.headers,body:JSON.parse(res.body)};
}

test('the recovered exclusion set is exact, bounded and immutable input',()=>{
  assert.equal(DEFAULT_EXCLUDE_REFS.length,44);
  assert.equal(new Set(DEFAULT_EXCLUDE_REFS).size,44);
  assert.ok(DEFAULT_EXCLUDE_REFS.every(x=>/^https:\/\/github\.com\/TeaShaman-cyber\/[a-z0-9-]+\/issues\/[1-9][0-9]*$/.test(x)));
});

test('route is preview-only and POST-only',async()=>{
  const prod=harness({env:{VERCEL_ENV:'production'}});
  assert.equal((await invoke(prod,'probe')).status,404);
  assert.equal(prod.state.db,0);
  const get=harness();
  assert.equal((await invoke(get,'probe',{}, {method:'GET'})).status,404);
  assert.equal(get.state.db,0);
});

test('probe reads database and current model eligibility without inference',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'999'}});
  const r=await invoke(h,'probe');
  assert.equal(r.status,200);
  assert.equal(r.body.sourceHead,'fixture-head');
  assert.equal(r.body.database.public_candidates,true);
  assert.equal(r.body.modelAccess.eligible,true);
  assert.equal(r.body.expiry.expired,true);
  assert.equal(r.body.externalModelCalls,0);
  assert.equal(h.state.inference,0);
  assert.equal(h.state.discover.length,0);
});

test('discover preserves the recovered 44 roots and accepts only bounded additive exclusions',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'1'}});
  const r=await invoke(h,'discover',{additionalExcludeRefs:[ref]});
  assert.equal(r.status,200);
  assert.equal(r.body.status,'CANDIDATE');
  assert.equal(r.body.digest,digest);
  assert.equal(r.body.externalModelCalls,0);
  assert.equal(h.state.discover[0].excludeRefs.length,45);
  assert.ok(h.state.discover[0].excludeRefs.includes(ref));
  assert.ok(DEFAULT_EXCLUDE_REFS.every(x=>h.state.discover[0].excludeRefs.includes(x)));
  assert.equal('candidate' in r.body,false);
  assert.equal(h.state.inference,0);
});

test('discover rejects caller-supplied repositories and unbounded body shape',async()=>{
  const h=harness();
  const r=await invoke(h,'discover',{repositories:['private-repo']});
  assert.equal(r.status,400);
  assert.equal(h.state.discover.length,0);
});

test('readback returns the exact staged candidate after expiry without model work',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'1'}});
  const r=await invoke(h,'readback',{digest});
  assert.equal(r.status,200);
  assert.equal(r.body.digest,digest);
  assert.equal(r.body.candidate,candidate);
  assert.equal(r.body.result.decision,'READBACK');
  assert.equal(r.body.externalModelCalls,0);
  assert.deepEqual(h.state.storeReads,[digest]);
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('run requires explicit operator approval and exact digest before storage or route access',async()=>{
  const h=harness();
  assert.equal((await invoke(h,'run',{digest,operatorApproved:false})).status,403);
  assert.equal((await invoke(h,'run',{operatorApproved:true})).status,400);
  assert.equal(h.state.run.length,0);
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('expired run fails closed before key/catalog access or inference',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'999'}});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,409);
  assert.equal(r.body.code,'EXPIRED');
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('run uses only the pinned zero-price ERNIE route and counts physical inference',async()=>{
  const h=harness();
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,200);
  assert.equal(r.body.result.decision,'BASELINE_VALIDATED');
  assert.equal(r.body.physicalCalls,1);
  assert.equal(r.body.externalModelCalls,1);
  assert.equal(h.state.inference,1);
  assert.equal(h.state.fetch.length,2);
  assert.equal(h.state.run[0].value,digest);
});

test('run rejects non-zero catalog pricing without model inference',async()=>{
  const h=harness({fetchImpl:async url=>{
    h.state.fetch.push(String(url));
    if(String(url).endsWith('/key'))return Response.json({data:{free_model_daily_requests:{remaining:100}}});
    return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0.0001'}}]});
  }});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,409);
  assert.equal(r.body.code,'MODEL_NOT_ZERO_PRICED');
  assert.equal(h.state.inference,0);
});

test('readback-first replay never fetches model eligibility or repeats inference',async()=>{
  const h=harness({runStored:async(value,_options,getRoute)=>{
    assert.equal(typeof getRoute,'function');
    return {decision:'READBACK',attemptedPasses:0,report:{status:'PARTIAL'}};
  }});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,200);
  assert.equal(r.body.result.decision,'READBACK');
  assert.equal(r.body.physicalCalls,0);
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});


test('readback reports a missing candidate without consulting the journal',async()=>{
  const h=harness({storeFactory:()=>({read:async()=>null})});
  const r=await invoke(h,'readback',{digest});
  assert.equal(r.status,404);
  assert.equal(r.body.code,'NOT_FOUND');
  assert.equal(h.state.run.length,0);
  assert.equal(h.state.inference,0);
});

test('invalid additive exclusions are rejected before discovery',async()=>{
  const h=harness();
  const r=await invoke(h,'discover',{additionalExcludeRefs:['https://example.com/issues/1']});
  assert.equal(r.status,400);
  assert.equal(h.state.discover.length,0);
});

test('run with missing key fails closed before inference',async()=>{
  const h=harness({env:{OPENROUTER_API_KEY:undefined}});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,409);
  assert.equal(r.body.code,'KEY_MISSING');
  assert.equal(h.state.inference,0);
});

test('request body is bounded before parsing',async()=>{
  const h=harness();
  const req=Readable.from([Buffer.alloc(65_537,0x20)]);
  req.method='POST';req.url='/api/pilot?action=discover';req.headers={};
  const res=response();
  await h.handler(req,res);
  assert.equal(res.statusCode,413);
  assert.equal(JSON.parse(res.body).code,'PILOT_BODY_TOO_LARGE');
  assert.equal(h.state.discover.length,0);
});

test('unknown and duplicate query parameters are rejected',async()=>{
  const h=harness();
  const req=Readable.from([Buffer.from('{}')]);
  req.method='POST';req.url='/api/pilot?action=discover&repositories=other';req.headers={};
  const res=response();
  await h.handler(req,res);
  assert.equal(res.statusCode,400);
  assert.equal(JSON.parse(res.body).code,'ACTION');
  assert.equal(h.state.discover.length,0);
});

test('run for a missing staged digest stops before provider eligibility',async()=>{
  const h=harness({runStored:async()=>({decision:'NOT_FOUND',attemptedPasses:0,report:null})});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,404);
  assert.equal(r.body.code,'NOT_FOUND');
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('readback never disguises unknown journal storage as an empty result',async()=>{
  const h=harness({runStored:async()=>({decision:'READBACK',attemptedPasses:0,report:{status:'STORAGE_UNKNOWN'}})});
  const r=await invoke(h,'readback',{digest});
  assert.equal(r.status,503);
  assert.equal(r.body.code,'PUBLIC_HISTORY_UNKNOWN');
  assert.equal(h.state.inference,0);
});
