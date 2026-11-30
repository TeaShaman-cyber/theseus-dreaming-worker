// Synthetic conditional reuse only. A matching request does not prove a candidate true.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {prepare,atoms,verdict} from './prepare.mjs';
import {validatePremises} from './admission.mjs';
import {compareCodeUnits} from './ordering.mjs';
import {fixtures} from './semantic-refresh-fixtures.mjs';

const modes=['full','cited','whole','local'];
const fields=['extractor','model','prompt','query','runtime'];
const questions={
  A:'Independent replay reproduced the exact artifact output.',
  B:'Independent digest check of the exact artifact matches.',
  C:'Independent source inspection establishes exact artifact provenance.'
};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const sorted=xs=>[...xs].sort(compareCodeUnits);
const digest=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');

function preparedInput(f){
  assert.ok(f&&Array.isArray(f.sources)&&f.sources.length<=64);
  assert.ok(Buffer.byteLength(JSON.stringify(f.sources))<=64*1024);
  assert.deepEqual(sorted(Object.keys(f.identity)),fields);
  assert.ok(fields.every(k=>typeof f.identity[k]==='string'&&f.identity[k].length>0&&f.identity[k].length<=128));
  assert.ok(['COMPLETE','PARTIAL','STALE'].includes(f.coverage));
  const prepared=prepare(f.context,f.sources);
  const eligible=f.sources.filter(s=>!prepared.rejected.includes(s.id));
  const expected=sorted(eligible.map(s=>s.id));
  const links=sorted(eligible.map(s=>JSON.stringify([s.atom,s.id])));
  const complete=f.coverage==='COMPLETE'&&f.graph.subject===f.context.subject&&f.graph.revision===f.context.revision&&
    Array.isArray(f.graph.refs)&&same(sorted(f.graph.refs),expected)&&
    Array.isArray(f.graph.links)&&same(sorted(f.graph.links.map(link=>JSON.stringify(link))),links);
  return {prepared,complete};
}

function admission(p,req){
  assert.ok(p&&typeof p==='object'&&!Array.isArray(p));
  assert.deepEqual(sorted(Object.keys(p)),['id','refs','state']);
  assert.ok(['T','F','U'].includes(p.state));
  assert.ok(Array.isArray(p.refs)&&p.refs.every(r=>typeof r==='string'));
  validatePremises([p],[req.atom],req.context,req.sources);
}

function citedIdentity(entry,req){
  const current=new Map(req.sources.map(s=>[s.id,s]));
  return entry.candidate.refs.every(ref=>{
    const old=entry.request.sources.find(s=>s.id===ref);
    return old&&same(old,current.get(ref));
  });
}

export class Refresh{
  constructor(mode='local'){
    assert.ok(modes.includes(mode));
    this.mode=mode;
    this.cache=new Map();
  }
  apply(f,interpret){
    const {prepared,complete}=preparedInput(f);
    if(!complete){
      this.cache.clear();
      return {status:'BLOCKED',requests:0,hits:0,staleHits:0,rejected:0,premises:[],decision:null};
    }
    const result={status:'COMPLETE',requests:0,hits:0,staleHits:0,rejected:0};
    const premises=structuredClone(prepared.bound);
    const next=new Map();
    const snapshot={context:f.context,identity:f.identity,coverage:f.coverage,graph:f.graph,sources:f.sources};
    for(const atom of prepared.unresolved){
      const req={atom,question:questions[atom],context:f.context,identity:f.identity,
        sources:prepared.semantic.filter(s=>s.atom===atom)};
      const key=digest(this.mode==='whole'?{snapshot,req}:req);
      const old=this.cache.get(atom);
      const hit=this.mode!=='full'&&old&&(this.mode==='cited'?citedIdentity(old,req):old.key===key);
      let candidate;
      if(hit){
        result.hits++;
        result.staleHits+=Number(old.localKey!==digest(req));
        candidate=structuredClone(old.candidate);
      }else{
        result.requests++;
        candidate=interpret(structuredClone(req));
      }
      try{admission(candidate,req);}catch{
        result.rejected++;
        continue;
      }
      premises.push(structuredClone(candidate));
      next.set(atom,structuredClone({key,localKey:hit?old.localKey:digest(req),request:hit?old.request:req,candidate}));
    }
    this.cache=next;
    premises.sort((a,b)=>compareCodeUnits(a.id,b.id));
    if(premises.length!==atoms.length)result.status='UNASSESSED';
    return {...result,premises,decision:premises.length===atoms.length?verdict(premises):null};
  }
}

export function report(){
  const arms={};
  const all=Object.fromEntries(modes.map(mode=>[mode,new Refresh(mode)]));
  for(const mode of modes)arms[mode]={requests:0,hits:0,staleHits:0,rejected:0,blocked:0,goldMismatches:0,freshMismatches:0};
  const events=[];
  for(const f of fixtures){
    const outcomes={};
    for(const mode of modes){
      const outcome=all[mode].apply(f,req=>structuredClone(f.gold.find(p=>p.id===req.atom)));
      const m=arms[mode];
      for(const field of ['requests','hits','staleHits','rejected'])m[field]+=outcome[field];
      m.blocked+=Number(outcome.status==='BLOCKED');
      m.goldMismatches+=Number(!same(outcome.premises,f.gold??[]));
      if(mode!=='full')m.freshMismatches+=Number(!same(outcome.premises,outcomes.full.premises)||outcome.decision!==outcomes.full.decision);
      outcomes[mode]=outcome;
    }
    events.push({id:f.id,outcomes});
  }
  return {kind:'SCRIPTED_SEMANTIC_REFRESH_CONTROL',snapshots:fixtures.length,fixtureSha:digest(fixtures),arms,events};
}
