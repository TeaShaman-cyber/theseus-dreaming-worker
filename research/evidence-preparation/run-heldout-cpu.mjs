import assert from 'node:assert/strict';
import {readSync,realpathSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {isAbsolute,relative} from 'node:path';
import {performance} from 'node:perf_hooks';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';
import {openResearchReceipt} from '../../scripts/research-receipt.mjs';
import {cleanExecutionSha} from './source-custody.mjs';
import {cases,CPU_MODEL,CPU_PINS,fixtureSha,sha,plan,usageOf,experiment,verifyReceipt} from './heldout.mjs';

const base='http://127.0.0.1:18080';
const [mode,id]=process.argv.slice(2);
if(mode==='--verify'){
  assert.equal(process.argv.length,4);
  const c=cases.find(x=>x.id===id);assert.ok(c);
  const buffer=Buffer.alloc(1024*1024+1);
  let length=0;
  while(length<buffer.length){
    const n=readSync(0,buffer,length,buffer.length-length,null);
    if(n===0)break;
    length+=n;
  }
  const r=verifyReceipt(c,buffer.subarray(0,length),CPU_MODEL);
  console.log(JSON.stringify(r));
  process.exitCode=r.status==='COMPLETE'?0:2;
}else{
  assert.equal(mode,'--run');assert.equal(process.argv.length,3);
  assert.equal(process.env.GITHUB_ACTIONS,'true');
  assert.equal(process.env.RUNNER_ENVIRONMENT,'github-hosted');
  const temp=realpathSync(process.env.RUNNER_TEMP),out=realpathSync(process.env.RECEIPT_DIR);
  const rel=relative(temp,out);
  assert.ok(rel&&!rel.startsWith('..')&&!isAbsolute(rel)&&statSync(out).isDirectory());
  assert.equal(realpathSync(process.cwd()),out);
  const checkout=fileURLToPath(new URL('../../',import.meta.url));
  const sourceSha=cleanExecutionSha(checkout);
  assert.equal(process.env.GITHUB_SHA,sourceSha);
  for(const name of ['GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT'])assert.match(process.env[name],/^[0-9]+$/);
  async function post(path,payload,ms=10000){
    const response=await fetch(base+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),redirect:'error',signal:AbortSignal.timeout(ms)});
    return response;
  }
  const models=await fetch(base+'/v1/models',{redirect:'error',signal:AbortSignal.timeout(10000)});
  assert.equal(models.status,200);
  assert.ok((await models.json()).data.some(x=>x.id===CPU_MODEL));
  // Template and tokenization are checked for every request before any inference.
  // Reserve the entire output cap within the fixed context, no context shifting.
  const preflight=new Map();
  for(const c of cases){
    for(const job of plan(c,CPU_MODEL)){
      if(!job.payload)continue;
      const a=await post('/apply-template',{messages:job.payload.messages});
      assert.equal(a.status,200);
      const {prompt}=await a.json();assert.equal(typeof prompt,'string');
      const b=await post('/tokenize',{content:prompt,add_special:true,parse_special:true});
      assert.equal(b.status,200);
      const {tokens}=await b.json();
      assert.ok(Array.isArray(tokens)&&tokens.length>0&&tokens.length<=CPU_PINS.promptCap);
      preflight.set(sha(JSON.stringify(job.payload)),tokens.length);
    }
  }
  assert.equal(preflight.size,11);
  for(const c of cases){
    assert.equal(cleanExecutionSha(checkout),sourceSha);
    const receipt=openResearchReceipt(c.id+'.jsonl');
    const emit=r=>receipt.append(JSON.stringify(r));
    let result;
    try{
      emit({kind:'header',id:c.id,fixtureSha,sourceSha,model:CPU_MODEL,pins:CPU_PINS,runId:process.env.GITHUB_RUN_ID,runAttempt:process.env.GITHUB_RUN_ATTEMPT});
      result=await experiment(c,async job=>{
        assert.equal(cleanExecutionSha(checkout),sourceSha);
        const wireSha=sha(JSON.stringify(job.payload));
        assert.ok(preflight.has(wireSha));
        const row={kind:'attempt',arm:job.arm,wireSha,preflightTokens:preflight.get(wireSha),status:null,model:null,finish:null,usage:null,raw:null,error:null,latencyMs:0};
        const start=performance.now();
        try{
          const response=await post('/v1/chat/completions',job.payload,180000);
          row.status=response.status;
          if(response.status!==200){row.error='HTTP_ERROR';return row;}
          const text=await response.text();
          if(Buffer.byteLength(text)>128*1024){row.error='RESPONSE_BOUND';return row;}
          const d=parseStrictModelJson(text);
          row.model=typeof d.model==='string'?d.model:null;
          row.finish=typeof d.choices?.[0]?.finish_reason==='string'?d.choices[0].finish_reason:null;
          row.raw=typeof d.choices?.[0]?.message?.content==='string'?d.choices[0].message.content:null;
          row.usage=usageOf({prompt:d.usage?.prompt_tokens,completion:d.usage?.completion_tokens,total:d.usage?.total_tokens,cost:null},CPU_MODEL);
          if(row.model!==CPU_MODEL||row.usage===null)row.error='IDENTITY_OR_ACCOUNTING';
        }catch(e){row.error=e.name==='TimeoutError'?'TIMEOUT':'TRANSPORT_OR_JSON_ERROR';}
        finally{row.latencyMs=Math.round(performance.now()-start);emit(row);}
        return row;
      },CPU_MODEL);
      emit({kind:'summary',result});
      console.log(JSON.stringify(result));
    }finally{receipt.close();}
    if(!result.complete){process.exitCode=2;break;}
  }
}
