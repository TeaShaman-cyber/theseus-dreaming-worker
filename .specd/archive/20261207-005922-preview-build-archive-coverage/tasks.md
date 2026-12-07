# Tasks: preview-build-archive-coverage

## 1. Local executable coverage

- [x] 1.1 Protect the three exact deployment paths and verify the isolated HTTP bundle.
      tools/specd/check-diff.py, test_py/test_specd_diff_gate.py — require native coverage for the entrypoint, bundler and configuration without changing runtime behavior.
      Approach: use a failing path regression, verify its repair, run existing standalone bundle test under pinned Node 22.
      (Req: Preview-only access boundary)
