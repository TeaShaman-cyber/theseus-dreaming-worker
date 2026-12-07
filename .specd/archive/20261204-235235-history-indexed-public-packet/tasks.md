# Tasks: indexed public research packet

## 1. Operator tools

- [x] 1.1 Add bounded index-driven selector and deterministic tests.
      tools/agent/select_history_public_refs.py, test_py/test_history_public_refs.py.
      (Req: Evidence remains separate from interpretation)
- [x] 1.2 Implement public-only packet preparation and verification.
      tools/agent/prepare_history_public_packet.py, test_py/test_history_public_packet.py.
      (Req: Every derived proposal is typed and provenance-bearing)
- [x] 1.3 Document real exploratory run and no-inference replay.
      docs/history-public-selection.md.
      (Req: No accepted evidence means no model work)
