# P4-01~03 — Schema Compiler and full reference validation

**Scope:** local, single synchronous authority; validation against a selected schema
without activating or mutating the graph. This runner is not a transaction or
typed interchange conformance gate.

```powershell
python -B tests/schema/run_schema.py --output schema-evidence
```

Python 3.12+ and Node.js 24 recommended. No package installation required.
The runner passes the case inputs, never the expected results, to the Python
and JavaScript target processes. It checks each result against the shared
independent expectations and compares the complete normalized results of both
targets (diagnostic order is ignored; path components retain their original
types). It exits nonzero on a mismatch and records source and evidence hashes.

## Fixture origin and contract coverage

- `GETRANKPOINT_DEMO2_SCHEMA.json` and `GETRANKPOINT_DEMO2_GRAPH.json`
  reproduce the two JSON blocks in [SCHEMA_SPECIFICATION.md §§15.2–15.3](../../docs/SCHEMA_SPECIFICATION.md#ss-15).
  The full example has 14 types, 8 cardinality rules, 4 pair rules and 38
  entities (14 vertices, 24 edges). It is synthetic, not a migration of live data.
- `fixtures.json`: 127 distinct inputs, including 53 compile, 63 validate
  (including explicit Core rejections), 10 default materialization and one
  multi-step registry case. Actual AGraph mutations construct independent
  full candidates for validation; pre/post checkpoint equality checks confirm
  that validation itself does not mutate records, revision or ledger.
- The demo snapshot case explicitly projects `domainSchema: null` in a test-only
  P2 Full Graph copy and validates using the separately compiled matching
  schema. The original fixture's reference is kept unchanged. Typed
  interchange remains unsupported, and no activation or authority restore is
  implied by this projection.
- Direct native guards test exact numeric semantics, UTF-8 byte compilation,
  untyped Core behavior, rejection of typed P2 wire, and duplicate detection
  when prepared creation attributes have identical defaults. The default cases
  test fresh copies of nested lists/maps and, in JS, mutable Date values.

| SS fixture group | Current execution |
|---|---|
| SS-T01–T16 | Compile/value/type/attribute/default reference checks and untyped guard; no automatic creation/update activation |
| SS-T17–T23 | Core duplicate guard, endpoint selector pair/Edge-to-Edge, cardinality/pair reference checks; cross-graph input covered by P1 |
| SS-T24–T25 | Validate completed or incomplete independent candidate, including Cascade; **not** atomic authority rejection or ledger rollback |
| SS-T26–T27 | Compile transition policy only; ChangeType operation deferred |
| SS-T28 | Registry normalized immutable publication and exact resolution |
| SS-T29–T39 | Activation/migration, partial, typed interchange, generator, DB, incremental validation deferred |
| SS-T40 | Names preserved in native graph and untyped snapshot; typed wire round-trip deferred |
| SS-T41–T47 | Singles/Doubles/cardinality/pair, team reuse and score schema checks |
| SS-T48–T50 | Confirm score completeness/legality and overlap are not declared structural rules; application action tests deferred |
| SS-T51–T53 | Final candidate construction/deletion checked; atomic commit and rollback deferred |
| SS-T54 | Demo-2 compiles; generic registry immutability tested; no active schema |

The original P1 fixtures and P2 fixtures are unchanged. Run the regression suites:

```powershell
python -B tests/conformance/run_conformance.py
python -B tests/interchange/run_interchange.py
```
