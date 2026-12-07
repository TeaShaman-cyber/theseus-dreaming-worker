import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync, existsSync } from 'node:fs';
import fixture from './fixtures/source-reader.json' with { type: 'json' };
import { decodeSourceHandoff } from '../src/dreaming/source-handoff.ts';
import { prepareSourceBatchExecution, prepareSourceBatchReceipt } from '../src/dreaming/source-batch-receipt.ts';
import { runDurablePilot2, validateWorkCompletion } from '../src/dreaming/durable-pilot2.ts';
import { sha256Fingerprint } from '../src/dreaming/proposal-schema.ts';

// Same fixed fixture, work identity and proposal text as the retired Studio test.
// This is test-only composition, not a new workflow framework or service.
test('native source preview preserves the retired Studio receipt exactly without external calls', async () => {
  const input = structuredClone({
    candidate: fixture.candidate, expected: fixture.expected,
    entries: fixture.entries.map(e => ({ sessionId: e.session_id, index: e.index, pages: e.pages })),
    bounds: { maxPages: 20, maxChars: 1000, maxMessages: 50 }, maxSessions: 2,
    task: 'Synthetic Studio source-batch preview.', analysisVersion: 'studio-preview-v1',
    previousCheckpoint: sha256Fingerprint('synthetic-studio-root'),
  });
  const handoff = decodeSourceHandoff(input.candidate, input.expected);
  assert.equal(handoff.scope, 'synthetic:chatgpt');
  assert.equal(handoff.selected.length, 2);
  const { plan, prepared } = prepareSourceBatchExecution(input);
  assert.equal(plan.work.length, 2);
  const reserved = new Map(), completed = new Map();
  const store = {
    async reserve(key, owner) { if (reserved.has(key)) return false; reserved.set(key, owner); return true; },
    async complete(owner, completion) {
      const key = completion.checkpoint.workFingerprint;
      assert.equal(reserved.get(key), owner);
      assert.ok(!completed.has(key));
      completed.set(key, structuredClone(completion));
    },
    async readCompletion(key) { return structuredClone(completed.get(key) ?? null); },
  };
  let syntheticCalls = 0;
  const routes = ['preview-a', 'preview-b'].map(id => ({
    id, provider: 'synthetic', model: id, modelFamily: id,
    infer: async request => {
      syntheticCalls++;
      return { provider: 'synthetic', model: id, finishReason: 'stop', text: JSON.stringify({
        schema: 'theseus.dreaming-worker.proposals.v1', proposals: [{
          type: 'FACT', claim: 'Synthetic Studio preview observation.',
          source_refs: request.packet.evidence.map(e => ({ source_ref: e.sourceRef, evidence_hash: e.evidenceHash })),
        }],
      }) };
    },
  }));
  for (const work of prepared) assert.equal((await runDurablePilot2(work.input, routes, store)).decision, 'COMMITTED');
  assert.deepEqual([...completed.values()].map(validateWorkCompletion).map(c => c.checkpoint.workFingerprint), plan.work.map(w => w.workFingerprint));
  const result = await prepareSourceBatchReceipt(input, store);
  assert.equal(result.status, 'RECEIPT_CANDIDATE');
  assert.equal(result.receipt.receiptFingerprint, 'sha256:10467d39696627a6102b8091be6853c989f82f7136034438f75a30c87531cbab');
  assert.equal(result.receipt.work.length, 2);
  assert.equal(syntheticCalls, 4);
  assert.equal(result.receipt.checkpointAdvanced, false);
});

test('retired Studio entrypoints and direct development dependencies cannot be launched by repository scripts', () => {
  const pkg = JSON.parse(readFileSync('package.json', 'utf8'));
  for (const path of ['src/mastra/index.ts', 'src/mastra/workflows/source-batch-preview.ts', 'tools/agent/sync-pilot1.mjs', 'tools/ci/studio-smoke.mjs', 'tools/patch_mcp_gate_path.py', 'src/runtime/cloudflare-worker.ts', 'cloudflare.config.ts']) assert.equal(existsSync(path), false, path);
  for (const script of ['dev', 'start', 'agent:check', 'agent:apply']) assert.equal(Object.hasOwn(pkg.scripts, script), false, script);
  for (const dep of Object.keys({...pkg.dependencies, ...pkg.devDependencies})) assert.doesNotMatch(dep, /^(?:@mastra\/|mastra$|@ai-sdk\/openai-compatible$)/);
  assert.ok(!Object.keys(pkg.scripts).some(name => name.startsWith('cloudflare:')));
  assert.equal(pkg.scripts.build, pkg.scripts['build:vercel-preview']);
  assert.doesNotMatch(readFileSync('tools/ci/build-check', 'utf8'), /mastra build|studio-smoke/);
});
