/** Offline candidate preparation and evaluation; model selection has no authority. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {prepareSources,lookup} from '../20261204-native-property-lookup/lookup.mjs';
import {catalogue,select,keyword} from '../20261204-native-property-selection/select.mjs';

const MAX_CANDIDATES=5;
const normalized=text=>typeof text==='string'&&text.length<=512&&!/[\r\n]/.test(text)?text.trim():'';
const escapeRegex=text=>text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const mentions=(text,token)=>new RegExp(`(?:^|[^A-Za-z0-9._-])${escapeRegex(token)}(?:$|[^A-Za-z0-9._-]|\\.(?=$|\\s))`,'i').test(text);
const memberTokens=text=>(text.match(/[A-Za-z0-9._-]+/g)??[]).map(t=>t.replace(/\.$/,''));

export function candidates(keys,text){
  text=normalized(text);
  if(!text)return [];
  const subjects=keys.filter(k=>k.aliases.some(a=>mentions(text,a)));
  const tokens=memberTokens(text);
  const members=keys.filter(k=>k.request.property==='member_sha256'&&tokens.includes(k.request.member));
  const matched=subjects.length&&members.length?subjects.filter(k=>members.includes(k)):subjects.length?subjects:members;
  return matched.length<=MAX_CANDIDATES&&new Set(matched.map(k=>k.id)).size===matched.length?matched:[];
}

function describe(key){
  const r=key.request;
  const s=r.scope;
  return {id:key.id,subject:s.subject,aliases:key.aliases,role:s.role,property:r.property,
    ...(r.property==='member_sha256'?{member:r.member,revisions:s.revisions}:{event_kind:r.event_kind,ordinal:r.ordinal,workFingerprint:s.workFingerprint})};
}

export function prepare(source){
  const fixture=JSON.parse(readFileSync(new URL('./fixture.json',import.meta.url)));
  const keys=catalogue(source);
  assert.equal(keys.length,10,'verified catalogue roster');
  assert.equal(fixture.rows.length,24,'fixture roster');
  assert.equal(new Set(fixture.rows.map(r=>r.id)).size,24,'fixture identity');
  const rows=fixture.rows.map(row=>({ ...row,strict:select(keys,row.text)?.id??null,
    keyword:keyword(keys,row.text)?.id??null,candidates:candidates(keys,row.text).map(describe)}));
  const batch=rows.filter(r=>r.strict===null&&r.candidates.length>0).map(({id,text,candidates})=>({id,text,candidates}));
  return {scope:fixture.scope,rows,batch};
}

function outcome(selected,expected){
  return selected===null?(expected===null?'correctAbstention':'missedIntent'):
    selected===expected?'correctSelection':'wrongSelection';
}

export function compare(source,prepared,decisions){
  assert.deepEqual(prepared,prepare(source),'prepared identity');
  const expected=new Map(prepared.batch.map(r=>[r.id,r]));
  const answers=new Map();
  if(!Array.isArray(decisions)||decisions.length!==expected.size)throw new Error('decision roster');
  for(const d of decisions){
    if(!d||Object.keys(d).length!==3||!['id','key','reason'].every(field=>Object.hasOwn(d,field))||!expected.has(d.id)||answers.has(d.id))throw new Error('decision roster');
    if(d.key!=='UNKNOWN'&&!expected.get(d.id).candidates.some(c=>c.id===d.key))throw new Error('foreign candidate');
    if(typeof d.reason!=='string'||!d.reason.trim()||d.reason.length>1024)throw new Error('decision reason');
    answers.set(d.id,d);
  }
  const keys=new Map(catalogue(source).map(k=>[k.id,k]));
  const methods=['strict','keyword','hybrid'];
  const summary=Object.fromEntries(methods.map(m=>[m,{correctSelection:0,wrongSelection:0,missedIntent:0,correctAbstention:0}]));
  const conditional={correctSelection:0,wrongSelection:0,missedIntent:0,correctAbstention:0};
  const rows=prepared.rows.map(r=>{
    const decision=answers.get(r.id)??null;
    const hybrid=r.strict??(decision?.key==='UNKNOWN'?null:decision?.key??null);
    const selected={strict:r.strict,keyword:r.keyword,hybrid};
    for(const method of methods)summary[method][outcome(selected[method],r.expected)]++;
    if(decision)conditional[outcome(hybrid,r.expected)]++;
    const receipt=hybrid===null?null:lookup(source,keys.get(hybrid).request);
    if(receipt&&receipt.status!=='FOUND')throw new Error('selected key failed lookup');
    return {...r,decision,hybrid,outcome:outcome(hybrid,r.expected),receipt:receipt?{property:receipt.property,source:receipt.source}:null};
  });
  const positive=rows.filter(r=>r.expected!==null);
  const covered=positive.filter(r=>r.candidates.some(c=>c.id===r.expected));
  return {scope:prepared.scope,summary,conditional,candidateCoverage:{totalPositive:positive.length,coveredPositive:covered.length,
    missingPositive:positive.length-covered.length,missingIds:positive.filter(r=>!r.candidates.some(c=>c.id===r.expected)).map(r=>r.id)},
    batchRows:prepared.batch.length,rows};
}

if(process.argv[1]===fileURLToPath(import.meta.url)){
  const source=prepareSources();const p=prepare(source);
  if(process.argv[2]==='plan')console.log(JSON.stringify(p,null,2));
  else if(process.argv[2]==='compare')console.log(JSON.stringify(compare(source,p,JSON.parse(readFileSync(new URL('./decisions.json',import.meta.url)))),null,2));
  else throw new Error('Usage: prepare.mjs plan | compare');
}
