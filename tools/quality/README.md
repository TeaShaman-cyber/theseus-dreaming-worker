# Deterministic code quality report (#128)

This advisory tool measures existing TypeScript code using c8 and
crap-typescript-core. It does not change the runtime or acceptance gates.

Install the isolated, locked tools:
    npm ci --prefix tools/quality --ignore-scripts --no-audit --no-fund
    node tools/quality/calibrate.mjs

On a clean checkout:
    tools/quality/run unit

For the combined report, use a fresh disposable loopback PostgreSQL fixture
as required by tools/ci/heavy-postgres, and run tools/quality/run combined.
Do not use a persistent database. The existing heavy-postgres version check
and runtime fixture apply. The unit and combined reports are not interchangeable.

The runner creates a new reports/quality directory for each measurement.
Native test concurrency is bounded at two for coverage: a real 40 ms
HTTP timeout test failed under the initial instrumented concurrent run.
No test or timeout assertion is disabled. Failed runs do not produce CRAP reports.
The report builder accepts an existing coverage JSON, and is intended for
the runner, not arbitrary historical coverage files. Do not assign a source
commit to coverage collected on a different checkout. The report includes
both coverage metrics, attribution status and unknown reasons. Structurally inapplicable methods retain structural_na status and are unscored (included in the historical unknown/unscored count); the analyzer’s conventional 100% is not a measured coverage observation. CRAP >30 is a
navigation aid, not an acceptance threshold. Statement coverage does not
prove branch coverage; V8 branch counts can change between suites.

The existing mutation matrix measures a different property. For main
62b5fe07, 12 exact-source mutation receipts were successful (1405 killed,
3 timed out, 991 compile errors, 0 survived, 0 uncovered). Only
runPooledSourceBatch among the five highest-CRAP methods is directly in that
matrix (source-batch-pooled); the other four require scope review.
A shard result is not a per-function mutation result. See #128.

GitHub Actions: Advisory code quality report runs on relevant pull requests,
main pushes and manual dispatch. It uses the existing runner PostgreSQL
fixture and uploads the combined JSON coverage and per-function report for
14 days, keyed by the measured commit. High CRAP scores do not fail the job.
Existing required test and mutation gates are unchanged.

## SonarQube Cloud integration (#139)

Reuse the combined coverage measurement above; c8 writes LCOV in the same
run. The export verifies exact source commit, combined receipt, JSON digest
and all tracked runtime TypeScript paths. It normalizes LCOV paths and
exports measured CRAP >30 findings through Sonar's generic external-issue
format (INFO maintainability). Unknown scores stay unknown in crap.json.
No custom server metric or Sonar plugin is needed. Cognitive complexity is
Sonar's native S3776 rule, not the CRAP cyclomatic metric.

Scope is declared in sonar-project.properties: runtime, engineering tools,
CI, SQL and tests. Coverage is measured for src only, with no runtime
coverage exclusions; engineering tools are analyzed statically but their
coverage is not measured by this c8 suite. Research scripts and their verifiers are included in static analysis, with
research tests classified as tests. Non-code research receipts, fixture data
and documents are excluded from scanning; research code is outside the
measured c8 coverage denominator. Do not compare project-wide issue totals
across profile/scope changes as though the source alone changed.

The scanner job consumes the same SHA-keyed artifact, rechecks its derived
reports, and uses project-scoped short-lived GitHub OIDC authentication.
It does not run a second coverage suite. External forks do not receive an
OIDC analysis job. This report is advisory and does not replace required
repository QA or mutation tests. No quality gate is added to branch protection.

Desired project-specific settings (organization teashaman-cyber):
- Project TeaShaman-cyber_theseus-dreaming-worker, existing GitHub binding.
- Automatic analysis off (CI analysis replaces it).
- GitHub repository variable SONAR_CI_ENABLED=true.
- Built-in Sonar way extended profile for TypeScript, JavaScript and Python;
  S3776 threshold 15. Other profiles and the built-in Sonar way quality gate
  remain unchanged. No organization default/profile/gate edits.
- Rollback: set SONAR_CI_ENABLED=false, restore previous project profile
  associations (Core), re-enable automatic analysis. Keep prior receipts.
- See #139 for measured scan and settings readback. A successful scanner
  submission is not evidence of a completed server-side analysis.

External issues do not become native profile rules or custom numeric
metrics. CRAP >30 is a triage signal, not an acceptance threshold; use
crap.json for complete per-method measurements and uncertainty.
