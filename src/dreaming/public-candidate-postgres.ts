import { Client } from 'pg';
import { createPostgresPoolJournalStore, createPostgresPooledCompletionStore, type LedgerPgClient, type LedgerPgClientFactory } from './proposal-ledger-postgres.ts';
import { preparePublicAdmission, readPublicHypotheses, runPublicBaselineForDiscussion, type PublicBaselineRoute } from './public-packet.ts';
import taskConfig from '../../config/public-research-task.json' with { type: 'json' };
import { discoverPublicPacket, publicIssueVersions } from './public-source-discovery.ts';

type ReportReader = (input: ReturnType<typeof preparePublicAdmission>) => Promise<{status:string;validatedPerspectives?:number}>;

type Options = {
  connectionString: string;
  clientFactory?: LedgerPgClientFactory;
};

function validateDigest(digest: string) {
  if (typeof digest !== 'string' || !/^sha256:[a-f0-9]{64}$/.test(digest) || digest.length !== 71)
    throw new Error('CANDIDATE_DIGEST');
}

function validateCandidate(candidate: string, digest: string) {
  validateDigest(digest);
  preparePublicAdmission(candidate,digest);
}

/** Trusted public discovery custody only: no reservation, admission or inference. */
export function createPostgresPublicCandidateStore(options: Options) {
  const factory=options.clientFactory ?? ((connectionString: string)=>new Client({connectionString,connectionTimeoutMillis:10000,statement_timeout:10000}));
  async function withClient<T>(fn: (client: LedgerPgClient)=>Promise<T>): Promise<T> {
    const client=factory(options.connectionString);
    try {
      await client.connect();
      return await fn(client);
    } finally {
      await client.end();
    }
  }

  async function read(digest: string): Promise<string|null> {
    validateDigest(digest);
    let rows: {candidate: unknown}[];
    try {
      rows=await withClient(async client=>(await client.query<{candidate: unknown}>(
        'SELECT candidate FROM dw_ledger.public_candidates WHERE digest = $1',[digest])).rows);
    } catch {
      throw new Error('PUBLIC_CANDIDATE_STORAGE_UNKNOWN');
    }
    if (rows.length===0) return null;
    const candidate=rows[0]?.candidate;
    if (rows.length!==1 || typeof candidate!=='string') throw new Error('PUBLIC_CANDIDATE_CORRUPT');
    try { validateCandidate(candidate,digest); }
    catch { throw new Error('PUBLIC_CANDIDATE_CORRUPT'); }
    return candidate;
  }

  async function stage(candidate: string,digest: string): Promise<void> {
    validateCandidate(candidate,digest);
    try {
      await withClient(client=>client.query(
        'INSERT INTO dw_ledger.public_candidates (digest, candidate) VALUES ($1, $2) ON CONFLICT (digest) DO NOTHING',
        [digest,candidate]));
    } catch {
      // A transport failure after commit is ambiguous; read using a fresh client.
    }
    const stored=await read(digest);
    if (stored===null) throw new Error('PUBLIC_CANDIDATE_WRITE_UNKNOWN');
    if (stored!==candidate) throw new Error('PUBLIC_CANDIDATE_CORRUPT');
  }

  /** Bounded read-only recovery index for operators; listing does not imply analysis or admission. */
  async function listCandidates(): Promise<{digest:string;candidate:string}[]> {
    let rows: {digest:string;candidate:unknown}[];
    try {
      rows=await withClient(async client=>(await client.query<{digest:string;candidate:unknown}>(
        'SELECT digest, candidate FROM dw_ledger.public_candidates ORDER BY digest LIMIT 65')).rows);
    } catch { throw new Error('PUBLIC_CANDIDATE_RECOVERY_UNKNOWN'); }
    if (rows.length>64) throw new Error('PUBLIC_CANDIDATE_RECOVERY_BOUND');
    try {
      return rows.map(row=>{
        if(typeof row.digest!=='string'||typeof row.candidate!=='string')
          throw new Error('PUBLIC_CANDIDATE_CORRUPT');
        validateCandidate(row.candidate,row.digest);
        return {digest:row.digest,candidate:row.candidate};
      });
    } catch { throw new Error('PUBLIC_CANDIDATE_CORRUPT'); }
  }

  /** Pilot-bounded history scan; fail closed rather than truncate or claim absence. */
  async function readAnalyzedVersions(inspect: ReportReader = input=>readPublicHypotheses(input,{
    journal:createPostgresPoolJournalStore(options),
    workStore:createPostgresPooledCompletionStore(options,input),
  })): Promise<string[]> {
    let rows: {digest:string;candidate:string}[];
    try {
      rows=await withClient(async client=>(await client.query<{digest:string;candidate:string}>(
        'SELECT digest, candidate FROM dw_ledger.public_candidates ORDER BY digest LIMIT 65')).rows);
    } catch { throw new Error('PUBLIC_HISTORY_UNKNOWN'); }
    if (rows.length>64) throw new Error('PUBLIC_HISTORY_BOUND');
    const versions=new Set<string>();
    try {
      for (const row of rows) {
        const input=preparePublicAdmission(row.candidate,row.digest);
        if (input.request.task!==taskConfig.task) continue;
        const report=await inspect(input);
        if (report.status==='STORAGE_UNKNOWN') throw new Error('PUBLIC_HISTORY_UNKNOWN');
        if (report.status!=='COMPLETE' && report.status!=='PARTIAL') continue;
        if (!report.validatedPerspectives || report.validatedPerspectives<1) continue;
        for (const version of publicIssueVersions(input.request.packet.evidence)) versions.add(version);
      }
    } catch { throw new Error('PUBLIC_HISTORY_UNKNOWN'); }
    return [...versions].sort((a,b)=>a<b?-1:a>b?1:0);
  }

  return { read, stage, listCandidates, readAnalyzedVersions };
}

/** Store exact successful discovery output before returning its digest. */
export async function discoverAndStagePublicCandidate(
  options: Parameters<typeof discoverPublicPacket>[0],
  store: Pick<ReturnType<typeof createPostgresPublicCandidateStore>,'stage'>,
  fetchImpl: typeof fetch = fetch,
) {
  const result=await discoverPublicPacket(options,fetchImpl);
  if (result.status==='CANDIDATE') await store.stage(result.candidate,result.digest);
  return result;
}

/** Resume selection using only verified prior analysis, then stage unaccepted evidence. */
export async function discoverNextPublicCandidate(
  options: Omit<Parameters<typeof discoverPublicPacket>[0],'knownVersions'>,
  store: Pick<ReturnType<typeof createPostgresPublicCandidateStore>,'stage'|'readAnalyzedVersions'>,
  fetchImpl: typeof fetch = fetch,
) {
  const knownVersions=await store.readAnalyzedVersions();
  return discoverAndStagePublicCandidate({...options,knownVersions},store,fetchImpl);
}


/** Explicit trusted caller admission by digest; discovery alone never invokes this. */
export async function runStoredPublicBaseline(
  admittedDigest: string, options: Options,
  getRoute?: () => Promise<PublicBaselineRoute | null>, clock=Date.now,
) {
  const bytes=await createPostgresPublicCandidateStore(options).read(admittedDigest);
  if (bytes===null) return {decision:'NOT_FOUND',attemptedPasses:0,report:null} as const;
  const input=preparePublicAdmission(bytes,admittedDigest);
  return runPublicBaselineForDiscussion(input,{
    journal:createPostgresPoolJournalStore(options),
    workStore:createPostgresPooledCompletionStore(options,input),
  },getRoute,clock);
}
