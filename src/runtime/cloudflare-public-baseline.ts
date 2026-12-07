import { preparePublicAdmission, runPublicBaselineForDiscussion, type PublicBaselineRoute } from '../dreaming/public-packet.ts';
import { createPostgresPoolJournalStore, createPostgresPooledCompletionStore } from '../dreaming/proposal-ledger-postgres.ts';

type Options = {
  hyperdrive: { connectionString: string };
  /** Trusted preview runtime adapter, not caller-provided HTTP configuration. */
  getRoute?: () => Promise<PublicBaselineRoute | null>;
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
  return runPublicBaselineForDiscussion(input, storage, options.getRoute);
}
