# Tasks: verified-session-work-design-path-correction

## 1. Preserve and decompose

- [x] 1.1 Establish exact behavior and rejection precedence witnesses.
      test/verified-session-work.test.mjs — verify unchanged evidence and mixed-invalid error order.
      (Req: Verified selected session evidence)
- [x] 1.2 Extract cohesive validation responsibilities without changing semantics.
      src/dreaming/verified-session-work.ts — preserve ordered reconstruction, limits, cursor validation and identity.
      (Req: Verified selected session evidence)
- [x] 1.3 Validate native artifacts and local witnesses; hosted QA and review remain separate acceptance checks.
      test/verified-session-work.test.mjs — focused suite and deterministic old/new parity.
      (Req: Verified selected session evidence)
