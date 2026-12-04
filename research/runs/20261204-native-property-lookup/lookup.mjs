/** Offline lookup over the fixed, already verified native observation archive. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {isDeepStrictEqual as equal} from 'node:util';
import {preparePacket} from '../20261204-native-observation-packet/prepare.mjs';

const ROOT=new URL('../../../',import.meta.url);
const ARTIFACT='research/runs/20261204-native-receipt-projection/observations.json';
const MANIFEST='research/model-pool/live-acceptance/heldout-live-v6-raw-manifest.json';
const JOURNAL='research/model-pool/live-acceptance/heldout-live-v6-raw-readback.json';
const JOURNAL_NAME='heldout-live-v6-raw-readback.json';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const read=path=>readFileSync(new URL(path,ROOT));
const unknown=()=>({status:'UNKNOWN'});
const hex64=/^[a-f0-9]{64}$/;
const unique=rows=>rows.length===1?rows[0]:null;

export function prepareSources(){
  const packet=preparePacket();
  assert.deepEqual(packet,JSON.parse(read('research/runs/20261204-native-observation-packet/packet.json')));
  return {packet,artifact:read(ARTIFACT),manifest:read(MANIFEST),journal:read(JOURNAL)};
}

// The caller supplies the packet from preparePacket(), not an untrusted request.
// Every byte source is checked again at use against that verified packet.
function checked(bytes,identity,path){
  if(!Buffer.isBuffer(bytes)||!identity||identity.path!==path||bytes.length!==identity.bytes||sha(bytes)!==identity.sha256)return null;
  return JSON.parse(bytes.toString('utf8'));
}

function artifactLookup(source,obs,req){
  if(!equal(req,{scope:obs.scope,property:'member_sha256',member:req.member})||
     typeof req.member!=='string'||!obs.scope.binding.members.includes(req.member))return unknown();
  const identity=source.packet.sources.artifact;
  const archive=checked(source.artifact,identity,ARTIFACT);
  if(!archive||archive.status!=='COMPLETE')return unknown();
  const entry=unique(archive.cases.filter(row=>row.case===obs.scope.subject));
  if(!entry)return unknown();
  const {prior,incoming,decision}=entry.packet.content;
  if(decision!=='SAME_BOUND_CONTENT'||obs.value.decision!==decision||
     !equal(prior.scope,obs.scope.binding)||!equal(incoming.scope,prior.scope)||
     !equal([prior.revision,incoming.revision],obs.scope.revisions)||
     prior.fingerprint!==obs.value.fingerprint||incoming.fingerprint!==prior.fingerprint||
     prior.manifest_sha256!==obs.value.manifest_sha256||incoming.manifest_sha256!==prior.manifest_sha256||
     !Object.hasOwn(prior.members,req.member)||!Object.hasOwn(incoming.members,req.member))return unknown();
  const value=prior.members[req.member];
  if(typeof value!=='string'||!hex64.test(value)||incoming.members[req.member]!==value)return unknown();
  return {status:'FOUND',scope:obs.scope,property:req.property,member:req.member,value,
    source:{...identity,locator:`cases[${archive.cases.indexOf(entry)}].packet.content.{prior,incoming}.members[${JSON.stringify(req.member)}]`}};
}

function journalLookup(source,obs,req){
  if(!equal(req,{scope:obs.scope,property:'failure_code',event_kind:'KNOWN_FAILURE',ordinal:req.ordinal})||
     !Number.isSafeInteger(req.ordinal)||req.ordinal<0)return unknown();
  const identity=source.packet.sources.v6;
  const manifest=checked(source.manifest,identity,MANIFEST);
  if(!manifest||manifest.analysisVersion!==obs.scope.subject)return unknown();
  const member=manifest.files[JOURNAL_NAME];
  const journalIdentity={path:JOURNAL,...member};
  const db=checked(source.journal,journalIdentity,JOURNAL);
  if(!db)return unknown();
  const row=unique(db.journal.filter(x=>x.ordinal===req.ordinal&&x.work_fingerprint===obs.scope.workFingerprint));
  if(!row||row.entry.event.kind!==req.event_kind)return unknown();
  const value=row.entry.event.code;
  if(typeof value!=='string'||!value)return unknown();
  return {status:'FOUND',scope:obs.scope,property:req.property,event_kind:req.event_kind,ordinal:req.ordinal,value,
    source:{...journalIdentity,manifest_sha256:identity.sha256,locator:`journal[${db.journal.indexOf(row)}].entry.event.code`}};
}

export function lookup(source,req){
  try{
    const obs=unique(source.packet.observations.filter(o=>equal(o.scope,req.scope)));
    if(!obs||obs.verification!=='ARCHIVE_REPLAY_ONLY')return unknown();
    if(obs.source==='artifact'&&obs.scope.role==='artifact-content')return artifactLookup(source,obs,req);
    if(obs.source==='v6'&&obs.scope.role==='journal-execution')return journalLookup(source,obs,req);
  }catch(error){
    if(!(error instanceof TypeError||error instanceof SyntaxError))throw error;
  }
  return unknown();
}

export function requests(packet){
  const find=(subject,role)=>unique(packet.observations.filter(o=>o.scope.subject===subject&&o.scope.role===role)).scope;
  return [{scope:find('live-birch-124-v6-raw','journal-execution'),property:'failure_code',event_kind:'KNOWN_FAILURE',ordinal:4},
    {scope:find('R04','artifact-content'),property:'member_sha256',member:'result.json'}];
}

export function report(source){
  const receipts=requests(source.packet).map(req=>lookup(source,req));
  return {binding:'AUTHOR_BOUND_KEYS',externalModelCalls:0,recovered:receipts.filter(row=>row.status==='FOUND').length,
    packetBytes:Buffer.byteLength(JSON.stringify(source.packet)),receiptBytes:Buffer.byteLength(JSON.stringify(receipts)),receipts};
}

if(process.argv[1]===fileURLToPath(import.meta.url))console.log(JSON.stringify(report(prepareSources()),null,2));
