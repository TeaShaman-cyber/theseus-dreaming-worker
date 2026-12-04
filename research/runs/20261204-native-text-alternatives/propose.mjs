/** Offline controlled-clause extraction. Syntactic coverage is not semantic completeness. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {isDeepStrictEqual as equal} from 'node:util';
import {prepareSources} from '../20261204-native-property-lookup/lookup.mjs';
import {bind} from '../20261204-native-property-constraints/guard.mjs';
import {resolve} from '../20261204-native-property-alternatives/resolve.mjs';

const MAX_LENGTH=512;
const MAX_BRANCHES=8;
const envelope=branches=>({origin:'PROPOSED',roster:'UNKNOWN',branches});
const unknown=(id,reason)=>({id,kind:'UNRESOLVED',reason});
const witness=(text,start,end)=>({start,end,text:text.slice(start,end)});
const unbound=reason=>({envelope:envelope([unknown('b1',reason)]),spans:[],tailSpan:null,syntax:'UNRESOLVED'});
const validText=text=>typeof text==='string'&&text.length<=MAX_LENGTH&&!/[\r\n]/.test(text);

function propertyTail(text){
  if(!validText(text))return null;
  const comma=text.lastIndexOf(',');
  if(comma<0)return null;
  const start=comma+1;
  const tail=text.slice(start).trim();
  const member=/^(?:give|return) the member hash of ([A-Za-z0-9._-]{1,128}?)[?.]?$/i.exec(tail);
  if(member)return {comma,tail,span:witness(text,start,text.length),property:{property:'member_sha256',member:member[1]}};
  if(/^(?:give|return) the failure code[?.]?$/i.test(tail))return {comma,tail,span:witness(text,start,text.length),property:{property:'failure_code'}};
  return null;
}

function clauses(text,end){
  const head=text.slice(0,end);
  const matches=[...head.matchAll(/, or (?:alternatively )?/gi)];
  const spans=[];
  let start=0;
  for(const match of matches){
    spans.push(witness(text,start,match.index));
    start=match.index+match[0].length;
  }
  spans.push(witness(text,start,end));
  return spans;
}

function bindClause(packet,span,tail,id){
  const c=span.text;
  const normalized=c.charAt(0).toUpperCase()+c.slice(1);
  const binding=bind(packet,normalized+', '+tail.tail);
  if(binding.status!=='BOUND'||binding.prefix!==normalized+','||binding.remainder!==tail.tail)return unknown(id,'UNSUPPORTED_SCOPE_CLAUSE');
  return {id,kind:'BOUND',constraint:binding.constraint,...tail.property};
}

export function propose(packet,text){
  if(!validText(text))return unbound('INPUT_BOUND_OR_FORMAT');
  const tail=propertyTail(text);
  if(!tail)return unbound('UNSUPPORTED_PROPERTY_TAIL');
  const spans=clauses(text,tail.comma);
  if(spans.length>MAX_BRANCHES)return unbound('BRANCH_BOUND');
  const branches=spans.map((span,index)=>bindClause(packet,span,tail,`b${index+1}`));
  const n=branches.filter(b=>b.kind==='BOUND').length;
  return {envelope:envelope(branches),spans,tailSpan:tail.span,syntax:n===branches.length?'FULL_GRAMMAR_MATCH':n?'PARTIAL_GRAMMAR_MATCH':'UNRESOLVED'};
}

function firstClause(packet,text){
  const tail=propertyTail(text);
  if(!tail)return [];
  const b=bind(packet,text);
  return b.status==='BOUND'?[{constraint:b.constraint,...tail.property}]:[];
}

const unique=rows=>rows.filter((row,index)=>!rows.slice(0,index).some(r=>equal(r,row)));
function descriptors(proposal){
  return unique(proposal.envelope.branches.filter(b=>b.kind==='BOUND').map(({id,kind,...descriptor})=>descriptor));
}
function score(expected,actual){
  const gold=unique(expected);
  const actualUnique=unique(actual);
  const matched=actualUnique.filter(a=>gold.some(g=>equal(a,g)));
  const missing=gold.filter(g=>!actualUnique.some(a=>equal(a,g)));
  const extra=actualUnique.filter(a=>!gold.some(g=>equal(a,g)));
  return {matched,missing,extra};
}
function summarize(rows,field){
  return Object.fromEntries(['matched','missing','extra'].map(key=>[key,rows.reduce((n,r)=>n+r[field][key].length,0)]));
}
export function report(source){
  const fixture=JSON.parse(readFileSync(new URL('./fixture.json',import.meta.url)));
  assert.equal(fixture.rows.length,20);
  assert.equal(new Set(fixture.rows.map(r=>r.id)).size,20);
  const rows=fixture.rows.map(row=>{
    const proposal=propose(source.packet,row.text);
    const result=resolve(source,proposal.envelope);
    const first=firstClause(source.packet,row.text);
    return {...row,proposal,result,firstClause:score(row.expected,first),proposed:score(row.expected,descriptors(proposal))};
  });
  return {scope:fixture.scope,externalModelCalls:0,summary:{expectedBranches:rows.reduce((n,r)=>n+unique(r.expected).length,0),
    firstClause:summarize(rows,'firstClause'),proposed:summarize(rows,'proposed'),
    fullGrammarRows:rows.filter(r=>r.proposal.syntax==='FULL_GRAMMAR_MATCH').length,
    partialGrammarRows:rows.filter(r=>r.proposal.syntax==='PARTIAL_GRAMMAR_MATCH').length,
    unresolvedRows:rows.filter(r=>r.proposal.envelope.branches.some(b=>b.kind==='UNRESOLVED')).length,
    promoted:rows.filter(r=>r.result.commonKey!==null||r.result.authority!=='NONE_RESEARCH_ONLY').length},rows};
}

if(process.argv[1]===fileURLToPath(import.meta.url))console.log(JSON.stringify(report(prepareSources()),null,2));
