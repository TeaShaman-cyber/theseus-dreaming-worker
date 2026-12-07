# Tasks: retire-mastra-pilot1-cli

## 1. Native Pilot 1 executable

- [x] 1.1 Replace the dead Mastra CLI path and exercise its actual HTTP boundary.
      tools/agent/run-pilot1.mjs, test/pilot1-native-cli.test.mjs — explicit bounded provider adapter, receipt and fail-closed admission.
      Approach: red/green subprocess tests with a loopback fixture; verify full existing Pilot 1 and transport suites.
      (Req: External inference is scope-gated; No accepted evidence means no model call; A valid Pilot 1 run is bounded to one model inference; Runtime receipt authority remains outside model prose)
