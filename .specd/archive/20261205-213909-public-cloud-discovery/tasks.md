# Tasks: public-cloud-discovery

## 1. Public source discovery

- [x] 1.1 Implement bounded deterministic candidate selection with exact provenance.
      src/dreaming/public-source-discovery.ts, src/dreaming/public-packet.ts, test/public-source-discovery.test.mjs.
      (Req: Evidence remains separate from interpretation)
- [x] 1.2 Reuse the fixed research task across runtimes and document admission boundary.
      config/public-research-task.json, tools/agent/prepare_history_public_packet.py, docs/history-public-selection.md.
      (Req: Runtime, persistence, and authority remain separable)
