/** Offline constraint calibration. Exact compatibility is not semantic authority. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {isDeepStrictEqual as equal} from 'node:util';
import {prepareSources} from '../20261204-native-property-lookup/lookup.mjs';
import {catalogue} from '../20261204-native-property-selection/select.mjs';
import {candidates,prepare,compare} from '../20261204-native-property-disambiguation/prepare.mjs';

const ROLES=new Set(['artifact-content','pr-lifecycle','journal-execution']);
const HEX40=/^[0-9a-f]{40}$/;
const SUBJECT=/^[A-Za-z0-9-]{1,128}$/;
const FIELDS=new Set(['subject','role','revision','ordinal']);
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url)));
const unbound=()=>({status:'UNBOUND'});

function validate(c){
  if(!c||Object.getPrototypeOf(c)!==Object.prototype||!Object.keys(c).length||Object.keys(c).some(k=>!FIELDS.has(k)))throw new Error('invalid constraint shape');
  if(Object.hasOwn(c,'subject')&&(typeof c.subject!=='string'||!SUBJECT.test(c.subject)))throw new Error('invalid subject constraint');
  if(Object.hasOwn(c,'role')&&!ROLES.has(c.role))throw new Error('invalid role constraint');
  if(Object.hasOwn(c,'revision')&&(typeof c.revision!=='string'||!HEX40.test(c.revision)))throw new Error('invalid revision constraint');
  if(Object.hasOwn(c,'ordinal')&&(!Number.isSafeInteger(c.ordinal)||c.ordinal<0||c.ordinal>999))throw new Error('invalid ordinal constraint');
}

export function filter(keys,c){
  validate(c);
  return keys.filter(k=>{
    const r=k.request,s=r.scope;
    return (!Object.hasOwn(c,'subject')||s.subject===c.subject)&&
      (!Object.hasOwn(c,'role')||s.role===c.role)&&
      (!Object.hasOwn(c,'revision')||(Array.isArray(s.revisions)&&s.revisions.includes(c.revision)))&&
      (!Object.hasOwn(c,'ordinal')||r.ordinal===c.ordinal);
  });
}

// Deliberately narrow controlled clauses, not a general discourse parser.
const roleNames=new Map([['artifact-content','artifact-content'],['artifact content','artifact-content'],['lifecycle','pr-lifecycle'],['pr lifecycle','pr-lifecycle'],['pr-lifecycle','pr-lifecycle'],['journal-execution','journal-execution'],['journal execution','journal-execution']]);
function subject(packet,name){
  const subjects=[...new Set(packet.observations.map(o=>o.scope.subject))];
  const aliases=new Map([['birch v5','live-birch-124-v5'],['birch v6','live-birch-124-v6-raw']]);
  const canonical=aliases.get(name.toLowerCase())??name;
  const matches=subjects.filter(s=>s.toLowerCase()===canonical.toLowerCase());
  return matches.length===1?matches[0]:null;
}

export function bind(packet,text){
  if(typeof text!=='string'||text.length>512||/[\r\n]/.test(text))return unbound();
  let m,c,name;
  if((m=/^In the ([A-Za-z -]+?) scope of ([A-Za-z0-9 -]+),/i.exec(text))){
    const role=roleNames.get(m[1].toLowerCase());name=subject(packet,m[2]);
    if(!role||!name)return unbound();
    c={subject:name,role};
  }else if((m=/^At revision ([0-9a-f]{40}) for ([A-Za-z0-9 -]+),/.exec(text))){
    name=subject(packet,m[2]);if(!name)return unbound();c={subject:name,revision:m[1]};
  }else if((m=/^For ([A-Za-z0-9 -]+), at ordinal (0|[1-9][0-9]{0,2}),/i.exec(text))){
    name=subject(packet,m[1]);if(!name)return unbound();c={subject:name,ordinal:Number(m[2])};
  }else return unbound();
  const remainder=text.slice(m[0].length).trimStart();
  if(!remainder.trim())return unbound();
  validate(c);
  return {status:'BOUND',constraint:c,prefix:m[0],remainder};
}

function prefilter(keys,binding){
  return binding.status==='BOUND'?filter(keys,binding.constraint):keys;
}

export function postSelect(keys,selected,binding){
  if(selected===null)return {selected:null,status:'NO_SELECTION'};
  const matches=keys.filter(k=>k.id===selected);
  if(matches.length!==1)return {selected:null,status:'VETOED'};
  if(binding.status==='UNBOUND')return {selected,status:'UNBOUND_PROVISIONAL'};
  if(binding.status!=='BOUND'||filter(matches,binding.constraint).length!==1)return {selected:null,status:'VETOED'};
  return {selected,status:'COMPATIBLE'};
}

const ids=keys=>keys.map(k=>k.id);
const difference=(a,b)=>a.filter(k=>!b.includes(k));
function fresh(source,keys){
  const fixture=read('./fixture.json');
  assert.equal(fixture.rows.length,24);assert.equal(new Set(fixture.rows.map(r=>r.id)).size,24);
  const summary={correctBinding:0,missedBinding:0,wrongBinding:0,correctUnbound:0,
    desiredTotal:0,desiredInRaw:0,desiredAfterText:0,desiredAfterGold:0,
    boundGoldCandidateExclusions:0,falseExclusionsOnGoldRows:0,missedExclusionsOnGoldRows:0};
  const rows=fixture.rows.map(row=>{
    const raw=candidates(keys,row.text),binding=bind(source.packet,row.text);
    const actual=binding.status==='BOUND'?binding.constraint:null;
    const result=equal(actual,row.gold)?actual===null?'correctUnbound':'correctBinding':actual===null?'missedBinding':'wrongBinding';
    summary[result]++;
    const after=ids(prefilter(raw,binding));const before=ids(raw);
    const oracle=row.gold===null?null:ids(filter(raw,row.gold));
    const falseExclusions=oracle===null?null:difference(oracle,after);
    const missedExclusions=oracle===null?null:difference(after,oracle);
    if(oracle!==null){summary.boundGoldCandidateExclusions+=before.length-oracle.length;summary.falseExclusionsOnGoldRows+=falseExclusions.length;summary.missedExclusionsOnGoldRows+=missedExclusions.length;}
    if(row.desired!==null){summary.desiredTotal++;summary.desiredInRaw+=Number(before.includes(row.desired));summary.desiredAfterText+=Number(after.includes(row.desired));summary.desiredAfterGold+=Number((oracle??before).includes(row.desired));}
    return {...row,binding,result,before,after,oracle,falseExclusions,missedExclusions};
  });
  return {scope:fixture.scope,summary,rows};
}

const count=(rows,field)=>{
  const out={correctSelection:0,wrongSelection:0,missedIntent:0,correctAbstention:0};
  for(const row of rows){const key=row[field];out[key===null?(row.expected===null?'correctAbstention':'missedIntent'):key===row.expected?'correctSelection':'wrongSelection']++;}
  return out;
};
function historical(source,keys){
  const old=read('../20261204-native-property-disambiguation/comparison.json');
  const p=prepare(source);assert.deepEqual(compare(source,p,read('../20261204-native-property-disambiguation/decisions.json')),old);
  const rows=old.rows.map(row=>{
    const raw=candidates(keys,row.text);assert.deepEqual(ids(raw),row.candidates.map(c=>c.id));
    const binding=bind(source.packet,row.text),eligible=prefilter(raw,binding);
    const result=postSelect(eligible,row.hybrid,binding);
    return {id:row.id,expected:row.expected,binding,before:row.hybrid,after:result.selected,status:result.status,
      rawCandidates:ids(raw),filteredCandidates:ids(eligible),wasDispatched:row.decision!==null};
  });
  return {scope:'RETROSPECTIVE_FROZEN_DECISION_VETO_NOT_LIVE_MODEL_RESULT',summary:{before:count(rows,'before'),after:count(rows,'after'),
    oldBatchRows:rows.filter(r=>r.wasDispatched).length,emptyAfterFilter:rows.filter(r=>r.wasDispatched&&!r.filteredCandidates.length).map(r=>r.id)},rows};
}

export function report(source){const keys=catalogue(source);assert.equal(keys.length,10);return {externalModelCalls:0,fresh:fresh(source,keys),historical:historical(source,keys)};}
if(process.argv[1]===fileURLToPath(import.meta.url))console.log(JSON.stringify(report(prepareSources()),null,2));
