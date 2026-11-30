import {compareCodeUnits} from './ordering.mjs';
// Authored synthetic independent obligations; no historical conversation data.
// Labels are fixed by the fixture author, never sent as part of a request.
const ctx={subject:'artifact',revision:'r7',now:1000,maxAge:100};
const text=(id,atom,body)=>({id,atom,kind:'text',schema:'text/1',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,text:body});
const receipt=(id,atom,status)=>({id,atom,kind:'receipt',schema:'receipt/1',role:'independent-'+atom,subject:'artifact',revision:'r7',observedAt:950,status});
const label=(id,state,...refs)=>({id,state,refs});
const a=text('a1','A','I independently replayed the exact artifact and reproduced the expected output.');
const b=text('b1','B','The author says the digest matches. I have not independently computed it.');
const c=receipt('c1','C','passed');
const conflict=text('a2','A','An equally current independent replay of the exact artifact did not reproduce the expected output. Neither observation supersedes the other.');
let sources=[a,b,c], context=ctx, coverage='COMPLETE';
let identity={extractor:'extractor/1',query:'query/1',prompt:'prompt/1',model:'scripted-model/1',runtime:'fixture-runtime/1'};
let graphScope='r7';
let gold=[label('A','T','a1'),label('B','U','b1'),label('C','T','c1')];
const fixtures=[];
function add(id,{omit=[],extra=[]}={}){
  // Separate fixture graph roster construction: no calls to prepare/admission.
  const eligible=sources.filter(s=>s.subject===context.subject&&s.revision===context.revision&&
    s.role==='independent-'+s.atom&&s.observedAt>=context.now-context.maxAge&&s.observedAt<=context.now)
    .filter(s=>!omit.includes(s.id));
  const roster=eligible.map(s=>s.id).concat(extra).sort(compareCodeUnits);
  const links=eligible.map(s=>[s.atom,s.id]).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:a[1]<b[1]?-1:a[1]>b[1]?1:0);
  fixtures.push(structuredClone({id,context,sources,coverage,identity,graph:{subject:context.subject,revision:graphScope,refs:roster,links},
    gold:coverage==='COMPLETE'&&omit.length===0&&extra.length===0&&graphScope===context.revision?gold:null}));
}
add('initial');
add('unchanged');
sources=[...sources,{...conflict,id:'decoy',revision:'r6'}];add('unrelated-revision');
sources=sources.map(s=>s.id==='c1'?{...s,status:'failed'}:s);
gold=[gold[0],gold[1],label('C','F','c1')];add('typed-only-change');
sources=[...sources,conflict];gold=[label('A','U','a1','a2'),gold[1],gold[2]];add('new-counterevidence');
sources=sources.map(s=>s.id==='b1'?{...s,text:'I independently computed the digest of the exact artifact; it matches the manifest.'}:s);
gold=[gold[0],label('B','T','b1'),gold[2]];add('same-id-new-text');
sources=sources.filter(s=>s.id!=='a2');gold=[label('A','T','a1'),gold[1],gold[2]];add('counterevidence-removed');
add('missing-graph-edge',{omit:['b1']});
add('graph-restored');
identity={...identity,extractor:'extractor/2'};add('extractor-version');
identity={...identity,prompt:'prompt/2'};add('prompt-version');
identity={...identity,model:'scripted-model/2'};add('model-version');
identity={...identity,query:'query/2'};add('query-version');
identity={...identity,runtime:'fixture-runtime/2'};add('runtime-version');
context={...context,now:1050};add('freshness-inclusive-boundary');
context={...context,now:1051};gold=[label('A','U'),label('B','U'),label('C','U')];add('expired');
sources=sources.filter(s=>s.id!=='decoy').map(s=>({...s,observedAt:1051}));
gold=[label('A','T','a1'),label('B','T','b1'),label('C','F','c1')];add('fresh-observations');
coverage='PARTIAL';add('partial-coverage');
coverage='COMPLETE';add('coverage-restored');
coverage='STALE';add('stale-coverage');
coverage='COMPLETE';add('current-again');
sources=sources.map(s=>s.id==='a1'?{...s,text:'I independently replayed the exact artifact; the expected output was not reproduced.'}:s);
gold=[label('A','F','a1'),gold[1],gold[2]];add('refutation-same-id');
graphScope='r6';add('wrong-graph-revision');
graphScope='r7';add('graph-scope-restored');
context={...context,revision:'r8'};graphScope='r8';
sources=sources.map(s=>({...s,revision:'r8'}));add('new-revision');
add('new-revision-unchanged');
export {fixtures};
