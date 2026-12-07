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

function syntheticTrace(sourceHead: string | null) {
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
  const span = provider.getTracer('theseus.dreaming.operational').startSpan('synthetic.trace-probe', {
    kind: SpanKind.INTERNAL,
    attributes: { 'theseus.scope': 'SYNTHETIC', 'theseus.external_model_calls': 0 },
  }, ROOT_CONTEXT);
  span.setStatus({ code: SpanStatusCode.OK });
  span.end();
  const bytes = ProtobufTraceSerializer.serializeRequest(ended);
  if (!bytes || ended.length !== 1) throw new Error('TRACE_SERIALIZATION');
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
      if (length > MAX_REPLY_BYTES) throw new Error('OTLP_REPLY_BOUND');
      chunks.push(value);
    }
    return Buffer.concat(chunks, length);
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}

export async function exportSyntheticGrafanaTrace(env: Environment, sourceHead: string | null, fetchImpl: typeof fetch): Promise<TraceReceipt> {
  const config = configuration(env);
  if (!config) return { traceId: null, exportStatus: 'CONFIG_INVALID' };
  let traceId: string | null = null;
  try {
    const trace = syntheticTrace(sourceHead);
    traceId = trace.traceId;
    const response = await fetchImpl(config.url, {
      method: 'POST',
      headers: { authorization: config.authorization, 'content-type': 'application/x-protobuf' },
      body: Buffer.from(trace.bytes),
      redirect: 'error',
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (response.status !== 200) {
      await response.body?.cancel();
      return { traceId, exportStatus: 'HTTP_REJECTED', httpStatus: response.status };
    }
    const bytes = await replyBytes(response);
    if (bytes.length > 0 && response.headers.get('content-type')?.split(';')[0]?.trim() !== 'application/x-protobuf')
      return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };
    const partial = ProtobufTraceSerializer.deserializeResponse(bytes)?.partialSuccess;
    return {
      traceId,
      exportStatus: partial?.rejectedSpans || partial?.errorMessage ? 'PARTIAL' : 'ACKNOWLEDGED',
      httpStatus: response.status,
    };
  } catch {
    return { traceId, exportStatus: 'DELIVERY_UNKNOWN' };
  }
}
