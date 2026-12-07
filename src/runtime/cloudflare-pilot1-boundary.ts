import pilotConfig from '../../config/agents/dreaming-worker-pilot1.json' with { type: 'json' };
import pilot1Fixture from '../../fixtures/pilot1-timeout.json' with { type: 'json' };
import { runPilot1, type Pilot1Request } from '../dreaming/pilot1-runner.ts';
import { createOpenAIChatInference, type ProviderCallEvidence } from '../dreaming/openai-provider-adapter.ts';
import { nativePilot1Options } from './pilot1-agent.ts';
import { buildCloudflareRuntimePlan, type CloudflareRuntimeBindings } from './cloudflare-runtime.ts';

export const PILOT1_SYNTHETIC_PATH = '/__theseus/pilot1/synthetic';

/** Candidate only: fixed synthetic canary. No database or external trace exporter. */
export function runNativeSyntheticPilot1(bindings: CloudflareRuntimeBindings, onEvidence: (evidence: ProviderCallEvidence) => void) {
  const plan = buildCloudflareRuntimePlan(bindings, pilotConfig);
  const options = nativePilot1Options(pilotConfig);
  return runPilot1(pilot1Fixture as Pilot1Request, createOpenAIChatInference({
    ...options,
    baseURL: plan.model.baseURL,
    apiKey: plan.model.apiKey,
    onEvidence,
  }));
}
