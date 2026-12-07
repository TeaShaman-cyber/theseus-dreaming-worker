import taskConfig from '../../config/public-research-task.json' with { type: 'json' };
import { PUBLIC_REPOSITORIES, preparePublicAdmission } from './public-packet.ts';
import { sha256Fingerprint } from './proposal-schema.ts';

const OWNER = 'TeaShaman-cyber';
const API = 'https://api.github.com';
const ROOT = 'https://github.com/' + OWNER + '/';
const REPOS = new Set(PUBLIC_REPOSITORIES);
const PREFIXES = ['research:', 'research ', 'discovery:', 'method:', 'architecture:'];
const MAX_RESPONSE_BYTES = 1_000_000;
const MAX_LIST = 20;
const compareText = (a: string, b: string) => a < b ? -1 : a > b ? 1 : 0;

type Options = { repositories?: readonly string[]; excludeRefs: readonly string[]; knownVersions?: readonly string[] };
type Evidence = { sourceRef: string; evidenceHash: string; text: string };
type Source = { sourceRef: string; updatedAt: string; fullBodyHash: string; fullBodyChars: number; excerptChars: number };
type DiscoveryResult =
  | { status: 'CANDIDATE'; candidate: string; digest: string; requests: number; sources: Source[] }
  | { status: 'INSUFFICIENT'; requests: number }
  | { status: 'ACQUISITION_FAILED'; requests: number; code: string; httpStatus?: number };

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('PUBLIC_DISCOVERY_DATA');
  return value as Record<string, unknown>;
}
function issueRef(repo: string, number: unknown): string {
  if (!Number.isSafeInteger(number) || Number(number) < 1 || Number(number) > 999999) throw new Error('PUBLIC_ISSUE_IDENTITY');
  return ROOT + repo + '/issues/' + number;
}
/** Identity of the exact bounded issue/comment excerpts, not the full issue. */
export function publicIssueVersions(evidence: readonly Pick<Evidence,'sourceRef'|'evidenceHash'>[]): string[] {
  const groups = new Map<string, [string,string][]>();
  for (const {sourceRef,evidenceHash} of evidence) {
    const root=sourceRef.split('#')[0];
    const group=groups.get(root) ?? [];
    group.push([sourceRef,evidenceHash]);
    groups.set(root,group);
  }
  return [...groups.values()].map(group=>sha256Fingerprint(JSON.stringify(
    group.sort((a,b)=>compareText(a[0],b[0])||compareText(a[1],b[1]))))).sort(compareText);
}

function optionsFor(raw: Options) {
  if (raw.repositories !== undefined && !Array.isArray(raw.repositories)) throw new Error('PUBLIC_DISCOVERY_CONFIG');
  const repos = [...new Set(raw.repositories ?? PUBLIC_REPOSITORIES)].sort(compareText);
  if (!repos.length || repos.some(r => !REPOS.has(r)) || !Array.isArray(raw.excludeRefs) || raw.excludeRefs.length > 1000) {
    throw new Error('PUBLIC_DISCOVERY_CONFIG');
  }
  const excluded = new Set(raw.excludeRefs);
  for (const ref of excluded) {
    if (typeof ref !== 'string' || !PUBLIC_REPOSITORIES.some(r =>
      new RegExp('^' + ROOT.replaceAll('.', '\\.') + r + '/issues/[1-9][0-9]{0,5}$').exec(ref)?.[0] === ref)) {
      throw new Error('PUBLIC_DISCOVERY_CONFIG');
    }
  }
  const versions=raw.knownVersions ?? [];
  if (!Array.isArray(versions) || versions.length>1792 || versions.some(v=>
    typeof v!=='string' || v.length!==71 || !/^sha256:[a-f0-9]{64}$/.test(v)))
    throw new Error('PUBLIC_DISCOVERY_CONFIG');
  return { repos, excluded, known:new Set(versions) };
}

class AcquisitionFailure extends Error {
  readonly code: string;
  readonly status?: number;
  constructor(code: string, status?: number) { super(code); this.code = code; this.status = status; }
}
async function boundedJson(response: Response) {
  if (!response.ok) {
    await response.body?.cancel().catch(() => {});
    throw new AcquisitionFailure('PUBLIC_HTTP', response.status);
  }
  const reader = response.body?.getReader();
  if (!reader) throw new Error('PUBLIC_DISCOVERY_DATA');
  const chunks: Uint8Array[] = [];
  let bytes = 0;
  try {
    for (;;) {
      const {done,value} = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > MAX_RESPONSE_BYTES) throw new AcquisitionFailure('PUBLIC_RESPONSE_BOUND');
      chunks.push(value);
    }
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(chunks,bytes))) as unknown;
  } finally {
    await reader.cancel().catch(()=>{});
    reader.releaseLock();
  }
}
function checkedIssue(value: unknown, repo: string) {
  const row = object(value);
  if (row.html_url !== issueRef(repo,row.number)) throw new Error('PUBLIC_ISSUE_IDENTITY');
  if (typeof row.updated_at !== 'string' || !Number.isFinite(Date.parse(row.updated_at))
      || typeof row.title !== 'string' || !Number.isSafeInteger(row.comments) || Number(row.comments) < 0) {
    throw new Error('PUBLIC_DISCOVERY_DATA');
  }
  return row as Record<string, unknown> & {number:number; html_url:string; updated_at:string; title:string; comments:number};
}
function addExcerpt(evidence: Evidence[], sources: Source[], ref: string, body: string, updatedAt: unknown, cap: number) {
  if (typeof updatedAt !== 'string' || !Number.isFinite(Date.parse(updatedAt))) throw new Error('PUBLIC_DISCOVERY_DATA');
  const chars = [...body];
  const text = chars.slice(0,cap).join('');
  if (!text.trim()) return;
  evidence.push({sourceRef:ref,evidenceHash:sha256Fingerprint(text),text});
  sources.push({sourceRef:ref,updatedAt,fullBodyHash:sha256Fingerprint(body),fullBodyChars:chars.length,excerptChars:[...text].length});
}

type ReadPublicJson = (path: string) => Promise<unknown>;

async function chooseIssues(repo: string, excluded: Set<string>, get: ReadPublicJson) {
  const base = '/repos/'+OWNER+'/'+repo;
  const meta = object(await get(base));
  if (meta.full_name !== OWNER+'/'+repo) throw new Error('PUBLIC_REPO_IDENTITY');
  if (meta.private !== false) return [];
  const list = await get(base+'/issues?state=all&sort=updated&direction=desc&per_page='+MAX_LIST);
  if (!Array.isArray(list) || list.length > MAX_LIST) throw new Error('PUBLIC_DISCOVERY_DATA');
  return list.map(object).filter(row=>!('pull_request' in row)).map(v=>checkedIssue(v,repo))
    .filter(row=>!excluded.has(row.html_url) && typeof row.body === 'string' && row.body.trim()
      && PREFIXES.some(p=>row.title.toLowerCase().startsWith(p)))
    .sort((a,b)=>Date.parse(b.updated_at)-Date.parse(a.updated_at)||a.number-b.number);
}

async function collectIssue(repo: string, chosen: ReturnType<typeof checkedIssue>,
    get: ReadPublicJson, evidence: Evidence[], sources: Source[]) {
  if (typeof chosen.body !== 'string') return false;
  const before = evidence.length;
  addExcerpt(evidence,sources,chosen.html_url,chosen.body,chosen.updated_at,2400);
  if (chosen.comments > 0) {
    const comments = await get('/repos/'+OWNER+'/'+repo+'/issues/'+chosen.number+'/comments?per_page=1&page='+chosen.comments);
    if (!Array.isArray(comments) || comments.length !== 1) throw new Error('PUBLIC_COMMENT_PAGE');
    const comment = object(comments[0]);
    const prefix = chosen.html_url+'#issuecomment-';
    if (typeof comment.html_url !== 'string'||!comment.html_url.startsWith(prefix)
        ||!/^[0-9]+$/.test(comment.html_url.slice(prefix.length))||typeof comment.body!=='string') throw new Error('PUBLIC_COMMENT_IDENTITY');
    addExcerpt(evidence,sources,comment.html_url,comment.body,comment.updated_at,1800);
  }
  return evidence.length > before;
}

async function collectUnseenIssue(repo: string, choices: Awaited<ReturnType<typeof chooseIssues>>,
    known: Set<string>, get: ReadPublicJson, evidence: Evidence[], sources: Source[]) {
  let commentReads=0;
  for (const chosen of choices) {
    if (chosen.comments>0 && commentReads>=3) continue;
    if (chosen.comments>0) commentReads++;
    const itemEvidence: Evidence[] = [], itemSources: Source[] = [];
    if (!await collectIssue(repo,chosen,get,itemEvidence,itemSources)) continue;
    if (known.has(publicIssueVersions(itemEvidence)[0])) continue;
    evidence.push(...itemEvidence);
    sources.push(...itemSources);
    return true;
  }
  return false;
}

/** Discover unaccepted public candidates only. No inference, private credentials or scheduler. */
export async function discoverPublicPacket(raw: Options, fetchImpl: typeof fetch = fetch): Promise<DiscoveryResult> {
  const {repos,excluded,known} = optionsFor(raw);
  const evidence: Evidence[] = [], sources: Source[] = [];
  const deadline = AbortSignal.timeout(90_000);
  let requests = 0, represented = 0;
  const get = async (path: string) => {
    requests++;
    const response = await fetchImpl(API+path,{
      method:'GET',redirect:'error',credentials:'omit',
      headers:{accept:'application/vnd.github+json','user-agent':'theseus-dreaming-worker'},
      signal:AbortSignal.any([deadline,AbortSignal.timeout(12_000)]),
    });
    return boundedJson(response);
  };
  try {
    for (const repo of repos) {
      const choices = await chooseIssues(repo,excluded,get);
      if (await collectUnseenIssue(repo,choices,known,get,evidence,sources)) represented++;
    }
    if (represented < 2) return {status:'INSUFFICIENT',requests};
    const ordered = evidence.sort((a,b)=>compareText(a.sourceRef,b.sourceRef));
    const fingerprint = sha256Fingerprint(JSON.stringify(ordered));
    const candidate = JSON.stringify({scope:'PUBLICATION_SAFE',task:taskConfig.task,packet:{
      schema:'theseus-evidence-packet-v1',packetId:'indexed-public-'+fingerprint.slice(7,23),acceptedNewEvidence:false,
      coverage:{state:'PARTIAL',currentness:'UNKNOWN'},evidence:ordered,
    }});
    const digest = sha256Fingerprint(candidate);
    // Verify compatibility, but do not return or persist the admitted form.
    preparePublicAdmission(candidate,digest);
    return {status:'CANDIDATE',candidate,digest,requests,sources:sources.sort((a,b)=>compareText(a.sourceRef,b.sourceRef))};
  } catch (error) {
    if (error instanceof AcquisitionFailure) return {status:'ACQUISITION_FAILED',requests,code:error.code,...(error.status===undefined?{}:{httpStatus:error.status})};
    return {status:'ACQUISITION_FAILED',requests,code:'PUBLIC_DISCOVERY_INVALID_OR_UNAVAILABLE'};
  }
}
