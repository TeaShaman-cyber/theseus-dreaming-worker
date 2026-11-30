import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {parseStrictModelJson} from '../../src/dreaming/strict-model-json.ts';
import {observedTokens} from '../evidence-preparation/usage.mjs';

export const MODEL='tencent/hy4-flash:free';
export const ALTERNATE_MODEL='stepfun/step-3.7-flash:free';
export const BASE='https://nous.int.exe.xyz/v1';
export const sha=x=>createHash('sha256').update(x).digest('hex');
export const orderFor=i=>i%2===0?['verbose','compact']:['compact','verbose'];
const system='Answer the questions using only the supplied evidence packet. A packet is either an array of named card objects or an object whose card_columns, source_columns (when present) and metric_columns name the fields of corresponding row arrays in order. A metric row belongs to its enclosing component. Sources and ranks are distinct from metric names and scores. Preserve component names and numeric values; do not infer missing values. If an answer is absent or not established, use JSON null. Return exactly one JSON object with the requested question IDs as keys and scalar answers as values, no additional keys or prose.';

export function makePayload(fixture,arm,model=MODEL){
  assert.ok([MODEL,ALTERNATE_MODEL].includes(model),'unapproved model');
  assert.ok(['verbose','compact'].includes(arm));
  const content='Questions: '+JSON.stringify(fixture.questions)+'\nPacket: '+fixture[arm];
  const payload={model,messages:[{role:'system',content:system},{role:'user',content}],max_tokens:512,
    response_format:{type:'json_object'},stream:false,temperature:0,reasoning:{enabled:false}};
  assert.ok(Buffer.byteLength(JSON.stringify(payload),'utf8')<=12*1024,'input byte bound');
  return payload;
}

export function score(fixture,raw){
  const keys=Object.keys(fixture.gold);
  let answers;
  try{
    if(typeof raw!=='string')throw new Error('missing');
    answers=parseStrictModelJson(raw);
    assert.ok(answers&&typeof answers==='object'&&!Array.isArray(answers));
    assert.deepEqual(Object.keys(answers).sort(),[...keys].sort());
    assert.ok(Object.values(answers).every(v=>v===null||['number','string','boolean'].includes(typeof v)));
  }catch{
    return {status:'REJECTED',correct:0,total:keys.length,exact:false,items:Object.fromEntries(keys.map(k=>[k,false]))};
  }
  const items=Object.fromEntries(keys.map(k=>[k,answers[k]===fixture.gold[k]]));
  const correct=Object.values(items).filter(Boolean).length;
  return {status:'VALID',correct,total:keys.length,exact:correct===keys.length,items};
}

export function usageOf(u){
  const prompt=observedTokens(u?.prompt_tokens),completion=observedTokens(u?.completion_tokens),total=observedTokens(u?.total_tokens);
  if(prompt===null||completion===null||total===null||prompt===0||completion>512||prompt+completion!==total||u?.cost!==0)return null;
  return {prompt,completion,total,cost:0};
}

export function summarize(fixture,attempts,model=MODEL){
  const arms={};
  for(const a of attempts){
    const admitted=a.status===200&&a.model===model&&a.usage!==null&&a.error===null;
    arms[a.arm]={status:admitted?(a.finish==='stop'?'RESPONDED':'OUTPUT_REJECTED'):'TRANSPORT_BLOCKED',
      usage:a.usage,latencyMs:a.latencyMs,
      score:score(fixture,admitted&&a.finish==='stop'?a.raw:null)};
  }
  const complete=['verbose','compact'].every(k=>arms[k]&&arms[k].status!=='TRANSPORT_BLOCKED');
  return {id:fixture.id,complete,arms};
}
