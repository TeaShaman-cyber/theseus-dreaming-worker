#!/usr/bin/env node
/** Operator-only admission and replay via the existing durable model pool. */
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { prepareCheckpointedPilot2 } from '../../src/dreaming/checkpoint-pilot2.ts';
import { fingerprintProposal, sha256Fingerprint } from '../../src/dreaming/proposal-schema.ts';
import { readVerifiedCompletion } from '../../src/dreaming/durable-pilot2.ts';
import { preparePoolJournal, replayPoolJournal } from '../../src/dreaming/pool-attempt-journal.ts';
import { buildPoolCompletion } from '../../src/dreaming/pool-completion.ts';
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
  // Validate all original fields before canonicalizing equivalent content.
  const checked=prepareCheckpointedPilot2({
    request,acceptedSourceFingerprint:expectedDigest,analysisVersion:VERSION,
    checkpoint:{status:'AVAILABLE',committed:null},
  }).input.request;
  const ordered=[...checked.packet.evidence].sort((a,b)=>a.sourceRef<b.sourceRef?-1:a.sourceRef>b.sourceRef?1:0);
  const acceptedSourceFingerprint=sha256Fingerprint(JSON.stringify(ordered));
  const canonical={...checked,packet:{...checked.packet,evidence:ordered,
    packetId:'indexed-public-'+acceptedSourceFingerprint.slice(7,23),
    acceptedNewEvidence:ordered.length>0}};
  const {input}=prepareCheckpointedPilot2({
    request:canonical,acceptedSourceFingerprint,analysisVersion:VERSION,
    checkpoint:{status:'AVAILABLE',committed:null},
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

export function guardCatalogDeadline(infer, deadline, clock=Date.now) {
  return async (...args)=>{
    if(!Number.isSafeInteger(deadline)||clock()>=deadline)throw Error('PUBLIC_CATALOG_EXPIRED');
    return infer(...args);
  };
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
        const data=res.ok?await res.json():null;
        catalog.set(r.provider,{data,deadline:Date.now()+300000});
      }catch{catalog.set(r.provider,{data:null,deadline:0});}
    }
    const {data,deadline}=catalog.get(r.provider);
    const present=freeCatalogContains(data,r.model);
    routes.push({id:r.id,provider:r.provider,model:r.model,modelFamily:r.modelFamily,
      admission:present?'FREE_RESEARCH':'NOT_AUTHORIZED',qualifiedTasks:['analysis'],
      catalog:present?'PRESENT':'UNKNOWN',catalogValidUntilMs:deadline,
      infer:guardCatalogDeadline(createOpenAIChatInference({baseURL:base,configuredProvider:r.provider,configuredModel:r.model,
        configuredModelFamily:r.modelFamily,maxOutputTokens:r.maxOutputTokens,timeoutMs:90000,stream:true}),deadline)});
  }
  return routes;
}

/** No filesystem path is accepted from a caller. The envelope is bounded before parsing. */
export async function readPublicEnvelope(stream) {
  const chunks=[];
  let size=0;
  for await (const chunk of stream) {
    const bytes=Buffer.isBuffer(chunk)?chunk:Buffer.from(chunk);
    size+=bytes.length;
    if(size>1000000)throw Error('PUBLIC_ENVELOPE_BOUND');
    chunks.push(bytes);
  }
  const raw=Buffer.concat(chunks);
  const text=raw.toString('utf8');
  if(!Buffer.from(text,'utf8').equals(raw))throw Error('PUBLIC_ENVELOPE_UTF8');
  const envelope=JSON.parse(text);
  if(!envelope||typeof envelope.candidate!=='string'||
    Object.keys(envelope).some(k=>!['candidate','routes'].includes(k)))
    throw Error('PUBLIC_ENVELOPE');
  return envelope;
}

/** Pure readback, not completion recovery or canonical promotion. */
export async function readPublicHypotheses(input,{journal,workStore}) {
  const prepared=prepareCheckpointedPilot2({...input,checkpoint:{status:'AVAILABLE',committed:null}});
  const base={workFingerprint:prepared.workFingerprint,externalModelCalls:0,canonicalWrites:0};
  const empty=status=>({...base,status,candidates:[],failures:[],completionFingerprint:null});
  if(prepared.skipDecision)return empty(prepared.skipDecision);
  const context=preparePoolJournal(input);
  const current=await journal.read(input);
  const completion=await readVerifiedCompletion(workStore,context.workFingerprint);
  if(current.status==='ABSENT'&&!completion)return empty('NOT_RUN');
  if(current.status!=='JOURNAL'){
    if(completion||current.status==='COMPLETION_EXISTS')throw Error('PUBLIC_READBACK_CONFLICT');
    return empty('STORAGE_UNKNOWN');
  }
  const state=replayPoolJournal(context,current.state.entries);
  if(Boolean(completion)!==current.completionExists)throw Error('PUBLIC_READBACK_CONFLICT');
  if(completion&&buildPoolCompletion(input,state.entries).projectionFingerprint!==completion.projectionFingerprint)
    throw Error('PUBLIC_READBACK_CONFLICT');
  const candidates=state.validated.flatMap(({start,result})=>result.proposalSet.proposals.map(proposal=>({
    attemptId:start.attemptId,route:start.route,receipt:result.receipt,
    proposalFingerprint:fingerprintProposal(proposal),proposal,
  })));
  const failures=state.failures.map(({start,result})=>({
    attemptId:start.attemptId,route:start.route,code:result.code,httpStatus:result.httpStatus??null,
  }));
  return {...base,status:completion?'COMPLETE':state.unresolved?'EXECUTION_UNKNOWN':'PARTIAL',
    journalTip:state.tip,remainingAttempts:state.remainingAttempts,
    attempts:state.attempts.length,validatedPerspectives:state.validated.length,
    completionFingerprint:completion?.projectionFingerprint??null,candidates,failures};
}

async function main(){
  const {values}=parseArgs({options:{
    'accept-sha256':{type:'string'},'max-invocations':{type:'string'},readback:{type:'boolean'},
  }});
  if(!values['accept-sha256']||!values['max-invocations']?.match(/^[0-4]$/))
    throw Error('Usage: stdin JSON {candidate,routes?} --accept-sha256 sha256:DIGEST --max-invocations 0..4 [--readback]');
  const budget=Number(values['max-invocations']);
  if(values.readback&&budget!==0)throw Error('READBACK_REQUIRES_ZERO_BUDGET');
  const envelope=await readPublicEnvelope(process.stdin);
  if(budget>0&&!envelope.routes)throw Error('PUBLIC_ROUTE_CONFIG_REQUIRED');
  const input=preparePublicAdmission(envelope.candidate,values['accept-sha256']);
  const connectionString=process.env.LEDGER_DATABASE_URL;
  if(!connectionString)throw Error('EXISTING_LAB_LEDGER_REQUIRED');
  const opts={connectionString};
  const storage={
    journal:createPostgresPoolJournalStore(opts),
    workStore:createPostgresPooledCompletionStore(opts,input),
  };
  const result=values.readback?await readPublicHypotheses(input,storage):
    await runPublicAdmission(input,storage,()=>liveRoutes(envelope.routes),budget);
  process.stdout.write(JSON.stringify(result,null,2)+'\n');
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  main().catch(error=>{
    // Do not leak connection strings or provider response bodies.
    process.stderr.write('PUBLIC_ADMISSION_FAILED: '+(error instanceof Error && /^[A-Z_]+$/.test(error.message)?error.message:'invalid input or runtime failure')+'\n');
    process.exitCode=2;
  });
}
