#!/usr/bin/env node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { runPilot1 } from '../../src/dreaming/pilot1-runner.ts';
import { createOpenAIChatInference } from '../../src/dreaming/openai-provider-adapter.ts';

const [requestPath, routePath] = process.argv.slice(2);
if (!requestPath || !routePath) {
  console.error('usage: node tools/agent/run-pilot1.mjs <pilot1-request.json> <route.json>');
  process.exit(2);
}

const request = JSON.parse(readFileSync(resolve(requestPath), 'utf8'));
const route = JSON.parse(readFileSync(resolve(routePath), 'utf8'));
const allowed = new Set(['provider', 'model', 'baseURL', 'maxOutputTokens', 'timeoutMs', 'apiKeyEnv', 'responseFormat']);
const nonempty = value => typeof value === 'string' && value.trim().length > 0;
const positiveInteger = value => Number.isSafeInteger(value) && value > 0;

function routeOptions(config) {
  if (!config || typeof config !== 'object' || Array.isArray(config) ||
      Object.keys(config).some(key => !allowed.has(key)) ||
      ![config.provider, config.model, config.baseURL].every(nonempty) ||
      !positiveInteger(config.maxOutputTokens) || !positiveInteger(config.timeoutMs) ||
      config.timeoutMs > 4_294_967_295 ||
      (config.responseFormat !== undefined && config.responseFormat !== 'json_object') ||
      (config.apiKeyEnv !== undefined && !nonempty(config.apiKeyEnv))) {
    throw new Error('PILOT1_ROUTE_INVALID');
  }
  let url;
  try { url = new URL(config.baseURL); }
  catch { throw new Error('PILOT1_ROUTE_INVALID'); }
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) {
    throw new Error('PILOT1_ROUTE_INVALID');
  }
  const apiKey = config.apiKeyEnv === undefined ? undefined : process.env[config.apiKeyEnv];
  if (config.apiKeyEnv !== undefined && !nonempty(apiKey)) {
    throw new Error('PILOT1_ROUTE_API_KEY_MISSING');
  }
  return {
    baseURL: config.baseURL,
    configuredProvider: config.provider,
    configuredModel: config.model,
    timeoutMs: config.timeoutMs,
    maxOutputTokens: config.maxOutputTokens,
    responseFormat: config.responseFormat,
    apiKey,
  };
}

const providerEvidence = [];
const infer = createOpenAIChatInference({ ...routeOptions(route), onEvidence: evidence => providerEvidence.push(evidence) });
try {
  const result = await runPilot1(request, infer);
  process.stdout.write(JSON.stringify({ ...result, providerEvidence }, null, 2) + '\n');
} catch (error) {
  if (providerEvidence.length > 0) console.error(JSON.stringify({ providerEvidence }));
  throw error;
}
