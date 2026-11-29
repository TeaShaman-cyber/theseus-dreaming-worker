# Recovery archive — issue #133
This is a non-promoted evidence branch, not a product change. Sources are
synthetic inputs and public-project QA; no account credentials, production
database, private history, dependency trees or deployment configs are retained.
The exact model transport logs and independently exported disposable SQL rows
preserve failed and successful attempts. R2 analysis and the critique
continuation are distinct processes; see #124. Amounts from BotHub's separately
verified report are recorded in issue #124, not inferred from tariffs.

Recovery: fetch this branch and the source refs in manifest.json. Verify file
SHA-256 and lengths against the manifest; unpack crap-evidence.tar.gz and verify
members against archiveMembers. The local source-refresh experiment is a
binary Git patch against sourceRefreshPatchBase (NOT accepted code).
Use a separate checkout of that SHA and git apply --check before applying it.
The serializer evidence is a rejected synthetic candidate, not an acceptance.
For Birch replay, checkout birchContinuation and run the existing
verify-bothub-r2.mjs against the r2 directory; use the retained continuation
record with complete-custody.mjs to verify critique composition without inference.
Never rerun historical paid calls just to reconstruct evidence.
