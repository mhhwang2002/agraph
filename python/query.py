"""P4 read-only committed observations, scoped interchange, and bounded traversal."""
from dataclasses import dataclass
if __package__:
    from .agraph import AGraph, EntityRef, GraphError, _scalar, _shape, _filter, identifier, _binding
    from .interchange import decode, _parse, _dump, _encode_value, _decode_value, _COMMON, _exact, _wire_id, _nonempty
    from .schema import SchemaRegistry, _validate_records
    from .transaction import TransactionalGraph, capture_active_schema
    from .typed_interchange import decode_typed, _resolve
else:
    from agraph import AGraph, EntityRef, GraphError, _scalar, _shape, _filter, identifier, _binding
    from interchange import decode, _parse, _dump, _encode_value, _decode_value, _COMMON, _exact, _wire_id, _nonempty
    from schema import SchemaRegistry, _validate_records
    from transaction import TransactionalGraph, capture_active_schema
    from typed_interchange import decode_typed, _resolve

MAX_HOPS = 32
MAX_EXPANSIONS = 100_000
_TOKEN = object()
_DEFAULT = object()


def _fail(code="INVALID_ARGUMENT"):
    raise GraphError(code)


def _scope(scope):
    _exact(scope, {"kind", "scopeId", "scopeVersion", "coverage"})
    if scope["kind"] != "scoped" or scope["coverage"] not in ("complete", "incomplete"):
        _fail("INVALID_PAYLOAD")
    for k in ("scopeId", "scopeVersion"):
        _nonempty(scope[k])


def _key(key, graph_id):
    if type(key) is EntityRef:
        owner, key = key.graphId, key.id
    elif type(key) is dict:
        if any(type(k) is not str for k in key) or set(key) != {"graphId", "id"}:
            _fail("INVALID_ID")
        owner, key = identifier(key["graphId"]), identifier(key["id"])
    else:
        return identifier(key)
    if owner != graph_id:
        _fail("CROSS_GRAPH_REFERENCE")
    return identifier(key)


def _native_records(obj):
    return [dict(r, attrs=_decode_value(r["attrs"])) for r in obj["entities"]]


def _normalize_view(obj):
    by_id = {}
    for r in obj["entities"]:
        if type(r) is not dict or r.get("kind") not in ("vertex", "edge"):
            _fail("INVALID_PAYLOAD")
        required = {"id", "kind", "attrs", "attrsCompleteness"}
        optional = {"src", "dst"} if r["kind"] == "edge" else set()
        if not required <= r.keys() or r.keys() - required - optional:
            _fail("INVALID_PAYLOAD")
        i = _wire_id(r["id"])
        if i in by_id or r["attrsCompleteness"] not in ("complete", "partial"):
            _fail("INVALID_PAYLOAD")
        attrs = _decode_value(r["attrs"])
        if type(attrs) is not dict:
            _fail("INVALID_PAYLOAD")
        for k in optional & r.keys():
            _wire_id(r[k])
        by_id[i] = dict(r, attrs=_encode_value(attrs))

    # Known contradictions cannot be repaired with fabricated endpoint records.
    edges = {i: r for i, r in by_id.items() if r["kind"] == "edge"}
    deps, reverse, signatures = {}, {}, set()
    for i, r in edges.items():
        ends = {r[k] for k in ("src", "dst") if k in r}
        if obj["structuralProfile"] == "vertex-only" and ends & edges.keys():
            _fail("INVALID_ENDPOINT")
        deps[i] = ends & edges.keys()
        for other in deps[i]:
            reverse.setdefault(other, []).append(i)
        if "src" in r and "dst" in r and r["attrsCompleteness"] == "complete":
            sig = (r["src"], r["dst"], _dump(r["attrs"]))
            if sig in signatures:
                _fail("DUPLICATE_EDGE")
            signatures.add(sig)
    ready = [i for i, d in deps.items() if not d]
    count = 0
    while ready:
        i = ready.pop()
        count += 1
        for other in reverse.get(i, ()):
            deps[other].remove(i)
            if not deps[other]:
                ready.append(other)
    if count != len(edges):
        _fail("UNSUPPORTED_FEATURE")
    return [by_id[i] for i in sorted(by_id)]


def _normalize(obj, registry, trusted_embedded):
    if type(obj) is not dict or not _COMMON <= obj.keys():
        _fail("INVALID_PAYLOAD")
    kind = obj["payloadKind"]
    if kind == "fullGraph":
        if obj["domainSchema"] is None:
            return _parse(decode(_dump(obj)).to_json()), None
        snap = decode_typed(_dump(obj), registry=registry, trusted_embedded=trusted_embedded)
        return _parse(snap.to_json()), snap._schema
    if kind not in ("partialGraph", "partialView"):
        _fail("UNSUPPORTED_FEATURE" if kind in ("checkpoint", "delta") else "INVALID_PAYLOAD")
    _exact(obj, _COMMON | ({"schemaDefinition"} if "schemaDefinition" in obj else set()))
    if obj["format"] != "agraph-json":
        _fail("INVALID_PAYLOAD")
    for k in ("formatVersion", "valueProfile", "structuralProfile", "revision"):
        _nonempty(obj[k])
    if (obj["formatVersion"] != "1.0" or obj["valueProfile"] != "portable-v1" or
            obj["structuralProfile"] not in ("initial-general", "vertex-only")):
        _fail("UNSUPPORTED_FEATURE")
    _wire_id(obj["graphId"])
    _scope(obj["scope"])
    if type(obj["entities"]) is not list:
        _fail("INVALID_PAYLOAD")
    if kind == "partialGraph":
        # Reuse the Core structural gate, but never expose a full projection.
        projection = dict(obj, domainSchema=None, payloadKind="fullGraph", scope={"kind": "full"})
        projection.pop("schemaDefinition", None)
        obj["entities"] = _parse(decode(_dump(projection)).to_json())["entities"]
    else:
        obj["entities"] = _normalize_view(obj)
    schema = None
    if obj["domainSchema"] is not None:
        schema = _resolve(obj, registry, trusted_embedded)
        if "schemaDefinition" in obj:
            obj["schemaDefinition"] = _parse(schema.to_json())
    elif "schemaDefinition" in obj:
        _fail("INVALID_PAYLOAD")
    return obj, schema


@_binding
def decode_query(source, *, registry=None, trusted_embedded=False):
    """Decode fullGraph, partialGraph or partialView; never create writable state."""
    if type(trusted_embedded) is not bool or (registry is not None and type(registry) is not SchemaRegistry):
        _fail()
    obj, schema = _normalize(_parse(source), registry, trusted_embedded)
    canonical = _dump(obj)
    _parse(canonical)
    return QuerySnapshot(canonical, schema, _TOKEN)


@_binding
def capture_query(graph):
    """Capture one committed local revision, not an open Transaction."""
    if type(graph) not in (AGraph, TransactionalGraph):
        _fail()
    if graph.validate().value["status"] != "valid":
        _fail("INVALID_PAYLOAD")
    info = graph.info()
    schema = capture_active_schema(graph) if type(graph) is TransactionalGraph else None
    payload = dict(format="agraph-json", formatVersion="1.0", valueProfile="portable-v1",
                   structuralProfile=info.value["profile"], graphId=info.context["graphId"],
                   revision=info.context["revision"], payloadKind="fullGraph",
                   domainSchema=None if schema is None else schema.ref, scope={"kind": "full"},
                   entities=[dict(r, attrs=_encode_value(r["attrs"])) for r in
                             graph.select_entities(order="id-asc").value])
    return _from_pinned(payload, schema)


def _from_pinned(payload, schema):
    registry = None
    if schema is not None:
        registry = SchemaRegistry()
        registry.publish(schema.to_json())
    return decode_query(_dump(payload), registry=registry)


def _hop(hop):
    h = _shape(hop, {"direction", "edgeFilter", "entityFilter"})
    if h.get("direction") not in ("out", "in", "both"):
        _fail()
    return (h["direction"], _filter(h.get("edgeFilter", {})), _filter(h.get("entityFilter", {})))


@dataclass(frozen=True, init=False)
class QuerySnapshot:
    """Read-only detached observations; scope is not an authorization token."""
    _wire: str

    def __init__(self, wire, schema, secret):
        if secret is not _TOKEN:
            _fail()
        object.__setattr__(self, "_wire", wire)
        object.__setattr__(self, "_schema", schema)

    def to_json(self):
        return self._wire

    @property
    def context(self):
        o = _parse(self._wire)
        return {"graphId": o["graphId"], "revision": o["revision"],
                "scope": o["scope"], "payloadKind": o["payloadKind"],
                "domainSchema": o["domainSchema"],
                # Scope coverage is not proof of completeness of an arbitrary original query.
                "completeness": "complete" if o["payloadKind"] == "fullGraph" else "incomplete"}

    @property
    def entities(self):
        return _native_records(_parse(self._wire))

    def _result(self, value):
        return {"value": value, "context": self.context}

    def _closed(self):
        if self.context["payloadKind"] == "partialView":
            _fail("UNSUPPORTED_FEATURE")

    def _full(self):
        if self.context["payloadKind"] != "fullGraph":
            _fail("SCOPE_INCOMPLETE")

    def _records(self):
        return {r["id"]: r for r in self.entities}

    def _target(self, key, records):
        i = _key(key, self.context["graphId"])
        if i not in records:
            _fail("ENTITY_NOT_FOUND" if self.context["payloadKind"] == "fullGraph" else "SCOPE_INCOMPLETE")
        return i

    @_binding
    def lookup(self, key):
        i = _key(key, self.context["graphId"])
        record = self._records().get(i)
        status = "present" if record is not None else ("absent" if self.context["payloadKind"] == "fullGraph" else "unknown")
        return self._result({"status": status, **({"entity": record} if record is not None else {})})

    @_binding
    def attribute(self, key, name):
        if not _scalar(name):
            _fail()
        value = self.lookup(key)["value"]
        if value["status"] != "present":
            return self._result({"status": value["status"]})
        r = value["entity"]
        if name in r["attrs"]:
            return self._result({"status": "present", "value": r["attrs"][name]})
        return self._result({"status": "unknown" if r.get("attrsCompleteness") == "partial" else "absent"})

    @_binding
    def select(self, filter=_DEFAULT):
        pred = _filter({} if filter is _DEFAULT else filter, observation=True)
        matches, unknown = [], []
        for r in self.entities:
            answer = pred(r)
            if answer is True:
                matches.append(r)
            elif answer is None:
                unknown.append(r["id"])
        return self._result({"matches": matches, "unknownIds": unknown})

    @_binding
    def adjacency(self, key, direction, *, edge_filter=_DEFAULT, entity_filter=_DEFAULT):
        self._closed()
        hop = _hop({"direction": direction, "edgeFilter": {} if edge_filter is _DEFAULT else edge_filter,
                    "entityFilter": {} if entity_filter is _DEFAULT else entity_filter})
        records = self._records()
        i = self._target(key, records)
        steps = list(_steps(i, hop, _index(records), records))
        return self._result({"edgeIds": sorted({e for e, _, _ in steps}),
                             "neighborIds": sorted({v for _, v, _ in steps})})

    @_binding
    def inspect_endpoints(self, key):
        self._closed()
        records = self._records()
        r = records[self._target(key, records)]
        if r["kind"] != "edge":
            _fail("INVALID_ENTITY_KIND")
        return self._result({"source": records[r["src"]], "destination": records[r["dst"]]})

    @_binding
    def traverse(self, start, hops, *, policy="walk", mode="exact"):
        """Bounded enumeration, retaining every traversed edge and orientation."""
        self._closed()
        if type(hops) is not list or policy not in ("walk", "trail", "simplePath") or mode not in ("exact", "within"):
            _fail()
        if len(hops) > MAX_HOPS:
            _fail("UNSUPPORTED_FEATURE")
        plans = [_hop(h) for h in hops]
        records = self._records()
        i = self._target(start, records)
        indexed = _index(records)
        paths = [{"entityIds": [i], "edgeIds": [], "directions": []}]
        results = list(paths) if mode == "within" else []
        work = 0
        for hop in plans:
            nxt, cached = [], {}
            for path in paths:
                current = path["entityIds"][-1]
                if current not in cached:
                    cached[current] = list(_steps(current, hop, indexed, records))
                for e, v, direction in cached[current]:
                    work += 1
                    if work > MAX_EXPANSIONS:
                        _fail("UNSUPPORTED_FEATURE")
                    if policy == "trail" and e in path["edgeIds"]:
                        continue
                    if policy == "simplePath" and v in path["entityIds"]:
                        continue
                    nxt.append({"entityIds": path["entityIds"] + [v], "edgeIds": path["edgeIds"] + [e],
                                "directions": path["directions"] + [direction]})
            paths = nxt
            if mode == "within":
                results.extend(paths)
        if mode == "exact":
            results = paths
        return self._result({"paths": results,
                             "reachedIds": sorted({p["entityIds"][-1] for p in results}),
                             "traversedEdgeIds": sorted({e for p in results for e in p["edgeIds"]})})

    @_binding
    def extract_subgraph(self, keys, *, scope_id, scope_version):
        """Extract the minimal endpoint closure of an explicit full-state selection."""
        self._full()
        if type(keys) is not list:
            _fail()
        records = self._records()
        chosen = {self._target(k, records) for k in keys}
        todo = list(chosen)
        while todo:
            r = records[todo.pop()]
            if r["kind"] == "edge":
                for i in (r["src"], r["dst"]):
                    if i not in chosen:
                        chosen.add(i)
                        todo.append(i)
        return self._scoped("partialGraph", [records[i] for i in sorted(chosen)], scope_id, scope_version)

    @_binding
    def project_view(self, fields, *, scope_id, scope_version):
        """Explicit top-level attribute/endpoint projection, never automatic ACL."""
        self._full()
        if type(fields) is not list:
            _fail()
        records, projected = self._records(), {}
        for field in fields:
            f = _shape(field, {"key", "attrs", "endpoints"})
            if "key" not in f or "attrs" not in f:
                _fail()
            i = self._target(f["key"], records)
            names, ends = f["attrs"], f.get("endpoints", [])
            if (i in projected or type(names) is not list or not all(_scalar(n) for n in names)
                    or type(ends) is not list or not all(k in ("src", "dst") for k in ends)
                    or (ends and records[i]["kind"] != "edge")):
                _fail()
            r = records[i]
            projected[i] = dict(id=i, kind=r["kind"], attrsCompleteness="partial",
                                attrs={n: r["attrs"][n] for n in names if n in r["attrs"]},
                                **{k: r[k] for k in ends})
        return self._scoped("partialView", [projected[i] for i in sorted(projected)], scope_id, scope_version)

    def _scoped(self, kind, records, scope_id, scope_version):
        if not _scalar(scope_id) or not scope_id or not _scalar(scope_version) or not scope_version:
            _fail()
        obj = _parse(self._wire)
        obj.update(payloadKind=kind, scope=dict(kind="scoped", scopeId=scope_id, scopeVersion=scope_version,
                                               coverage="complete"),
                   entities=[dict(r, attrs=_encode_value(r["attrs"])) for r in records])
        return _from_pinned(obj, self._schema)

    @_binding
    def validate_schema(self):
        if self._schema is None:
            _fail("UNSUPPORTED_FEATURE")
        if self.context["payloadKind"] == "fullGraph":
            # Full typed decode already requires a valid Domain candidate.
            issues = _validate_records(self.entities, self._schema.definition)
            bounds = []
            status = "invalid" if issues else "valid"
        else:
            bounds = []
            issues = _validate_records(self.entities, self._schema.definition, bounds)
            status = "invalid" if issues else "unknown"
        return {"status": status, "schema": self._schema.ref, "context": self.context,
                "issues": issues, "cardinalityBounds": bounds}


def _index(records):
    by_id = {"out": {}, "in": {}}
    for e in records.values():
        if e["kind"] == "edge":
            by_id["out"].setdefault(e["src"], []).append((e["id"], e["dst"], "out"))
            by_id["in"].setdefault(e["dst"], []).append((e["id"], e["src"], "in"))
    return by_id


def _steps(i, hop, by_id, records):
    direction, ep, vp = hop
    hits = []
    for side in ("out", "in") if direction == "both" else (direction,):
        hits.extend(by_id[side].get(i, ()))
    # Both directions retain self-loop orientations as distinct traversals.
    for e, v, d in sorted(hits, key=lambda h: (h[0], h[1], h[2])):
        if ep(records[e]) and vp(records[v]):
            yield e, v, d
