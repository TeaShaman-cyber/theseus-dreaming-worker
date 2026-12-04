# Matched context diagnostic — operator recovery

Historical attempts are immutable. Never delete or reuse a reserved
private attempt root to recover from an interruption. If a reservation
exists but its terminal result is absent, unreadable, or fails replay,
classify the attempted arm as ATTEMPT_OUTCOME_UNKNOWN: the provider may
have accepted it. Do not infer zero calls or a successful response.
Preserve raw custody and the reservation; do not dispatch the other arm
or retry. A fresh study needs separate scope and admission.

Phase telemetry is optional and requested explicitly only for this study.
Missing measurements remain unknown, not transport failures or zeroes.
The earlier Solar and blind-review callers retain their existing capture
behavior.

The historical matched.py CLI is read-only (plan, verify, diagnose).
Live capture is only exposed through the separately admitted pair runners.
