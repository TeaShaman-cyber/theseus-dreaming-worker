// Import-only synthetic runtime. No command-line handler path or entrypoint.
import assert from 'node:assert/strict';
import { createPostgresSourceBatchStore } from '../src/dreaming/source-batch-postgres.ts';
import { runPooledSourceCycle } from '../src/dreaming/source-cycle.ts';

export function createNativeRuntime(analysisVersion){
 const url=new URL(process.env.LEDGER_DATABASE_URL);
 assert.equal(url.hostname,'127.0.0.1');
 assert.equal(url.pathname,'/dreaming_worker_contract');
 const options={connectionString:url.href};
 const limits={maxRequests:20,maxPageBytes:12000,maxTotalBytes:100000,timeoutMs:1000,pageMessages:100,pageChars:1000};
 const makeInput=f=>({candidate:f.candidate,expected:f.expected,indexes:f.entries.map(e=>({sessionId:e.sessionId,index:e.index})),maxSessions:4,bounds:{maxPages:20,maxChars:1000,maxMessages:100},task:'Synthetic cross-generation native reader.',analysisVersion});
 function router(f,makeRouterHandler,makeShardHandler){
  const dispatched=[];
  const catalog=f.expected.catalog.map(c=>({...c,url:'https://'+c.shard_id+'.test/search'}));
  const shards=new Map(catalog.map(c=>[c.shard_id,makeShardHandler(async call=>{
   assert.match(call.text,/read_generation_session_v1/);
   const [gen,sid,ordinal,mid,offset]=call.values;
   const e=f.entries.find(e=>e.sessionId===sid&&e.index.shard_id===c.shard_id);
   assert.ok(e);assert.equal(gen,e.index.generation_id);assert.deepEqual([ordinal,mid,offset],[0,null,0]);
   const {next_cursor,coverage_complete,queried_shards,unavailable_shards,generation_binding,...body}=e.pages[0];
   dispatched.push([c.shard_id,gen,sid]);return body;
  },{authToken:'synthetic-shard'})]));
  const handler=makeRouterHandler({catalog,authToken:'synthetic-router',shardAuthToken:'synthetic-shard',sessionBrowseAuthToken:'synthetic-worker',fetchImpl:async(url,init)=>shards.get(new URL(url).hostname.replace(/\.test$/,'')).fetch(new Request(url,init))});
  const transport=(body,signal)=>handler.fetch(new Request('https://router.test/session-browse',{method:'POST',headers:{authorization:'Bearer synthetic-worker','content-type':'application/json'},body:JSON.stringify(body),signal}));
  return {dispatched,transport};
 }
 let calls=0;
 const routes=['a','b'].map(id=>({id,provider:'fixture-'+id,model:'fixture-'+id,modelFamily:id,admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:100000,async infer(request){calls++;return {provider:'fixture-'+id,model:'fixture-'+id,finishReason:'stop',text:JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{type:'FACT',claim:'Synthetic observation '+id,source_refs:request.packet.evidence.map(e=>({source_ref:e.sourceRef,evidence_hash:e.evidenceHash}))}]})};}}));

 const createStore=()=>createPostgresSourceBatchStore(options);
 const store=createStore();
 const run=(input,transport,store,maxInvocations)=>runPooledSourceCycle(input,{limits,transport,store,policy:{routes,taskClass:'analysis',maxAttempts:4,maxInvocations,rotation:0,cooldowns:[],clock:()=>100}});
 return {store,createStore,run,router,makeInput,getCalls:()=>calls};
}

export async function runNativeChild({input,stage,budget,fixture},makeRouterHandler,makeShardHandler){
 assert.ok(stage==='first'||stage==='last');
 const runtime=createNativeRuntime('three-stage-native-v1');
 const result=await runtime.run(input,runtime.router(fixture,makeRouterHandler,makeShardHandler).transport,runtime.store,budget);
 return {result,calls:runtime.getCalls(),pid:process.pid};
}
