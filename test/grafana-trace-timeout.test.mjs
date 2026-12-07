import assert from 'node:assert/strict';
import test from 'node:test';
import { createServer } from 'node:http';
import { once } from 'node:events';
import { exportSyntheticGrafanaTrace } from '../src/runtime/grafana-trace.ts';

test('a stalled loopback OTLP reply is aborted within the explicit export deadline',async()=>{
  let requests=0;
  const server=createServer((_req,res)=>{requests++;res.writeHead(200,{'content-type':'application/x-protobuf'});res.flushHeaders();});
  server.listen(0,'127.0.0.1');await once(server,'listening');
  try {
    const start=performance.now();
    const receipt=await exportSyntheticGrafanaTrace({GRAFANA_OTLP_ENDPOINT:'https://otlp-gateway-prod-eu-west-2.grafana.net/otlp',GRAFANA_OTLP_INSTANCE_ID:'1',GRAFANA_OTLP_TOKEN:'fixture'},null,(_url,init)=>fetch('http://127.0.0.1:'+server.address().port,init));
    assert.equal(receipt.exportStatus,'DELIVERY_UNKNOWN');assert.equal(requests,1);
    assert.ok(performance.now()-start<6000);
  }finally{server.closeAllConnections();server.close();await once(server,'close');}
});
