# P4-05 — ChangeType, Schema Migration and Typed Interchange

From repository root (Python 3.12+ and Node 24 recommended):

```powershell
python -B tests/migration/run_migration.py --output migration-evidence
python -B tests/transaction/run_transaction.py --output transaction-regression
python -B tests/schema/run_schema.py --output schema-regression
python -B tests/interchange/run_interchange.py --output interchange-regression
python -B tests/conformance/run_conformance.py --output core-regression
```

Independent expected errors, revisions, snapshots, handles and selected result values are defined in fixtures.json and wire_fixtures.json. Target processes receive input-only scenarios. The runner compares complete normalized authority traces, verifies unchanged authority after rejection/staging/rollback, revision/no-op and ledger invariants and retained structural fields. Wire fixtures check exact shape, registry/ref and embedded conflict, unsupported formats/projections, domain validation and checkpoint state after normalization. Actual native demo-2 typed Full Graph and Checkpoint exports are tested against the original demo records; read-only alias isolation and one retired ID are verified. Six accepted payloads (reference and embedded plus native exports) execute each bidirectional route. Native guards additionally verify detached type mapping, exact options and JS accessor/proxy rejection and that legacy codec cannot launder typed authority/snapshot.

No claims about DB restore, distributed migration, auth, partial or score/ranking semantics. See [implementation](../../docs/P4_MIGRATION_IMPLEMENTATION_kr.md) and [RUN-008](../../docs/TEST_REPORT.md#run-008).
