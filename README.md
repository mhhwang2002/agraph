# AGraph — Common Core and Portable Interchange

**[최신 상태와 다음 작업](docs/IMPLEMENTATION_STATUS.md)** · [설계 결정과 명세 변경](docs/DESIGN_DECISIONS.md) · [작업 이력](docs/DEVELOPMENT_LOG.md) · [테스트 보고서](docs/TEST_REPORT.md) · [작업 규칙](AGENTS.md)

AGraph's memory-only common core for Python and JavaScript. P1 implements
all 18 required operations in API Contract 0.1.0, the initial-general and
vertex-only structural profiles, and the portable-v1 value profile.
The Python and Node.js targets pass the shared 56-scenario/441-step fixture
suite (per language). P2 implements the initial read-only portable interchange codec. See the
[interchange tests](tests/interchange/README.md) for its separate verification scope.

## Run all P1 tests

From the repository root (Python 3.12+ and Node.js 24 recommended):

```powershell
python -B tests/conformance/run_conformance.py
```

The command runs the structural regression, ID allocation tests, supplemental
core tests, structural smoke, both full actual-target traces, and the independent
checker. It exits nonzero on failure and prints the evidence directory. To
retain evidence at a specific location, add `--output <directory>`. Pass
`--node <executable>` when Node is not on PATH.

Run individual suites:

```powershell
python -B tests/structural.py
node tests/structural.mjs
python -B tests/id_allocation.py -v
node --test tests/id_allocation.mjs
python -B tests/core.py -v
node --test tests/core.mjs
```

## Python

```python
from agraph import AGraph, EntityRef, date_time

g = AGraph.create(graph_id="Sports")
a = g.add_vertex({"name": {"ko": "선수 A", "en": "Player A"}}, id="A")
b = g.add_vertex({"name": "Club B"}, id="B")
e = g.add_edge(EntityRef("Sports", "A"), "B", {"type": "MemberOf"}, id="e")
g.set_attribute("e", "since", date_time("2026-12-29T00:00:00Z"),
                expected_revision=e.revision)
assert g.out_edges("A").value[0]["id"] == "e"
assert g.validate().value["status"] == "valid"
```

Add the repository's `python/` directory to the import path. Packaging is
not yet implemented.

## JavaScript

```javascript
import {AGraph, EntityRef, dateTime, float64} from "./javascript/agraph.mjs";

const g = AGraph.create({graphId: "Sports"});
g.addVertex({name: {ko: "선수 A", en: "Player A"}}, {id: "A"});
g.addVertex({name: "Club B"}, {id: "B"});
const e = g.addEdge(new EntityRef("Sports", "A"), "B", {type: "MemberOf"}, {id: "e"});
g.setAttribute("e", "since", dateTime("2026-12-29T00:00:00Z"), {expectedRevision: e.revision});
g.addVertex({measurement: float64(2 ** 53)}, {id: "M"});
console.assert(g.outEdges("A").value[0].id === "e");
console.assert(g.validate().value.status === "valid");
```

Use `selectEntities(filter, {order: "id-asc"})` or the earlier
`selectEntities({filter, order})` form. Python uses
`select_entities(filter, order="id-asc")`. EntityRef can also be supplied as
a plain `{graphId, id}` key object (not as a typed relationship Attribute).
The explicit Float64 wrapper represents large binary64 values without
ambiguous unsafe integral Number admission; its `.value` exposes the Number.
Native JSON stringify is **not** the portable interchange codec.

ID allocation uses UUID v4 by default; trusted synchronous generators can be
injected through `graph_id_generator` / `entity_id_generator` in Python or
`graphIdGenerator` / `entityIdGenerator` in JavaScript. Omitted IDs allow
up to 16 candidate checks. Rejected operations and reads do not advance
revision; equivalent attribute changes return changed=false. Revision tokens
are opaque strings, with the local issuer starting at "0".

## Portable Interchange (P2)

Run from the repository root:

```powershell
python -B tests/interchange/run_interchange.py
python -B tests/conformance/run_conformance.py
```

Encode a local authoritative Graph, then inspect a detached read-only snapshot:

```python
from interchange import encode, decode

wire = encode(g)
snapshot = decode(wire)
assert snapshot.graph_id == "Sports"
assert snapshot.get_entity("A")["attrs"]["name"]["ko"] == "선수 A"
checkpoint = encode(g, checkpoint=True)
```

```javascript
import {encode, decode} from "./javascript/interchange.mjs";

const wire = encode(g);
const snapshot = decode(wire);
console.assert(snapshot.graphId === "Sports");
console.assert(snapshot.getEntity("A").attrs.name.ko === "선수 A");
const checkpoint = encode(g, {checkpoint: true});
```

The decoder supports UTF-8 bytes or JSON text and returns a read-only snapshot,
not a writable AGraph. Full Graph export never contains the allocation ledger.
Checkpoint export explicitly includes the ledger (including retired IDs),
revision issuer and capabilities; it is for trusted local use, not a public
network response. Checkpoint validation and round-trip are supported; authority
restore, partial graph/view, Delta, schema resolution, and synchronization are
not supported by this codec. Local input limits: 4 MiB UTF-8 and 64 container
levels. No byte-level canonicalization or network authorization is claimed.

## Scope and limitations

- Single synchronous local authority; not thread-safe, distributed, or a
  database transaction engine. General circular Edge dependencies, reconnect,
  explicit transaction, schema, partial graphs and persistence are deferred.
- Python accepts exact built-in data dict/list and standard timezone/ZoneInfo
  datetime instances; JS accepts plain data objects, dense arrays, string-keyed
  Maps and valid Dates. Both reject unsupported native values and typed refs
  in attributes. Node rejects Proxy before inspection; browser environments
  cannot generally identify arbitrary Proxy without invoking traps. Use
  data-only trusted or parsed inputs in browsers; browser/hostile-script
  admission is **not certified**. This is not an authorization boundary.
- The core favors correctness over indexing/large-graph performance; adjacency
  and duplicate checks are derived from records, with no persisted index.
- No SOCS regression, MongoDB, network, production security, or application
  conformance has been performed yet. See the implementation plan.

## Domain schema reference engine (P4-01~03)

Compile a JSON schema from the existing DSL, publish/resolve immutable versions
locally, prepare creation attributes, and validate a full graph without
changing it. Run the shared Python/JS gate:

```powershell
python -B tests/schema/run_schema.py --output schema-evidence
```

Python:

```python
from pathlib import Path
from agraph import AGraph
from schema import SchemaRegistry, validate_graph

registry = SchemaRegistry()
schema = registry.publish(Path("tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_bytes())
g = AGraph.create()
attrs = schema.materialize_defaults("vertex", {"type": "Player", "names": {"ko": "김민수", "en": "Minsu Kim"}})
g.add_vertex(attrs, id="P001")
assert validate_graph(g, schema)["status"] == "valid"
```

JavaScript:

```javascript
import {AGraph} from "./javascript/agraph.mjs";
import {compileSchema, validateGraph} from "./javascript/schema.mjs";
// schemaText comes from the JSON schema document.
const schema = compileSchema(schemaText);
const g = AGraph.create();
g.addVertex(schema.materializeDefaults("vertex", {
  type: "Player", names: {ko: "김민수", en: "Minsu Kim"}
}), {id: "P001"});
console.assert(validateGraph(g, schema).status === "valid");
```

**This is not yet an activated typed graph.** Existing Core mutations are
untyped, and must not be used as a schema-enforced application authority.
Explicit default preparation does not mutate or activate the graph. Atomic
domain enforcement, ChangeType, migration, and typed wire are implemented in the
separate transaction and typed interchange modules below.
See [the P4 reference tests](tests/schema/README.md) for the tested scope.


## Run P4-04 transaction tests

```powershell
python -B tests/transaction/run_transaction.py --output transaction-evidence
```

The opt-in `TransactionalGraph` supports local explicit transactions and an initial active
schema without changing the existing P1 AGraph public contract. See the
[implementation review (Korean, diagrams)](docs/P4_TRANSACTION_IMPLEMENTATION_kr.md)
and [test scope](tests/transaction/README.md). P4-05 migration/ChangeType/typed interchange
are implemented separately below.


## Run P4-05 migration and typed interchange tests

```powershell
python -B tests/migration/run_migration.py --output migration-evidence
```

Explicit ChangeType and source-pinned schema migration extend TransactionalGraph;
the opt-in typed_interchange module handles verified typed full/checkpoint snapshots.
See [implementation (Korean, diagrams)](docs/P4_MIGRATION_IMPLEMENTATION_kr.md)
and [test scope](tests/migration/README.md). Partial graph is implemented below; durable restore remains P5.

## Run P4-06 query / partial graph tests and the P4-07 integration gate

```powershell
python -B tests/query/run_query.py --output query-evidence
python -B tests/phase4/run_phase4.py --output phase4-evidence
```

The read-only `query` module captures committed local state and supports
`fullGraph`, `partialGraph` and `partialView` observations. All query results
retain the origin revision and scope. Explicit recursive endpoint closure
does not traverse unrelated edges. Missing scoped IDs are Unknown, not
deleted; partial views distinguish known null from unobserved fields.
Use explicit per-hop filters and walk/trail/simplePath traversal.

See [P4-06/P4-07 review (Korean, diagrams)](docs/P4_QUERY_IMPLEMENTATION_kr.md),
[query suite](tests/query/README.md), and [integrated gate](tests/phase4/README.md).
This is a local reference implementation, not a network authorization,
distributed transaction, or durable restore mechanism. Do not expose the
trusted-local projection API directly to untrusted clients.

### P5 Query Pushdown

[Verified vs indexed read mode and MongoDB benchmark](docs/P5_QUERY_PUSHDOWN_kr.md). Explicit `query_mode="indexed"` uses graph-qualified selective reads under a trusted adapter-only write boundary.
