# Local TLS/HTTP2 control

Run `python3 -B research/runs/20261204-native-packet-matched-qa/tls-control/probe.py`
from the repository root with Node.js, OpenSSL and HTTP/2-capable curl.
The server binds only loopback, uses a disposable certificate trusted by
curl for the child process, and returns synthetic success and 429 JSON.
No external provider is contacted. `result.json` is an observed receipt,
not an expected byte-for-byte timing snapshot. Native phase times are
cumulative; poll times are upper bounds. The diagnostic origin in the
429 fixture is synthetic, not a new provider claim.

Review hardening: the current fixture reads fixed key.pem/cert.pem names
inside its own temporary working directory; phase telemetry is opt-in.
The original observed result.json is unchanged. Its original fixture and
manifest are preserved at Git revision 7122d1cbe10cda88a8dd7258dd10e68d46019018.
The current SHA256SUMS covers the hardened reproducible fixture and the
unchanged historical result. No new hosted request was made.
