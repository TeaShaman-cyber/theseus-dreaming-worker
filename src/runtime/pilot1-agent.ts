import type { OpenAIChatInferenceOptions } from '../dreaming/openai-provider-adapter.ts';

type Pilot1GitConfig = {
  desired: {
    instructions: string;
    tools: Record<string, never>;
    memory: null;
    model: { provider: string; name: string };
    defaultOptions: {
      maxSteps: number;
      activeTools: readonly string[];
      toolChoice: string;
      maxProcessorRetries: number;
      requireToolApproval: boolean;
      modelSettings: { maxTokens: number; temperature: number; maxRetries: number };
    };
  };
};

/** Git-owned limits, not a stored agent or an executable tool registry. */
export function nativePilot1Options(config: Pilot1GitConfig): Pick<OpenAIChatInferenceOptions,
  'configuredProvider' | 'configuredModel' | 'systemInstructions' | 'maxOutputTokens' | 'temperature' | 'timeoutMs'> {
  const desired = config.desired;
  if (desired.memory !== null) throw new Error('PILOT1_STATIC_AGENT_INVALID: memory must remain disabled');
  if (Object.keys(desired.tools).length !== 0 || desired.defaultOptions.activeTools.length !== 0 || desired.defaultOptions.toolChoice !== 'none') {
    throw new Error('PILOT1_STATIC_AGENT_INVALID: tools must remain disabled');
  }
  const { maxSteps, maxProcessorRetries, modelSettings } = desired.defaultOptions;
  if (maxSteps !== 1 || maxProcessorRetries !== 0 || modelSettings.maxRetries !== 0 ||
      !Number.isSafeInteger(modelSettings.maxTokens) || modelSettings.maxTokens <= 0 ||
      !Number.isFinite(modelSettings.temperature) || modelSettings.temperature < 0 || modelSettings.temperature > 2 ||
      !desired.instructions.trim() || !desired.model.provider.trim() || !desired.model.name.trim()) {
    throw new Error('PILOT1_STATIC_AGENT_INVALID: bounded inference settings required');
  }
  return {
    configuredProvider: desired.model.provider,
    configuredModel: desired.model.name,
    systemInstructions: desired.instructions,
    maxOutputTokens: modelSettings.maxTokens,
    temperature: modelSettings.temperature,
    timeoutMs: 90_000,
  };
}
