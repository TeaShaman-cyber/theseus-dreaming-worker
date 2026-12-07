import { ProviderAdapterError, type ProviderCallEvidence } from '../dreaming/openai-provider-adapter.ts';
import { PILOT1_SYNTHETIC_PATH, runNativeSyntheticPilot1 } from './cloudflare-pilot1-boundary.ts';
import type { CloudflareRuntimeBindings } from './cloudflare-runtime.ts';

function json(value: unknown, status: number) {
  return Response.json(value, { status, headers: { 'cache-control': 'no-store' } });
}

async function fetch(request: Request, bindings: CloudflareRuntimeBindings) {
  if (request.method !== 'POST' || new URL(request.url).pathname !== PILOT1_SYNTHETIC_PATH) {
    return json({ error: 'not_found' }, 404);
  }
  const providerEvidence: ProviderCallEvidence[] = [];
  try {
    const result = await runNativeSyntheticPilot1(bindings, evidence => providerEvidence.push(evidence));
    return json({ ...result, providerEvidence }, 200);
  } catch (error) {
    if (error instanceof ProviderAdapterError) return json({ code: error.code, providerEvidence }, 502);
    if (providerEvidence.length === 0) return json({ code: 'PILOT1_CANARY_UNAVAILABLE', providerEvidence }, 503);
    return json({ code: 'PILOT1_CANARY_REJECTED', providerEvidence }, 502);
  }
}

export default { fetch };
