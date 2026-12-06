import assert from 'node:assert/strict';
import { Client } from 'pg';
import { createPostgresPublicCandidateStore } from '../../src/dreaming/public-candidate-postgres.ts';
import { preparePublicAdmission } from '../../src/dreaming/public-packet.ts';
import { sha256Fingerprint } from '../../src/dreaming/proposal-schema.ts';

const connectionString=process.env.LEDGER_DATABASE_URL;
if(!connectionString)throw Error('LEDGER_DATABASE_URL_REQUIRED');
const text='Public fixture: exact UTF-8 bytes α β.';
const candidate=JSON.stringify({scope:'PUBLICATION_SAFE',task:'Find hypotheses.',packet:{
  schema:'theseus-evidence-packet-v1',packetId:'public-custody-integration',acceptedNewEvidence:false,
  coverage:{state:'PARTIAL',currentness:'UNKNOWN'},evidence:[{
    sourceRef:'https://github.com/TeaShaman-cyber/theseus-research/issues/1',
    text,evidenceHash:sha256Fingerprint(text)}]}})+'\n';
const digest=sha256Fingerprint(candidate);
const store=()=>createPostgresPublicCandidateStore({connectionString});

await Promise.all([store().stage(candidate,digest),store().stage(candidate,digest)]);
const recovered=await store().read(digest);
assert.equal(recovered,candidate);
const orphanCandidate=candidate.replace('public-custody-integration','public-custody-orphan');
const orphanDigest=sha256Fingerprint(orphanCandidate);
const recoveryClient=new Client({connectionString});
try{
  await recoveryClient.connect();
  await recoveryClient.query(
    'INSERT INTO dw_ledger.public_candidates (digest,candidate) VALUES ($1,$2)',
    [orphanDigest,orphanCandidate]);
}finally{await recoveryClient.end();}
const recoveredCandidates=await store().listCandidates();
assert.ok(recoveredCandidates.some(row=>row.digest===orphanDigest&&row.candidate===orphanCandidate));
assert.equal(JSON.parse(recovered).packet.acceptedNewEvidence,false);
assert.equal(preparePublicAdmission(recovered,digest).request.packet.acceptedNewEvidence,true);
assert.equal(await store().read(sha256Fingerprint('not staged')),null);
const client=new Client({connectionString});
try{
  await client.connect();
  const otherDigest=sha256Fingerprint(candidate+' ');
  await assert.rejects(client.query(
    'INSERT INTO dw_ledger.public_candidates (digest,candidate) VALUES ($1,$2)',
    [otherDigest,candidate]), {code:'23514'});
  assert.equal(await store().read(otherDigest),null);
  const {rows}=await client.query('SELECT count(*)::int AS n FROM dw_ledger.public_candidates WHERE digest=$1',[digest]);
  assert.equal(rows[0].n,1);
  for(const privilege of ['UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']){
    const {rows}=await client.query("SELECT has_table_privilege(current_user,'dw_ledger.public_candidates',$1) AS allowed",[privilege]);
    assert.equal(rows[0].allowed,false,privilege);
  }
  for(const privilege of ['SELECT','INSERT']){
    const {rows}=await client.query("SELECT has_table_privilege(current_user,'dw_ledger.public_candidates',$1) AS allowed",[privilege]);
    assert.equal(rows[0].allowed,true,privilege);
  }
}finally{await client.end();}
console.log('PUBLIC_CANDIDATE_POSTGRES_PASS exact-restart duplicate-concurrency explicit-admission append-only');
