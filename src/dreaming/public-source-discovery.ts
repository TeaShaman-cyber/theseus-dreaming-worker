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

type Options = { repositories?: readonly string[]; excludeRefs: readonly string[] };
type Evidence = { sourceRef: string; evidenceHash: string; text: string };
type Source = { sourceRef: string; updatedAt: string; fullBodyHash: string; fullBodyChars: number; excerptChars: number };
type DiscoveryResult =
  | { status: 'CANDIDATE'; candidate: string; digest: string; requests: number; sources: Source[] }
  | { status: 'INSUFFICIENT'; requests: number }
  | { status: 'ACQUISITION_FAILED'; requests: number; code: string; httpStatus?: number };

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error('PUBLIC_DISCOVERY_DATA');
  return value as Record<string, unknown>;
}
function issueRef(repo: string, number: unknown): string {
  if (!Number.isSafeInteger(number) || Number(number) < 1 || Number(number) > 999999) throw Error('PUBLIC_ISSUE_IDENTITY');
  return ROOT + repo + '/issues/' + number;
}
function optionsFor(raw: Options) {
  if (raw.repositories !== undefined && !Array.isArray(raw.repositories)) throw Error('PUBLIC_DISCOVERY_CONFIG');
  const repos = [...new Set(raw.repositories ?? PUBLIC_REPOSITORIES)].sort();
  if (!repos.length || repos.some(r => !REPOS.has(r)) || !Array.isArray(raw.excludeRefs) || raw.excludeRefs.length > 1000) {
    throw Error('PUBLIC_DISCOVERY_CONFIG');
  }
  const excluded = new Set(raw.excludeRefs);
  for (const ref of excluded) {
    if (typeof ref !== 'string' || !PUBLIC_REPOSITORIES.some(r =>
      new RegExp('^' + ROOT.replaceAll('.', '\\.') + r + '/issues/[1-9][0-9]{0,5}$').exec(ref)?.[0] === ref)) {
      throw Error('PUBLIC_DISCOVERY_CONFIG');
    }
  }
  return { repos, excluded };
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
  if (!reader) throw Error('PUBLIC_DISCOVERY_DATA');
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
  if (row.html_url !== issueRef(repo,row.number)) throw Error('PUBLIC_ISSUE_IDENTITY');
  if (typeof row.updated_at !== 'string' || !Number.isFinite(Date.parse(row.updated_at))
      || typeof row.title !== 'string' || !Number.isSafeInteger(row.comments) || Number(row.comments) < 0) {
    throw Error('PUBLIC_DISCOVERY_DATA');
  }
  return row as Record<string, unknown> & {number:number; html_url:string; updated_at:string; title:string; comments:number};
}
function addExcerpt(evidence: Evidence[], sources: Source[], ref: string, body: string, updatedAt: unknown, cap: number) {
  if (typeof updatedAt !== 'string' || !Number.isFinite(Date.parse(updatedAt))) throw Error('PUBLIC_DISCOVERY_DATA');
  const chars = [...body];
  const text = chars.slice(0,cap).join('');
  if (!text.trim()) return;
  evidence.push({sourceRef:ref,evidenceHash:sha256Fingerprint(text),text});
  sources.push({sourceRef:ref,updatedAt,fullBodyHash:sha256Fingerprint(body),fullBodyChars:chars.length,excerptChars:[...text].length});
}

/** Discover unaccepted public candidates only. No inference, private credentials or scheduler. */
export async function discoverPublicPacket(raw: Options, fetchImpl: typeof fetch = fetch): Promise<DiscoveryResult> {
  const {repos,excluded} = optionsFor(raw);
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
      const base = '/repos/'+OWNER+'/'+repo;
      const meta = object(await get(base));
      if (meta.full_name !== OWNER+'/'+repo) throw Error('PUBLIC_REPO_IDENTITY');
      if (meta.private !== false) continue;
      const list = await get(base+'/issues?state=all&sort=updated&direction=desc&per_page='+MAX_LIST);
      if (!Array.isArray(list) || list.length > MAX_LIST) throw Error('PUBLIC_DISCOVERY_DATA');
      const rows = list.map(object).filter(row=>!('pull_request' in row)).map(v=>checkedIssue(v,repo));
      const chosen = rows.filter(row=>!excluded.has(row.html_url)
        && typeof row.body === 'string' && row.body.trim() && PREFIXES.some(p=>row.title.toLowerCase().startsWith(p)))
        .sort((a,b)=>Date.parse(b.updated_at)-Date.parse(a.updated_at)||a.number-b.number)[0];
      if (!chosen || typeof chosen.body !== 'string') continue;
      const before = evidence.length;
      addExcerpt(evidence,sources,chosen.html_url,chosen.body,chosen.updated_at,2400);
      if (chosen.comments > 0) {
        const comments = await get(base+'/issues/'+chosen.number+'/comments?per_page=1&page='+chosen.comments);
        if (!Array.isArray(comments) || comments.length !== 1) throw Error('PUBLIC_COMMENT_PAGE');
        const comment = object(comments[0]);
        const prefix = chosen.html_url+'#issuecomment-';
        if (typeof comment.html_url !== 'string'||!comment.html_url.startsWith(prefix)
            ||!/^[0-9]+$/.test(comment.html_url.slice(prefix.length))||typeof comment.body!=='string') throw Error('PUBLIC_COMMENT_IDENTITY');
        addExcerpt(evidence,sources,comment.html_url,comment.body,comment.updated_at,1800);
      }
      if (evidence.length > before) represented++;
    }
    if (represented < 2) return {status:'INSUFFICIENT',requests};
    const ordered = evidence.sort((a,b)=>a.sourceRef<b.sourceRef?-1:a.sourceRef>b.sourceRef?1:0);
    const fingerprint = sha256Fingerprint(JSON.stringify(ordered));
    const candidate = JSON.stringify({scope:'PUBLICATION_SAFE',task:taskConfig.task,packet:{
      schema:'theseus-evidence-packet-v1',packetId:'indexed-public-'+fingerprint.slice(7,23),acceptedNewEvidence:false,
      coverage:{state:'PARTIAL',currentness:'UNKNOWN'},evidence:ordered,
    }});
    const digest = sha256Fingerprint(candidate);
    // Verify compatibility, but do not return or persist the admitted form.
    preparePublicAdmission(candidate,digest);
    return {status:'CANDIDATE',candidate,digest,requests,sources:sources.sort((a,b)=>a.sourceRef<b.sourceRef?-1:a.sourceRef>b.sourceRef?1:0)};
  } catch (error) {
    if (error instanceof AcquisitionFailure) return {status:'ACQUISITION_FAILED',requests,code:error.code,...(error.status===undefined?{}:{httpStatus:error.status})};
    return {status:'ACQUISITION_FAILED',requests,code:'PUBLIC_DISCOVERY_INVALID_OR_UNAVAILABLE'};
  }
}
