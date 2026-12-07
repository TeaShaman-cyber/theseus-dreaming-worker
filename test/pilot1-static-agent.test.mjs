import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { nativePilot1Options } from '../src/runtime/pilot1-agent.ts';

const config = JSON.parse(readFileSync('config/agents/dreaming-worker-pilot1.json', 'utf8'));

test('native Pilot 1 uses Git prompt, model and limits without stored agent state', () => {
  assert.deepEqual(nativePilot1Options(config), {
    configuredProvider: config.desired.model.provider,
    configuredModel: config.desired.model.name,
    systemInstructions: config.desired.instructions,
    maxOutputTokens: 1200, temperature: 0.2, timeoutMs: 90_000,
  });
});

test('native Pilot 1 rejects Git config that enables memory or tools', () => {
  for (const change of [
    d => { d.memory = { enabled: true }; },
    d => { d.tools = { unexpectedTool: {} }; },
    d => { d.defaultOptions.activeTools = ['unexpected']; },
    d => { d.defaultOptions.toolChoice = 'auto'; },
  ]) {
    const changed = structuredClone(config); change(changed.desired);
    assert.throws(() => nativePilot1Options(changed), /PILOT1_STATIC_AGENT_INVALID/);
  }
});

test('native Pilot 1 rejects unbounded or invalid model policy', () => {
  for (const change of [
    d => { d.defaultOptions.maxSteps = 2; },
    d => { d.defaultOptions.maxProcessorRetries = 1; },
    d => { d.defaultOptions.modelSettings.maxRetries = 1; },
    d => { d.defaultOptions.modelSettings.maxTokens = 0; },
    d => { d.defaultOptions.modelSettings.temperature = Infinity; },
    d => { d.defaultOptions.modelSettings.temperature = -1; },
    d => { d.defaultOptions.modelSettings.temperature = 3; },
    d => { d.instructions = ' '; },
    d => { d.model.provider = ' '; },
    d => { d.model.name = ' '; },
  ]) {
    const changed = structuredClone(config); change(changed.desired);
    assert.throws(() => nativePilot1Options(changed), /PILOT1_STATIC_AGENT_INVALID/);
  }
});
