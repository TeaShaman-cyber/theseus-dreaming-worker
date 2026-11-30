import {test} from 'node:test';
import assert from 'node:assert/strict';
import {prepare,verdict} from './prepare.mjs';
const context={subject:'artifact',revision:'r7',now:1000,maxAge:100};
const receipt=(id,atom,status,extra={})=>({id,atom,kind:'receipt',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,schema:'receipt/1',status,...extra});
test('exact identity and source role; pending is unknown, failed is false',()=>{
 const p=prepare(context,[receipt('x','A','passed'),receipt('y','B','pending'),receipt('z','C','failed')]);
 assert.deepEqual(p.bound,[{id:'A',state:'T',refs:['x']},{id:'B',state:'U',refs:['y']},{id:'C',state:'F',refs:['z']}]);
 assert.deepEqual(p.unresolved,[]);
 assert.equal(verdict(p.bound),'DENIED');
});
test('stale, future, wrong revision, role and schema are not evidence',()=>{
 const p=prepare(context,[receipt('x','A','passed',{observedAt:899}),receipt('y','B','passed',{observedAt:1001}),receipt('z','C','passed',{revision:'r6'}),receipt('w','C','passed',{role:'author'}),receipt('v','C','passed',{schema:'receipt/2'})]);
 assert.deepEqual(p.bound,['A','B','C'].map(id=>({id,state:'U',refs:[]})));
 assert.deepEqual(p.unresolved,[]);
});
test('freshness boundary and conflict; no silently discarded observation',()=>{
 const p=prepare(context,[receipt('x','A','passed',{observedAt:900}),receipt('y','A','failed')]);
 assert.deepEqual(p.bound[0],{id:'A',state:'U',refs:['x','y']});
});
test('eligible prose remains unresolved; bound typed evidence is not reinterpreted',()=>{
 const p=prepare(context,[receipt('x','A','passed'),receipt('y','B',undefined,{kind:'text',schema:'text/1',text:'digest appears consistent'}),receipt('z','C','passed')]);
 assert.deepEqual(p.unresolved,['B']);
 assert.deepEqual(p.semantic.map(x=>x.id),['y']);
 assert.equal(verdict(p.bound),null);
});
test('mixed receipt and prose in same obligation remains unresolved',()=>{
 const p=prepare(context,[receipt('x','A','passed'),receipt('y','A',undefined,{kind:'text',schema:'text/1',text:'replay needs review'})]);
 assert.deepEqual(p.unresolved,['A']);
 assert.deepEqual(p.semantic.map(x=>x.id),['x','y']);
});
test('duplicate source identities rejected',()=>{
 assert.throws(()=>prepare(context,[receipt('x','A','passed'),receipt('x','B','passed')]));
});
