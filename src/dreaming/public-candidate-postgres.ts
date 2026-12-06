import { Client } from 'pg';
import type { LedgerPgClient, LedgerPgClientFactory } from './proposal-ledger-postgres.ts';
import { preparePublicAdmission } from './public-packet.ts';
import { discoverPublicPacket } from './public-source-discovery.ts';

type Options = {
  connectionString: string;
  clientFactory?: LedgerPgClientFactory;
};

function validateDigest(digest: string) {
  if (typeof digest !== 'string' || !/^sha256:[a-f0-9]{64}$/.test(digest) || digest.length !== 71)
    throw Error('CANDIDATE_DIGEST');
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
      throw Error('PUBLIC_CANDIDATE_STORAGE_UNKNOWN');
    }
    if (rows.length===0) return null;
    const candidate=rows[0]?.candidate;
    if (rows.length!==1 || typeof candidate!=='string') throw Error('PUBLIC_CANDIDATE_CORRUPT');
    try { validateCandidate(candidate,digest); }
    catch { throw Error('PUBLIC_CANDIDATE_CORRUPT'); }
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
    if (stored===null) throw Error('PUBLIC_CANDIDATE_WRITE_UNKNOWN');
    if (stored!==candidate) throw Error('PUBLIC_CANDIDATE_CORRUPT');
  }

  return { read, stage };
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
