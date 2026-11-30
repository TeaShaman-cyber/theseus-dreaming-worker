import assert from 'node:assert/strict';
import {readSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {performance} from 'node:perf_hooks';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';
import {openResearchReceipt,requireReceiptFilename} from '../../scripts/research-receipt.mjs';
import {assertFreePricing} from './admission.mjs';
import {cleanExecutionSha} from './source-custody.mjs';
import {cases,MODEL,BASE,fixtureSha,sha,usageOf,experiment,verifyReceipt} from './heldout.mjs';

const [mode,id,file]=process.argv.slice(2);
const c=cases.find(x=>x.id===id);
assert.ok(c);
if(mode==='--verify'){
  assert.equal(process.argv.length,4);
  const buffer=Buffer.alloc(1024*1024+1);
  let length=0;
  while(length<buffer.length){
    const n=readSync(0,buffer,length,buffer.length-length,null);
    if(n===0)break;
    length+=n;
  }
  const r=verifyReceipt(c,buffer.subarray(0,length));
  console.log(JSON.stringify(r));
  process.exitCode=r.status==='COMPLETE'?0:2;
}else{
  assert.equal(mode,'--run');
  assert.equal(process.argv.length,5);
  requireReceiptFilename(file);
  const checkout=fileURLToPath(new URL('../../',import.meta.url));
  const sourceSha=cleanExecutionSha(checkout);
  const catalog=await fetch(BASE+'/models',{redirect:'error',signal:AbortSignal.timeout(10000)});
  assert.equal(catalog.status,200);
  const pricing=(await catalog.json()).data.find(x=>x.id===MODEL)?.pricing;
  assertFreePricing(pricing);
  assert.equal(cleanExecutionSha(checkout),sourceSha);
  const receipt=openResearchReceipt(file);
  const emit=r=>receipt.append(JSON.stringify(r));
  try{
    emit({kind:'header',id,fixtureSha,sourceSha,model:MODEL,pricing});
    const result=await experiment(c,async job=>{
      assert.equal(cleanExecutionSha(checkout),sourceSha);
      const body=JSON.stringify(job.payload);
      const row={kind:'attempt',arm:job.arm,wireSha:sha(body),status:null,model:null,finish:null,usage:null,raw:null,error:null,latencyMs:0};
      const start=performance.now();
      try{
        const response=await fetch(BASE+'/chat/completions',{method:'POST',headers:{'Content-Type':'application/json'},body,redirect:'error',signal:AbortSignal.timeout(20000)});
        row.status=response.status;
        if(response.status!==200){row.error='HTTP_ERROR';return row;}
        const text=await response.text();
        if(Buffer.byteLength(text)>128*1024){row.error='RESPONSE_BOUND';return row;}
        const d=parseStrictModelJson(text);
        row.model=typeof d.model==='string'?d.model:null;
        row.finish=typeof d.choices?.[0]?.finish_reason==='string'?d.choices[0].finish_reason:null;
        row.raw=typeof d.choices?.[0]?.message?.content==='string'?d.choices[0].message.content:null;
        row.usage=usageOf({prompt:d.usage?.prompt_tokens,completion:d.usage?.completion_tokens,total:d.usage?.total_tokens,cost:d.usage?.cost});
        if(row.model!==MODEL||row.usage===null)row.error='IDENTITY_OR_ACCOUNTING';
      }catch(e){row.error=e.name==='TimeoutError'?'TIMEOUT':'TRANSPORT_OR_JSON_ERROR';}
      finally{row.latencyMs=Math.round(performance.now()-start);emit(row);}
      return row;
    });
    emit({kind:'summary',result});
    console.log(JSON.stringify(result));
    if(!result.complete)process.exitCode=2;
  }finally{receipt.close();}
}
