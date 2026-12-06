-- Separate public discovery custody migration; apply only to an authorized ledger.
-- Does not grant inference, advance checkpoints, or change the proposal journal.
BEGIN;
CREATE TABLE IF NOT EXISTS dw_ledger.public_candidates (
  digest text PRIMARY KEY CHECK (digest ~ '^sha256:[0-9a-f]{64}$' AND length(digest) = 71),
  candidate text NOT NULL CHECK (octet_length(candidate) BETWEEN 1 AND 400000),
  CONSTRAINT public_candidates_digest_matches CHECK (
    digest = 'sha256:' || encode(sha256(convert_to(candidate, 'UTF8')), 'hex')
  )
);
REVOKE ALL ON TABLE dw_ledger.public_candidates FROM PUBLIC;
GRANT SELECT, INSERT ON TABLE dw_ledger.public_candidates TO dw_runtime_issue23;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON TABLE dw_ledger.public_candidates FROM dw_runtime_issue23;
COMMIT;
