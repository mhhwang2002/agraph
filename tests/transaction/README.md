# P4-04 — Transaction and active schema gate

Run from the repository root with Python 3.12+ and Node.js 24:

```powershell
python -B tests/transaction/run_transaction.py --output transaction-evidence
python -B tests/conformance/run_conformance.py --output p1-regression
python -B tests/interchange/run_interchange.py --output p2-regression
python -B tests/schema/run_schema.py --output schema-regression
```

The 33 input-only scenarios have 223 steps per runtime; independent expected codes, results,
revisions, live/allocated counts, IDs, handle state and diagnostics are checked after execution.
Every result includes the full committed records, ledger and schema reference. The runner
checks no committed change after failure/rollback/staged/read operations, ledger monotonicity,
retired ID non-reuse, revision/no-op semantics, staged result wrappers and exact final demo
records. Complete traces must also agree across languages. Native guards cover aliases,
nested defaults, callback reentry, capability separation, explicit refusal by the P2 codec,
and non-executing JS option/registry rejection. Expectations are never sent to targets.

The common cases cover commit isolation and OCC (including stale no-op), candidate allocation
and reuse, generator failure, abort/closed handles, core profile and scope, cascade (including
Edge-to-Edge), schema activation/unchanged/conflict/invalid existing data, default-induced
duplicate, immutable type, commit-only repair, schema-vs-cardinality precedence, pair
constraints, and actual GetRankPoint demo-2 Singles/Doubles full candidate creation/deletion.

Synthetic fixtures only. This is not a gate for distributed/database atomicity, migration,
ChangeType, typed interchange, partial queries, user authorization, browser/Windows runtime,
ranking algorithms or score business rules. See [implementation note](../../docs/P4_TRANSACTION_IMPLEMENTATION_kr.md)
and [RUN-007](../../docs/TEST_REPORT.md#run-007).
