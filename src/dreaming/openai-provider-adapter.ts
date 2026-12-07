import type {
  Pilot1Correlation,
  Pilot1Inference,
  Pilot1InferenceResult,
  Pilot1Request,
} from './pilot1-runner.ts';
import { proposalSetJsonSchema } from './proposal-schema.ts';

export type ProviderExecutionState = 'UNKNOWN' | 'RESPONDED';

export type ProviderAdapterErrorCode =
  | 'MALFORMED_RESPONSE'
  | 'RATE_LIMITED'
  | 'TIMEOUT'
  | 'EMPTY_FINAL_CONTENT'
  | 'OUTPUT_BUDGET_EXHAUSTED'
  | 'HTTP_ERROR'
  | 'STREAM_ERROR';

export type ProviderFailureDiagnostics = {
  limitSource?: string;
  providerName?: string;
  providerErrorCode?: number;
  requestId?: string;
  rateLimitResetMs?: number;
};

export class ProviderAdapterError extends Error {
  readonly code: ProviderAdapterErrorCode;
  readonly status?: number;
  readonly retryAfterMs?: number;
  readonly diagnostics?: ProviderFailureDiagnostics;
  readonly providerState: ProviderExecutionState;
  readonly usage?: Pilot1InferenceResult['usage'];

  constructor(
    code: ProviderAdapterErrorCode,
    message: string,
    options: {
      status?: number;
      retryAfterMs?: number;
      diagnostics?: ProviderFailureDiagnostics;
      providerState: ProviderExecutionState;
      usage?: Pilot1InferenceResult['usage'];
      cause?: unknown;
    },
  ) {
    super(message, { cause: options.cause });
    this.name = 'ProviderAdapterError';
    this.code = code;
    this.status = options.status;
    this.retryAfterMs = options.retryAfterMs;
    this.diagnostics = options.diagnostics;
    this.providerState = options.providerState;
    this.usage = options.usage;
  }
}

export type ProviderCallEvidence = {
  configuredProvider: string;
  configuredModel: string;
  configuredModelFamily?: string;
  observedProvider?: string;
  observedModel?: string;
  requestId?: string;
  requestFingerprint: string;
  evidenceFingerprint: string;
  latencyMs: number;
  status?: number;
  retryAfterMs?: number;
  diagnostics?: ProviderFailureDiagnostics;
  providerState: ProviderExecutionState;
  usageState: 'PRESENT' | 'ABSENT';
  usage?: Pilot1InferenceResult['usage'];
  outcome: 'SUCCESS' | 'FAILURE';
  usableArtifact: boolean;
  failureCode?: ProviderAdapterErrorCode;
};

export type OpenAIChatInferenceOptions = {
  baseURL: string;
  configuredProvider: string;
  configuredModel: string;
  configuredModelFamily?: string;
  timeoutMs?: number;
  maxOutputTokens?: number;
  temperature?: number;
  apiKey?: string;
  responseFormat?: 'json_object';
  stream?: boolean;
  systemInstructions?: string;
  onEvidence?: (evidence: ProviderCallEvidence) => void;
};


export type OpenAIChatMessage = {
  role: string;
  content: string;
};

export type OpenAIChatTransportOptions = {
  baseURL: string;
  configuredProvider: string;
  configuredModel: string;
  timeoutMs?: number;
  maxOutputTokens?: number;
  temperature?: number;
  apiKey?: string;
  responseFormat?: 'json_object';
  stream?: boolean;
  messages: readonly OpenAIChatMessage[];
};

export type OpenAIChatTransportResult = Pilot1InferenceResult & {
  status: number;
  observedProvider?: string;
  observedModel?: string;
};

type OpenAIUsage = {
  prompt_tokens?: unknown;
  completion_tokens?: unknown;
  total_tokens?: unknown;
  completion_tokens_details?: { reasoning_tokens?: unknown };
  prompt_tokens_details?: { cached_tokens?: unknown };
};

type OpenAIChoice = {
  finish_reason?: unknown;
  message?: { content?: unknown; tool_calls?: unknown; function_call?: unknown };
  delta?: { content?: unknown; tool_calls?: unknown; function_call?: unknown };
};

type OpenAIResponse = {
  id?: unknown;
  model?: unknown;
  provider?: unknown;
  choices?: unknown;
  usage?: unknown;
};

function numberOrUndefined(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

function normalizeUsage(value: unknown): Pilot1InferenceResult['usage'] | undefined {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) return undefined;
  const usage = value as OpenAIUsage;

  const normalized = {
    inputTokens: numberOrUndefined(usage.prompt_tokens),
    outputTokens: numberOrUndefined(usage.completion_tokens),
    totalTokens: numberOrUndefined(usage.total_tokens),
    reasoningTokens: numberOrUndefined(usage.completion_tokens_details?.reasoning_tokens),
    cachedInputTokens: numberOrUndefined(usage.prompt_tokens_details?.cached_tokens),
  };

  return Object.values(normalized).some(value => value !== undefined) ? normalized : undefined;
}

function firstChoice(payload: OpenAIResponse): OpenAIChoice {
  if (!Array.isArray(payload.choices) || !payload.choices[0] || typeof payload.choices[0] !== 'object') {
    throw new ProviderAdapterError(
      'MALFORMED_RESPONSE',
      'Provider response is missing choices[0]',
      { providerState: 'RESPONDED' },
    );
  }
  return payload.choices[0] as OpenAIChoice;
}

function retryAfterMs(value: string | null): number | undefined {
  if (!value) return undefined;

  const seconds = Number(value);
  if (!Number.isNaN(seconds)) {
    return Number.isFinite(seconds) && seconds >= 0 ? seconds * 1000 : undefined;
  }

  const dateMs = Date.parse(value);
  if (!Number.isFinite(dateMs)) return undefined;
  return Math.max(0, dateMs - Date.now());
}

const FAILURE_BODY_CAP = 16 * 1024;
const limitSources = new Set([
  'openrouter_free_tier_per_minute', 'openrouter_free_tier_per_day',
  'upstream_provider_shared_pool', 'openrouter_in_flight_budget',
  'openrouter_key_limit', 'openrouter_credits',
  'openrouter_guardrail_budget', 'openrouter_workspace_budget',
]);

function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as Record<string, unknown> : {};
}

function safeDiagnosticLabel(value: unknown): string | undefined {
  return typeof value === 'string' && /^[a-zA-Z0-9][a-zA-Z0-9 ._:/-]{0,95}$/.test(value)
    && !/^(?:sk-|bearer |eyJ)/i.test(value) ? value : undefined;
}

function safeNonnegativeInteger(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0 ? value : undefined;
}

/** Never retain raw body, provider message, arbitrary metadata or request headers. */
function failureDiagnostics(headers: Headers, payload: unknown): ProviderFailureDiagnostics | undefined {
  const err = record(record(payload).error);
  const meta = record(err.metadata);
  const reset = headers.get('x-ratelimit-reset');
  const limitSource = typeof meta.limit_source === 'string' && limitSources.has(meta.limit_source)
    ? meta.limit_source : undefined;
  const providerName = safeDiagnosticLabel(meta.provider_name);
  const providerErrorCode = safeNonnegativeInteger(err.code);
  const requestId = safeDiagnosticLabel(headers.get('x-request-id'));
  const rateLimitResetMs = reset && /^\d+$/.test(reset) ? safeNonnegativeInteger(Number(reset)) : undefined;
  const diagnostics = { limitSource, providerName, providerErrorCode, requestId, rateLimitResetMs };
  const fields = Object.fromEntries(Object.entries(diagnostics).filter(([, value]) => value !== undefined));
  return Object.keys(fields).length ? fields : undefined;
}

async function boundedFailureBody(response: Response): Promise<unknown> {
  if (!response.body) return undefined;
  const reader = response.body.getReader();
  let size = 0;
  const chunks: Uint8Array[] = [];
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > FAILURE_BODY_CAP) return undefined;
      chunks.push(value);
    }
    const bytes = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
    return JSON.parse(new TextDecoder().decode(bytes));
  } catch {
    // The status remains authoritative even if the body is malformed or times out.
    return undefined;
  } finally {
    try { await reader.cancel(); } catch { /* preserve original response */ }
    reader.releaseLock();
  }
}

function providerFailure(response: Response, payload: unknown, usage?: Pilot1InferenceResult['usage']) {
  const diagnostics = failureDiagnostics(response.headers, payload);
  // The HTTP status controls the existing retry/cooldown policy.
  // Body metadata explains the failure, but cannot grant retry authority.
  const code = response.status === 429 ? 'RATE_LIMITED'
    : response.ok ? 'MALFORMED_RESPONSE' : 'HTTP_ERROR';
  return new ProviderAdapterError(code, code === 'RATE_LIMITED'
    ? 'Provider rate limited the request' : response.ok
      ? 'Provider returned an error envelope' : 'Provider returned HTTP ' + response.status, {
    status: response.status, providerState: 'RESPONDED', usage, diagnostics,
    retryAfterMs: response.status === 429 ? retryAfterMs(response.headers.get('retry-after')) : undefined,
  });
}

const proposalV1SystemPrompt = [
  'Return only one JSON object. No markdown, code fences, or prose before or after JSON.',
  'Match this JSON Schema exactly:',
  JSON.stringify(proposalSetJsonSchema),
  'Do not claim provider/model identity from prose and do not emit runtime receipt fields.',
].join(' ');

function transportMessages(request: Pilot1Request, correlation: Pilot1Correlation, systemInstructions?: string) {
  return [
    {
      role: 'system',
      content: systemInstructions ? systemInstructions + "\n\n" + proposalV1SystemPrompt : proposalV1SystemPrompt,
    },
    {
      role: 'user',
      content: JSON.stringify({
        task: request.task,
        packet: request.packet,
        correlation,
      }),
    },
  ];
}

function ensureUsableContent(
  text: string | undefined,
  finishReason: string | undefined,
  status: number,
  usage: Pilot1InferenceResult['usage'] | undefined,
): string {
  if (text?.trim()) return text;

  if (finishReason === 'length') {
    throw new ProviderAdapterError(
      'OUTPUT_BUDGET_EXHAUSTED',
      'Provider exhausted the output budget before producing usable final content',
      { status, providerState: 'RESPONDED', usage },
    );
  }

  throw new ProviderAdapterError(
    'EMPTY_FINAL_CONTENT',
    'Provider returned no usable final content',
    { status, providerState: 'RESPONDED', usage },
  );
}

function rejectUnexpectedTools(choice: OpenAIChoice, status: number, usage?: Pilot1InferenceResult['usage']) {
  const hasToolFields = (message: OpenAIChoice['message']) =>
    message?.function_call != null ||
    (message?.tool_calls != null && (!Array.isArray(message.tool_calls) || message.tool_calls.length > 0));
  if (choice.finish_reason === 'tool_calls' || choice.finish_reason === 'function_call' ||
      hasToolFields(choice.message) || hasToolFields(choice.delta)) {
    throw new ProviderAdapterError('MALFORMED_RESPONSE', 'Provider returned an unexpected tool call', {
      status, providerState: 'RESPONDED', usage,
    });
  }
}

function normalizeJsonResponse(
  payload: OpenAIResponse,
  status: number,
  configuredProvider: string,
  configuredModel: string,
): OpenAIChatTransportResult {
  const choice = firstChoice(payload);
  const finishReason =
    typeof choice.finish_reason === 'string' ? choice.finish_reason : undefined;
  const text =
    typeof choice.message?.content === 'string' ? choice.message.content : undefined;
  const usage = normalizeUsage(payload.usage);
  rejectUnexpectedTools(choice, status, usage);

  const observedProvider =
    typeof payload.provider === 'string' && payload.provider.trim().length > 0
      ? payload.provider
      : undefined;
  const observedModel =
    typeof payload.model === 'string' && payload.model.trim().length > 0
      ? payload.model
      : undefined;

  return {
    text: ensureUsableContent(text, finishReason, status, usage),
    provider: observedProvider ?? configuredProvider,
    model: observedModel ?? configuredModel,
    observedProvider,
    observedModel,
    finishReason,
    usage,
    runId: typeof payload.id === 'string' ? payload.id : undefined,
    status,
  };
}

async function parseSse(
  response: Response,
  configuredProvider: string,
  configuredModel: string,
  timeoutSignal: AbortSignal,
): Promise<OpenAIChatTransportResult> {
  if (!response.body) {
    throw new ProviderAdapterError('STREAM_ERROR', 'Provider stream body is missing', {
      status: response.status,
      providerState: 'RESPONDED',
    });
  }

  const decoder = new TextDecoder();
  let buffer = '';
  let text = '';
  let model = configuredModel;
  let provider = configuredProvider;
  let observedModel: string | undefined;
  let observedProvider: string | undefined;
  let finishReason: string | undefined;
  let runId: string | undefined;
  let usage: Pilot1InferenceResult['usage'] | undefined;

  const reader = response.body.getReader();

  const consumeEvent = (event: string) => {
    const dataLines = event
      .split(/\r?\n/)
      .filter(line => line.startsWith('data:'))
      .map(line => line.slice(5).trimStart());

    if (dataLines.length === 0) return false;

    const data = dataLines.join('\n').trim();
    if (!data) return false;
    if (data === '[DONE]') return true;

    let payload: unknown;
    try {
      payload = JSON.parse(data);
    } catch (error) {
      throw new ProviderAdapterError('MALFORMED_RESPONSE', 'Provider SSE event is not valid JSON', {
        status: response.status,
        providerState: 'RESPONDED',
        cause: error,
      });
    }
    if (payload === null || typeof payload !== 'object' || Array.isArray(payload)) {
      throw new ProviderAdapterError('MALFORMED_RESPONSE', 'Provider SSE event is not a JSON object', {
        status: response.status,
        providerState: 'RESPONDED',
      });
    }
    if (record(payload).error != null)
      throw providerFailure(response, payload, usage);
    const responsePayload = payload as OpenAIResponse;

    if (typeof responsePayload.model === 'string' && responsePayload.model.trim().length > 0) {
      observedModel = responsePayload.model;
      model = responsePayload.model;
    }
    if (typeof responsePayload.provider === 'string' && responsePayload.provider.trim().length > 0) {
      observedProvider = responsePayload.provider;
      provider = responsePayload.provider;
    }
    if (typeof responsePayload.id === 'string') runId = responsePayload.id;
    usage = normalizeUsage(responsePayload.usage) ?? usage;

    if (Array.isArray(responsePayload.choices) && responsePayload.choices.length === 0 && responsePayload.usage !== undefined) {
      return false;
    }

    const choice = firstChoice(payload);
    rejectUnexpectedTools(choice, response.status, usage);
    if (typeof choice.delta?.content === 'string') text += choice.delta.content;
    if (typeof choice.finish_reason === 'string') finishReason = choice.finish_reason;
    return false;
  };

  try {
    try {
      for (;;) {
        const { done, value } = await reader.read();
        buffer += decoder.decode(value, { stream: !done });
        buffer = buffer.replace(/\r\n/g, '\n');

        let boundary = buffer.indexOf('\n\n');
        while (boundary >= 0) {
          const event = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          if (consumeEvent(event)) {
            await reader.cancel();
            return {
              text: ensureUsableContent(text, finishReason, response.status, usage),
              provider,
              model,
              observedProvider,
              observedModel,
              finishReason,
              usage,
              runId,
              status: response.status,
            };
          }
          boundary = buffer.indexOf('\n\n');
        }

        if (done) break;
      }

      const trailingDone = buffer.trim() ? consumeEvent(buffer) : false;
      if (!trailingDone && finishReason === undefined) {
        throw new ProviderAdapterError('STREAM_ERROR', 'Provider stream ended without completion evidence', {
          status: response.status,
          providerState: 'RESPONDED',
          usage,
        });
      }

      return {
        text: ensureUsableContent(text, finishReason, response.status, usage),
        provider,
        model,
        observedProvider,
        observedModel,
        finishReason,
        usage,
        runId,
        status: response.status,
      };
    } catch (error) {
      if (error instanceof ProviderAdapterError) throw error;
      if (timeoutSignal.aborted) {
        throw new ProviderAdapterError('TIMEOUT', 'Provider response body timed out', {
          status: response.status,
          providerState: 'RESPONDED',
          usage,
          cause: error,
        });
      }
      throw new ProviderAdapterError('STREAM_ERROR', 'Provider stream terminated unexpectedly', {
        status: response.status,
        providerState: 'UNKNOWN',
        usage,
        cause: error,
      });
    }
  } finally {
    reader.releaseLock();
  }
}

export async function executeOpenAIChatTransport(
  options: OpenAIChatTransportOptions,
): Promise<OpenAIChatTransportResult> {
  const baseURL = options.baseURL.replace(/\/+$/, '');
  const timeoutMs = options.timeoutMs ?? 10_000;
  const stream = options.stream ?? false;
  const timeoutSignal = AbortSignal.timeout(timeoutMs);

  let response: Response;
  try {
    const headers: Record<string, string> = { 'content-type': 'application/json' };
    if (options.apiKey) headers.authorization = `Bearer ${options.apiKey}`;

    response = await fetch(baseURL + '/chat/completions', {
      method: 'POST',
      redirect: 'manual',
      headers,
      body: JSON.stringify({
        model: options.configuredModel,
        messages: options.messages,
        max_tokens: options.maxOutputTokens,
        ...(options.temperature === undefined ? {} : { temperature: options.temperature }),
        ...(options.responseFormat === undefined
          ? {}
          : { response_format: { type: options.responseFormat } }),
        stream,
      }),
      signal: timeoutSignal,
    });
  } catch (error) {
    if (timeoutSignal.aborted || (error instanceof Error && error.name === 'TimeoutError')) {
      throw new ProviderAdapterError('TIMEOUT', 'Provider request timed out', {
        providerState: 'UNKNOWN',
        cause: error,
      });
    }
    throw new ProviderAdapterError('HTTP_ERROR', 'Provider request failed before a response', {
      providerState: 'UNKNOWN',
      cause: error,
    });
  }

  if (!response.ok)
    throw providerFailure(response, await boundedFailureBody(response));

  const contentType = response.headers.get('content-type') ?? '';
  let result: OpenAIChatTransportResult;

  if (stream || contentType.includes('text/event-stream')) {
    result = await parseSse(
      response,
      options.configuredProvider,
      options.configuredModel,
      timeoutSignal,
    );
  } else {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch (error) {
      if (timeoutSignal.aborted) {
        throw new ProviderAdapterError('TIMEOUT', 'Provider response body timed out', {
          status: response.status,
          providerState: 'RESPONDED',
          cause: error,
        });
      }
      throw new ProviderAdapterError('MALFORMED_RESPONSE', 'Provider response is not valid JSON', {
        status: response.status,
        providerState: 'RESPONDED',
        cause: error,
      });
    }
    if (payload === null || typeof payload !== 'object' || Array.isArray(payload)) {
      throw new ProviderAdapterError('MALFORMED_RESPONSE', 'Provider response is not a JSON object', {
        status: response.status,
        providerState: 'RESPONDED',
      });
    }

    if (record(payload).error != null)
      throw providerFailure(response, payload);
    result = normalizeJsonResponse(
      payload as OpenAIResponse,
      response.status,
      options.configuredProvider,
      options.configuredModel,
    );
  }

  return result;
}

export function createOpenAIChatInference(options: OpenAIChatInferenceOptions): Pilot1Inference {
  return async (request, correlation) => {
    const startedAt = Date.now();

    const emitEvidence = (
      evidence: Omit<
        ProviderCallEvidence,
        | 'configuredProvider'
        | 'configuredModel'
        | 'configuredModelFamily'
        | 'requestFingerprint'
        | 'evidenceFingerprint'
        | 'latencyMs'
      >,
    ) => {
      options.onEvidence?.({
        configuredProvider: options.configuredProvider,
        configuredModel: options.configuredModel,
        configuredModelFamily: options.configuredModelFamily,
        requestFingerprint: correlation.requestFingerprint,
        evidenceFingerprint: correlation.evidenceFingerprint,
        latencyMs: Math.max(0, Date.now() - startedAt),
        ...evidence,
      });
    };

    try {
      const result = await executeOpenAIChatTransport({
        baseURL: options.baseURL,
        configuredProvider: options.configuredProvider,
        configuredModel: options.configuredModel,
        timeoutMs: options.timeoutMs,
        maxOutputTokens: options.maxOutputTokens,
        temperature: options.temperature,
        apiKey: options.apiKey,
        responseFormat: options.responseFormat,
        stream: options.stream,
        messages: transportMessages(request, correlation, options.systemInstructions),
      });

      emitEvidence({
        observedProvider: result.provider,
        observedModel: result.model,
        requestId: result.runId,
        status: result.status,
        providerState: 'RESPONDED',
        usageState: result.usage ? 'PRESENT' : 'ABSENT',
        usage: result.usage,
        outcome: 'SUCCESS',
        usableArtifact: true,
      });

      return result;
    } catch (error) {
      const failure =
        error instanceof ProviderAdapterError
          ? error
          : new ProviderAdapterError('HTTP_ERROR', 'Provider adapter failed unexpectedly', {
              providerState: 'UNKNOWN',
              cause: error,
            });

      emitEvidence({
        status: failure.status,
        retryAfterMs: failure.retryAfterMs,
        ...(failure.diagnostics ? { diagnostics: failure.diagnostics } : {}),
        providerState: failure.providerState,
        usageState: failure.usage ? 'PRESENT' : 'ABSENT',
        usage: failure.usage,
        outcome: 'FAILURE',
        usableArtifact: false,
        failureCode: failure.code,
      });

      throw failure;
    }
  };
}
