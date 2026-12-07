import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { readFileSync } from 'node:fs';

const exec = promisify(execFile);
const fixture = JSON.parse(readFileSync('fixtures/pilot1-timeout.json', 'utf8'));

async function withCli(fn) {
  const dir = await mkdtemp(join(tmpdir(), 'dw-pilot1-native-'));
  const calls = [];
  const server = createServer(async (req, res) => {
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    calls.push({ path: req.url, method: req.method, authorization: req.headers.authorization, body: JSON.parse(Buffer.concat(chunks).toString()) });
    const content = JSON.stringify({ schema: 'theseus.dreaming-worker.proposals.v1', proposals: [{
      type: 'FACT', claim: 'Synthetic fixture timed out.', source_refs: [{ source_ref: 'fixture:message:1', evidence_hash: 'sha256:fixture-message-1' }],
    }] });
    res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify({ id: 'fixture-call', model: 'fixture-model', provider: 'fixture-provider', choices: [{ finish_reason: 'stop', message: { role: 'assistant', content } }] }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const baseURL = `http://127.0.0.1:${server.address().port}/v1`;
  const route = { provider: 'fixture-provider', model: 'fixture-model', baseURL, maxOutputTokens: 200, timeoutMs: 2000, apiKeyEnv: 'FIXTURE_KEY', responseFormat: 'json_object' };
  async function invoke(request = fixture, config = route, env = { FIXTURE_KEY: 'synthetic-only-key' }) {
    const requestPath = join(dir, 'request.json');
    const routePath = join(dir, 'route.json');
    await writeFile(requestPath, JSON.stringify(request));
    await writeFile(routePath, JSON.stringify(config));
    const result = await exec(process.execPath, ['tools/agent/run-pilot1.mjs', requestPath, routePath], {
      env: { PATH: process.env.PATH, MASTRA_API_URL: baseURL, ...env }, timeout: 5000,
    });
    assert.ok(!result.stdout.includes('synthetic-only-key'));
    return JSON.parse(result.stdout);
  }
  try { await fn({ invoke, calls, route }); }
  finally {
    await new Promise(resolve => { server.close(resolve); server.closeAllConnections(); });
    await rm(dir, { recursive: true, force: true });
  }
}

test('native Pilot 1 CLI performs one bounded direct request and reports caller-observed receipt', async () => {
  await withCli(async ({ invoke, calls }) => {
    const result = await invoke();
    assert.equal(calls.length, 1);
    assert.equal(calls[0].path, '/v1/chat/completions');
    assert.equal(calls[0].method, 'POST');
    assert.equal(calls[0].authorization, 'Bearer synthetic-only-key');
    assert.equal(calls[0].body.max_tokens, 200);
    assert.equal(calls[0].body.model, 'fixture-model');
    assert.deepEqual(calls[0].body.response_format, { type: 'json_object' });
    assert.equal(result.outcome, 'PROPOSED');
    assert.equal(result.receipt.externalModelCalls, 1);
    assert.equal(result.receipt.runtimeWitness, 'CALLER_OBSERVED');
    assert.equal(result.receipt.toolsUsed, 0);
    assert.equal(result.receipt.memoryUsed, false);
    assert.equal(result.receipt.canonicalWrites, 0);
    assert.equal(result.providerEvidence.length, 1);
    assert.equal(result.providerEvidence[0].requestFingerprint, result.receipt.requestFingerprint);
    assert.equal(result.providerEvidence[0].evidenceFingerprint, result.receipt.evidenceFingerprint);
    assert.equal(result.providerEvidence[0].outcome, 'SUCCESS');
  });
});

test('native Pilot 1 CLI admits no data without contacting provider and rejects private scope', async () => {
  await withCli(async ({ invoke, calls }) => {
    const result = await invoke({ ...fixture, packet: { ...fixture.packet, acceptedNewEvidence: false, evidence: [] } });
    assert.equal(result.outcome, 'NO_DATA');
    assert.equal(result.receipt.externalModelCalls, 0);
    assert.deepEqual(result.providerEvidence, []);
    await assert.rejects(invoke({ ...fixture, scope: 'PRIVATE' }), /PILOT1_SCOPE_REJECTED/);
    assert.equal(calls.length, 0);
  });
});

test('native Pilot 1 CLI requires explicit bounded route and does not accept inline credentials', async () => {
  await withCli(async ({ invoke, calls, route }) => {
    for (const invalid of [{ ...route, maxOutputTokens: 0 }, { ...route, timeoutMs: 0 }, { ...route, baseURL: 'file:///tmp/not-http' }, { ...route, apiKey: 'not-allowed' }]) {
      await assert.rejects(invoke(fixture, invalid), /PILOT1_ROUTE_INVALID/);
    }
    await assert.rejects(invoke(fixture, route, {}), /PILOT1_ROUTE_API_KEY_MISSING/);
    assert.equal(calls.length, 0);
  });
});
