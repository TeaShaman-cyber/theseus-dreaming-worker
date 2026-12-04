/** Offline control for supplied alternative interpretations. No execution authority. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {isDeepStrictEqual as equal} from 'node:util';
import {prepareSources,lookup} from '../20261204-native-property-lookup/lookup.mjs';
import {catalogue} from '../20261204-native-property-selection/select.mjs';
import {filter} from '../20261204-native-property-constraints/guard.mjs';

const plain=o=>o!==null&&typeof o==='object'&&Object.getPrototypeOf(o)===Object.prototype;
const exact=(o,fields)=>plain(o)&&equal(Object.keys(o).sort(),[...fields].sort());
const identifier=/^[A-Za-z0-9_-]{1,64}$/;
const memberName=/^[A-Za-z0-9._-]{1,128}$/;
const distinct=xs=>[...new Set(xs)].sort();
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)));

function checkEnvelope(e){
  if(!exact(e,['origin','roster','branches'])||!['CALLER_TYPED','PROPOSED'].includes(e.origin)||
    !['DECLARED_COMPLETE','UNKNOWN'].includes(e.roster)||!Array.isArray(e.branches)||e.branches.length<1||e.branches.length>8)throw new Error('invalid envelope');
  const seen=new Set();
  for(const b of e.branches){
    if(!plain(b)||typeof b.id!=='string'||!identifier.test(b.id)||seen.has(b.id))throw new Error('invalid or duplicate branch ID');
    seen.add(b.id);
    if(b.kind==='UNRESOLVED'){
      if(!exact(b,['id','kind','reason'])||typeof b.reason!=='string'||!b.reason.trim()||b.reason.length>512)throw new Error('invalid unresolved branch');
    }else if(b.kind==='BOUND'){
      const fields=['id','kind','constraint','property'];
      if(b.property==='member_sha256'&&Object.hasOwn(b,'member')){
        fields.push('member');
        if(typeof b.member!=='string'||!memberName.test(b.member))throw new Error('invalid branch member');
      }
      if(!exact(b,fields)||!['member_sha256','failure_code'].includes(b.property))throw new Error('invalid bound branch');
      filter([],b.constraint); // Reuse existing typed constraint validation.
    }else throw new Error('invalid branch kind');
  }
}

function evaluateBranch(keys,b){
  if(b.kind==='UNRESOLVED')return {...structuredClone(b),state:'UNRESOLVED',keys:[]};
  const matches=filter(keys,b.constraint).filter(k=>k.request.property===b.property&&(!Object.hasOwn(b,'member')||k.request.member===b.member));
  const state=matches.length===0?'NO_SUPPORTED_KEY':matches.length===1?'SINGLE_SUPPORTED_KEY':'MULTIPLE_SUPPORTED_KEYS';
  return {...structuredClone(b),state,keys:distinct(matches.map(k=>k.id))};
}

function intersectionBaseline(branches){
  const nonempty=branches.filter(b=>b.keys.length>0).map(b=>b.keys);
  if(!nonempty.length)return null;
  const shared=nonempty[0].filter(key=>nonempty.every(ks=>ks.includes(key)));
  return shared.length===1?shared[0]:null;
}

export function resolve(source,envelope){
  checkEnvelope(envelope);
  const keys=catalogue(source);
  if(keys.length!==10||distinct(keys.map(k=>k.id)).length!==10)throw new Error('incomplete verified catalogue');
  const branches=envelope.branches.map(b=>evaluateBranch(keys,b));
  const possibleKeys=distinct(branches.flatMap(b=>b.keys));
  const commonKey=envelope.roster==='DECLARED_COMPLETE'&&branches.every(b=>b.state==='SINGLE_SUPPORTED_KEY')&&possibleKeys.length===1?possibleKeys[0]:null;
  const commonReceipt=commonKey===null?null:lookup(source,keys.find(k=>k.id===commonKey).request);
  if(commonReceipt&&commonReceipt.status!=='FOUND')throw new Error('common key lookup not verified');
  return {origin:envelope.origin,roster:envelope.roster,authority:'NONE_RESEARCH_ONLY',
    status:commonKey===null?'NO_CONDITIONAL_COMMON_KEY':'CONDITIONAL_COMMON_KEY',branches,possibleKeys,commonKey,commonReceipt,
    firstSingleton:branches.find(b=>b.state==='SINGLE_SUPPORTED_KEY')?.keys[0]??null,intersection:intersectionBaseline(branches)};
}

function score(rows,field){
  const result={correctSelection:0,wrongSelection:0,missedIntent:0,correctAbstention:0};
  for(const row of rows){const key=row.result[field],expected=row.expected.commonKey;
    result[key===null?(expected===null?'correctAbstention':'missedIntent'):key===expected?'correctSelection':'wrongSelection']++;
  }
  return result;
}

function runRow(source,row){
  const result=resolve(source,row.envelope);
  const reversed=resolve(source,{...row.envelope,branches:[...row.envelope.branches].reverse()});
  return {...row,result,reversed:{commonKey:reversed.commonKey,firstSingleton:reversed.firstSingleton,intersection:reversed.intersection,possibleKeys:reversed.possibleKeys}};
}

export function report(source){
  const fixture=read('./fixture.json');assert.equal(fixture.rows.length,18);assert.equal(new Set(fixture.rows.map(r=>r.id)).size,18);
  const rows=fixture.rows.map(row=>runRow(source,row));
  const retrospective=runRow(source,fixture.retrospective);
  const summary={branchStateMismatches:rows.filter(r=>!equal(r.result.branches.map(b=>b.state),r.expected.branchStates)).length,
    commonKeyMismatches:rows.filter(r=>r.result.commonKey!==r.expected.commonKey).length,
    commonKeyOrderChanges:rows.filter(r=>r.result.commonKey!==r.reversed.commonKey).length,
    possibleKeyOrderChanges:rows.filter(r=>!equal(r.result.possibleKeys,r.reversed.possibleKeys)).length,
    firstSingletonOrderChanges:rows.filter(r=>r.result.firstSingleton!==r.reversed.firstSingleton).length,
    common:score(rows,'commonKey'),firstSingleton:score(rows,'firstSingleton'),intersection:score(rows,'intersection')};
  return {scope:fixture.scope,externalModelCalls:0,summary,rows,retrospective};
}

if(process.argv[1]===fileURLToPath(import.meta.url))console.log(JSON.stringify(report(prepareSources()),null,2));
