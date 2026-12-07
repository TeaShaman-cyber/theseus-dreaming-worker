import { exportPublicReadbackGrafanaTrace } from '../src/runtime/grafana-trace.ts';
import { otlpFields, onlyField, otlpSpan } from './otlp-wire-helpers.mjs';
import assert from 'node:assert/strict';
import test from 'node:test';
import { Readable } from 'node:stream';
import { createServer } from 'node:http';
import { once } from 'node:events';
import { createVercelPilotHandler } from '../src/runtime/vercel-pilot.ts';

const endpoint='https://otlp-gateway-prod-eu-west-2.grafana.net/otlp';
const token='fixture-secret-never-in-span';
const env={VERCEL_ENV:'preview',GRAFANA_OTLP_ENDPOINT:endpoint,GRAFANA_OTLP_INSTANCE_ID:'1891821',GRAFANA_OTLP_TOKEN:token,SOURCE_HEAD:'a'.repeat(40)};
function forbidden(){throw new Error('unexpected database or model invocation');}
function harness(fetchImpl, overrides={}) {
  return createVercelPilotHandler({env:{...env,...overrides},fetchImpl,clientFactory:forbidden,storeFactory:forbidden,createInference:forbidden,runStored:forbidden,discover:forbidden});
}
async function invoke(handler,body={operatorApproved:true},method='POST') {
  const req=Readable.from([Buffer.from(JSON.stringify(body))]);
  req.method=method;req.url='/api/pilot?action=trace-probe';req.headers={authorization:'never-export-request-headers'};
  const res={statusCode:0,setHeader(){},end(v){this.body=JSON.parse(v);}};
  await handler(req,res);return res;
}
test('synthetic Preview probe sends one binary OTLP request to exact gateway and returns trace ID',async()=>{
  const requests=[];
  const server=createServer(async(req,res)=>{
    const chunks=[];for await(const chunk of req)chunks.push(chunk);
    requests.push({method:req.method,url:req.url,headers:req.headers,body:Buffer.concat(chunks)});
    res.writeHead(200,{'content-type':'application/x-protobuf'});res.end();
  });
  server.listen(0,'127.0.0.1');await once(server,'listening');
  try{
    const handler=harness(async(url,init)=>{
      assert.equal(url,endpoint+'/v1/traces');
      assert.equal(init.redirect,'error');assert.ok(init.signal instanceof AbortSignal);
      return fetch('http://127.0.0.1:'+server.address().port+'/otlp/v1/traces',init);
    });
    const res=await invoke(handler);
    assert.equal(res.statusCode,200);assert.equal(res.body.exportStatus,'ACKNOWLEDGED');
    assert.match(res.body.traceId,/^[a-f0-9]{32}$/);
    assert.equal(res.body.externalModelCalls,0);assert.equal(requests.length,1);
    const r=requests[0];assert.equal(r.method,'POST');assert.equal(r.url,'/otlp/v1/traces');
    assert.equal(r.headers['content-type'],'application/x-protobuf');
    assert.equal(r.headers.authorization,'Basic '+Buffer.from('1891821:'+token).toString('base64'));
    assert.ok(r.body.includes(Buffer.from(res.body.traceId,'hex')));
    assert.ok(r.body.includes(Buffer.from('theseus-dreaming-worker')));
    assert.ok(r.body.includes(Buffer.from('synthetic.trace-probe')));
    for(const marker of ['deployment.environment.name','preview','theseus.dreaming.operational','theseus.scope','SYNTHETIC','theseus.external_model_calls','service.version',env.SOURCE_HEAD]) assert.ok(r.body.includes(Buffer.from(marker)),marker);
    assert.ok(!r.body.includes(Buffer.from(token)));
    assert.ok(!r.body.includes(Buffer.from('never-export-request-headers')));
  }finally{server.closeAllConnections();server.close();await once(server,'close');}
});
test('probe denies unapproved, nonpreview, non-POST and caller content without any egress',async()=>{
  let sends=0;const f=async()=>{sends++;throw Error('unexpected')};
  const denied=await invoke(harness(f),{});
  assert.equal(denied.statusCode,403);
  assert.deepEqual(denied.body,{sourceHead:env.SOURCE_HEAD,action:'trace-probe',code:'OPERATOR_APPROVAL_REQUIRED',externalModelCalls:0});
  assert.equal((await invoke(harness(f),{operatorApproved:true,prompt:'private'})).statusCode,400);
  assert.equal((await invoke(harness(f,{VERCEL_ENV:'production'}))).statusCode,404);
  assert.equal((await invoke(harness(f),{operatorApproved:true},'GET')).statusCode,404);
  assert.equal(sends,0);
});
test('missing or unsafe configuration is fail-closed and does not send',async()=>{
  let sends=0;const f=async()=>{sends++;throw Error('unexpected')};
  for(const overrides of [{GRAFANA_OTLP_TOKEN:''},{GRAFANA_OTLP_INSTANCE_ID:'not-numeric'},{GRAFANA_OTLP_INSTANCE_ID:'x1891821'},{GRAFANA_OTLP_INSTANCE_ID:'1891821x'},{GRAFANA_OTLP_INSTANCE_ID:'0'},{GRAFANA_OTLP_TOKEN:'bad token'},{GRAFANA_OTLP_ENDPOINT:'https://example.com/otlp'},{GRAFANA_OTLP_ENDPOINT:endpoint+'?redirect=x'}]){
    const res=await invoke(harness(f,overrides));assert.equal(res.body.exportStatus,'CONFIG_INVALID');assert.equal(res.body.traceId,null);
  }
  assert.equal(sends,0);
});
test('HTTP rejection, partial success and uncertain delivery never trigger retry or claim receipt',async()=>{
  for(const [response,status] of [
    [()=>new Response('private-error',{status:401}),'HTTP_REJECTED'],
    [()=>new Response(Uint8Array.from([10,2,8,1]),{headers:{'content-type':'application/x-protobuf'}}),'PARTIAL'],
    [()=>new Response(Uint8Array.from([10,3,18,1,120]),{headers:{'content-type':'application/x-protobuf'}}),'PARTIAL'],
    [()=>new Response(new Uint8Array(4097),{headers:{'content-type':'application/x-protobuf'}}),'DELIVERY_UNKNOWN'],
    [()=>new Response(Uint8Array.from([10,0]),{headers:{'content-type':'text/plain'}}),'DELIVERY_UNKNOWN'],
    [()=>new Response(Uint8Array.from([10,0]),{headers:{'content-type':'application/x-protobuf ; charset=binary'}}),'ACKNOWLEDGED'],
    [()=>new Response(Uint8Array.from([10,0])),'DELIVERY_UNKNOWN'],
    [()=>new Response('<html>unexpected</html>',{headers:{'content-type':'text/html'}}),'DELIVERY_UNKNOWN'],
    [()=>new Response(Uint8Array.from([10,127]),{headers:{'content-type':'application/x-protobuf'}}),'DELIVERY_UNKNOWN'],
    [()=>{throw Error('private-error')},'DELIVERY_UNKNOWN'],
  ]){
    let sends=0;const res=await invoke(harness(async()=>{sends++;return response()}));
    assert.equal(res.body.exportStatus,status);assert.equal(sends,1);assert.equal(res.body.externalModelCalls,0);
    assert.ok(!JSON.stringify(res.body).includes('private-error'));
  }
});

test('a trailing slash is canonicalized; invalid source identity never becomes telemetry',async()=>{
  for(const source of ['private-source-sentinel','x'+'a'.repeat(40),'a'.repeat(40)+'x']){
    let sends=0;const res=await invoke(harness(async(url,init)=>{
      sends++;assert.equal(url,endpoint+'/v1/traces');
      assert.ok(!Buffer.from(init.body).includes(Buffer.from(source)));
      assert.ok(!Buffer.from(init.body).includes(Buffer.from('service.version')));
      return new Response(null,{status:200});
    },{GRAFANA_OTLP_ENDPOINT:endpoint+'/',SOURCE_HEAD:source}));
    assert.equal(sends,1);assert.equal(res.body.exportStatus,'ACKNOWLEDGED');
  }
});

test('reply byte bound is enforced and reader is released on both sides of the limit',async()=>{
  for(const size of [4096,4097]){
    // Valid protobuf unknown length-delimited field 2, total wire size exactly size.
    const n=size-3;
    const bytes=Buffer.concat([Buffer.from([18,(n&127)|128,n>>7]),Buffer.alloc(n)]);
    let cancelled=0;
    let pulls=0;const stream=new ReadableStream({start(controller){controller.enqueue(bytes);if(size===4096)controller.close();},pull(controller){pulls++;controller.error(new Error('unexpected second read'));},cancel(){cancelled++;}},{highWaterMark:0});
    const response=new Response(stream,{headers:{'content-type':'application/x-protobuf'}});
    // Oversized stream must be cancelled before attempting a second read.
    const receipt=await invoke(harness(async()=>response));
    assert.equal(receipt.body.exportStatus,size===4096?'ACKNOWLEDGED':'DELIVERY_UNKNOWN');
    assert.equal(stream.locked,false);
    assert.equal(cancelled,size===4096?0:1);assert.equal(pulls,0);
  }
});

test('known HTTP rejection survives errored response body cancellation',async()=>{
  const stream=new ReadableStream({start(c){c.error(new Error('private-cancel-error'));}});
  const r=await invoke(harness(async()=>new Response(stream,{status:401})));
  assert.equal(r.body.exportStatus,'HTTP_REJECTED');
  assert.equal(r.body.httpStatus,401);
  assert.ok(!JSON.stringify(r.body).includes('private-cancel-error'));
});

test('readback exporter preserves explicit operation identity, exact timestamps and status boundary',async()=>{
 for(const status of [200,399,400,503]){
  let wire;
  const start=Date.now()-50;
  const receipt=await exportPublicReadbackGrafanaTrace(env,env.SOURCE_HEAD,async(_url,init)=>{
   wire=Buffer.from(init.body);return new Response(null,{status:200});
  },start,status);
  assert.equal(receipt.exportStatus,'ACKNOWLEDGED');
  const span=otlpSpan(wire);
  assert.equal(onlyField(span,1).toString('hex'),receipt.traceId);
  assert.equal(onlyField(span,5).toString(),'public.readback');
  assert.equal(onlyField(span,7),BigInt(start)*1000000n);
  assert.ok(onlyField(span,8)>=onlyField(span,7));
  const attrs=new Map(span.get(9).map(bytes=>{const kv=otlpFields(bytes);return [onlyField(kv,1).toString(),otlpFields(onlyField(kv,2))];}));
  assert.equal(attrs.size,3);
  assert.equal(onlyField(attrs.get('theseus.scope'),1).toString(),'PUBLICATION_SAFE');
  assert.equal(onlyField(attrs.get('http.response.status_code'),3),BigInt(status));
  assert.equal(onlyField(attrs.get('theseus.external_model_calls'),3),0n);
  assert.equal(onlyField(otlpFields(onlyField(span,15)),3),status>=400?2n:1n);
 }
});
test('HTTP rejection cancels an unread response stream',async()=>{
 let cancelled=0;
 const stream=new ReadableStream({cancel(){cancelled++;}},{highWaterMark:0});
 const r=await invoke(harness(async()=>new Response(stream,{status:401})));
 assert.equal(r.body.exportStatus,'HTTP_REJECTED');
 assert.equal(r.body.httpStatus,401);
 assert.equal(cancelled,1);
});
