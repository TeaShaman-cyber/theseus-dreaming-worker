# Tasks: matched packet QA

## 1. Research witness

- [x] 1.1 Freeze questions, evidence, rubric and paired requests after tests.
      research/runs/20261204-native-packet-matched-qa/, research/evidence-workspace/test_native_packet_matched_qa.py.
      (Req: Evidence remains separate from interpretation)
- [x] 1.2 Execute and verify two matched requests and account for omissions (completed on separately admitted NIM; Particle remains incomplete).
      research/runs/20261204-native-packet-matched-qa/.
      (Req: Deterministic sufficiency precedes additional model work)

- [x] 1.3 Preserve typed transport diagnostic and historical receipt.
      research/evidence-workspace/refresh_hosted_transport/http_diagnostic.py, research/evidence-workspace/test_http_diagnostic.py, research/runs/20261204-native-packet-matched-qa/.
      (Req: Evidence remains separate from interpretation)

- [x] 1.4 Qualify live phase measurements on controlled local responses.
      research/evidence-workspace/refresh_hosted_transport/curl_capture.py, research/evidence-workspace/refresh_hosted_transport/http_diagnostic.py, research/evidence-workspace/test_curl_phase_timing.py.
      (Req: Evidence remains separate from interpretation)

- [x] 1.5 Verify loopback TLS/HTTP2 phase measurements and preserve witness.
      research/runs/20261204-native-packet-matched-qa/tls-control/.
      (Req: Evidence remains separate from interpretation)
- [x] 1.6 Qualify separately admitted fixed pair runner and capture both arms or explicit stop.
      research/runs/20261204-native-packet-matched-qa/.
      (Req: Deterministic sufficiency precedes additional model work)

- [x] 1.7 Freeze and qualify independent NIM matched context diagnostic, execute bounded pair and archive results.
      research/runs/20261204-native-packet-matched-qa/nim_pair.py, research/evidence-workspace/test_native_packet_nim.py.
      (Req: Deterministic sufficiency precedes additional model work)
