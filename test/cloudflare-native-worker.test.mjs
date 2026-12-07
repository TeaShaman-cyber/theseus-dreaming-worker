import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import worker from '../src/runtime/cloudflare-worker.ts';

const path = '/__theseus/pilot1/synthetic';
const url = 'https://worker.example.invalid';
const context = { waitUntil() {} };
const content = JSON.stringify({ schema: 'theseus.dreaming-worker.proposals.v1', proposals: [{ type: 'FACT', claim: 'Synthetic worker timed out.', source_refs: [{ source_ref: 'fixture:message:1', evidence_hash: 'sha256:fixture-message-1' }] }] });

async function withProvider(fn, extra = {}) {
  const calls = [];
  const server = createServer(async (req, res) => {
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    calls.push({ path: req.url, body: JSON.parse(Buffer.concat(chunks).toString()) });
    res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify({ id: 'fixture-run', provider: 'fixture-provider', model: 'fixture-model', choices: [{ finish_reason: 'stop', message: { content, ...extra } }] }));
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const bindings = { HYPERDRIVE: { connectionString: 'postgresql://unused.invalid/never' }, MODEL_BASE_URL: `http://127.0.0.1:${server.address().port}/v1`, MODEL_API_KEY: 'synthetic-only' };
  try { await fn(bindings, calls); } finally { await new Promise(resolve => { server.close(resolve); server.closeAllConnections(); }); }
}

test('native Worker denies retired raw API and other routes before reading configuration', async () => {
  for (const [method, suffix] of [['GET','/api/agents'],['POST','/api/agents/a/generate'],['GET',path],['POST','/unknown']]) {
    const response = await worker.fetch(new Request(url + suffix, { method }), {}, context);
    assert.equal(response.status, 404);
  }
});

test('native Worker invokes exactly one fixed synthetic request and returns truthful transport receipt', async () => {
  await withProvider(async (bindings, calls) => {
    const response = await worker.fetch(new Request(url + path, { method: 'POST', body: 'private-caller-marker' }), bindings, context);
    assert.equal(response.status, 200);
    const result = await response.json();
    assert.equal(calls.length, 1);
    assert.equal(calls[0].path, '/v1/chat/completions');
    assert.equal(calls[0].body.max_tokens, 1200);
    assert.equal(calls[0].body.temperature, 0.2);
    assert.equal(calls[0].body.model, 'minimaxai/minimax-m3.1-flash');
    assert.ok(!JSON.stringify(calls).includes('private-caller-marker'));
    assert.ok(calls[0].body.messages[0].content.includes('Never write canonical memory'));
    assert.ok(!Object.hasOwn(calls[0].body, 'tools'));
    assert.equal(result.outcome, 'PROPOSED');
    assert.equal(result.receipt.externalModelCalls, 1);
    assert.equal(result.receipt.runtimeWitness, 'CALLER_OBSERVED');
    assert.equal(result.receipt.workspaceActionsObserved, null);
    assert.equal(result.receipt.canonicalWrites, 0);
    assert.equal(result.providerEvidence.length, 1);
    assert.equal(result.providerEvidence[0].requestFingerprint, result.receipt.requestFingerprint);
  });
});

test('native Worker fails closed on unexpected tool call rather than accepting model content', async () => {
  await withProvider(async (bindings, calls) => {
    const response = await worker.fetch(new Request(url + path, { method: 'POST' }), bindings, context);
    assert.equal(response.status, 502);
    const result = await response.json();
    assert.equal(result.code, 'MALFORMED_RESPONSE');
    assert.equal(result.providerEvidence[0].outcome, 'FAILURE');
    assert.equal(calls.length, 1);
  }, { tool_calls: [{ id: 'unexpected', type: 'function', function: { name: 'anything', arguments: '{}' } }] });
});

test('native Worker fails closed on missing runtime configuration without provider access', async () => {
  await withProvider(async (bindings, calls) => {
    const response = await worker.fetch(new Request(url + path, { method: 'POST' }), { ...bindings, MODEL_API_KEY: undefined }, context);
    assert.equal(response.status, 503);
    assert.deepEqual(await response.json(), { code: 'PILOT1_CANARY_UNAVAILABLE', providerEvidence: [] });
    assert.equal(calls.length, 0);
  });
});

test('native Worker distinguishes transport success from rejected proposal artifact', async () => {
  await withProvider(async (bindings, calls) => {
    const response = await worker.fetch(new Request(url + path, { method: 'POST' }), bindings, context);
    assert.equal(response.status, 502);
    const result = await response.json();
    assert.equal(result.code, 'PILOT1_CANARY_REJECTED');
    assert.equal(result.providerEvidence[0].outcome, 'SUCCESS');
    assert.equal(calls.length, 1);
  }, { content: '{"not":"a proposal"}' });
});
