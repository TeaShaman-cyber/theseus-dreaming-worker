import { exportSyntheticGrafanaTrace, exportPublicReadbackGrafanaTrace, exportSyntheticDualTrace } from './grafana-trace.ts';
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

export const PINNED_PUBLIC_MODEL = 'baidu/ernie-5.5-flash-preview:free' satisfies `${string}:free`;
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
type Eligibility = ({ eligible: true; code?: never } | { eligible: false; code: string }) & {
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
  if (typeof value !== 'string' || !/^sha256:[a-f0-9]{64}$/.test(value))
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


type KeyMetadata = NonNullable<Eligibility['meta']>;
type KeyInspection =
  | { key: Record<string, unknown>; meta: KeyMetadata }
  | { failure: Eligibility };
type CatalogInspection =
  | { pricing: Record<string, unknown> | null }
  | { failure: Eligibility };

function asRecord(value: unknown): Record<string, unknown> | null {
  return typeof value === 'object' && !Array.isArray(value)
    ? value as Record<string, unknown> | null : null;
}

async function inspectOpenRouterKey(token: string | undefined, fetchImpl: typeof fetch): Promise<KeyInspection> {
  if (typeof token !== 'string' || !token) return { failure: { eligible: false, code: 'KEY_MISSING' } };
  let response: Response;
  try {
    response = await fetchImpl(OPENROUTER_BASE + '/key', {
      headers: { authorization: 'Bearer ' + token },
      signal: AbortSignal.timeout(10_000),
      redirect: 'error',
    });
  } catch {
    return { failure: { eligible: false, code: 'KEY_UNAVAILABLE' } };
  }
  if (!response.ok)
    return { failure: { eligible: false, code: 'KEY_HTTP', status: response.status } };

  let payload: unknown;
  try { payload = await response.json(); }
  catch { /* The absent payload is classified as KEY_METADATA below. */ }
  const key = asRecord(asRecord(payload)?.data);
  if (!key) return { failure: { eligible: false, code: 'KEY_METADATA' } };
  const freeRequests = asRecord(key.free_model_daily_requests);
  return {
    key,
    meta: {
      limit: key.limit ?? null,
      limitRemaining: key.limit_remaining ?? null,
      isFreeTier: key.is_free_tier ?? null,
      freeRemaining: freeRequests?.remaining ?? null,
    },
  };
}

async function inspectOpenRouterCatalog(fetchImpl: typeof fetch, meta: KeyMetadata): Promise<CatalogInspection> {
  let response: Response;
  try {
    response = await fetchImpl(OPENROUTER_BASE + '/models', {
      signal: AbortSignal.timeout(10_000),
      redirect: 'error',
    });
  } catch {
    return { failure: { eligible: false, code: 'CATALOG_UNAVAILABLE', meta, model: PINNED_PUBLIC_MODEL } };
  }
  if (!response.ok) {
    return { failure: { eligible: false, code: 'CATALOG_HTTP', status: response.status, meta, model: PINNED_PUBLIC_MODEL } };
  }

  let payload: unknown;
  try { payload = await response.json(); }
  catch { return { failure: { eligible: false, code: 'CATALOG_INVALID', meta, model: PINNED_PUBLIC_MODEL } }; }
  const data = asRecord(payload)?.data;
  const matches = Array.isArray(data)
    ? data.filter(item => asRecord(item)?.id === PINNED_PUBLIC_MODEL) : [];
  if (matches.length !== 1) {
    return { failure: { eligible: false, code: 'MODEL_CATALOG_ENTRY', meta, model: PINNED_PUBLIC_MODEL } };
  }
  return { pricing: asRecord(asRecord(matches[0])?.pricing) };
}

function evaluateModelEligibility(
  key: Record<string, unknown>,
  meta: KeyMetadata,
  pricing: Record<string, unknown> | null,
): Eligibility {
  const zero = (value: unknown) => value === 0 || value === '0';
  const priceIsZero = !!pricing && zero(pricing.prompt) && zero(pricing.completion)
    && Object.values(pricing).every(zero);
  const allowance = meta.freeRemaining === null || Number(meta.freeRemaining) > 0;
  const keyAllowed = !key.is_management_key && !key.is_provisioning_key;
  const eligible = priceIsZero && allowance && keyAllowed;
  return {
    ...(eligible ? { eligible: true } as const : {
      eligible: false,
      code: !priceIsZero ? 'MODEL_NOT_ZERO_PRICED'
        : !allowance ? 'FREE_ALLOWANCE_EXHAUSTED' : 'MODEL_NOT_AUTHORIZED',
    } as const),
    meta,
    model: PINNED_PUBLIC_MODEL,
    pricing: pricing ?? undefined,
  };
}

async function inspectModelEligibility(token: string | undefined, fetchImpl: typeof fetch): Promise<Eligibility> {
  const key = await inspectOpenRouterKey(token, fetchImpl);
  if ('failure' in key) return key.failure;
  const catalog = await inspectOpenRouterCatalog(fetchImpl, key.meta);
  if ('failure' in catalog) return catalog.failure;
  return evaluateModelEligibility(key.key, key.meta, catalog.pricing);
}

type PilotAction = 'probe' | 'discover' | 'readback' | 'run' | 'trace-probe';
type PilotContext = {
  env: Environment;
  fetchImpl: typeof fetch;
  clock: () => number;
  clientFactory: RuntimeClientFactory;
  storeFactory: (options: RunOptions) => CandidateStore;
  discover: typeof discoverNextPublicCandidate;
  runStored: typeof runStoredPublicBaseline;
  createInference: typeof createOpenAIChatInference;
  options: RunOptions;
  sourceHead: string | null;
  res: any;
};

async function handleProbe(body: Record<string, unknown>, context: PilotContext) {
  exactFields(body, []);
  const client = context.clientFactory(context.options.connectionString);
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
  const modelAccess = await inspectModelEligibility(context.env.OPENROUTER_API_KEY, context.fetchImpl);
  const expiry = expiryState(context.env, context.clock);
  response(context.res, 200, {
    action: 'probe',
    node: process.version,
    environment: context.env.VERCEL_ENV,
    region: context.env.VERCEL_REGION ?? null,
    database,
    modelAccess,
    expiry: { valid: expiry.valid, expiresAt: expiry.expiresAt, expired: expiry.expired },
    externalModelCalls: 0,
  }, context.sourceHead);
}

async function handleDiscover(body: Record<string, unknown>, context: PilotContext) {
  exactFields(body, ['additionalExcludeRefs']);
  const historical = new Set(DEFAULT_EXCLUDE_REFS);
  const extras = additionalExclusions(body.additionalExcludeRefs).filter(ref => !historical.has(ref));
  const excludeRefs = [...DEFAULT_EXCLUDE_REFS, ...extras];
  const store = context.storeFactory(context.options);
  const result = await context.discover({ excludeRefs }, store, context.fetchImpl);
  if (result.status === 'CANDIDATE') {
    response(context.res, 200, {
      action: 'discover',
      status: result.status,
      digest: result.digest,
      requests: result.requests,
      sources: result.sources,
      historicalExclusions: DEFAULT_EXCLUDE_REFS.length,
      additionalExclusions: extras.length,
      staged: true,
      externalModelCalls: 0,
    }, context.sourceHead);
    return;
  }
  if (result.status === 'INSUFFICIENT') {
    response(context.res, 200, {
      action: 'discover',
      status: result.status,
      requests: result.requests,
      externalModelCalls: 0,
    }, context.sourceHead);
    return;
  }
  response(context.res, 502, {
    action: 'discover',
    status: result.status,
    code: result.code,
    httpStatus: result.httpStatus ?? null,
    requests: result.requests,
    externalModelCalls: 0,
  }, context.sourceHead);
}

async function readbackResult(digest: string, context: PilotContext) {
  const store = context.storeFactory(context.options);
  const candidate = await store.read(digest);
  if (candidate === null) {
    return { status: 404, payload: { action: 'readback', code: 'NOT_FOUND', digest, externalModelCalls: 0 } };
  }
  const result = await context.runStored(digest, context.options, undefined, context.clock);
  if (result.report?.status === 'STORAGE_UNKNOWN') {
    return { status: 503, payload: { action: 'readback', code: 'PUBLIC_HISTORY_UNKNOWN', digest, externalModelCalls: 0 } };
  }
  return { status: 200, payload: {
    action: 'readback',
    digest,
    candidate,
    result,
    externalModelCalls: 0,
  } };
}

async function handleReadback(body: Record<string, unknown>, context: PilotContext) {
  exactFields(body, ['digest', 'traceApproved']);
  if (body.traceApproved !== undefined && typeof body.traceApproved !== 'boolean') throw new Error('PILOT_BODY_FIELDS');
  const digest = checkedDigest(body.digest);
  const startTime = Date.now();
  const record = async (status: number) => {
    if (body.traceApproved !== true) return;
    const receipt = await exportPublicReadbackGrafanaTrace(context.env, context.sourceHead, context.fetchImpl, startTime, status);
    context.res.setHeader('x-theseus-trace-export', receipt.exportStatus);
    if (receipt.traceId) context.res.setHeader('x-theseus-trace-id', receipt.traceId);
  };
  let result: Awaited<ReturnType<typeof readbackResult>>;
  try {
    result = await readbackResult(digest, context);
  } catch (error) {
    await record(errorStatus(errorCode(error)));
    throw error;
  }
  await record(result.status);
  response(context.res, result.status, result.payload, context.sourceHead);
}

type RunState = {
  routeEligibility: Eligibility | null;
  providerEvidence: ProviderCallEvidence | null;
  physicalCalls: number;
};

function createRouteResolver(context: PilotContext, state: RunState) {
  return async () => {
    const expiry = expiryState(context.env, context.clock);
    if (expiry.expired) {
      state.routeEligibility = { eligible: false, code: 'EXPIRED' };
      return null;
    }
    state.routeEligibility = await inspectModelEligibility(context.env.OPENROUTER_API_KEY, context.fetchImpl);
    if (!state.routeEligibility.eligible || expiry.timestamp === null) return null;
    const infer = context.createInference({
      baseURL: OPENROUTER_BASE,
      apiKey: context.env.OPENROUTER_API_KEY,
      configuredProvider: 'openrouter',
      configuredModel: PINNED_PUBLIC_MODEL,
      configuredModelFamily: 'ernie-5.5',
      timeoutMs: 260_000,
      stream: true,
      onEvidence: evidence => { state.providerEvidence = evidence; },
    });
    return {
      id: 'openrouter-ernie-free',
      provider: 'openrouter',
      model: PINNED_PUBLIC_MODEL,
      modelFamily: 'ernie-5.5',
      admission: 'FREE_RESEARCH' as const,
      qualifiedTasks: ['analysis'],
      catalog: 'PRESENT' as const,
      catalogValidUntilMs: Math.min(expiry.timestamp, context.clock() + 60_000),
      infer: async (...args: Parameters<typeof infer>) => {
        state.physicalCalls++;
        return infer(...args);
      },
    };
  };
}

function respondToRun(result: Awaited<ReturnType<typeof runStoredPublicBaseline>>, state: RunState, digest: string, context: PilotContext) {
  if (result.decision === 'NOT_FOUND') {
    response(context.res, 404, { action: 'run', code: 'NOT_FOUND', digest, physicalCalls: state.physicalCalls, externalModelCalls: state.physicalCalls }, context.sourceHead);
    return;
  }
  if (result.report?.status === 'STORAGE_UNKNOWN') {
    response(context.res, 503, { action: 'run', code: 'PUBLIC_HISTORY_UNKNOWN', digest, physicalCalls: state.physicalCalls, externalModelCalls: state.physicalCalls, providerEvidence: state.providerEvidence }, context.sourceHead);
    return;
  }
  if (result.decision === 'INSUFFICIENT_ELIGIBILITY' && state.routeEligibility && !state.routeEligibility.eligible) {
    response(context.res, 409, {
      action: 'run',
      code: state.routeEligibility.code,
      eligibility: state.routeEligibility,
      digest,
      physicalCalls: state.physicalCalls,
      externalModelCalls: state.physicalCalls,
      result,
    }, context.sourceHead);
    return;
  }
  response(context.res, 200, {
    action: 'run',
    digest,
    physicalCalls: state.physicalCalls,
    providerEvidence: state.providerEvidence,
    externalModelCalls: state.physicalCalls,
    result,
  }, context.sourceHead);
}

async function handleRun(body: Record<string, unknown>, context: PilotContext) {
  exactFields(body, ['digest', 'operatorApproved']);
  if (body.operatorApproved !== true) {
    response(context.res, 403, { action: 'run', code: 'OPERATOR_APPROVAL_REQUIRED', externalModelCalls: 0 }, context.sourceHead);
    return;
  }
  const digest = checkedDigest(body.digest);
  const state: RunState = { routeEligibility: null, providerEvidence: null, physicalCalls: 0 };
  let result: Awaited<ReturnType<typeof runStoredPublicBaseline>>;
  try {
    result = await context.runStored(digest, context.options, createRouteResolver(context, state), context.clock);
  } catch (error) {
    const code = errorCode(error);
    response(context.res, errorStatus(code), {
      action: 'run',
      code,
      digest,
      physicalCalls: state.physicalCalls,
      externalModelCalls: state.physicalCalls,
      providerEvidence: state.providerEvidence,
    }, context.sourceHead);
    return;
  }
  respondToRun(result, state, digest, context);
}

function parseAction(requestUrl: string | undefined): PilotAction | null {
  const url = new URL(String(requestUrl), 'https://local.invalid');
  const actions = url.searchParams.getAll('action');
  if (actions.length !== 1 || [...url.searchParams.keys()].some(key => key !== 'action')) return null;
  const action = actions[0];
  return ['probe', 'discover', 'readback', 'run', 'trace-probe'].includes(action) ? action as PilotAction : null;
}

async function dispatchAction(action: PilotAction, body: Record<string, unknown>, context: PilotContext) {
  switch (action) {
    case 'probe': return handleProbe(body, context);
    case 'discover': return handleDiscover(body, context);
    case 'readback': return handleReadback(body, context);
    case 'run': return handleRun(body, context);
  }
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
    const action = parseAction(req.url);
    if (!action) return response(res, 400, { code: 'ACTION' }, sourceHead);

    try {
      const body = await readJsonObject(req);
      if (action === 'trace-probe') {
        exactFields(body, ['operatorApproved', 'langfuseApproved']);
        if (body.langfuseApproved !== undefined && typeof body.langfuseApproved !== 'boolean') throw new Error('PILOT_BODY_FIELDS');
        if (body.operatorApproved !== true)
          return response(res, 403, { action, code: 'OPERATOR_APPROVAL_REQUIRED', externalModelCalls: 0 }, sourceHead);
        const receipt = body.langfuseApproved === true
          ? await exportSyntheticDualTrace(env, sourceHead, fetchImpl)
          : await exportSyntheticGrafanaTrace(env, sourceHead, fetchImpl);
        return response(res, 200, { action, ...receipt, externalModelCalls: 0 }, sourceHead);
      }
      const connectionString = env.LEDGER_DATABASE_URL;
      if (!connectionString) throw new Error('LEDGER_BINDING_MISSING');
      const context: PilotContext = {
        env, fetchImpl, clock, clientFactory, storeFactory, discover, runStored, createInference,
        options: { connectionString, clientFactory },
        sourceHead, res,
      };
      await dispatchAction(action, body, context);
    } catch (error) {
      const code = errorCode(error);
      response(res, errorStatus(code), { action, code, externalModelCalls: 0 }, sourceHead);
    }
  };
}
