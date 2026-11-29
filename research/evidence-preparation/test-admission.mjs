import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validatePremises,assertFreePricing} from './admission.mjs';
const context={subject:'artifact',revision:'r7',now:1000,maxAge:100};
const receipt=(id,status,extra={})=>({id,atom:'A',kind:'receipt',role:'independent-A',subject:'artifact',revision:'r7',observedAt:950,schema:'receipt/1',status,...extra});
test('exact eligible references are required, including conflicting observations',()=>{
 const sources=[receipt('good','passed'),receipt('negative','failed'),receipt('stale','passed',{observedAt:899}),receipt('author','passed',{role:'author'})];
 const run=refs=>validatePremises([{id:'A',state:'U',refs}],['A'],context,sources);
 assert.doesNotThrow(()=>run(['good','negative']));
 for(const refs of [['good'],['good','negative','stale'],['good','negative','author'],['good','negative','good'],[]])assert.throws(()=>run(refs));
});
test('typed-only obligation cannot be reinterpreted by model',()=>{
 const sources=[receipt('good','passed'),receipt('negative','failed')];
 assert.throws(()=>validatePremises([{id:'A',state:'T',refs:['good','negative']}],['A'],context,sources));
 assert.throws(()=>validatePremises([{id:'B',state:'F',refs:[]}],['B'],context,sources));
});
test('free catalog must explicitly establish zero prompt and completion prices',()=>{
 for(const valid of [{prompt:'0',completion:'0',input_cache_read:'0'},{prompt:0,completion:'0.000'}])assert.doesNotThrow(()=>assertFreePricing(valid));
 for(const invalid of [null,[],{},{prompt:'0'},{prompt:null,completion:'0'},{prompt:'',completion:'0'},{prompt:' ',completion:'0'},{prompt:false,completion:'0'},{prompt:'0',completion:'1e-999'},{prompt:'0',completion:'0',request:'0.01'},{prompt:'0',completion:'0',input_cache_read:null}])assert.throws(()=>assertFreePricing(invalid));
});
