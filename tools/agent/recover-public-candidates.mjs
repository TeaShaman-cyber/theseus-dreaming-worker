#!/usr/bin/env node
/** Read-only operator reconciliation for staged PUBLICATION_SAFE candidates. */
import { parseArgs } from 'node:util';
import { createPostgresPublicCandidateStore } from '../../src/dreaming/public-candidate-postgres.ts';

async function main() {
  const { values } = parseArgs({ options: {
    digest: { type: 'string' },
    help: { type: 'boolean' },
  } });
  if (values.help) {
    process.stdout.write('Usage: LEDGER_DATABASE_URL=... node --experimental-strip-types tools/agent/recover-public-candidates.mjs [--digest sha256:<64 hex>]\n');
    return;
  }
  if (process.argv.length > 4 || !process.env.LEDGER_DATABASE_URL)
    throw new Error('PUBLIC_CANDIDATE_RECOVERY_USAGE');
  const store = createPostgresPublicCandidateStore({ connectionString: process.env.LEDGER_DATABASE_URL });
  if (values.digest !== undefined) {
    const candidate = await store.read(values.digest);
    process.stdout.write(JSON.stringify({
      schema: 'theseus.public-candidate-recovery.v1',
      status: candidate === null ? 'NOT_FOUND' : 'RECOVERED',
      digest: values.digest,
      candidate,
    }, null, 2) + '\n');
    return;
  }
  const candidates = await store.listCandidates();
  process.stdout.write(JSON.stringify({
    schema: 'theseus.public-candidate-recovery-index.v1',
    count: candidates.length,
    candidates: candidates.map(({ digest, candidate }) => {
      const packet = JSON.parse(candidate);
      return {
        digest,
        task: packet.task,
        packetId: packet.packet.packetId,
        evidenceCount: packet.packet.evidence.length,
        acceptedNewEvidence: packet.packet.acceptedNewEvidence,
      };
    }),
  }, null, 2) + '\n');
}

main().catch(error => {
  const code = error instanceof Error && /^[A-Z_]+$/.test(error.message)
    ? error.message : 'PUBLIC_CANDIDATE_RECOVERY_UNKNOWN';
  process.stderr.write('PUBLIC_CANDIDATE_RECOVERY_FAILED: ' + code + '\n');
  process.exitCode = 2;
});
