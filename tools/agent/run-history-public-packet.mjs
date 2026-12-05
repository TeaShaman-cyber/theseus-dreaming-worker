#!/usr/bin/env node
/** Operator-only admission and replay via the existing durable model pool. */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { prepareCheckpointedPilot2 } from '../../src/dreaming/checkpoint-pilot2.ts';
import { sha256Fingerprint } from '../../src/dreaming/proposal-schema.ts';
import { runPooledDurablePilot2 } from '../../src/dreaming/pooled-durable-pilot2.ts';
import { createOpenAIChatInference } from '../../src/dreaming/openai-provider-adapter.ts';
import { createPostgresPoolJournalStore, createPostgresPooledCompletionStore } from '../../src/dreaming/proposal-ledger-postgres.ts';

const VERSION = 'history-public-dreaming-v1';
const MAX_ATTEMPTS = 4;
const REPOS = new Set([
  'theseus-research', 'theseus-model-usage-lab', 'theseus-session-search-lab',
  'theseus-public-observatory', 'theseus-dreaming-worker',
  'theseus-repo-search-lab', 'theseus-math-research-lab',
]);
const REF = /^https:\/\/github\.com\/TeaShaman-cyber\/([a-z0-9-]+)\/issues\/[1-9][0-9]{0,5}(?:#issuecomment-[0-9]+)?$/;
const BASES = {
  openrouter: 'https://openrouter.int.exe.xyz/api/v1',
  nous: 'https://nous.int.exe.xyz/v1',
};

export function preparePublicAdmission(bytes, expectedDigest) {
  if (typeof bytes !== 'string' || Buffer.byteLength(bytes) > 400000 ||
      sha256Fingerprint(bytes) !== expectedDigest) throw Error('CANDIDATE_DIGEST');
  const request = JSON.parse(bytes);
  if (request.scope !== 'PUBLICATION_SAFE' ||
      request.packet?.acceptedNewEvidence !== false) throw Error('UNACCEPTED_CANDIDATE_REQUIRED');
  const { evidence, coverage } = request.packet;
  if (!Array.isArray(evidence) || evidence.length > 28 ||
      coverage?.state !== 'PARTIAL' || coverage.currentness !== 'UNKNOWN')
    throw Error('PUBLIC_CANDIDATE_BOUND');
  for (const item of evidence) {
    const match = typeof item?.sourceRef === 'string' && REF.exec(item.sourceRef);
    if (!match || match[0] !== item.sourceRef || !REPOS.has(match[1])) throw Error('PUBLIC_EVIDENCE_REF');
    const cap = item.sourceRef.includes('#issuecomment-') ? 1800 : 2400;
    if (typeof item.text !== 'string' || [...item.text].length > cap ||
        sha256Fingerprint(item.text) !== item.evidenceHash) throw Error('EVIDENCE_DIGEST_OR_BOUND');
  }
  // Existing work identity ignores packetId and the admission flag. Preparation
  // is never authority; this explicit operator call admits exact reviewed bytes.
  request.packet.acceptedNewEvidence = evidence.length > 0;
  const acceptedSourceFingerprint = sha256Fingerprint(JSON.stringify(evidence));
  const { input } = prepareCheckpointedPilot2({
    request, acceptedSourceFingerprint, analysisVersion: VERSION,
    checkpoint: {status:'AVAILABLE',committed:null},
  });
  return {request:input.request,acceptedSourceFingerprint,analysisVersion:VERSION};
}

export function freeCatalogContains(catalog, model) {
  if (typeof model !== 'string' || !model.endsWith(':free') || !Array.isArray(catalog?.data)) return false;
  const matches = catalog.data.filter(item=>item.id===model);
  if (matches.length!==1) return false;
  const p = matches[0].pricing;
  const zero = v => v === 0 || v === '0';
  return !!p && zero(p.prompt) && zero(p.completion) && Object.values(p).every(zero);
}

function policy(routes, maxInvocations, clock) {
  return {routes, taskClass:'analysis',maxAttempts:MAX_ATTEMPTS,maxInvocations,
    rotation:0,cooldowns:[],clock};
}

/** Zero-budget read/recovery first: no catalog fetch or model call on replay. */
export async function runPublicAdmission(input, {journal,workStore}, getRoutes, maxInvocations, clock=Date.now) {
  if (!Number.isInteger(maxInvocations)||maxInvocations<0||maxInvocations>MAX_ATTEMPTS)
    throw Error('PUBLIC_ADMISSION_INVOCATION_BOUND');
  const probe = await runPooledDurablePilot2(input,policy([],0,clock),journal,workStore);
  if (maxInvocations===0 || probe.decision!=='BUDGET_EXHAUSTED') return probe;
  const routes=await getRoutes();
  return runPooledDurablePilot2(input,policy(routes,maxInvocations,clock),journal,workStore);
}

async function liveRoutes(config) {
  if (!Array.isArray(config?.routes)||config.routes.length<2||config.routes.length>MAX_ATTEMPTS)
    throw Error('PUBLIC_ROUTE_COUNT');
  const catalog = new Map(), routes=[];
  for(const r of config.routes){
    if (!Object.hasOwn(BASES,r.provider) || typeof r.model!=='string' || !r.model.endsWith(':free') ||
        typeof r.id!=='string'||!r.id.trim()||typeof r.modelFamily!=='string'||!r.modelFamily.trim()||
        !Number.isInteger(r.maxOutputTokens)||r.maxOutputTokens<1||r.maxOutputTokens>32768 ||
        Object.keys(r).some(k=>!['provider','model','id','modelFamily','maxOutputTokens'].includes(k)))
      throw Error('PUBLIC_ROUTE_CONFIG');
  }
  for(const r of config.routes){
    const base=BASES[r.provider];
    if(!catalog.has(r.provider)){
      try{
        const res=await fetch(base+'/models',{signal:AbortSignal.timeout(10000),redirect:'error'});
        catalog.set(r.provider,res.ok?await res.json():null);
      }catch{catalog.set(r.provider,null);}
    }
    const present=freeCatalogContains(catalog.get(r.provider),r.model);
    routes.push({id:r.id,provider:r.provider,model:r.model,modelFamily:r.modelFamily,
      admission:present?'FREE_RESEARCH':'NOT_AUTHORIZED',qualifiedTasks:['analysis'],
      catalog:present?'PRESENT':'UNKNOWN',catalogValidUntilMs:Date.now()+300000,
      infer:createOpenAIChatInference({baseURL:base,configuredProvider:r.provider,configuredModel:r.model,
        configuredModelFamily:r.modelFamily,maxOutputTokens:r.maxOutputTokens,timeoutMs:90000,stream:true})});
  }
  return routes;
}

async function main(){
  const {values}=parseArgs({options:{
    candidate:{type:'string'},'accept-sha256':{type:'string'},
    routes:{type:'string'},'max-invocations':{type:'string'},
  }});
  if(!values.candidate||!values['accept-sha256']||!values['max-invocations']?.match(/^[0-4]$/))
    throw Error('Usage: --candidate FILE --accept-sha256 sha256:DIGEST --max-invocations 0..4 [--routes FILE]');
  const budget=Number(values['max-invocations']);
  if(budget>0&&!values.routes)throw Error('PUBLIC_ROUTE_CONFIG_REQUIRED');
  const raw=readFileSync(values.candidate);
  const bytes=raw.toString('utf8');
  if(!Buffer.from(bytes,'utf8').equals(raw))throw Error('CANDIDATE_UTF8');
  const input=preparePublicAdmission(bytes,values['accept-sha256']);
  const connectionString=process.env.LEDGER_DATABASE_URL;
  if(!connectionString)throw Error('EXISTING_LAB_LEDGER_REQUIRED');
  const opts={connectionString};
  const result=await runPublicAdmission(input,{
    journal:createPostgresPoolJournalStore(opts),
    workStore:createPostgresPooledCompletionStore(opts,input),
  },()=>liveRoutes(JSON.parse(readFileSync(values.routes,'utf8'))),budget);
  process.stdout.write(JSON.stringify(result,null,2)+'\n');
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  main().catch(error=>{
    // Do not leak connection strings or provider response bodies.
    process.stderr.write('PUBLIC_ADMISSION_FAILED: '+(error instanceof Error && /^[A-Z_]+$/.test(error.message)?error.message:'invalid input or runtime failure')+'\n');
    process.exitCode=2;
  });
}
