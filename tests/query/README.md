# P4-06 query and scoped representation conformance

Run from repository root (Python 3.12+, Node.js 24):

```powershell
python -B tests/query/run_query.py --output query-evidence
```

The fixture includes 113 shared cases. The targets receive the actual inputs,
not the expected outputs. The independent runner asserts expected responses,
full-record preservation and scope metadata, exact normalized Python/JS trace
equality, and both-way round trips of successful partial/view decodes,
extractions, and five actual native exports per language. No authority state
is restored by decoding these snapshots.

| Coverage | Examples |
|---|---|
| DP-30 / IF-09 | Minimal recursive Edge-to-Edge closure, non-induced selection, empty partial, same Graph IDs/revision/schema, exact records, scope shape, insufficient scope |
| AC-08 / SS-11 | Present/absent/unknown, observed null, incomplete attrs, complete attrs, missing ID not deleted |
| DP-31 / AC-09 | Filter AND and three-valued observation, Unicode ordering, parallel and distinct adjacency, explicit endpoint inspection, per-hop edge/entity filter |
| DP-31 traversal | exact/within hop counts, walk/trail/simplePath, self-loop direction, repeated entity/edge, depth/work limits, no implicit endpoint inspection |
| IF-09 strict wire | Malformed shape, closure, profile, duplicate ID/edge, observed dependency cycle, invalid endpoint, unknown schema, conflict, trusted embedded, reserved tag values |
| SS-11 | Known lower bounds including distinct count, min sufficient/max unknown, max and pair violation, known attribute/endpoint violations, missing projected attr unknown |
| Synthetic domain | Native transaction commit of demo-2, 38 exact records, 7-record singles and 13-record doubles projection, names and scores, snapshot Revision isolation, no ledger mutation |

The native guards also reject uncommitted transactions, promotion of partial
snapshots to existing full/checkpoint encoders, Node getter/proxy inputs,
and verify copies of native values. Cross-language route tests use real
target-produced JSON rather than comparing static expected JSON alone.

The partial scope's enumeration completeness is not proof of arbitrary query
completeness or authorization. Known scoped schema violations are reported
by an explicit three-valued validator. PartialView traversal, scoped
re-extraction/authority merge, operation-level completeness proof,
arbitrary query language, durable storage/sync and production authorization
are outside this initial reference scope.
