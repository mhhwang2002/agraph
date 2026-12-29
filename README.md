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
