import { Client } from 'pg';
import historicalExclusions from '../../config/public-discovery-exclusions.json' with { type: 'json' };
import {
  createOpenAIChatInference,
  type ProviderCallEvidence,
} from '../dreaming/openai-provider-adapter.ts';
import {
  PUBLIC_REPOSITORIES,
} from '../dreaming/public-packet.ts';
import {
  createPostgresPublicCandidateStore,
  discoverNextPublicCandidate,
  runStoredPublicBaseline,
} from '../dreaming/public-candidate-postgres.ts';
import type { LedgerPgClient, LedgerPgClientFactory } from '../dreaming/proposal-ledger-postgres.ts';

export const PINNED_PUBLIC_MODEL = 'baidu/ernie-5.5-flash-preview:free';
export const DEFAULT_EXCLUDE_REFS: readonly string[] = Object.freeze([...historicalExclusions]);
const OPENROUTER_BASE = 'https://openrouter.ai/api/v1';
const MAX_BODY_BYTES = 64_000;
const MAX_ADDITIONAL_EXCLUSIONS = 956;
const PUBLIC_ROOT = 'https://github.com/TeaShaman-cyber/';
const PUBLIC_ISSUE_REF = new RegExp(
  '^' + PUBLIC_ROOT.replaceAll('.', '\\.') +
  '(' + PUBLIC_REPOSITORIES.join('|') + ')/issues/[1-9][0-9]{0,5}$',
);

type Environment = Record<string, string | undefined>;
type RuntimeClientFactory = LedgerPgClientFactory;
type CandidateStore = ReturnType<typeof createPostgresPublicCandidateStore>;
type RunOptions = { connectionString: string; clientFactory?: RuntimeClientFactory };
type Eligibility = {
  eligible: boolean;
  code?: string;
  status?: number;
  model?: string;
  pricing?: Record<string, unknown>;
  meta?: {
    limit: unknown;
    limitRemaining: unknown;
    isFreeTier: unknown;
    freeRemaining: unknown;
  };
};
type Dependencies = {
  env?: Environment;
  fetchImpl?: typeof fetch;
  clock?: () => number;
  clientFactory?: RuntimeClientFactory;
  storeFactory?: (options: RunOptions) => CandidateStore;
  discover?: typeof discoverNextPublicCandidate;
  runStored?: typeof runStoredPublicBaseline;
  createInference?: typeof createOpenAIChatInference;
};

function makeClientFactory(): RuntimeClientFactory {
  return (connectionString: string) => new Client({
    connectionString,
    connectionTimeoutMillis: 10_000,
    statement_timeout: 10_000,
  }) as unknown as LedgerPgClient;
}

function response(res: any, status: number, payload: Record<string, unknown>, sourceHead: string | null) {
  res.statusCode = status;
  res.setHeader('content-type', 'application/json; charset=utf-8');
  res.setHeader('cache-control', 'no-store');
  res.setHeader('x-content-type-options', 'nosniff');
  res.end(JSON.stringify({ sourceHead, ...payload }));
}

function errorCode(error: unknown) {
  return error instanceof Error && /^[A-Z0-9_]+$/.test(error.message)
    ? error.message : 'PILOT_RUNTIME_UNKNOWN';
}

function errorStatus(code: string) {
  if (code === 'PILOT_BODY_TOO_LARGE') return 413;
  if (code.startsWith('PILOT_BODY') || code === 'CANDIDATE_DIGEST' ||
      code === 'PUBLIC_DISCOVERY_CONFIG') return 400;
  if (code === 'PUBLIC_CANDIDATE_CORRUPT' || code === 'PUBLIC_HISTORY_BOUND') return 409;
  if (code === 'LEDGER_BINDING_MISSING' || code.includes('STORAGE_UNKNOWN') || code.includes('HISTORY_UNKNOWN') ||
      code === 'PUBLIC_CANDIDATE_RECOVERY_UNKNOWN') return 503;
  return 500;
}

async function readJsonObject(req: any): Promise<Record<string, unknown>> {
  const declared = Number(req.headers?.['content-length']);
  if (Number.isFinite(declared) && declared > MAX_BODY_BYTES) throw new Error('PILOT_BODY_TOO_LARGE');
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of req) {
    const bytes = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    size += bytes.length;
    if (size > MAX_BODY_BYTES) throw new Error('PILOT_BODY_TOO_LARGE');
    chunks.push(bytes);
  }
  if (size === 0) return {};
  const raw = Buffer.concat(chunks, size);
  const text = raw.toString('utf8');
  if (!Buffer.from(text, 'utf8').equals(raw)) throw new Error('PILOT_BODY_UTF8');
  let value: unknown;
  try { value = JSON.parse(text); }
  catch { throw new Error('PILOT_BODY_JSON'); }
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('PILOT_BODY_OBJECT');
  return value as Record<string, unknown>;
}

function exactFields(body: Record<string, unknown>, allowed: readonly string[]) {
  const keys = new Set(allowed);
  if (Object.keys(body).some(key => !keys.has(key))) throw new Error('PILOT_BODY_FIELDS');
}

function checkedDigest(value: unknown): string {
  if (typeof value !== 'string' || value.length !== 71 || !/^sha256:[a-f0-9]{64}$/.test(value))
    throw new Error('CANDIDATE_DIGEST');
  return value;
}

function additionalExclusions(value: unknown): string[] {
  if (value === undefined) return [];
  if (!Array.isArray(value) || value.length > MAX_ADDITIONAL_EXCLUSIONS)
    throw new Error('PUBLIC_DISCOVERY_CONFIG');
  const refs = new Set<string>();
  for (const ref of value) {
    if (typeof ref !== 'string' || !PUBLIC_ISSUE_REF.test(ref)) throw new Error('PUBLIC_DISCOVERY_CONFIG');
    refs.add(ref);
  }
  return [...refs];
}

function expiryState(env: Environment, clock: () => number) {
  const expiry = Number(env.PILOT_EXPIRES_AT);
  const valid = Number.isSafeInteger(expiry) && expiry > 0 && expiry <= 8.64e15;
  return {
    valid,
    expiresAt: valid ? new Date(expiry).toISOString() : null,
    expired: !valid || clock() >= expiry,
    timestamp: valid ? expiry : null,
  };
}

async function inspectModelEligibility(token: string | undefined, fetchImpl: typeof fetch): Promise<Eligibility> {
  if (typeof token !== 'string' || !token) return { eligible: false, code: 'KEY_MISSING' };
  let keyResponse: Response;
  try {
    keyResponse = await fetchImpl(OPENROUTER_BASE + '/key', {
      headers: { authorization: 'Bearer ' + token },
      signal: AbortSignal.timeout(10_000),
      redirect: 'error',
    });
  } catch {
    return { eligible: false, code: 'KEY_UNAVAILABLE' };
  }
  if (!keyResponse.ok) return { eligible: false, code: 'KEY_HTTP', status: keyResponse.status };
  let keyPayload: any;
  try { keyPayload = await keyResponse.json(); }
  catch { return { eligible: false, code: 'KEY_METADATA' }; }
  const key = keyPayload?.data;
  if (!key || typeof key !== 'object') return { eligible: false, code: 'KEY_METADATA' };
  const meta = {
    limit: key.limit ?? null,
    limitRemaining: key.limit_remaining ?? null,
    isFreeTier: key.is_free_tier ?? null,
    freeRemaining: key.free_model_daily_requests?.remaining ?? null,
  };

  let catalogResponse: Response;
  try {
    catalogResponse = await fetchImpl(OPENROUTER_BASE + '/models', {
      signal: AbortSignal.timeout(10_000),
      redirect: 'error',
    });
  } catch {
    return { eligible: false, code: 'CATALOG_UNAVAILABLE', meta, model: PINNED_PUBLIC_MODEL };
  }
  if (!catalogResponse.ok)
    return { eligible: false, code: 'CATALOG_HTTP', status: catalogResponse.status, meta, model: PINNED_PUBLIC_MODEL };
  let catalog: any;
  try { catalog = await catalogResponse.json(); }
  catch { return { eligible: false, code: 'CATALOG_INVALID', meta, model: PINNED_PUBLIC_MODEL }; }
  const matches = Array.isArray(catalog?.data)
    ? catalog.data.filter((item: any) => item?.id === PINNED_PUBLIC_MODEL) : [];
  if (matches.length !== 1)
    return { eligible: false, code: 'MODEL_CATALOG_ENTRY', meta, model: PINNED_PUBLIC_MODEL };
  const pricing = matches[0]?.pricing;
  const zero = (value: unknown) => value === 0 || value === '0';
  const priceIsZero = !!pricing && zero(pricing.prompt) && zero(pricing.completion)
    && Object.values(pricing).every(zero);
  const allowance = meta.freeRemaining === null || Number(meta.freeRemaining) > 0;
  const keyAllowed = !key.is_management_key && !key.is_provisioning_key;
  const eligible = PINNED_PUBLIC_MODEL.endsWith(':free') && priceIsZero && allowance && keyAllowed;
  return {
    eligible,
    ...(eligible ? {} : { code: !priceIsZero ? 'MODEL_NOT_ZERO_PRICED' : !allowance ? 'FREE_ALLOWANCE_EXHAUSTED' : 'MODEL_NOT_AUTHORIZED' }),
    meta,
    model: PINNED_PUBLIC_MODEL,
    pricing,
  };
}

export function createVercelPilotHandler(dependencies: Dependencies = {}) {
  const env = dependencies.env ?? process.env;
  const fetchImpl = dependencies.fetchImpl ?? fetch;
  const clock = dependencies.clock ?? Date.now;
  const clientFactory = dependencies.clientFactory ?? makeClientFactory();
  const storeFactory = dependencies.storeFactory ?? (options => createPostgresPublicCandidateStore(options));
  const discover = dependencies.discover ?? discoverNextPublicCandidate;
  const runStored = dependencies.runStored ?? runStoredPublicBaseline;
  const createInference = dependencies.createInference ?? createOpenAIChatInference;
  const sourceHead = env.SOURCE_HEAD ?? env.VERCEL_GIT_COMMIT_SHA ?? null;

  return async function handler(req: any, res: any) {
    if (env.VERCEL_ENV !== 'preview' || req.method !== 'POST')
      return response(res, 404, { code: 'PREVIEW_ONLY' }, sourceHead);

    const url = new URL(req.url ?? '/', 'http://local');
    const actions = url.searchParams.getAll('action');
    if (actions.length !== 1 || [...url.searchParams.keys()].some(key => key !== 'action'))
      return response(res, 400, { code: 'ACTION' }, sourceHead);
    const action = actions[0];
    if (!['probe', 'discover', 'readback', 'run'].includes(action))
      return response(res, 400, { code: 'ACTION' }, sourceHead);

    try {
      const body = await readJsonObject(req);
      const connectionString = env.LEDGER_DATABASE_URL;
      if (!connectionString) throw new Error('LEDGER_BINDING_MISSING');
      const options: RunOptions = { connectionString, clientFactory };

      if (action === 'probe') {
        exactFields(body, []);
        const client = clientFactory(connectionString);
        let database: Record<string, unknown>;
        try {
          await client.connect();
          const result = await client.query<{
            database: string;
            role: string;
            ledger_schema: boolean;
            public_candidates: boolean;
          }>(
            'SELECT current_database() AS database, current_user AS role, ' +
            'to_regnamespace($1) IS NOT NULL AS ledger_schema, ' +
            'to_regclass($2) IS NOT NULL AS public_candidates',
            ['dw_ledger', 'dw_ledger.public_candidates'],
          );
          if (!result.rows[0]) throw new Error('LEDGER_PROBE_EMPTY');
          database = result.rows[0];
        } finally {
          await client.end();
        }
        const modelAccess = await inspectModelEligibility(env.OPENROUTER_API_KEY, fetchImpl);
        const expiry = expiryState(env, clock);
        return response(res, 200, {
          action,
          node: process.version,
          environment: env.VERCEL_ENV,
          region: env.VERCEL_REGION ?? null,
          database,
          modelAccess,
          expiry: { valid: expiry.valid, expiresAt: expiry.expiresAt, expired: expiry.expired },
          externalModelCalls: 0,
        }, sourceHead);
      }

      if (action === 'discover') {
        exactFields(body, ['additionalExcludeRefs']);
        const historical = new Set(DEFAULT_EXCLUDE_REFS);
        const extras = additionalExclusions(body.additionalExcludeRefs).filter(ref => !historical.has(ref));
        const excludeRefs = [...DEFAULT_EXCLUDE_REFS, ...extras];
        const store = storeFactory(options);
        const result = await discover({ excludeRefs }, store, fetchImpl);
        if (result.status === 'CANDIDATE') {
          return response(res, 200, {
            action,
            status: result.status,
            digest: result.digest,
            requests: result.requests,
            sources: result.sources,
            historicalExclusions: DEFAULT_EXCLUDE_REFS.length,
            additionalExclusions: extras.length,
            staged: true,
            externalModelCalls: 0,
          }, sourceHead);
        }
        if (result.status === 'INSUFFICIENT') {
          return response(res, 200, {
            action,
            status: result.status,
            requests: result.requests,
            externalModelCalls: 0,
          }, sourceHead);
        }
        return response(res, 502, {
          action,
          status: result.status,
          code: result.code,
          httpStatus: result.httpStatus ?? null,
          requests: result.requests,
          externalModelCalls: 0,
        }, sourceHead);
      }

      if (action === 'readback') {
        exactFields(body, ['digest']);
        const digest = checkedDigest(body.digest);
        const store = storeFactory(options);
        const candidate = await store.read(digest);
        if (candidate === null)
          return response(res, 404, { action, code: 'NOT_FOUND', digest, externalModelCalls: 0 }, sourceHead);
        const result = await runStored(digest, options, undefined, clock);
        if (result.report?.status === 'STORAGE_UNKNOWN')
          return response(res, 503, { action, code: 'PUBLIC_HISTORY_UNKNOWN', digest, externalModelCalls: 0 }, sourceHead);
        return response(res, 200, {
          action,
          digest,
          candidate,
          result,
          externalModelCalls: 0,
        }, sourceHead);
      }

      exactFields(body, ['digest', 'operatorApproved']);
      if (body.operatorApproved !== true)
        return response(res, 403, { action, code: 'OPERATOR_APPROVAL_REQUIRED', externalModelCalls: 0 }, sourceHead);
      const digest = checkedDigest(body.digest);
      const routeEligibility: { current: Eligibility | null } = { current: null };
      let providerEvidence: ProviderCallEvidence | null = null;
      let physicalCalls = 0;
      const getRoute = async () => {
        const expiry = expiryState(env, clock);
        if (expiry.expired) {
          routeEligibility.current = { eligible: false, code: 'EXPIRED' };
          return null;
        }
        routeEligibility.current = await inspectModelEligibility(env.OPENROUTER_API_KEY, fetchImpl);
        if (!routeEligibility.current.eligible || expiry.timestamp === null) return null;
        const infer = createInference({
          baseURL: OPENROUTER_BASE,
          apiKey: env.OPENROUTER_API_KEY,
          configuredProvider: 'openrouter',
          configuredModel: PINNED_PUBLIC_MODEL,
          configuredModelFamily: 'ernie-5.5',
          timeoutMs: 260_000,
          stream: true,
          onEvidence: evidence => { providerEvidence = evidence; },
        });
        return {
          id: 'openrouter-ernie-free',
          provider: 'openrouter',
          model: PINNED_PUBLIC_MODEL,
          modelFamily: 'ernie-5.5',
          admission: 'FREE_RESEARCH' as const,
          qualifiedTasks: ['analysis'],
          catalog: 'PRESENT' as const,
          catalogValidUntilMs: Math.min(expiry.timestamp, clock() + 60_000),
          infer: async (...args: Parameters<typeof infer>) => {
            physicalCalls++;
            return infer(...args);
          },
        };
      };
      const result = await runStored(digest, options, getRoute, clock);
      if (result.decision === 'NOT_FOUND')
        return response(res, 404, { action, code: 'NOT_FOUND', digest, physicalCalls, externalModelCalls: physicalCalls }, sourceHead);
      if (result.report?.status === 'STORAGE_UNKNOWN')
        return response(res, 503, { action, code: 'PUBLIC_HISTORY_UNKNOWN', digest, physicalCalls, externalModelCalls: physicalCalls }, sourceHead);
      if (result.decision === 'INSUFFICIENT_ELIGIBILITY' && routeEligibility.current && !routeEligibility.current.eligible) {
        return response(res, 409, {
          action,
          code: routeEligibility.current.code ?? 'MODEL_NOT_AUTHORIZED',
          eligibility: routeEligibility.current,
          digest,
          physicalCalls,
          externalModelCalls: physicalCalls,
          result,
        }, sourceHead);
      }
      return response(res, 200, {
        action,
        digest,
        physicalCalls,
        providerEvidence,
        externalModelCalls: physicalCalls,
        result,
      }, sourceHead);
    } catch (error) {
      const code = errorCode(error);
      return response(res, errorStatus(code), { action, code, externalModelCalls: 0 }, sourceHead);
    }
  };
}
