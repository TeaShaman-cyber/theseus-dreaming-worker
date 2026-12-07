export const OBSERVABILITY_SCOPE_KEY = 'observabilityScope';
export const EXTERNAL_SAFE_SCOPE = 'external-safe';
export const OBSERVABILITY_SERVICE_NAME = 'theseus-dreaming-builder';

export type ExporterPlan = {
  otel: null | {
    endpoint: string;
    protocol: 'http/protobuf';
    headers: Record<string, string>;
  };
  langfuse: null | {
    publicKey: string;
    secretKey: string;
    baseUrl?: string;
  };
};

export function parseOtelHeaders(raw: string | undefined): Record<string, string> {
  if (!raw) return {};

  const headers: Record<string, string> = {};

  for (const entry of raw.split(',')) {
    const trimmed = entry.trim();
    if (!trimmed) continue;

    const separator = trimmed.indexOf('=');
    if (separator <= 0) {
      throw new Error(
        `OBSERVABILITY_CONFIG_INVALID: malformed OTEL header entry "${trimmed}"`,
      );
    }

    const key = trimmed.slice(0, separator).trim();
    const encodedValue = trimmed.slice(separator + 1).trim();

    try {
      headers[decodeURIComponent(key)] = decodeURIComponent(encodedValue);
    } catch {
      throw new Error(
        `OBSERVABILITY_CONFIG_INVALID: invalid URL encoding in OTEL header "${key}"`,
      );
    }
  }

  return headers;
}

export function buildExporterPlan(
  env: Record<string, string | undefined>,
): ExporterPlan {
  const endpoint = env.OTEL_EXPORTER_OTLP_ENDPOINT?.trim();
  const protocol = env.OTEL_EXPORTER_OTLP_PROTOCOL?.trim();

  if (protocol && protocol !== 'http/protobuf') {
    throw new Error(
      `OBSERVABILITY_CONFIG_INVALID: OTEL_EXPORTER_OTLP_PROTOCOL must be http/protobuf for the Grafana Pilot 1 route, got "${protocol}"`,
    );
  }

  const otel = endpoint
    ? {
        endpoint,
        protocol: 'http/protobuf' as const,
        headers: parseOtelHeaders(env.OTEL_EXPORTER_OTLP_HEADERS),
      }
    : null;

  const publicKey = env.LANGFUSE_PUBLIC_KEY?.trim();
  const secretKey = env.LANGFUSE_SECRET_KEY?.trim();
  const baseUrl = env.LANGFUSE_BASE_URL?.trim();

  const langfuse =
    publicKey && secretKey
      ? {
          publicKey,
          secretKey,
          ...(baseUrl ? { baseUrl } : {}),
        }
      : null;

  return { otel, langfuse };
}

// Pure policy only. No exporter is wired here; native Vercel integration is deferred to #225.
export function operationalSpanFormatter<T extends { input?: unknown; output?: unknown }>(span: T) {
  return { ...span, input: undefined, output: undefined };
}

export const selectObservabilityConfig = ({ requestContext }: { requestContext?: { get(key: string): unknown } }) =>
  requestContext?.get(OBSERVABILITY_SCOPE_KEY) === EXTERNAL_SAFE_SCOPE
    ? EXTERNAL_SAFE_SCOPE
    : 'local';
