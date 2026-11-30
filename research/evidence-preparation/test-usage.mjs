import {test} from 'node:test';
import assert from 'node:assert/strict';
import {observedTokens} from './usage.mjs';
test('only measured safe integer token usage is admitted',()=>{
 for(const value of [0,1,42,Number.MAX_SAFE_INTEGER])assert.equal(observedTokens(value),value);
 for(const value of [undefined,null,'42',false,{},-1,0.5,NaN,Infinity,Number.MAX_SAFE_INTEGER+1])assert.equal(observedTokens(value),null);
});
