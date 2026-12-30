# P4-07 integrated reference conformance gate

```powershell
python -B tests/phase4/run_phase4.py --output phase4-evidence
```

Python 3.12+ and Node.js 24 on PATH are recommended. Runs the real P1, P2, P4
schema, transaction, migration and query suites. Each must return exit code 0
and its own `crossLanguageGate=true` with the expected counts. Existing
fixture/checker expectations are not modified. The integrated report records
commands, log/report SHA-256, and hashes of the implementation/fixture/runner
sources checked both before and after execution. Failure exits nonzero.
Do not rely on stale historical reports to pass a run.

Gate coverage is the local synchronous reference feature set and synthetic
GetRankPoint demo-2. It does not imply all 372 source-register items, actual
SOCS examples, real GetRankPoint domain logic, Windows/Browser, MongoDB layout
B/C, durable restore, delta/network consistency or authorization have passed.
See [RUN-009](../../docs/TEST_REPORT.md#run-009) and the
[review](../../docs/P4_QUERY_IMPLEMENTATION_kr.md).
