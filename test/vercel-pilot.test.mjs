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
  const state={fetch:[],fetchRequests:[],discover:[],run:[],inference:0,db:0,dbLifecycle:[],dbQueries:[],storeReads:[],storeOptions:[],route:null,inferenceOptions:[]};
  const env={VERCEL_ENV:'preview',VERCEL_REGION:'fra1',LEDGER_DATABASE_URL:'fixture',OPENROUTER_API_KEY:'opaque',PILOT_EXPIRES_AT:'5000',SOURCE_HEAD:'fixture-head',...overrides.env};
  const fetchImpl=overrides.fetchImpl??(async (url,init={})=>{
    state.fetch.push(String(url));
    state.fetchRequests.push({url:String(url),init});
    if(String(url).endsWith('/key'))return Response.json({data:{
      limit:null,limit_remaining:null,is_free_tier:false,free_model_daily_requests:{remaining:1000}
    }});
    if(String(url).endsWith('/models'))return Response.json({data:[{
      id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}
    }]});
    return Response.json({});
  });
  const clientFactory=overrides.clientFactory??(()=>({
    async connect(){state.dbLifecycle.push('connect');},
    async end(){state.dbLifecycle.push('end');},
    async query(sql,params){state.db++;state.dbQueries.push({sql,params});return {rows:[{
      database:'fixture_db',role:'dw_runtime_issue23',ledger_schema:true,public_candidates:true
    }]};}
  }));
  const storeFactory=overrides.storeFactory??(options=>{
    state.storeOptions.push(options);
    return {async read(value){state.storeReads.push(value);return candidate;}};
  });
  const discover=overrides.discover??(async(options)=>{
    state.discover.push(options);
    return {status:'CANDIDATE',candidate,digest,requests:8,sources:[{sourceRef:ref,excerptChars:20}]};
  });
  const runStored=overrides.runStored??(async(value,_options,getRoute)=>{
    state.run.push({value,hasRoute:typeof getRoute==='function'});
    if(getRoute){
      const route=await getRoute();
      state.route=route;
      if(route){
        await route.infer({messages:[]});
        return {decision:'BASELINE_VALIDATED',attemptedPasses:1,report:{status:'PARTIAL'}};
      }
      return {decision:'INSUFFICIENT_ELIGIBILITY',attemptedPasses:0,report:{status:'NOT_RUN'}};
    }
    return {decision:'READBACK',attemptedPasses:0,report:{status:'PARTIAL'}};
  });
  const createInference=overrides.createInference??(options=>{
    state.inferenceOptions.push(options);
    return async()=>{
    state.inference++;
    options.onEvidence?.({requestId:'fixture-request'});
    return {provider:'Baidu',model:PINNED_PUBLIC_MODEL,finishReason:'stop',text:'{}'};
    };
  });
  const handler=createVercelPilotHandler({
    env,fetchImpl,clientFactory,storeFactory,discover,runStored,createInference,
    clock:overrides.clock??(()=>1000),
  });
  return {handler,state,env};
}
async function invokeRequest(h,req){
  const res=response();
  await h.handler(req,res);
  return {status:res.statusCode,headers:res.headers,body:JSON.parse(res.body)};
}
async function invoke(h,action,body={},options={}){
  return invokeRequest(h,makeRequest(action,body,options));
}

test('the recovered exclusion set is exact, bounded and immutable input',()=>{
  assert.equal(DEFAULT_EXCLUDE_REFS.length,44);
  assert.equal(new Set(DEFAULT_EXCLUDE_REFS).size,44);
  assert.ok(DEFAULT_EXCLUDE_REFS.every(x=>/^https:\/\/github\.com\/TeaShaman-cyber\/[a-z0-9-]+\/issues\/[1-9][0-9]*$/.test(x)));
});

test('route is preview-only and POST-only',async()=>{
  const prod=harness({env:{VERCEL_ENV:'production'}});
  const production=await invoke(prod,'probe');
  assert.equal(production.status,404);
  assert.equal(production.body.code,'PREVIEW_ONLY');
  assert.equal(prod.state.db,0);
  const get=harness();
  const method=await invoke(get,'probe',{}, {method:'GET'});
  assert.equal(method.status,404);
  assert.equal(method.body.code,'PREVIEW_ONLY');
  assert.equal(get.state.db,0);
});

test('probe reads database and current model eligibility without inference',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'999'}});
  const r=await invoke(h,'probe');
  assert.equal(r.status,200);
  assert.equal(r.body.action,'probe');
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
  assert.equal(r.body.action,'discover');
  assert.equal(r.body.status,'CANDIDATE');
  assert.equal(r.body.staged,true);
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
  assert.equal(r.body.action,'readback');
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
  const denied=await invoke(h,'run',{digest,operatorApproved:false});
  assert.equal(denied.status,403);
  assert.equal(denied.body.action,'run');
  assert.equal(denied.body.code,'OPERATOR_APPROVAL_REQUIRED');
  assert.equal((await invoke(h,'run',{operatorApproved:true})).status,400);
  assert.equal(h.state.run.length,0);
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('expired run fails closed before key/catalog access or inference',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'999'}});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,409);
  assert.equal(r.body.action,'run');
  assert.equal(r.body.code,'EXPIRED');
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('run uses only the pinned zero-price ERNIE route and counts physical inference',async()=>{
  const h=harness();
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,200);
  assert.equal(r.body.action,'run');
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
  assert.equal(r.body.action,'run');
  assert.equal(r.body.code,'MODEL_NOT_ZERO_PRICED');
  assert.equal(r.body.eligibility.eligible,false);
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
  assert.equal(r.body.action,'readback');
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
  assert.equal(r.body.action,'run');
  assert.equal(r.body.code,'NOT_FOUND');
  assert.equal(h.state.fetch.length,0);
  assert.equal(h.state.inference,0);
});

test('readback never disguises unknown journal storage as an empty result',async()=>{
  const h=harness({runStored:async()=>({decision:'READBACK',attemptedPasses:0,report:{status:'STORAGE_UNKNOWN'}})});
  const r=await invoke(h,'readback',{digest});
  assert.equal(r.status,503);
  assert.equal(r.body.action,'readback');
  assert.equal(r.body.code,'PUBLIC_HISTORY_UNKNOWN');
  assert.equal(h.state.inference,0);
});

function rawRequest(url,chunks,headers={}){
  const req=Readable.from(chunks);
  req.method='POST';req.url=url;req.headers=headers;
  return req;
}

test('response envelope is JSON, non-cacheable and protected by response headers',async()=>{
  const h=harness();
  const r=await invoke(h,'probe');
  assert.deepEqual(r.headers,{
    'content-type':'application/json; charset=utf-8',
    'cache-control':'no-store',
    'x-content-type-options':'nosniff',
  });
  assert.equal(r.body.action,'probe');
  assert.equal(r.body.sourceHead,'fixture-head');
});

test('probe reports the exact pinned model, OpenRouter URLs, headers and key metadata',async()=>{
  const h=harness();
  const r=await invoke(h,'probe');
  assert.equal(PINNED_PUBLIC_MODEL,'baidu/ernie-5.5-flash-preview:free');
  assert.deepEqual(h.state.fetch,[
    'https://openrouter.ai/api/v1/key',
    'https://openrouter.ai/api/v1/models',
  ]);
  assert.deepEqual(h.state.fetchRequests[0].init.headers,{authorization:'Bearer opaque'});
  assert.equal(h.state.fetchRequests[0].init.redirect,'error');
  assert.equal(h.state.fetchRequests[1].init.redirect,'error');
  assert.ok(h.state.fetchRequests[0].init.signal instanceof AbortSignal);
  assert.ok(h.state.fetchRequests[1].init.signal instanceof AbortSignal);
  assert.deepEqual(r.body.modelAccess.meta,{
    limit:null,limitRemaining:null,isFreeTier:false,freeRemaining:1000,
  });
  assert.deepEqual(r.body.modelAccess.pricing,{prompt:'0',completion:'0'});
  assert.equal(r.body.modelAccess.model,PINNED_PUBLIC_MODEL);
});

test('OpenRouter key failures are classified and stop before catalog lookup',async()=>{
  const cases=[
    ['network',async()=>{throw new Error('network');},'KEY_UNAVAILABLE',undefined],
    ['HTTP',async()=>new Response('{}',{status:401}),'KEY_HTTP',401],
    ['invalid JSON',async()=>new Response('{',{status:200}),'KEY_METADATA',undefined],
    ['invalid data shape',async()=>Response.json({data:[]}),'KEY_METADATA',undefined],
    ['missing data',async()=>Response.json({}), 'KEY_METADATA',undefined],
  ];
  for(const [name,fetchImpl,code,status] of cases){
    const requests=[];
    const h=harness({fetchImpl:async (...args)=>{requests.push(String(args[0]));return fetchImpl(...args);}});
    const r=await invoke(h,'probe');
    assert.equal(r.status,200,name);
    assert.equal(r.body.modelAccess.eligible,false,name);
    assert.equal(requests.length,1,name);
    assert.equal(r.body.modelAccess.code,code,name);
    if(status!==undefined)assert.equal(r.body.modelAccess.status,status,name);
    assert.equal(h.state.inference,0,name);
  }
});

test('OpenRouter catalog failures are classified without inference',async()=>{
  const cases=[
    ['network',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):(async()=>{throw new Error('network');})(),'CATALOG_UNAVAILABLE'],
    ['HTTP',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):new Response('{}',{status:503}),'CATALOG_HTTP'],
    ['invalid JSON',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):new Response('{'),'CATALOG_INVALID'],
    ['non-array data',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):Response.json({data:{}}),'MODEL_CATALOG_ENTRY'],
    ['missing model',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):Response.json({data:[]}),'MODEL_CATALOG_ENTRY'],
    ['duplicate model',async url=>String(url).endsWith('/key')?Response.json({data:{free_model_daily_requests:{remaining:10}}}):Response.json({data:[
      {id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}},
      {id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}},
    ]}),'MODEL_CATALOG_ENTRY'],
  ];
  for(const [name,fetchImpl,code] of cases){
    const h=harness({fetchImpl});
    const r=await invoke(h,'probe');
    assert.equal(r.body.modelAccess.code,code,name);
    assert.equal(r.body.modelAccess.eligible,false,name);
    assert.equal(h.state.inference,0,name);
  }
});

test('eligibility rejects zero daily allowance and management or provisioning keys',async()=>{
  const cases=[
    ['exhausted allowance',{free_model_daily_requests:{remaining:0}},'FREE_ALLOWANCE_EXHAUSTED'],
    ['management key',{is_management_key:true,free_model_daily_requests:{remaining:10}},'MODEL_NOT_AUTHORIZED'],
    ['provisioning key',{is_provisioning_key:true,free_model_daily_requests:{remaining:10}},'MODEL_NOT_AUTHORIZED'],
  ];
  for(const [name,keyFields,code] of cases){
    const h=harness({fetchImpl:async url=>{
      if(String(url).endsWith('/key'))return Response.json({data:keyFields});
      return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:0,completion:'0',request:0}}]});
    }});
    const r=await invoke(h,'probe');
    assert.equal(r.body.modelAccess.eligible,false,name);
    assert.equal(r.body.modelAccess.code,code,name);
    assert.equal(h.state.inference,0,name);
  }
});

test('all catalog price fields must be zero and a null free allowance remains eligible',async()=>{
  const h=harness({fetchImpl:async url=>{
    if(String(url).endsWith('/key'))return Response.json({data:{limit:0,limit_remaining:0,is_free_tier:null}});
    return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:0,completion:'0',request:0}}]});
  }});
  const r=await invoke(h,'probe');
  assert.equal(r.body.modelAccess.eligible,true);
  assert.deepEqual(r.body.modelAccess.meta,{
    limit:0,limitRemaining:0,isFreeTier:null,freeRemaining:null,
  });
  const paid=harness({fetchImpl:async url=>{
    if(String(url).endsWith('/key'))return Response.json({data:{free_model_daily_requests:{remaining:1}}});
    return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0',request:'0.0001'}}]});
  }});
  const denied=await invoke(paid,'probe');
  assert.equal(denied.body.modelAccess.code,'MODEL_NOT_ZERO_PRICED');
});

test('expiry is valid before its deadline and expired exactly at its deadline',async()=>{
  const before=harness({env:{PILOT_EXPIRES_AT:'5000'}});
  const live=await invoke(before,'probe');
  assert.deepEqual(live.body.expiry,{valid:true,expiresAt:new Date(5000).toISOString(),expired:false});
  const at=harness({env:{PILOT_EXPIRES_AT:'1000'}});
  const boundary=await invoke(at,'probe');
  assert.deepEqual(boundary.body.expiry,{valid:true,expiresAt:new Date(1000).toISOString(),expired:true});
});

test('invalid expiry values fail closed with no valid timestamp',async()=>{
  for(const value of ['not-a-time','0','-1','1.5','8640000000000001']){
    const h=harness({env:{PILOT_EXPIRES_AT:value}});
    const r=await invoke(h,'probe');
    assert.deepEqual(r.body.expiry,{valid:false,expiresAt:null,expired:true},value);
  }
});

test('body parser rejects invalid UTF-8, invalid JSON and non-object JSON distinctly',async()=>{
  const cases=[
    ['UTF-8',[Buffer.from([0xc3,0x28])],'PILOT_BODY_UTF8'],
    ['JSON',[Buffer.from('{')],'PILOT_BODY_JSON'],
    ['null',[Buffer.from('null')],'PILOT_BODY_OBJECT'],
    ['array',[Buffer.from('[]')],'PILOT_BODY_OBJECT'],
    ['string',[Buffer.from('"hello"')],'PILOT_BODY_OBJECT'],
    ['number',[Buffer.from('7')],'PILOT_BODY_OBJECT'],
  ];
  for(const [name,chunks,code] of cases){
    const h=harness();
    const r=await invokeRequest(h,rawRequest('/api/pilot?action=probe',chunks));
    assert.equal(r.status,400,name);
    assert.equal(r.body.code,code,name);
    assert.equal(h.state.db,0,name);
  }
});

test('declared oversized body is rejected before stream consumption and empty body is an empty object',async()=>{
  const oversized=harness();
  const rejected=await invokeRequest(oversized,rawRequest('/api/pilot?action=probe',[],{'content-length':'64001'}));
  assert.equal(rejected.status,413);
  assert.equal(rejected.body.code,'PILOT_BODY_TOO_LARGE');
  assert.equal(oversized.state.db,0);
  const empty=harness();
  const accepted=await invokeRequest(empty,rawRequest('/api/pilot?action=probe',[]));
  assert.equal(accepted.status,200);
  assert.equal(accepted.body.action,'probe');
  assert.equal(empty.state.db,1);
});

test('each action rejects body fields outside its exact contract',async()=>{
  const probe=harness();
  const p=await invoke(probe,'probe',{extra:true});
  assert.equal(p.status,400);
  assert.equal(p.body.code,'PILOT_BODY_FIELDS');
  assert.equal(probe.state.db,0);
  const readback=harness();
  const rb=await invoke(readback,'readback',{digest,extra:true});
  assert.equal(rb.status,400);
  assert.equal(rb.body.code,'PILOT_BODY_FIELDS');
  assert.equal(readback.state.storeReads.length,0);
  const run=harness();
  const rr=await invoke(run,'run',{digest,operatorApproved:true,extra:true});
  assert.equal(rr.status,400);
  assert.equal(rr.body.code,'PILOT_BODY_FIELDS');
  assert.equal(run.state.run.length,0);
});

test('digest validation rejects uppercase, wrong length and non-string values before storage',async()=>{
  for(const invalid of ['sha256:'+'A'.repeat(64),'sha256:'+'a'.repeat(63),42,null]){
    const h=harness();
    const r=await invoke(h,'readback',{digest:invalid});
    assert.equal(r.status,400);
    assert.equal(r.body.code,'CANDIDATE_DIGEST');
    assert.equal(h.state.storeReads.length,0);
  }
});

test('additional exclusions are deduplicated and historical exclusions cannot be removed',async()=>{
  const historical=DEFAULT_EXCLUDE_REFS[0];
  const h=harness();
  const r=await invoke(h,'discover',{additionalExcludeRefs:[ref,ref,historical]});
  assert.equal(r.status,200);
  assert.equal(r.body.additionalExclusions,1);
  assert.equal(h.state.discover[0].excludeRefs.length,45);
  assert.equal(h.state.discover[0].excludeRefs.filter(x=>x===ref).length,1);
  assert.equal(h.state.discover[0].excludeRefs.filter(x=>x===historical).length,1);
});

test('additional exclusion limit accepts 956 unique issue references and rejects 957',async()=>{
  const refs=Array.from({length:956},(_,i)=>'https://github.com/TeaShaman-cyber/theseus-research/issues/'+(1000+i));
  const accepted=harness();
  const ok=await invoke(accepted,'discover',{additionalExcludeRefs:refs});
  assert.equal(ok.status,200);
  assert.equal(ok.body.additionalExclusions,956);
  assert.equal(accepted.state.discover[0].excludeRefs.length,1000);
  const rejected=harness();
  const no=await invoke(rejected,'discover',{additionalExcludeRefs:[...refs,'https://github.com/TeaShaman-cyber/theseus-research/issues/9999']});
  assert.equal(no.status,400);
  assert.equal(no.body.code,'PUBLIC_DISCOVERY_CONFIG');
  assert.equal(rejected.state.discover.length,0);
});

test('public issue references reject non-allowlisted, zero, padded and decorated forms',async()=>{
  const invalid=[
    'https://github.com/other/project/issues/1',
    'https://github.com/TeaShaman-cyber/theseus-research/issues/0',
    'https://github.com/TeaShaman-cyber/theseus-research/issues/01',
    'https://github.com/TeaShaman-cyber/theseus-research/issues/1/',
    'https://github.com/TeaShaman-cyber/theseus-research/issues/1?x=1',
    'https://github.com/TeaShaman-cyber/theseus-research/issues/1#comment',
  ];
  for(const value of invalid){
    const h=harness();
    const r=await invoke(h,'discover',{additionalExcludeRefs:[value]});
    assert.equal(r.status,400,value);
    assert.equal(r.body.code,'PUBLIC_DISCOVERY_CONFIG',value);
    assert.equal(h.state.discover.length,0,value);
  }
});

test('probe always closes the database client and uses the exact ledger identity query',async()=>{
  const h=harness();
  const r=await invoke(h,'probe');
  assert.equal(r.status,200);
  assert.deepEqual(h.state.dbLifecycle,['connect','end']);
  assert.deepEqual(h.state.dbQueries,[{
    sql:'SELECT current_database() AS database, current_user AS role, to_regnamespace($1) IS NOT NULL AS ledger_schema, to_regclass($2) IS NOT NULL AS public_candidates',
    params:['dw_ledger','dw_ledger.public_candidates'],
  }]);
  assert.equal(h.state.storeOptions.length,0);
});

test('empty ledger probe rows return LEDGER_PROBE_EMPTY and still close the client',async()=>{
  const lifecycle=[];
  const h=harness({clientFactory:()=>({
    async connect(){lifecycle.push('connect');},
    async end(){lifecycle.push('end');},
    async query(){return {rows:[]};},
  })});
  const r=await invoke(h,'probe');
  assert.equal(r.status,500);
  assert.equal(r.body.code,'LEDGER_PROBE_EMPTY');
  assert.deepEqual(lifecycle,['connect','end']);
});

test('missing ledger binding is a 503 and does not create a database client',async()=>{
  const h=harness({env:{LEDGER_DATABASE_URL:undefined}});
  const r=await invoke(h,'probe');
  assert.equal(r.status,503);
  assert.equal(r.body.code,'LEDGER_BINDING_MISSING');
  assert.equal(h.state.db,0);
});

test('discover preserves insufficient and upstream failure outcomes without inference',async()=>{
  const insufficient=harness({discover:async()=>({status:'INSUFFICIENT',requests:4})});
  const short=await invoke(insufficient,'discover');
  assert.equal(short.status,200);
  assert.equal(short.body.action,'discover');
  assert.equal(short.body.status,'INSUFFICIENT');
  assert.equal(short.body.requests,4);
  assert.equal(short.body.externalModelCalls,0);
  const failed=harness({discover:async()=>({status:'UNAVAILABLE',code:'GITHUB_UNAVAILABLE',httpStatus:429,requests:2})});
  const bad=await invoke(failed,'discover');
  assert.equal(bad.status,502);
  assert.equal(bad.body.action,'discover');
  assert.equal(bad.body.status,'UNAVAILABLE');
  assert.equal(bad.body.code,'GITHUB_UNAVAILABLE');
  assert.equal(bad.body.httpStatus,429);
  assert.equal(bad.body.externalModelCalls,0);
});

test('readback storage corruption and recovery uncertainty remain distinct HTTP outcomes',async()=>{
  const corrupt=harness({storeFactory:()=>({read:async()=>{throw new Error('PUBLIC_CANDIDATE_CORRUPT');}})});
  const c=await invoke(corrupt,'readback',{digest});
  assert.equal(c.status,409);
  assert.equal(c.body.action,'readback');
  assert.equal(c.body.code,'PUBLIC_CANDIDATE_CORRUPT');
  const unknown=harness({storeFactory:()=>({read:async()=>{throw new Error('PUBLIC_CANDIDATE_RECOVERY_UNKNOWN');}})});
  const u=await invoke(unknown,'readback',{digest});
  assert.equal(u.status,503);
  assert.equal(u.body.action,'readback');
  assert.equal(u.body.code,'PUBLIC_CANDIDATE_RECOVERY_UNKNOWN');
});

test('run exposes exact pinned route configuration, bounded catalog validity and provider evidence',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'120000'}});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,200);
  assert.equal(r.body.providerEvidence.requestId,'fixture-request');
  assert.equal(r.body.physicalCalls,1);
  assert.equal(r.body.externalModelCalls,1);
  assert.equal(h.state.route.id,'openrouter-ernie-free');
  assert.equal(h.state.route.provider,'openrouter');
  assert.equal(h.state.route.model,PINNED_PUBLIC_MODEL);
  assert.equal(h.state.route.modelFamily,'ernie-5.5');
  assert.equal(h.state.route.admission,'FREE_RESEARCH');
  assert.deepEqual(h.state.route.qualifiedTasks,['analysis']);
  assert.equal(h.state.route.catalog,'PRESENT');
  assert.equal(h.state.route.catalogValidUntilMs,61000);
  assert.deepEqual(h.state.inferenceOptions[0],{
    baseURL:'https://openrouter.ai/api/v1',
    apiKey:'opaque',
    configuredProvider:'openrouter',
    configuredModel:PINNED_PUBLIC_MODEL,
    configuredModelFamily:'ernie-5.5',
    timeoutMs:260000,
    stream:true,
    onEvidence:h.state.inferenceOptions[0].onEvidence,
  });
  assert.equal(typeof h.state.inferenceOptions[0].onEvidence,'function');
});

test('run reports unknown journal storage as 503 without hiding physical call count',async()=>{
  const h=harness({runStored:async()=>({decision:'READBACK',attemptedPasses:0,report:{status:'STORAGE_UNKNOWN'}})});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,503);
  assert.equal(r.body.action,'run');
  assert.equal(r.body.code,'PUBLIC_HISTORY_UNKNOWN');
  assert.equal(r.body.physicalCalls,0);
  assert.equal(r.body.externalModelCalls,0);
});

test('run preserves invocation accounting and provider evidence when post-inference readback throws',async()=>{
  const h=harness({runStored:async(_digest,_options,getRoute)=>{
    const route=await getRoute();
    assert.ok(route);
    await route.infer({messages:[]});
    throw new Error('POST_RUN_READBACK_FAILURE');
  }});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,500);
  assert.equal(r.body.action,'run');
  assert.equal(r.body.code,'POST_RUN_READBACK_FAILURE');
  assert.equal(r.body.digest,digest);
  assert.equal(r.body.physicalCalls,1);
  assert.equal(r.body.externalModelCalls,1);
  assert.deepEqual(r.body.providerEvidence,{requestId:'fixture-request'});
  assert.equal(h.state.inference,1);
});

test('action parsing rejects absent, unknown and duplicate action parameters',async()=>{
  for(const url of [
    '/api/pilot',
    '/api/pilot?action=unknown',
    '/api/pilot?action=probe&action=discover',
  ]){
    const h=harness();
    const r=await invokeRequest(h,rawRequest(url,[Buffer.from('{}')]));
    assert.equal(r.status,400,url);
    assert.equal(r.body.code,'ACTION',url);
    assert.equal(h.state.db,0,url);
  }
});

test('source head falls back to Vercel commit SHA and absent region is explicit null',async()=>{
  const h=harness({env:{SOURCE_HEAD:undefined,VERCEL_GIT_COMMIT_SHA:'vercel-source-sha',VERCEL_REGION:undefined}});
  const r=await invoke(h,'probe');
  assert.equal(r.body.sourceHead,'vercel-source-sha');
  assert.equal(r.body.region,null);
});

test('non-error thrown values become PILOT_RUNTIME_UNKNOWN while uppercase error codes are preserved',async()=>{
  const thrown=harness({discover:async()=>{throw 'plain failure';}});
  const unknown=await invoke(thrown,'discover');
  assert.equal(unknown.status,500);
  assert.equal(unknown.body.code,'PILOT_RUNTIME_UNKNOWN');
  const prefixed=harness({discover:async()=>{throw new Error('prefixPUBLIC_HISTORY_BOUND');}});
  assert.equal((await invoke(prefixed,'discover')).body.code,'PILOT_RUNTIME_UNKNOWN');
  const suffixed=harness({discover:async()=>{throw new Error('PUBLIC_HISTORY_BOUNDsuffix');}});
  assert.equal((await invoke(suffixed,'discover')).body.code,'PILOT_RUNTIME_UNKNOWN');
  const known=harness({discover:async()=>{throw new Error('PUBLIC_HISTORY_BOUND');}});
  const bounded=await invoke(known,'discover');
  assert.equal(bounded.status,409);
  assert.equal(bounded.body.code,'PUBLIC_HISTORY_BOUND');
});

test('run preserves provider evidence when the runner returns unknown journal state after inference',async()=>{
  const h=harness({runStored:async(_digest,_options,getRoute)=>{
    const route=await getRoute();
    assert.ok(route);
    await route.infer({messages:[]});
    return {
      decision:'STORAGE_UNKNOWN',
      attemptedPasses:1,
      report:{status:'STORAGE_UNKNOWN',candidates:[],failures:[],completionFingerprint:null,
        externalModelCalls:0,canonicalWrites:0},
    };
  }});
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,503);
  assert.equal(r.body.code,'PUBLIC_HISTORY_UNKNOWN');
  assert.equal(r.body.digest,digest);
  assert.equal(r.body.physicalCalls,1);
  assert.equal(r.body.externalModelCalls,1);
  assert.deepEqual(r.body.providerEvidence,{requestId:'fixture-request'});
  assert.equal(h.state.inference,1);
});


test('request body length headers and the exact byte ceiling are enforced without off-by-one rejection',async()=>{
  const small=harness();
  const smallRequest=makeRequest('probe');
  smallRequest.headers['content-length']='2';
  const accepted=await invokeRequest(small,smallRequest);
  assert.equal(accepted.status,200);
  assert.equal(accepted.body.action,'probe');

  const declaredLimit=harness();
  const declaredRequest=makeRequest('probe');
  declaredRequest.headers['content-length']='64000';
  assert.equal((await invokeRequest(declaredLimit,declaredRequest)).status,200);

  const prefix='{"padding":"';
  const suffix='"}';
  const exactBody=Buffer.from(prefix+'x'.repeat(64_000-prefix.length-suffix.length)+suffix);
  assert.equal(exactBody.length,64_000);
  const actualRequest=Readable.from([exactBody]);
  actualRequest.method='POST';
  actualRequest.url='/api/pilot?action=probe';
  actualRequest.headers={'content-type':'application/json'};
  const actualLimit=await invokeRequest(harness(),actualRequest);
  assert.equal(actualLimit.status,400);
  assert.equal(actualLimit.body.code,'PILOT_BODY_FIELDS');
});

test('digest and public issue reference validators reject prefixes, suffixes and line terminators',async()=>{
  for (const invalid of ['x'+digest,digest+'x',...['\n','\r','\r\n','\u2028','\u2029'].map(end=>digest+end)]) {
    const r=await invoke(harness(),'readback',{digest:invalid});
    assert.equal(r.status,400);
    assert.equal(r.body.code,'CANDIDATE_DIGEST');
  }
  for (const invalid of [
    'prefix'+ref,
    ref+'\n',
    ref.replace('github.com','githubXcom'),
    [ref],
  ]) {
    const r=await invoke(harness(),'discover',{additionalExcludeRefs:[invalid]});
    assert.equal(r.status,400);
    assert.equal(r.body.code,'PUBLIC_DISCOVERY_CONFIG');
  }
});

test('discover with no caller exclusions preserves only the fixed historical set',async()=>{
  const h=harness();
  const r=await invoke(h,'discover');
  assert.equal(r.status,200);
  assert.equal(r.body.action,'discover');
  assert.equal(r.body.staged,true);
  assert.equal(r.body.additionalExclusions,0);
  assert.equal(h.state.discover[0].excludeRefs.length,44);
  assert.deepEqual(h.state.discover[0].excludeRefs,DEFAULT_EXCLUDE_REFS);
});

test('expiry accepts the maximum valid JavaScript Date timestamp',async()=>{
  const h=harness({env:{PILOT_EXPIRES_AT:'8640000000000000'},clock:()=>1});
  const r=await invoke(h,'probe');
  assert.equal(r.status,200);
  assert.equal(r.body.expiry.valid,true);
  assert.equal(r.body.expiry.expired,false);
  assert.equal(r.body.expiry.expiresAt,new Date(8.64e15).toISOString());
});

test('OpenRouter key metadata rejects non-record JSON shapes and preserves nonzero metadata',async()=>{
  for (const invalid of [null,7,'metadata',false,[]]) {
    const h=harness({fetchImpl:async url=>{
      h.state.fetch.push(String(url));
      if(String(url).endsWith('/key')) return Response.json({data:invalid});
      return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}}]});
    }});
    const r=await invoke(h,'probe');
    assert.equal(r.body.modelAccess.code,'KEY_METADATA');
    assert.equal(r.body.modelAccess.eligible,false);
    assert.equal(h.state.fetch.length,1);
  }

  const metadata=harness({fetchImpl:async url=>{
    metadata.state.fetch.push(String(url));
    if(String(url).endsWith('/key')) return Response.json({data:{
      limit:500,limit_remaining:400,is_free_tier:true,free_model_daily_requests:{remaining:9},
    }});
    return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}}]});
  }});
  const r=await invoke(metadata,'probe');
  assert.deepEqual(r.body.modelAccess.meta,{
    limit:500,limitRemaining:400,isFreeTier:true,freeRemaining:9,
  });
});

test('truthy non-string OpenRouter token is rejected before transport',async()=>{
  const h=harness({env:{OPENROUTER_API_KEY:42}});
  const r=await invoke(h,'probe');
  assert.equal(r.body.modelAccess.code,'KEY_MISSING');
  assert.equal(r.body.modelAccess.eligible,false);
  assert.equal(h.state.fetch.length,0);
});

test('catalog selects exactly the pinned entry among unrelated public models',async()=>{
  const h=harness({fetchImpl:async url=>{
    h.state.fetch.push(String(url));
    if(String(url).endsWith('/key')) return Response.json({data:{
      free_model_daily_requests:{remaining:9},
    }});
    return Response.json({data:[
      {id:'another/provider:free',pricing:{prompt:'0',completion:'0'}},
      {id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'0'}},
    ]});
  }});
  const r=await invoke(h,'probe');
  assert.equal(r.body.modelAccess.eligible,true);
  assert.equal(r.body.modelAccess.model,PINNED_PUBLIC_MODEL);
});

test('probe rejects the mutation sentinel field and missing URL remains a typed action error',async()=>{
  const h=harness();
  const unexpected=await invoke(h,'probe',{'Stryker was here':true});
  assert.equal(unexpected.status,400);
  assert.equal(unexpected.body.code,'PILOT_BODY_FIELDS');
  assert.equal(h.state.db,0);

  const missingUrl=harness();
  const req=makeRequest('probe');
  req.url=undefined;
  const action=await invokeRequest(missingUrl,req);
  assert.equal(action.status,400);
  assert.equal(action.body.code,'ACTION');
  assert.equal(missingUrl.state.db,0);
});

test('run decision discriminator keeps non-insufficient results on the normal response path',async()=>{
  const h=harness({
    fetchImpl:async url=>{
      h.state.fetch.push(String(url));
      if(String(url).endsWith('/key')) return Response.json({data:{free_model_daily_requests:{remaining:9}}});
      return Response.json({data:[{id:PINNED_PUBLIC_MODEL,pricing:{prompt:'0',completion:'1'}}]});
    },
    runStored:async(_value,_options,getRoute)=>{
      await getRoute();
      return {decision:'BASELINE_VALIDATED',attemptedPasses:0,report:{status:'PARTIAL'}};
    },
  });
  const r=await invoke(h,'run',{digest,operatorApproved:true});
  assert.equal(r.status,200);
  assert.equal(r.body.action,'run');
  assert.equal(r.body.result.decision,'BASELINE_VALIDATED');
});


test('probe accepts a body stream without optional headers',async()=>{
  const h=harness();
  const req=makeRequest('probe');
  delete req.headers;
  const r=await invokeRequest(h,req);
  assert.equal(r.status,200);
  assert.equal(r.body.action,'probe');
});


function otlpFields(bytes){
 const fields=new Map();let i=0;
 function varint(){
  let value=0n,shift=0n;
  for(;;){assert.ok(i<bytes.length&&shift<70n);const b=bytes[i++];value|=BigInt(b&127)<<shift;if(!(b&128))return value;shift+=7n;}
 }
 while(i<bytes.length){
  const tag=Number(varint()),field=tag>>>3,kind=tag&7;
  let value;
  if(kind===0)value=varint();
  else if(kind===1){assert.ok(i+8<=bytes.length);value=bytes.readBigUInt64LE(i);i+=8;}
  else if(kind===2){const n=Number(varint());assert.ok(i+n<=bytes.length);value=bytes.subarray(i,i+n);i+=n;}
  else if(kind===5){assert.ok(i+4<=bytes.length);value=bytes.readUInt32LE(i);i+=4;}
  else throw Error('unexpected OTLP wire type');
  if(!fields.has(field))fields.set(field,[]);
  fields.get(field).push(value);
 }
 return fields;
}
function onlyField(fields,n){assert.equal(fields.get(n)?.length,1);return fields.get(n)[0];}
function otlpSpan(wire){
 const resource=otlpFields(onlyField(otlpFields(wire),1));
 const scope=otlpFields(onlyField(resource,2));
 return otlpFields(onlyField(scope,2));
}
const traceEnv={GRAFANA_OTLP_ENDPOINT:'https://otlp-gateway-prod-eu-west-2.grafana.net/otlp',GRAFANA_OTLP_INSTANCE_ID:'1891821',GRAFANA_OTLP_TOKEN:'fixture-token-not-in-wire',SOURCE_HEAD:'b'.repeat(40)};
test('opt-in public readback traces the actual operation without changing its receipt',async()=>{
 const packets=[];let completed=false;
 const h=harness({env:traceEnv,runStored:async()=>{
  await new Promise(resolve=>setTimeout(resolve,12));completed=true;
  return {decision:'READBACK',attemptedPasses:0,report:{status:'PARTIAL',privateMarker:'do-not-export-research-content'}};
 },fetchImpl:async(url,init)=>{
  assert.ok(completed);
  assert.equal(url,traceEnv.GRAFANA_OTLP_ENDPOINT+'/v1/traces');
  assert.equal(init.redirect,'error');packets.push(Buffer.from(init.body));return new Response(null,{status:200});
 }});
 const legacy=await invoke(h,'readback',{digest});
 assert.equal(packets.length,0);
 completed=false;
 const traced=await invoke(h,'readback',{digest,traceApproved:true});
 assert.equal(traced.status,legacy.status);assert.deepEqual(traced.body,legacy.body);
 assert.equal(packets.length,1);assert.equal(traced.headers['x-theseus-trace-export'],'ACKNOWLEDGED');
 const id=traced.headers['x-theseus-trace-id'];assert.match(id,/^[a-f0-9]{32}$/);
 const wire=packets[0];
 for(const marker of ['public.readback','PUBLICATION_SAFE','http.response.status_code','theseus.external_model_calls','service.version',traceEnv.SOURCE_HEAD])assert.ok(wire.includes(Buffer.from(marker)),marker);
 for(const marker of [digest,'do-not-export-research-content',traceEnv.GRAFANA_OTLP_TOKEN,candidate])assert.ok(!wire.includes(Buffer.from(marker)),marker);
 const span=otlpSpan(wire);
 assert.equal(onlyField(span,1).toString('hex'),id);
 assert.equal(onlyField(span,5).toString(),'public.readback');
 assert.equal(onlyField(otlpFields(onlyField(span,15)),3),1n);
 const duration=onlyField(span,8)-onlyField(span,7);
 assert.ok(duration>=10_000_000n,'span includes actual storage wait');
 assert.ok(duration<5_000_000_000n,'span excludes export wait and has bounded fixture duration');
 assert.equal(span.has(11),false);assert.equal(span.has(13),false);
 assert.equal(h.state.inference,0);
});
test('readback trace gate is explicit, typed and only after valid digest',async()=>{
 let sends=0;const h=harness({env:traceEnv,fetchImpl:async()=>{sends++;return new Response(null,{status:200});}});
 const disabled=await invoke(h,'readback',{digest,traceApproved:false});
 assert.equal(disabled.status,200);assert.equal(disabled.headers['x-theseus-trace-export'],undefined);
 for(const body of [{digest,traceApproved:'true'},{digest:'invalid',traceApproved:true},{digest,traceApproved:true,extra:'private'}]){
  const r=await invoke(h,'readback',body);assert.equal(r.status,400);
 }
 assert.equal(sends,0);assert.equal(h.state.storeReads.length,1);
});
test('trace transport failure never overwrites readback or its original failure classification',async()=>{
 for(const [overrides,expected] of [
  [{},200],
  [{storeFactory:()=>({read:async()=>null})},404],
  [{runStored:async()=>({decision:'READBACK',report:{status:'STORAGE_UNKNOWN'}})},503],
  [{storeFactory:()=>({read:async()=>{throw Error('PUBLIC_CANDIDATE_CORRUPT');}})},409],
 ]){
  let sends=0,wire;
  const h=harness({...overrides,env:traceEnv,fetchImpl:async(_url,init)=>{
   sends++;wire=Buffer.from(init.body);throw Error('telemetry failure');
  }});
  const baseline=await invoke(h,'readback',{digest});
  const traced=await invoke(h,'readback',{digest,traceApproved:true});
  const span=otlpSpan(wire);
   assert.equal(onlyField(otlpFields(onlyField(span,15)),3),expected>=400?2n:1n);
   const attrs=span.get(9).map(bytes=>{const kv=otlpFields(bytes);return [onlyField(kv,1).toString(),otlpFields(onlyField(kv,2))];});
   assert.equal(onlyField(new Map(attrs).get('http.response.status_code'),3),BigInt(expected));
  assert.equal(traced.status,expected);assert.deepEqual(traced.body,baseline.body);
  assert.equal(traced.headers['x-theseus-trace-export'],'DELIVERY_UNKNOWN');
  assert.match(traced.headers['x-theseus-trace-id'],/^[a-f0-9]{32}$/);
  assert.equal(sends,1);assert.equal(h.state.inference,0);
 }
});
