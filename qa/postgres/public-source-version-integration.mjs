import assert from 'node:assert/strict';
import { createPostgresPublicCandidateStore, discoverNextPublicCandidate } from '../../src/dreaming/public-candidate-postgres.ts';
import { preparePublicAdmission, runPublicBaselineForDiscussion } from '../../src/dreaming/public-packet.ts';
import { createPostgresPoolJournalStore, createPostgresPooledCompletionStore } from '../../src/dreaming/proposal-ledger-postgres.ts';
import { publicIssueVersions } from '../../src/dreaming/public-source-discovery.ts';

const connectionString=process.env.LEDGER_DATABASE_URL;
assert.ok(connectionString);
const options={connectionString};
const store=()=>createPostgresPublicCandidateStore(options);
const discovery={repositories:['theseus-research','theseus-model-usage-lab'],excludeRefs:[]};
let revised=false,callbacks=0;
const ref=(repo,n)=>'https://github.com/TeaShaman-cyber/'+repo+'/issues/'+n;
const fetchFixture=async url=>{
  const path=new URL(url).pathname,repo=path.split('/')[3];
  if(path.endsWith('/issues'))return Response.json([1,2].map(n=>({
    number:n,html_url:ref(repo,n),title:'Research: fixture',body:n===1&&revised?'Updated evidence':'Fixture evidence '+n,
    updated_at:n===1?'2026-12-06T00:00:00Z':'2026-12-05T00:00:00Z',comments:0
  })));
  return Response.json({full_name:'TeaShaman-cyber/'+repo,private:false});
};
const first=await discoverNextPublicCandidate(discovery,store(),fetchFixture);
assert.equal(first.status,'CANDIDATE');
assert.deepEqual(await store().readAnalyzedVersions(),[]);
const pending=await discoverNextPublicCandidate(discovery,store(),fetchFixture);
assert.equal(pending.digest,first.digest,'pending custody does not establish analysis');
const restored=await store().read(first.digest);
assert.equal(restored,first.candidate);
const input=preparePublicAdmission(restored,first.digest);
const evidence=input.request.packet.evidence[0];
const storage={journal:createPostgresPoolJournalStore(options),workStore:createPostgresPooledCompletionStore(options,input)};
const route={id:'fixture',provider:'fixture-provider',model:'fixture-model',modelFamily:'fixture-family',
  admission:'FREE_RESEARCH',qualifiedTasks:['analysis'],catalog:'PRESENT',catalogValidUntilMs:10000,
  async infer(){callbacks++;return {provider:'fixture-provider',model:'fixture-model',finishReason:'stop',
    text:JSON.stringify({schema:'theseus.dreaming-worker.proposals.v1',proposals:[{
      type:'HYPOTHESIS',claim:'A possible explanation',why_plausible:'Fixture observation',
      falsifier:'Conflicting observation',required_evidence:['Matched observation'],
      competing_explanations:['Alternative mechanism'],uncertainty:'HIGH',
      source_refs:[{source_ref:evidence.sourceRef,evidence_hash:evidence.evidenceHash}]
    }]})};}};
const run=await runPublicBaselineForDiscussion(input,storage,async()=>route,()=>100);
assert.equal(run.decision,'BASELINE_VALIDATED');
assert.equal(run.report.validatedPerspectives,1);
assert.deepEqual(await store().readAnalyzedVersions(),publicIssueVersions(input.request.packet.evidence));
const second=await discoverNextPublicCandidate(discovery,store(),fetchFixture);
assert.equal(second.status,'CANDIDATE');
assert.ok(JSON.parse(second.candidate).packet.evidence.every(e=>e.sourceRef.endsWith('/2')));
assert.equal(JSON.parse(second.candidate).packet.acceptedNewEvidence,false);
revised=true;
const third=await discoverNextPublicCandidate(discovery,store(),fetchFixture);
assert.equal(third.status,'CANDIDATE');
assert.ok(JSON.parse(third.candidate).packet.evidence.every(e=>e.sourceRef.endsWith('/1')&&e.text==='Updated evidence'));
assert.equal(callbacks,1);
console.log('PUBLIC_SOURCE_VERSION_POSTGRES_PASS pending-replay analyzed-skip changed-eligible synthetic-callbacks=1');
