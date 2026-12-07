/** Offline calibration only: text selects a typed key, never execution authority. */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {prepareSources,lookup} from '../20261204-native-property-lookup/lookup.mjs';

const unique=rows=>rows.length===1?rows[0]:null;
const normalized=text=>typeof text==='string'&&text.length<=512&&!/[\r\n]/.test(text)?text.trim().replace(/ +/g,' '):'';
const aliases=scope=>scope.subject==='live-birch-124-v6-raw'?[scope.subject,'Birch v6']:[scope.subject];
const subjectMatches=(key,subject)=>key.aliases.some(a=>a.toLowerCase()===subject.toLowerCase());

export function catalogue(source){
  const keys=[];
  const add=request=>{
    const receipt=lookup(source,request);
    if(receipt.status!=='FOUND')return null;
    const key={id:[request.scope.subject,request.property,request.member??request.ordinal].join('/'),aliases:aliases(request.scope),request};
    return key;
  };
  for(const obs of source.packet.observations){
    const scope=obs.scope;
    if(scope.role==='artifact-content'){
      for(const member of scope.binding.members){
        const key=add({scope,property:'member_sha256',member});
        if(key)keys.push(key);
      }
    }
    if(scope.role==='journal-execution'&&obs.source==='v6'){
      // Fixed research bound: the verified v6 journal has five entries.
      // No partial catalogue if its recorded failure count cannot be recovered.
      const failures=[];
      for(let ordinal=0;ordinal<16;ordinal++){
        const key=add({scope,property:'failure_code',event_kind:'KNOWN_FAILURE',ordinal});
        if(key)failures.push(key);
      }
      if(failures.length===obs.value.knownFailures)keys.push(...failures);
    }
  }
  return keys;
}

const memberGrammar=/^(?:what is|give|return|show)(?: the)? (?:exact )?(?:sha-?256(?: digest)?|member hash) (?:of|for) ([A-Za-z][A-Za-z0-9-]*) ([A-Za-z0-9._-]+?)[?.]?$/i;
const failureGrammar=/^(?:what is|give|return|show)(?: the)? (?:exact )?(?:journal )?KNOWN_FAILURE (?:event )?code (?:in|for) ([A-Za-z0-9 -]+?)(?: at ordinal (0|[1-9][0-9]{0,2}))?[?.]?$/i;

export function select(keys,text){
  text=normalized(text);
  const member=memberGrammar.exec(text);
  if(member)return unique(keys.filter(k=>k.request.property==='member_sha256'&&subjectMatches(k,member[1])&&k.request.member===member[2]));
  const failure=failureGrammar.exec(text);
  if(failure)return unique(keys.filter(k=>k.request.property==='failure_code'&&subjectMatches(k,failure[1])&&(failure[2]===undefined||k.request.ordinal===Number(failure[2]))));
  return null;
}

// Deliberately simple comparison: unique keyword hit, without sentence semantics.
const escapeRegex=text=>text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const contains=(text,token)=>new RegExp(`(?:^|[^A-Za-z0-9_-])${escapeRegex(token)}(?:$|[^A-Za-z0-9_-])`,'i').test(text);
export function keyword(keys,text){
  text=normalized(text);
  return unique(keys.filter(k=>k.aliases.some(a=>contains(text,a))&&(
    k.request.property==='member_sha256'?/\b(?:sha-?256|hash)\b/i.test(text)&&contains(text,k.request.member):
      /\bKNOWN_FAILURE\b/i.test(text)&&/\bcode\b/i.test(text))));
}

function evaluate(source,keys,rows){
  const methods={strict:select,keyword};
  const summary=Object.fromEntries(Object.keys(methods).map(name=>[name,{correctSelection:0,wrongSelection:0,missedIntent:0,correctAbstention:0}]));
  const results=rows.map(row=>{
    const outcomes={};
    for(const [name,method] of Object.entries(methods)){
      const chosen=method(keys,row.text);
      const receipt=chosen?lookup(source,chosen.request):null;
      if(chosen&&receipt.status!=='FOUND')throw new Error('selected key failed lookup');
      const selected=chosen?.id??null;
      const result=selected===null?(row.expected===null?'correctAbstention':'missedIntent'):
        (selected===row.expected?'correctSelection':'wrongSelection');
      summary[name][result]++;
      outcomes[name]={selected,result,...(receipt?{source:receipt.source}: {})};
    }
    return {...row,outcomes};
  });
  return {rows:results,summary};
}

export function report(source){
  const fixture=JSON.parse(readFileSync(new URL('./fixture.json',import.meta.url)));
  const keys=catalogue(source);
  const main=evaluate(source,keys,fixture.rows);
  const original=evaluate(source,keys,fixture.original_calibration);
  return {scope:fixture.scope,externalModelCalls:0,catalogue:keys.map(k=>k.id),...main,original_calibration:original.rows,original_summary:original.summary};
}

if(process.argv[1]===fileURLToPath(import.meta.url))console.log(JSON.stringify(report(prepareSources()),null,2));
