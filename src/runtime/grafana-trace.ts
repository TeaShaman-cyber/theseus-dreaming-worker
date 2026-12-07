import { ROOT_CONTEXT, SpanKind, SpanStatusCode } from '@opentelemetry/api';
import { ProtobufTraceSerializer } from '@opentelemetry/otlp-transformer';
import { resourceFromAttributes } from '@opentelemetry/resources';
import { AlwaysOnSampler, TracerProvider, type ReadableSpan } from '@opentelemetry/sdk-trace';

const GATEWAY = 'https://otlp-gateway-prod-eu-west-2.grafana.net/otlp';
const TIMEOUT_MS = 3000;
const MAX_REPLY_BYTES = 4096;
const SERVICE = 'theseus-dreaming-worker';

type Environment = Record<string, string | undefined>;
type ExportStatus = 'CONFIG_INVALID' | 'ACKNOWLEDGED' | 'PARTIAL' | 'HTTP_REJECTED' | 'DELIVERY_UNKNOWN';
type TraceReceipt = { traceId: string | null; exportStatus: ExportStatus; httpStatus?: number };

function configuration(env: Environment) {
  const endpoint = env.GRAFANA_OTLP_ENDPOINT;
  const instance = env.GRAFANA_OTLP_INSTANCE_ID;
  const token = env.GRAFANA_OTLP_TOKEN;
  if ((endpoint !== GATEWAY && endpoint !== GATEWAY + '/') ||
      !instance || !/^[1-9][0-9]{0,19}$/.test(instance) ||
      !token || !/^[!-~]{1,4096}$/.test(token)) return null;
  return { url: GATEWAY + '/v1/traces', authorization: 'Basic ' + Buffer.from(instance + ':' + token).toString('base64') };
}

type Observation = { scope: 'SYNTHETIC' } | { scope: 'PUBLICATION_SAFE'; startTime: number; status: number };

function operationalTrace(sourceHead: string | null, observation: Observation) {
  const ended: ReadableSpan[] = [];
  const provider = new TracerProvider({
    sampler: new AlwaysOnSampler(),
    resource: resourceFromAttributes({
      'service.name': SERVICE,
      'deployment.environment.name': 'preview',
      ...(sourceHead && /^[a-f0-9]{40}$/.test(sourceHead) ? { 'service.version': sourceHead } : {}),
    }),
    spanProcessors: [{
      onStart() {},
      onEnd(span) { ended.push(span); },
      async forceFlush() {},
      async shutdown() {},
    }],
  });
  const span = provider.getTracer('theseus.dreaming.operational').startSpan(
    observation.scope === 'SYNTHETIC' ? 'synthetic.trace-probe' : 'public.readback', {
      kind: SpanKind.INTERNAL,
      attributes: {
        'theseus.scope': observation.scope,
        'theseus.external_model_calls': 0,
        ...(observation.scope === 'PUBLICATION_SAFE' ? { 'http.response.status_code': observation.status } : {}),
      },
      ...(observation.scope === 'PUBLICATION_SAFE' ? { startTime: observation.startTime } : {}),
    }, ROOT_CONTEXT);
  span.setStatus({ code: observation.scope === 'PUBLICATION_SAFE' && observation.status >= 400 ? SpanStatusCode.ERROR : SpanStatusCode.OK });
  span.end();
  const bytes = ProtobufTraceSerializer.serializeRequest(ended);
  if (!bytes?.length) throw new Error();
  return { traceId: span.spanContext().traceId, bytes };
}

async function replyBytes(response: Response) {
  const chunks: Uint8Array[] = [];
  const reader = response.body?.getReader();
  if (!reader) return new Uint8Array();
  let length = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > MAX_REPLY_BYTES) throw new Error();
      chunks.push(value);
    }
    return Buffer.concat(chunks, length);
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}

async function exportObservation(env: Environment, sourceHead: string | null, fetchImpl: typeof fetch, observation: Observation): Promise<TraceReceipt> {
  const config = configuration(env);
  if (!config) return { traceId: null, exportStatus: 'CONFIG_INVALID' };
  let traceId: string | null = null;
  try {
    const trace = operationalTrace(sourceHead, observation);
    traceId = trace.traceId;
    const response = await fetchImpl(config.url, {
      method: 'POST',
      headers: { authorization: config.authorization, 'content-type': 'application/x-protobuf' },
      body: Buffer.from(trace.bytes),
      redirect: 'error',
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (response.status !== 200) {
      try { await response.body?.cancel(); } catch { /* Preserve observed rejection. */ }
      return { traceId, exportStatus: 'HTTP_REJECTED', httpStatus: response.status };
    }
    const bytes = await replyBytes(response);
    if (bytes.length > 0 && response.headers.get('content-type')?.split(';')[0].trim() !== 'application/x-protobuf')
      return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };
    const partial = ProtobufTraceSerializer.deserializeResponse(bytes)!.partialSuccess;
    return {
      traceId,
      exportStatus: partial?.rejectedSpans || partial?.errorMessage ? 'PARTIAL' : 'ACKNOWLEDGED',
      httpStatus: response.status,
    };
  } catch {
    return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };
  }
}

export function exportSyntheticGrafanaTrace(env: Environment, sourceHead: string | null, fetchImpl: typeof fetch) {
  return exportObservation(env, sourceHead, fetchImpl, { scope: 'SYNTHETIC' });
}

export function exportPublicReadbackGrafanaTrace(env: Environment, sourceHead: string | null, fetchImpl: typeof fetch, startTime: number, status: number) {
  return exportObservation(env, sourceHead, fetchImpl, { scope: 'PUBLICATION_SAFE', startTime, status });
}
