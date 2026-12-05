import { preparePublicAdmission, readPublicHypotheses, guardCatalogDeadline } from '../dreaming/public-packet.ts';
import { runPublicBaseline } from '../dreaming/pooled-durable-pilot2.ts';
import { createPostgresPoolJournalStore, createPostgresPooledCompletionStore } from '../dreaming/proposal-ledger-postgres.ts';

type Route = Parameters<typeof runPublicBaseline>[1]['routes'][number];
type Options = {
  hyperdrive: { connectionString: string };
  /** Trusted preview runtime adapter, not caller-provided HTTP configuration. */
  getRoute?: () => Promise<Route | null>;
};

/** Cloudflare composition; exact public admission and existing Hyperdrive journal.
 * No new endpoint, deployment, source acknowledgement, or provider authority.
 * The caller must independently verify preview entitlement before supplying a route.
 */
export async function runCloudflarePublicBaseline(bytes: string, digest: string, options: Options) {
  const input = preparePublicAdmission(bytes, digest);
  const db = { connectionString: options.hyperdrive.connectionString };
  const storage = {
    journal: createPostgresPoolJournalStore(db),
    workStore: createPostgresPooledCompletionStore(db, input),
  };
  const report = await readPublicHypotheses(input, storage);
  if (!options.getRoute || report.status !== 'NOT_RUN')
    return { decision: 'READBACK', attemptedPasses: 0, report };
  const route = await options.getRoute();
  if (!route) return { decision: 'INSUFFICIENT_ELIGIBILITY', attemptedPasses: 0, report };
  const run = await runPublicBaseline(input, {
    routes: [{ ...route, infer: guardCatalogDeadline(route.infer, route.catalogValidUntilMs) }],
    taskClass: 'analysis', maxAttempts: 4, maxInvocations: 1,
    rotation: 0, cooldowns: [], clock: Date.now,
  }, storage.journal, storage.workStore);
  return { decision: run.decision, attemptedPasses: run.attemptedPasses,
    report: await readPublicHypotheses(input, storage) };
}
