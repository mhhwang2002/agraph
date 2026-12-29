# AGraph shared conformance kit

Version 1.0-draft.1 | API Contract 0.1.0 | Phase 1

The fixtures specify expected behavior, not an implementation. Real Python and JavaScript adapters now execute the P1 Core. RUN-003 verifies 56 scenarios and 441 steps per target; the original fixture and checker are unchanged. The historical VALIDATION_REPORT.json and CONFORMANCE_TRACEABILITY.json are not runtime results; see the current full checker report and docs/TEST_REPORT.md.

## Files

- `AGRAPH_CORE_TEST_FIXTURES.json`: 56 independently initialized scenarios, 441 steps; complete expected result and committed state after each step.
- `fixture.schema.json`: JSON Schema for the *fixture envelope*, not the AGraph wire format. Operation-specific semantics and negative input values are intentionally not constrained by this envelope.
- `CONFORMANCE_TRACEABILITY.json`: source register (212 C, 32 AC-T, 30 IF-T, 54 SS-T, 44 AGT). Links are related coverage, **not** certification of an entire source row. Original register status is NOT RUN; this is historical traceability, not a blanket certification.
- `GETRANKPOINT_DEMO2_SCHEMA.json`, `GETRANKPOINT_DEMO2_GRAPH.json`: exact content of the two JSON examples in Schema Specification §15.2 and §15.3; P4 input data only, NOT RUN.
- `check_conformance.py`: standard-library semantic fixture/trace checker with internal synthetic self-tests.
- `VALIDATION_REPORT.json`: historical evidence of fixture/checker validation, not runtime conformance.
- `P1_RUN_003_REPORT.json`: actual independent checker result for both P1 targets.
- `P1_RUN_003_MANIFEST.json`: source and full trace SHA-256 hashes, actual runtime versions, runner provenance.

## Run

From the repository root, use the complete gate:

```sh
python -B tests/conformance/run_conformance.py
# Optional: --node /path/to/node --output /path/to/evidence
```

This runs both implementations and independent checker, records their source
and actual trace hashes in manifest.json, and retains the full raw traces. It
does not rely on target labels alone for provenance: the runner launches distinct
Python and Node processes using the checked-in adapters and source. It also
runs regression and supplemental tests before evaluating the gate.

To run individual traces from this directory:

```sh
python check_conformance.py --self-test
# The real adapters each emit full trace JSON to stdout:
python python_adapter.py AGRAPH_CORE_TEST_FIXTURES.json > python-trace.json
node js_adapter.mjs AGRAPH_CORE_TEST_FIXTURES.json > js-trace.json
python check_conformance.py --trace python-trace.json --trace js-trace.json --report report.json
# Or directly invoke a real adapter (command + arguments must come last):
python check_conformance.py --run-adapter python python_adapter.py
```

The real adapter scripts above run each scenario in a fresh process and pass only operation inputs and probe instructions, never expected results. They independently observe current records, ledger and revisions. Exit 0 for successful fixture validation or supplied trace(s) with no FAIL/NOT RUN; 1 for a supplied target with FAIL/NOT RUN; 2 for malformed suite/trace, missing required capability or runner error. CI must check `crossLanguageGate: true` and establish Python/JS provenance; no-target validation is not a release gate.

## Operation mapping

Each scenario runs in a fresh isolated local allocation authority; graph handles are runner-only. CreateGraph args contain GraphOptions plus optional **test-only** `entityCandidates` (a finite sequence, consumed only for automatic candidate calls). Supply a test generator; no private state writes. All other logical arguments map to OP-01..18 in API Contract §5. Invoke Python snake_case / JS camelCase. `id`, `expectedRevision`, `order`, `compareLocalIds` are options; pass only present fields. `direction` and `filter` on Neighbors specify direction and edgeFilter. Resolve `otherGraph` to that actual graph instance. A missing optional argument is omitted, never converted to null. `@rN` in `expectedRevision` resolves to the previously observed raw revision token for that graph; unprefixed strings are raw tokens. Failed CreateGraph creates no handle. Test-only probes do not add production operations.

## Fixture values and logical trace normalization

Input JSON data is not an IF wire payload. Primitive JSON values and ordinary maps/lists are recursively decoded in attribute arguments. Reserved **fixture-only** descriptor `$fixture` supports:
- float64: 16 lowercase big-endian IEEE-754 hexadecimal bits. Construct an explicit Float64 at the binding, even for large integral values. Raw JSON 10.0 is a Python float/JS Number and is intentionally equal to 10.
- datetime: ISO instant with offset or Z. Construct a native valid DateTime, not a String. For output normalize UTC to exactly three fractional digits (year 0001–9999).
- entityRef: explicit typed logical reference using graphId and id. Do not turn this descriptor into an ordinary data map in an Attribute. Normal endpoint/lookup qualified reference arguments are `{graphId,id}`.
- native: negative input recipe (see spec). If native binding cannot represent the source input exactly, use the real input construction/admission API that rejects it without silently coercing, and record the actual error. Do not fabricate AGraph errors.
- literal: unwrap its `value` object as an ordinary data map including the reserved key (nested values remain decoded). Ordinary `$agraph` and `__proto__` are data keys; use safe plain dictionaries/maps, no property side effects.

Output attributes: null, bool, safe integral values (normalize 10.0 and -0), scalar string, lists, maps; other finite numbers use exact float64 bits, native DateTime uses normalized datetime tag. Preserve Map key set, distinguish Boolean/Number and list order. Do not stringify numeric or DateTime values. Do not globally sort lists or normalize Unicode. Normalize only unordered Entity-result sets, deletedIds, and snapshot records by Unicode scalar ID order. The checker does this for result sets where ordering is unspecified; for `order=id-asc` it compares returned order as-is. For normal map data containing `$fixture`, wrap its map as literal.

## Actual trace protocol

One object, exact schema by example (illustrative; not a passing trace):

```json
{
  "traceFormat": "agraph-conformance-trace",
  "fixtureVersion": "1.0-draft.1",
  "implementation": "python-agraph@commit",
  "capabilities": {
    "apiVersion": "0.1.0",
    "operations": ["CreateGraph"],
    "profiles": ["initial-general"],
    "valueProfiles": ["portable-v1"],
    "features": []
  },
  "scenarios": [
    {"id": "CT-001", "status": "NOT RUN", "reason": "example"}
  ]
}
```

The real capabilities must list all 18 operations and both required profiles. Each executed scenario provides `{"id":"CT-001","status":"executed","steps":[...]}`. Each step provides exactly `{"id":"s01","result":...,"states":...}`. Use expected *shape*, but populate independently from actual target behavior. 
- Read result includes {outcome, context, value}; mutation result includes {outcome, graphId, baseRevision, revision, changed, value}. Copy actual tokens, not r0/r1. No revision token rewriting; the checker compares relations per graph and detects reused tokens. CreateGraph returns accepted value {graphId}; ContentEquals accepted Boolean; rejection is {outcome:"rejected",code:...}, optional diagnostic fields. Never map an uncaught unknown exception to a convenient expected code.
- GetGraphInfo projects actual public fields to {profile,valueProfile,schema,entityCount,vertexCount,edgeCount}; active capability declarations also independently checked. DescribeCapabilities projects API version, requiredOperations (in normative OP order), requiredProfiles (in given suite order), requiredValueProfile, derived from actual reports. Validate projects {status,violations,unknownChecks}; verify actual checked list includes required checks for supported profile (record separately as diagnostic). These field names are normalized test fields, not new API names.
- State after **every** step includes all graph handles, each with actual graphId/profile/valueProfile/schema/revision, full current records from public selection, immutable allocated-ID-to-original-Kind projection. Capture via read-only trusted test bridge or equivalent evidence, not a mutable production ledger API. State reconstruction by copying expected fixture or merely maintaining an expected ledger is forbidden. Compare active records and allocation evidence independently. Supplement with retired/provisional ID probes already in fixtures. Run observation without changing state; verify observation reads don't advance revision.
- `saveResultAs`: retain real returned object plus normalized observation at time of return; `ProbeSavedResult` re-observes it later. `saveInputAs`: retain exact actual nested attrs object (AddVertex attrs or UpdateAttributes patch.set), not a fresh copy. `ProbeInputAlias` attempts mutation through saved input; `ProbeReturnedAlias` through actual returned object. Accept refused mutation or local copy edit, but verify committed state unchanged. A probe must not change public graph, nor hide a mutating alias. Use actual path and replacement. ProbeDefaultUuid uses an isolated authority, creates two default-generated Graph IDs and count=8 default Entity IDs in one graph; verify UUID v4 shape, variant, uniqueness and that lookup returns the right record. ProbeAllocatorCalls reads the instrumented candidate generator invocation count. Such probes are runner operations, not AGraph methods.
- N/A specifically for the absence-case when the named optional feature/profile is declared; checker's absence cases CT-013/046/047. Do not skip missing required features. If real support is declared, positive tests for that optional feature are still needed before claiming conformance of it. NOT RUN must say why. Report raw assertion failures and keep the target output; don't regenerate fixtures to fit bugs.

## Guardrails

Do not serialize or mutate live private objects merely to satisfy the checker. A pass on these cases is evidence for this P1 suite only; it does not certify all 372 register rows, synchronization, schema, database, or SOCS domain calculations. Run tests again after any baseline/fixture change. Supplement with invariant/property, fault injection, and existing SOCS regression tests. All code and comments are English; Korean discussion is in the specification.
