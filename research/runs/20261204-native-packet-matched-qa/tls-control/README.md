# Local TLS/HTTP2 control

Run `python3 -B research/runs/20261204-native-packet-matched-qa/tls-control/probe.py`
from the repository root with Node.js, OpenSSL and HTTP/2-capable curl.
The server binds only loopback, uses a disposable certificate trusted by
curl for the child process, and returns synthetic success and 429 JSON.
No external provider is contacted. `result.json` is an observed receipt,
not an expected byte-for-byte timing snapshot. Native phase times are
cumulative; poll times are upper bounds. The diagnostic origin in the
429 fixture is synthetic, not a new provider claim.
