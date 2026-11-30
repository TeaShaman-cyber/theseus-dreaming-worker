import assert from 'node:assert/strict';
import test from 'node:test';
import { runPooledDurablePilot2 } from '../src/dreaming/pooled-durable-pilot2.ts';
import { ProviderAdapterError } from '../src/dreaming/openai-provider-adapter.ts';
import { PoolStartDeferred, preparePoolJournal, poolJournalAdmission, makePoolJournalEntry, replayPoolJournal } from '../src/dreaming/pool-attempt-journal.ts';

const request = {
  acceptedSourceFingerprint:'sha256:'+'a'.repeat(64),analysisVersion:'pooled-executor-test',
  request:{scope:'SYNTHETIC_FIXTURE',task:'Analyze fixture.',packet:{
    schema:'theseus-evidence-packet-v1',packetId:'pool-fixture',acceptedNewEvidence:true,
    coverage:{state:'COMPLETE',currentness:'CURRENT'},
    evidence:[{sourceRef:'fixture:1',evidenceHash:'sha256:fixture',text:'Synthetic observation.'}],
  }},
};
const proposal={type:'FACT',claim:'Synthetic observation.',source_refs:[{source_ref:'fixture:1',evidence_hash:'sha256:fixture'}]};
const body=JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[proposal]});
const route=(id,calls,behavior='success',extra={})=>({
  id,provider:'provider-'+id,model:'model-'+id,modelFamily:id,admission:'FREE_RESEARCH',
  qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:100000,
  async infer(){
    calls.push(id);
    if(behavior==='429')throw new ProviderAdapterError('RATE_LIMITED','fixture rate limit',{status:429,retryAfterMs:5000,providerState:'RESPONDED'});
    if(behavior==='unknown')throw new ProviderAdapterError('TIMEOUT','fixture timeout',{providerState:'UNKNOWN'});
    if(behavior==='generic')throw Error('unclassified callback failure');
    if(behavior==='402')throw new ProviderAdapterError('HTTP_ERROR','fixture payment required',{status:402,providerState:'RESPONDED'});
    return {provider:'provider-'+id,model:behavior==='wrong-model'?'wrong': 'model-'+id,
      finishReason:behavior==='length'?'length':'stop',
      text:behavior==='duplicate'?JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[proposal,proposal]}):body};
  },...extra,
});
const policy=(routes,extra={})=>({routes,taskClass:'analysis',maxAttempts:4,maxInvocations:4,rotation:0,cooldowns:[],clock:()=>100,...extra});
function fake({loseStartAck=false,loseOutcomeAck=false,loseCompleteAck=false}={}){
  let entries=[],ownerToken=null,completion=null;
  const state=raw=>replayPoolJournal(preparePoolJournal(raw),entries);
  const read=async raw=>entries.length?{status:'JOURNAL',ownerToken,completionExists:completion!==null,state:state(raw)}:{status:'ABSENT'};
  const journal={read,async admit(raw,max,owner){
    if(!entries.length){ownerToken=owner;entries=[makePoolJournalEntry(null,poolJournalAdmission(preparePoolJournal(raw),max))];}
    return read(raw);
  },async append(raw,tip,event){
    assert.equal(tip,state(raw).tip);
    const next=[...entries,makePoolJournalEntry(entries.at(-1),event)];
    replayPoolJournal(preparePoolJournal(raw),next);
    entries=next;
    if(loseStartAck&&event.kind==='START')throw Error('simulated lost start ack');
    if(loseOutcomeAck&&event.kind==='VALIDATED')throw Error('simulated lost outcome ack');
    return state(raw);
  }};
  const workStore={async readCompletion(){return structuredClone(completion);},async complete(owner,candidate){
    assert.equal(owner,ownerToken);assert.equal(completion,null);completion=structuredClone(candidate);
    if(loseCompleteAck)throw Error('simulated lost completion ack');
  }};
  return {journal,workStore,run:(p,r=request)=>runPooledDurablePilot2(r,p,journal,workStore),get state(){return state(request);}};
}
test('resumes only missing slot after typed 429, commits, and replays with no calls',async()=>{
  const calls=[],store=fake({loseCompleteAck:true});
  const p=policy([route('a',calls),route('b',calls,'429'),route('c',calls)]);
  const first=await store.run({...p,maxInvocations:2});
  assert.equal(first.decision,'BUDGET_EXHAUSTED');assert.equal(first.attemptedPasses,2);
  assert.deepEqual(calls,['a','b']);
  const frozen=structuredClone(store.state.validated[0]);
  assert.equal(store.state.failures[0].result.cooldown.notBeforeMs,5100);
  const next=await store.run({...p,maxInvocations:1,rotation:first.nextRotation});
  assert.equal(next.decision,'COMMITTED');assert.equal(next.attemptedPasses,1);
  assert.deepEqual(calls,['a','b','c']);
  assert.deepEqual(store.state.validated[0],frozen);
  assert.equal(next.completion.checkpoint.resultFingerprint,store.state.tip);
  assert.deepEqual(next.completion.records.map(r=>r.origin.route.id),['a','c']);
  const again=await store.run({...p,routes:[],maxInvocations:0});
  assert.equal(again.decision,'ALREADY_PROCESSED');assert.equal(again.attemptedPasses,0);
  assert.deepEqual(again.completion,next.completion);
  assert.deepEqual(calls,['a','b','c']);
});
test('unknown callback outcome and uncertain start cannot grant another dispatch',async()=>{
  for(const behavior of ['unknown','generic']){
    const calls=[],store=fake(),p=policy([route('a',calls,behavior),route('b',calls),route('c',calls)]);
    assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN');
    assert.equal((await store.run(p)).attemptedPasses,0);
    assert.deepEqual(calls,['a']);
  }
  const calls=[],store=fake({loseStartAck:true}),p=policy([route('a',calls),route('b',calls)]);
  assert.equal((await store.run(p)).decision,'STORAGE_UNKNOWN');
  assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN');
  assert.deepEqual(calls,[]);
});
test('lost successful outcome acknowledgement does not replay the frozen analysis',async()=>{
  const calls=[],store=fake({loseOutcomeAck:true});
  const p=policy([route('a',calls),route('b',calls)]);
  assert.equal((await store.run(p)).decision,'STORAGE_UNKNOWN');
  assert.deepEqual(calls,['a']);
  assert.equal((await store.run({...p,maxInvocations:1})).decision,'STORAGE_UNKNOWN');
  assert.deepEqual(calls,['a','b']);
  assert.equal((await store.run({...p,maxInvocations:0})).decision,'COMMITTED');
  assert.deepEqual(calls,['a','b']);
});
test('invalid artifacts and refused billing do not freeze a slot or select unapproved routes',async()=>{
  for(const behavior of ['wrong-model','duplicate','length','402']){
    const calls=[],store=fake();
    const p=policy([route('a',calls,behavior),route('b',calls),route('c',calls),
      route('paid',calls,'success',{admission:'NOT_AUTHORIZED'})]);
    const out=await store.run(p);
    assert.equal(out.decision,'COMMITTED',behavior);
    assert.deepEqual(calls,['a','b','c']);
    assert.equal(store.state.validated.length,2);
    assert.equal(store.state.failures.length,1);
    if(behavior==='402')assert.equal(store.state.failures[0].result.cooldown.notBeforeMs,Number.MAX_SAFE_INTEGER);
  }
});
test('no-data, inadequate budget and no eligible pair have zero callbacks',async()=>{
  const calls=[],store=fake(),p=policy([route('a',calls),route('b',calls)]);
  const noData={...request,request:{...request.request,packet:{...request.request.packet,acceptedNewEvidence:false}}};
  assert.equal((await store.run(p,noData)).decision,'NO_DATA');
  assert.equal((await store.run({...p,maxInvocations:1})).decision,'BUDGET_EXHAUSTED');
  assert.equal((await store.run({...p,routes:[route('a',calls),route('b',calls,'success',{admission:'UNKNOWN'})]})).decision,'INSUFFICIENT_ELIGIBILITY');
  assert.equal((await store.journal.read(request)).status,'ABSENT');
  assert.deepEqual(calls,[]);
});
test('full external cooldown set plus journal failure preserves all relevant restrictions',async()=>{
  const calls=[],store=fake();
  const cooldowns=Array.from({length:255},(_,i)=>({scope:'provider',key:'unrelated-'+i,notBeforeMs:9000}));
  cooldowns.push({scope:'route',key:'c',notBeforeMs:6000});
  const routes=[route('a',calls),route('b',calls,'429'),route('c',calls),route('d',calls,'success',{provider:'provider-b'})];
  const p=policy(routes,{cooldowns});
  const first=await store.run(p);
  assert.equal(first.decision,'DEFERRED');
  assert.equal(first.wakeAtMs,5100);
  assert.deepEqual(calls,['a','b']);
  const resumed=await store.run({...p,clock:()=>5100,rotation:first.nextRotation});
  assert.equal(resumed.decision,'COMMITTED');
  assert.deepEqual(calls,['a','b','d']);
});

test('shared cooldown prevents admission, expires, and locked deferral consumes no attempt',async()=>{
  const calls=[],store=fake(),p=policy([route('a',calls),route('b',calls)]);
  let clock=100;
  store.journal.readCooldowns=async providers=>{
    assert.deepEqual(providers,['provider-a','provider-b']);
    return [{scope:'provider',key:'provider-a',notBeforeMs:5100}];
  };
  const waiting=await store.run({...p,clock:()=>clock});
  assert.equal(waiting.decision,'DEFERRED');assert.equal(waiting.wakeAtMs,5100);
  assert.equal(waiting.attemptedPasses,0);
  assert.equal((await store.journal.read(request)).status,'ABSENT');
  clock=5100;
  const append=store.journal.append;
  store.journal.append=async (raw,tip,event)=>{
    if(event.kind==='START')throw new PoolStartDeferred(6100);
    return append(raw,tip,event);
  };
  const race=await store.run({...p,clock:()=>clock});
  assert.equal(race.decision,'DEFERRED');assert.equal(race.wakeAtMs,6100);
  assert.equal(race.attemptedPasses,0);assert.equal(store.state.attempts.length,0);
  assert.deepEqual(calls,[]);
  store.journal.append=append;clock=6100;
  assert.equal((await store.run({...p,clock:()=>clock})).decision,'COMMITTED');
  assert.deepEqual(calls,['a','b']);
});
test('shared cooldown is merged with local and caller restrictions; alternative is selected',async()=>{
  const calls=[],store=fake(),p=policy([route('a',calls),route('b',calls),route('c',calls),route('d',calls)]);
  store.journal.readCooldowns=async()=>[{scope:'provider',key:'provider-a',notBeforeMs:5100}];
  const next=await store.run({...p,cooldowns:[{scope:'provider',key:'provider-b',notBeforeMs:6100}]});
  assert.equal(next.decision,'COMMITTED');
  assert.deepEqual(calls,['c','d']);
});

test('rejects each invalid execution bound before journal admission or inference',async()=>{
  for(const invalid of [
    {maxAttempts:1},{maxAttempts:201},{maxAttempts:2.5},
    {maxInvocations:-1},{maxInvocations:201},{maxInvocations:2.5},{clock:null},
  ]){
    const calls=[],store=fake();
    await assert.rejects(store.run(policy([route('a',calls),route('b',calls)],invalid)),/POOL_EXECUTION_BUDGET/);
    assert.equal((await store.journal.read(request)).status,'ABSENT');
    assert.deepEqual(calls,[]);
  }
  for(const n of [-1,0.5,Number.MAX_SAFE_INTEGER+1]){
    const calls=[],store=fake();
    await assert.rejects(store.run(policy([route('a',calls),route('b',calls)],{clock:()=>n})),/POOL_EXECUTION_CLOCK/);
    assert.deepEqual(calls,[]);
  }
  const calls=[],store=fake();
  await assert.rejects(store.run(policy([route('a',calls,'success',{infer:null}),route('b',calls)])),/POOL_EXECUTION_ADAPTER/);
  assert.deepEqual(calls,[]);
});

test('exact valid attempt limits and zero clock do not exclude admissible work',async()=>{
  for(const n of [2,200]){
    const calls=[],store=fake();
    const p=policy([route('a',calls),route('b',calls)],{maxAttempts:n,maxInvocations:n,clock:()=>0});
    assert.equal((await store.run(p)).decision,'COMMITTED');
    assert.deepEqual(calls,['a','b']);
  }
});

test('provider failure classification preserves actual status, retry hint and provider restriction',async()=>{
  for(const [code,status,wait,wake] of [
    ['RATE_LIMITED',429,undefined,Number.MAX_SAFE_INTEGER],
    ['RATE_LIMITED',429,0,100],
    ['HTTP_ERROR',500,undefined,Number.MAX_SAFE_INTEGER],
    ['HTTP_ERROR',500,12.5,113],
    ['HTTP_ERROR',400,undefined,null],
    ['HTTP_ERROR',401,0,Number.MAX_SAFE_INTEGER],
    ['HTTP_ERROR',403,undefined,Number.MAX_SAFE_INTEGER],
    ['MALFORMED_RESPONSE',undefined,undefined,null],
  ]){
    const calls=[],store=fake();
    const a=route('a',calls,'success',{async infer(){
      calls.push('a');
      throw new ProviderAdapterError(code,'injected transport failure',{status,retryAfterMs:wait,providerState:'RESPONDED'});
    }});
    const out=await store.run(policy([a,route('b',calls),route('c',calls)]));
    assert.equal(out.decision,'COMMITTED');
    assert.deepEqual(calls,['a','b','c']);
    const f=store.state.failures[0].result;
    assert.equal(f.code,code);assert.equal(f.httpStatus,status);assert.equal(f.retryAfterMs,wait);
    assert.deepEqual(f.cooldown,wake===null?null:{scope:'provider',key:'provider-a',notBeforeMs:wake});
  }
});

test('timeout remains unresolved even if adapter reports a response',async()=>{
  for(const [code,providerState,expected] of [
    ['TIMEOUT','RESPONDED','TIMEOUT'],['TIMEOUT','UNKNOWN','TIMEOUT'],['HTTP_ERROR','UNKNOWN','TRANSPORT_UNKNOWN'],
  ]){
    const calls=[],store=fake();
    const a=route('a',calls,'success',{async infer(){
      calls.push('a');
      throw new ProviderAdapterError(code,'injected uncertain outcome',{providerState});
    }});
    const p=policy([a,route('b',calls),route('c',calls)]);
    assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN');
    assert.equal(store.state.entries.at(-1).event.code,expected);
    assert.equal((await store.run(p)).attemptedPasses,0);
    assert.deepEqual(calls,['a']);
  }
});

test('malformed or policy-invalid final responses are classified without committing a perspective',async()=>{
  for(const [patch,expected] of [
    [{text:'not JSON'},'INVALID_JSON'],
    [{text:'{}'},'INVALID_SCHEMA'],
    [{text:body.replace('sha256:fixture','sha256:invented')},'PROVENANCE_REJECTED'],
    [{finishReason:'length'},'OUTPUT_BUDGET_EXHAUSTED'],
    [{model:'other-model'},'MODEL_IDENTITY_MISMATCH'],
    [{finishReason:'tool_calls'},'MALFORMED_RESPONSE'],
    [{text:'   '},'EMPTY_FINAL_CONTENT'],
    [{toolCalls:[{}]},'POLICY_VIOLATION'],
  ]){
    const calls=[],store=fake();
    const a=route('a',calls,'success',{async infer(){
      calls.push('a');
      return {provider:'provider-a',model:'model-a',finishReason:'stop',text:body,...patch};
    }});
    assert.equal((await store.run(policy([a,route('b',calls),route('c',calls)]))).decision,'COMMITTED',expected);
    assert.deepEqual(calls,['a','b','c']);
    const f=store.state.failures[0].result;
    assert.equal(f.code,expected);
    assert.deepEqual(f.observed,{provider:'provider-a',model:patch.model??'model-a',finishReason:patch.finishReason??'stop'});
    assert.deepEqual(store.state.validated.map(v=>v.start.route.id),['b','c']);
  }
});

test('unclassified failure after receiving malformed adapter value remains unknown',async()=>{
  const calls=[],store=fake();
  const a=route('a',calls,'success',{async infer(){
    calls.push('a');
    return {provider:'provider-a',model:'model-a',finishReason:'stop',text:123};
  }});
  const p=policy([a,route('b',calls),route('c',calls)]);
  assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN');
  assert.equal(store.state.entries.at(-1).event.code,'EXECUTION_UNKNOWN');
  assert.equal((await store.run(p)).attemptedPasses,0);
  assert.deepEqual(calls,['a']);
});

test('cooldown merge obeys max deadline independently of input order and duplication',async()=>{
  // Independent oracle: both routes must be available; no third route exists.
  for(const scope of ['route','provider']){
    const key=scope==='route'?'a':'provider-a';
    for(const [external,shared] of [[200,300],[300,200],[300,300],[200,200]]){
      for(const duplicate of [false,true]){
        const deadline=Math.max(external,shared);
        for(const now of [deadline-1,deadline,deadline+1]){
          const calls=[],store=fake();
          const restriction={scope,key,notBeforeMs:external};
          const p=policy([route('a',calls),route('b',calls)],{
            clock:()=>now,cooldowns:duplicate?[restriction,restriction]:[restriction],
          });
          store.journal.readCooldowns=async()=>[{scope,key,notBeforeMs:shared}];
          const out=await store.run(p);
          if(now<deadline){
            assert.equal(out.decision,'DEFERRED');
            assert.equal(out.wakeAtMs,deadline);
            assert.equal(out.attemptedPasses,0);
            assert.deepEqual(calls,[]);
            assert.equal((await store.journal.read(request)).status,'ABSENT');
          }else{
            assert.equal(out.decision,'COMMITTED');
            assert.equal(out.attemptedPasses,2);
            assert.equal(calls.length,2);
          }
        }
      }
    }
  }
});

test('insufficient budgets and unresolved journal do not depend on a cooldown read',async()=>{
  // A read fault must not change a decision already forced by durable state or budget.
  for(const maxInvocations of [0,1,2]){
    const calls=[],store=fake();
    store.journal.readCooldowns=async()=>{throw Error('synthetic cooldown read outage');};
    const out=await store.run(policy([route('a',calls),route('b',calls)],{maxInvocations}));
    assert.equal(out.decision,maxInvocations<2?'BUDGET_EXHAUSTED':'STORAGE_UNKNOWN');
    assert.equal(out.attemptedPasses,0);
    assert.deepEqual(calls,[]);
  }
  const calls=[],store=fake(),p=policy([route('a',calls,'unknown'),route('b',calls)]);
  assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN');
  store.journal.readCooldowns=async()=>{throw Error('synthetic cooldown read outage');};
  for(const maxInvocations of [0,1,2,4]){
    const out=await store.run({...p,maxInvocations});
    assert.equal(out.decision,'BLOCKED_UNKNOWN');
    assert.equal(out.attemptedPasses,0);
  }
  assert.deepEqual(calls,['a']);

  // The invocation budget also applies after callbacks, independently of
  // the remaining durable budget. An unnecessary read must not mask it.
  const spentCalls=[],spent=fake();
  const spentPolicy=policy([route('a',spentCalls),route('b',spentCalls,'429'),route('c',spentCalls)],{maxInvocations:2});
  spent.journal.readCooldowns=async()=>{
    if(spentCalls.length===2)throw Error('synthetic cooldown read outage');
    return [];
  };
  const exhausted=await spent.run(spentPolicy);
  assert.equal(exhausted.decision,'BUDGET_EXHAUSTED');
  assert.equal(exhausted.attemptedPasses,2);
  assert.deepEqual(spentCalls,['a','b']);
  assert.equal(spent.state.remainingAttempts,2);
  assert.equal(spent.state.validated.length,1);
});

test('durable completion custody matrix refuses contradictory observations without dispatch',async()=>{
  // Two independently committed journals for the same work have distinct tips.
  const seed=fake(),other=fake();
  const seedPolicy=policy([route('a',[]),route('b',[])]);
  const first=await seed.run(seedPolicy),second=await other.run(seedPolicy);
  assert.equal(first.decision,'COMMITTED');
  assert.equal(second.decision,'COMMITTED');
  assert.notEqual(first.completion.projectionFingerprint,second.completion.projectionFingerprint);
  const completeState=seed.state;
  const incompleteState=replayPoolJournal(preparePoolJournal(request),completeState.entries.slice(0,1));
  // Independent decision table: an existing verified completion may be reused
  // only with a matching journal or the legacy completion marker.
  const cases=[
    ['legacy completed','COMPLETION_EXISTS',false,null,first.completion,'ALREADY_PROCESSED'],
    ['legacy missing','COMPLETION_EXISTS',false,null,null,'STORAGE_UNKNOWN'],
    ['legacy reservation','LEGACY_UNRESOLVED',false,null,null,'LEGACY_UNRESOLVED'],
    ['legacy contradiction','LEGACY_UNRESOLVED',false,null,first.completion,'STORAGE_UNKNOWN'],
    ['absent contradiction','ABSENT',false,null,first.completion,'STORAGE_UNKNOWN'],
    ['exact pooled','JOURNAL',true,completeState,first.completion,'ALREADY_PROCESSED'],
    ['different projection','JOURNAL',true,completeState,second.completion,'STORAGE_UNKNOWN'],
    ['missing projection','JOURNAL',true,completeState,null,'STORAGE_UNKNOWN'],
    ['unmarked completion','JOURNAL',false,completeState,first.completion,'STORAGE_UNKNOWN'],
    ['incomplete journal','JOURNAL',true,incompleteState,first.completion,'STORAGE_UNKNOWN'],
  ];
  for(const [label,status,completionExists,state,completion,expected] of cases){
    const calls=[],store=fake();
    let writes=0;
    store.journal.read=async()=>status==='JOURNAL'
      ?{status,completionExists,state,ownerToken:'11111111-1111-4111-8111-111111111111'}:{status};
    store.workStore.readCompletion=async()=>structuredClone(completion);
    store.journal.admit=async()=>{writes++;throw Error('unexpected admit');};
    store.journal.append=async()=>{writes++;throw Error('unexpected append');};
    store.workStore.complete=async()=>{writes++;throw Error('unexpected complete');};
    const out=await store.run(policy([route('a',calls),route('b',calls)]));
    assert.equal(out.decision,expected,label);
    assert.equal(out.attemptedPasses,0,label);
    assert.deepEqual(calls,[],label);
    assert.equal(writes,0,label);
    assert.deepEqual(out.completion,expected==='ALREADY_PROCESSED'?completion:null,label);
  }
});

test('admission budget is immutable and START readback must name the admitted attempt',async()=>{
  for(const originalBudget of [2,4,200]){
    for(const requestedBudget of [2,4,200]){
      const calls=[],store=fake();
      await store.journal.admit(request,originalBudget,'11111111-1111-4111-8111-111111111111');
      const out=await store.run(policy([route('a',calls),route('b',calls)],{maxAttempts:requestedBudget}));
      assert.equal(out.decision,requestedBudget===originalBudget?'COMMITTED':'POLICY_CONFLICT');
      assert.equal(calls.length,requestedBudget===originalBudget?2:0);
    }
  }
  for(const fault of ['missing','different','throw']){
    const calls=[],store=fake(),append=store.journal.append;
    store.journal.append=async(raw,tip,event)=>{
      const actual=await append(raw,tip,event);
      if(event.kind!=='START')return actual;
      if(fault==='throw')throw Error('uncertain acknowledgement');
      return {...actual,pending:fault==='missing'?null:{...actual.pending,attemptId:'22222222-2222-4222-8222-222222222222'}};
    };
    const p=policy([route('a',calls),route('b',calls)]);
    const first=await store.run(p);
    assert.equal(first.decision,'STORAGE_UNKNOWN',fault);
    assert.equal(first.attemptedPasses,0,fault);
    assert.equal(store.state.attempts.length,1,fault);
    assert.equal((await store.run(p)).decision,'BLOCKED_UNKNOWN',fault);
    assert.deepEqual(calls,[],fault);
  }
});

test('attempt identity follows the provider-model pair across renamed routes',async()=>{
  for(const [provider,model,expected] of [
    ['provider-a','model-a','INSUFFICIENT_ELIGIBILITY'],
    ['provider-a','another-model','COMMITTED'],
    ['another-provider','model-a','COMMITTED'],
    ['another-provider','another-model','COMMITTED'],
  ]){
    const calls=[],store=fake();
    const first=await store.run(policy([route('b',calls),route('a',calls,'wrong-model'),route('c',calls)],{maxInvocations:2}));
    assert.equal(first.decision,'BUDGET_EXHAUSTED');
    assert.deepEqual(calls,['b','a']);
    const frozen=structuredClone(store.state.validated[0]);
    const candidate=route('renamed',calls,'success',{provider,model,
      async infer(){calls.push('renamed');return {provider,model,finishReason:'stop',text:body};},
    });
    const resumed=await store.run(policy([candidate],{maxInvocations:1}));
    assert.equal(resumed.decision,expected,provider+'/'+model);
    assert.equal(resumed.attemptedPasses,expected==='COMMITTED'?1:0);
    assert.deepEqual(calls,expected==='COMMITTED'?['b','a','renamed']:['b','a']);
    assert.deepEqual(store.state.validated[0],frozen);
  }
});

test('retry hints preserve the safe numeric domain and never shorten a provider restriction',async()=>{
  const limit=Number.MAX_SAFE_INTEGER;
  const cases=[
    [-1,undefined,limit],[NaN,undefined,limit],[Infinity,undefined,limit],
    [limit+1,undefined,limit],[0,0,100],[0.25,0.25,101],[limit,limit,limit],
  ];
  for(const [hint,accepted,deadline] of cases){
    const calls=[],store=fake();
    const a=route('a',calls,'success',{async infer(){
      calls.push('a');
      throw new ProviderAdapterError('RATE_LIMITED','synthetic rate limit',{status:429,retryAfterMs:hint,providerState:'RESPONDED'});
    }});
    assert.equal((await store.run(policy([a,route('b',calls),route('c',calls)]))).decision,'COMMITTED',String(hint));
    assert.deepEqual(calls,['a','b','c']);
    const event=store.state.failures[0].result;
    assert.equal(event.retryAfterMs,accepted,String(hint));
    assert.deepEqual(event.cooldown,{scope:'provider',key:'provider-a',notBeforeMs:deadline},String(hint));
  }
});

test('missing and non-string response content never freezes a perspective',async()=>{
  for(const [text,expected] of [[undefined,'EMPTY_FINAL_CONTENT'],[null,'EMPTY_FINAL_CONTENT'],['','EMPTY_FINAL_CONTENT'],[123,'EXECUTION_UNKNOWN']]){
    const calls=[],store=fake();
    const a=route('a',calls,'success',{async infer(){calls.push('a');return {provider:'provider-a',model:'model-a',finishReason:'stop',text};}});
    const out=await store.run(policy([a,route('b',calls),route('c',calls)]));
    if(expected==='EXECUTION_UNKNOWN'){
      assert.equal(out.decision,'BLOCKED_UNKNOWN');
      assert.equal(store.state.entries.at(-1).event.code,expected);
      assert.deepEqual(calls,['a']);
    }else{
      assert.equal(out.decision,'COMMITTED');
      assert.equal(store.state.failures[0].result.code,expected);
      assert.deepEqual(calls,['a','b','c']);
    }
  }
});

test('each callback follows confirmed START; outcome precedes the next START and completion',async()=>{
  const store=fake(), events=[];
  const append=store.journal.append;
  store.journal.append=async(raw,tip,event)=>{
    events.push('append:'+event.kind);
    const state=await append(raw,tip,event);
    events.push('confirmed:'+event.kind);
    return state;
  };
  const complete=store.workStore.complete;
  store.workStore.complete=async(owner,candidate)=>{
    events.push('complete');
    return complete(owner,candidate);
  };
  const routes=['a','b'].map(id=>route(id,[],'success',{async infer(){
    events.push('infer:'+id);
    return {provider:'provider-'+id,model:'model-'+id,finishReason:'stop',text:body};
  }}));
  const out=await store.run(policy(routes));
  assert.equal(out.decision,'COMMITTED');
  assert.equal(out.attemptedPasses,2);
  assert.deepEqual(events,[
    'append:START','confirmed:START','infer:a','append:VALIDATED','confirmed:VALIDATED',
    'append:START','confirmed:START','infer:b','append:VALIDATED','confirmed:VALIDATED','complete',
  ]);
});

test('failure clock rejection leaves durable START unresolved and never dispatches replacement',async()=>{
  const calls=[],store=fake();
  const p=policy([route('a',calls,'generic'),route('b',calls),route('c',calls)],{
    clock:()=>calls.length?NaN:100,
  });
  const out=await store.run(p);
  assert.equal(out.decision,'STORAGE_UNKNOWN');
  assert.equal(out.attemptedPasses,1);
  assert.deepEqual(calls,['a']);
  assert.equal(store.state.entries.at(-1).event.kind,'START');
  assert.equal((await store.run({...p,clock:()=>100})).decision,'BLOCKED_UNKNOWN');
  assert.deepEqual(calls,['a']);
});
