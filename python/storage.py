"""P5 storage orchestration using private P4 candidates and transactional backends."""
from base64 import urlsafe_b64encode, urlsafe_b64decode
from hashlib import sha256
import json
import re
from types import SimpleNamespace

if __package__:
    from .agraph import AGraph, GraphError, identifier, _value, _uuid_candidate, _PROFILES, _scalar, _filter
    from .interchange import decode, encode, _parse, _dump, _CHECKPOINT, _COMMON, _decode_value, _encode_value
    from .typed_interchange import decode_typed, encode_typed
    from .schema import SchemaRegistry
    from .transaction import TransactionalGraph, _validate_candidate
    from .query import decode_query, _key, _hop
else:
    from agraph import AGraph, GraphError, identifier, _value, _uuid_candidate, _PROFILES, _scalar, _filter
    from interchange import decode, encode, _parse, _dump, _CHECKPOINT, _COMMON, _decode_value, _encode_value
    from typed_interchange import decode_typed, encode_typed
    from schema import SchemaRegistry
    from transaction import TransactionalGraph, _validate_candidate
    from query import decode_query, _key, _hop

_COLLECTIONS = ("entities", "vertices", "edges", "allocated_ids")
_LAYOUTS = ("B", "C")
_OP_FIELDS = {
    "add_vertex": (set(), {"id", "attrs"}),
    "add_edge": ({"src", "dst"}, {"id", "attrs"}),
    "update_attributes": ({"key", "patch"}, set()),
    "set_attribute": ({"key", "name", "value"}, set()),
    "remove_attribute": ({"key", "name"}, set()),
    "remove_entity": ({"key"}, set()),
    "change_type": ({"key", "target_type"}, {"patch"}),
}


def _fail(code="STORAGE_CORRUPT"):
    raise GraphError(code)


def _layout(value):
    if type(value) is not str or value not in _LAYOUTS:
        _fail("INVALID_ARGUMENT")
    return value


def _revision(value):
    if type(value) is not str or not value.isascii() or not value.isdecimal() or (len(value) > 1 and value.startswith("0")):
        _fail("INVALID_ARGUMENT")
    return value


def _field(key):
    if not key or key.startswith(("$", "~")) or "." in key or "\x00" in key:
        return "~" + urlsafe_b64encode(key.encode("utf-8")).decode("ascii").rstrip("=")
    return key


def _unfield(key):
    if not key.startswith("~"):
        if _field(key) != key:
            _fail()
        return key
    try:
        raw = key[1:]
        decoded = urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8")
        if _field(decoded) != key:
            _fail()
        return decoded
    except (ValueError, UnicodeError) as exc:
        raise GraphError("STORAGE_CORRUPT") from exc


def _bson_tree(value, *, restore=False):
    """Escape Mongo field names; preserve portable tagged values and native ints."""
    if type(value) is dict:
        f = _unfield if restore else _field
        return {f(k): _bson_tree(v, restore=restore) for k, v in value.items()}
    if type(value) is list:
        return [_bson_tree(v, restore=restore) for v in value]
    # PyMongo decodes BSON int64 as a subclass of int.
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    if value is None or type(value) in (str, bool):
        return value
    _fail()


def _pk(graph_id, entity_id):
    return {"graphId": graph_id, "id": entity_id}


def _collection(layout, kind):
    return "entities" if layout == "C" else ("vertices" if kind == "vertex" else "edges")


def _snapshot(wire):
    if wire["domainSchema"] is None:
        return decode(_dump(wire))
    return decode_typed(_dump(wire), trusted_embedded=True)


def _digest(snapshot):
    return sha256(json.dumps(_parse(snapshot.to_json()), ensure_ascii=False,
                             sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _physical(snapshot, layout):
    wire = _parse(snapshot.to_json())
    graph_id = wire["graphId"]
    metadata = {k: v for k, v in wire.items() if k not in ("entities", "allocationLedger", "schemaDefinition")}
    metadata.update(_id=graph_id, storageVersion=1, layout=layout,
                    entityCount=len(wire["entities"]), ledgerCount=len(wire["allocationLedger"]["entries"]),
                    digest=_digest(snapshot), ledgerStrategy=wire["allocationLedger"]["strategy"])
    if "schemaDefinition" in wire:
        metadata["schemaDefinition"] = _dump(wire["schemaDefinition"])
    rows = {name: {} for name in _COLLECTIONS}
    for r in wire["entities"]:
        rows[_collection(layout, r["kind"])][r["id"]] = dict(
            r, _id=_pk(graph_id, r["id"]), graphId=graph_id, attrs=_bson_tree(r["attrs"]))
    for entry in wire["allocationLedger"]["entries"]:
        rows["allocated_ids"][entry["id"]] = dict(entry, _id=_pk(graph_id, entry["id"]), graphId=graph_id)
    return metadata, rows


def _read(unit, graph_id):
    meta = unit.find_one("graphs", {"_id": graph_id})
    if meta is None:
        _fail("GRAPH_NOT_FOUND")
    try:
        if meta["_id"] != graph_id or meta["graphId"] != graph_id or meta["storageVersion"] != 1:
            _fail()
        layout = _layout(meta["layout"])
        rows = {name: {} for name in _COLLECTIONS}
        entities, ledger = [], []
        for name in _COLLECTIONS:
            for row in unit.find(name, {"graphId": graph_id}):
                r = dict(row)
                entity_id = identifier(r["id"])
                if r.pop("_id") != _pk(graph_id, entity_id) or r.pop("graphId") != graph_id or entity_id in rows[name]:
                    _fail()
                rows[name][entity_id] = row
                if name == "allocated_ids":
                    ledger.append(r)
                else:
                    if name != _collection(layout, r["kind"]):
                        _fail()
                    r["attrs"] = _bson_tree(r["attrs"], restore=True)
                    entities.append(r)
        wire = {k: v for k, v in meta.items() if k not in
                ("_id", "storageVersion", "layout", "entityCount", "ledgerCount", "digest", "ledgerStrategy", "schemaDefinition")}
        wire.update(entities=entities, allocationLedger={"strategy": meta["ledgerStrategy"], "entries": ledger})
        if "schemaDefinition" in meta:
            wire["schemaDefinition"] = _parse(meta["schemaDefinition"])
        snap = _snapshot(wire)
        canonical_meta, canonical_rows = _physical(snap, layout)
        if canonical_meta != meta or canonical_rows != rows:
            _fail()
        if _parse(snap.to_json())["revisionIssuer"]["next"] != str(int(snap.revision) + 1):
            _fail()
        if wire["domainSchema"] is not None:
            schema_key = wire["domainSchema"]
            schema_doc = unit.find_one("schemas", {"_id": schema_key})
            if schema_doc != {"_id": schema_key, "definition": meta["schemaDefinition"]}:
                _fail()
        return snap, meta, rows
    except (GraphError, KeyError, ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise GraphError("STORAGE_CORRUPT") from exc


# Indexed reads trust the committed database authority. They validate the
# returned closure, not the global digest, cardinalities or unseen ledger.
_QUERY_BATCH = 256


def _indexed_header(unit, graph_id):
    meta = unit.find_one("graphs", {"_id": graph_id})
    if meta is None:
        _fail("GRAPH_NOT_FOUND")
    try:
        fields = (_COMMON - {"entities"}) | (_CHECKPOINT - {"allocationLedger"}) | {
            "_id", "storageVersion", "layout", "entityCount", "ledgerCount", "digest", "ledgerStrategy"}
        typed = meta["domainSchema"] is not None
        if typed:
            fields.add("schemaDefinition")
        if (set(meta) != fields or meta["_id"] != graph_id or meta["graphId"] != graph_id or
                type(meta["storageVersion"]) is not int or meta["storageVersion"] != 1 or
                meta["format"] != "agraph-json" or meta["formatVersion"] != "1.0" or
                meta["valueProfile"] != "portable-v1" or meta["structuralProfile"] not in _PROFILES or
                meta["payloadKind"] != "checkpoint" or meta["scope"] != {"kind": "full"} or
                meta["ledgerStrategy"] != "explicit-v1" or meta["capabilities"] != [] or
                not all(isinstance(meta[k], int) and not isinstance(meta[k], bool)
                        for k in ("entityCount", "ledgerCount")) or
                not 0 <= meta["entityCount"] <= meta["ledgerCount"] or
                not isinstance(meta["digest"], str) or not re.fullmatch("[0-9a-f]{64}", meta["digest"])):
            _fail()
        _layout(meta["layout"])
        rev = _revision(meta["revision"])
        if meta["revisionIssuer"] != {"strategy": "local-counter-v1", "next": str(int(rev)+1)}:
            _fail()
        wire = {k: meta[k] for k in ("format", "formatVersion", "valueProfile", "structuralProfile",
                                      "graphId", "revision", "payloadKind", "domainSchema", "scope")}
        wire["entities"] = []
        if typed:
            ref = meta["domainSchema"]
            if (type(ref) is not dict or set(ref) != {"id", "version"} or
                    any(not _scalar(v) or not v for v in ref.values())):
                _fail()
            if unit.find_one("schemas", {"_id": ref}) != {"_id": ref, "definition": meta["schemaDefinition"]}:
                _fail()
            wire["schemaDefinition"] = _parse(meta["schemaDefinition"])
        return meta, wire
    except (GraphError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise GraphError("STORAGE_CORRUPT") from exc


class _IndexedReader:
    """One session, one revision; only graph-qualified indexed candidate reads."""

    def __init__(self, unit, graph_id):
        self.unit, self.graph_id = unit, graph_id
        self.meta, self.wire = _indexed_header(unit, graph_id)
        self.cache = {}
        self.layout = self.meta["layout"]

    def _query(self, ids):
        return {"graphId": self.graph_id, "id": {"$in": ids}}

    def _record(self, name, row, requested):
        i = identifier(row["id"])
        kind = row["kind"]
        if (i not in requested or kind not in ("vertex", "edge") or
                name != _collection(self.layout, kind) or row["graphId"] != self.graph_id or
                row["_id"] != _pk(self.graph_id, i)):
            _fail()
        keys = {"id", "kind", "attrs"} | ({"src", "dst"} if kind == "edge" else set())
        if set(row) != keys | {"graphId", "_id"}:
            _fail()
        r = {k: row[k] for k in keys}
        r["attrs"] = _bson_tree(r["attrs"], restore=True)
        native = _decode_value(r["attrs"])
        if type(native) is not dict or _encode_value(_value(native)) != r["attrs"]:
            _fail()
        if kind == "edge":
            identifier(r["src"])
            identifier(r["dst"])
        return r

    def fetch(self, ids):
        pending = sorted(set(ids) - self.cache.keys())
        try:
            for start in range(0, len(pending), _QUERY_BATCH):
                batch = pending[start:start+_QUERY_BATCH]
                requested = set(batch)
                records, ledger = {}, {}
                # Check both active and inactive layouts for the touched IDs.
                for name in ("entities", "vertices", "edges"):
                    for row in self.unit.find(name, self._query(batch)):
                        r = self._record(name, row, requested)
                        if r["id"] in records:
                            _fail()
                        records[r["id"]] = r
                for row in self.unit.find("allocated_ids", self._query(batch)):
                    i = identifier(row["id"])
                    kind = row["kind"]
                    if (i not in requested or i in ledger or kind not in ("vertex", "edge") or
                            row != dict(id=i, kind=kind, graphId=self.graph_id, _id=_pk(self.graph_id, i))):
                        _fail()
                    ledger[i] = kind
                if any(ledger.get(i) != r["kind"] for i, r in records.items()):
                    _fail()
                self.cache.update({i: records.get(i) for i in batch})
        except (GraphError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise GraphError("STORAGE_CORRUPT") from exc

    def chosen(self, keys):
        if type(keys) is not list:
            _fail("INVALID_ARGUMENT")
        ids, error = [], None
        for key in keys:
            try:
                ids.append(_key(key, self.graph_id))
            except GraphError as exc:
                error = exc
                break
        self.fetch(ids)
        if any(self.cache[i] is None for i in ids):
            _fail("ENTITY_NOT_FOUND")
        if error is not None:
            raise error
        return set(ids)

    def closure(self, ids):
        chosen, pending = set(ids), set(ids)
        while pending:
            self.fetch(pending)
            extra = set()
            for i in pending:
                r = self.cache[i]
                if r is None:
                    _fail()
                if r["kind"] == "edge":
                    extra.update((r["src"], r["dst"]))
            pending = extra - chosen
            chosen.update(pending)
        if len(chosen) > self.meta["entityCount"]:
            _fail()
        return [self.cache[i] for i in sorted(chosen)]

    def partial(self, ids, scope_id, scope_version):
        if not _scalar(scope_id) or not scope_id or not _scalar(scope_version) or not scope_version:
            _fail("INVALID_ARGUMENT")
        rows = self.closure(ids)
        wire = dict(self.wire, payloadKind="partialGraph", entities=rows,
                    scope={"kind": "scoped", "scopeId": scope_id, "scopeVersion": scope_version,
                           "coverage": "complete"})
        try:
            snapshot = decode_query(_dump(wire), trusted_embedded=True)
            if wire["domainSchema"] is not None and snapshot.validate_schema()["status"] == "invalid":
                _fail()
            return snapshot
        except (GraphError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise GraphError("STORAGE_CORRUPT") from exc

    def result(self, value):
        # Context describes the authoritative query source, not a full payload.
        return {"value": value, "context": {"graphId": self.graph_id, "revision": self.meta["revision"],
                "scope": {"kind": "full"}, "payloadKind": "fullGraph",
                "domainSchema": self.meta["domainSchema"], "completeness": "complete"}}

    def lookup(self, key):
        i = _key(key, self.graph_id)
        self.fetch([i])
        selected = self.partial({i} if self.cache[i] is not None else set(), "indexed", "1")
        if self.cache[i] is None:
            return self.result({"status": "absent"})
        return self.result(selected.lookup(i)["value"])

    def candidates(self, name, query):
        """Only internal query shapes; no client-supplied Mongo operators."""
        try:
            rows = self.unit.find(name, {"graphId": self.graph_id, **query})
            ids = set()
            for row in rows:
                i = identifier(row["id"])
                if i in ids:
                    _fail()
                self._record(name, row, {i})
                ids.add(i)
            return ids
        except (GraphError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise GraphError("STORAGE_CORRUPT") from exc

    def adjacency(self, key, direction, edge_filter, entity_filter):
        _hop({"direction": direction, "edgeFilter": edge_filter, "entityFilter": entity_filter})
        i = next(iter(self.chosen([key])))
        ids = {i}
        name = _collection(self.layout, "edge")
        if direction in ("out", "both"):
            ids |= self.candidates(name, {"src": i, "kind": "edge"})
        if direction in ("in", "both"):
            ids |= self.candidates(name, {"dst": i, "kind": "edge"})
        snapshot = self.partial(ids, "indexed", "1")
        # Closure may contain other edges incident to i. They also satisfy the
        # exact incidence predicate and were included by the indexed query.
        return self.result(snapshot.adjacency(i, direction, edge_filter=edge_filter,
                                              entity_filter=entity_filter)["value"])

    def select(self, filter):
        predicate = _filter(filter, observation=True)
        kind = filter.get("kind")
        type_value = filter.get("attrsEq", {}).get("type")
        ids = set()
        for name in (("entities",) if self.layout == "C" else ("vertices", "edges")):
            if kind is not None and name != _collection(self.layout, kind):
                continue
            query = {} if kind is None else {"kind": kind}
            if type(type_value) is str:
                # A reserved-key map is encoded as a tagged list, so include
                # all such maps as conservative candidates. Mongo array
                # matching also yields false positives; native predicate wins.
                ids |= self.candidates(name, query | {"$or": [
                    {"attrs.type": type_value}, {"attrs." + _field("$agraph"): "map"}]})
            else:
                ids |= self.candidates(name, query)
        snapshot = self.partial(ids, "indexed", "1")
        return self.result({"matches": [r for r in snapshot.entities if r["id"] in ids and predicate(r)],
                            "unknownIds": []})



def _candidate(graph_id, profile, schema=None, snapshot=None):
    # This candidate is not registered or exposed as an independent authority.
    # Only the database transaction can publish it.
    core = object.__new__(AGraph)
    core.__dict__.update(_id=graph_id, _profile=profile, _storage_candidate=True,
                         _entity_id_generator=_uuid_candidate, _allocating=False,
                         _creation_defaults=None, _schema_bound=False,
                         _records={}, _ledger={}, _revision="0")
    if snapshot is not None:
        wire = _parse(snapshot.to_json())
        core._records = {r["id"]: r for r in snapshot.entities}
        core._ledger = {r["id"]: r["kind"] for r in wire["allocationLedger"]["entries"]}
        core._revision = snapshot.revision
    owner = object.__new__(TransactionalGraph)
    owner._TransactionalGraph__core = core
    owner._TransactionalGraph__schema = schema
    owner._TransactionalGraph__contracts = {} if schema is None else {
        (schema.ref["id"], schema.ref["version"]): schema.to_json()}
    owner._TransactionalGraph__busy = False
    return core, owner


def _commands(operations):
    if type(operations) is not list:
        _fail("INVALID_ARGUMENT")
    out = []
    for operation in operations:
        if type(operation) is not dict or type(operation.get("op")) is not str or operation["op"] not in _OP_FIELDS:
            _fail("INVALID_ARGUMENT")
        op = operation["op"]
        required, optional = _OP_FIELDS[op]
        fields = set(operation) - {"op"}
        if not required <= fields <= required | optional:
            _fail("INVALID_ARGUMENT")
        out.append((op, _value({k: v for k, v in operation.items() if k != "op"})))
    return out


def _stage(owner, commands, base):
    tx = owner.begin_transaction(base_revision=base)
    values = [getattr(tx, op)(**args).value for op, args in commands]
    result = tx.commit()
    return result, values


def _export(core, owner, schema):
    _validate_candidate(core, schema, "storage")
    return (decode(encode(core, checkpoint=True)) if schema is None else
            decode_typed(encode_typed(owner, checkpoint=True, embed_schema=True), trusted_embedded=True))


def _persist(unit, meta, rows, old_meta=None, old_rows=None):
    if old_meta is None:
        unit.insert_one("graphs", meta)
        old_rows = {name: {} for name in _COLLECTIONS}
    elif not unit.replace_one("graphs", {"_id": meta["_id"], "revision": old_meta["revision"],
                                        "layout": old_meta["layout"]}, meta):
        _fail("REVISION_CONFLICT")
    for name in _COLLECTIONS:
        before, after = old_rows[name], rows[name]
        for key in before.keys() - after.keys():
            if name == "allocated_ids":
                _fail("INTERNAL_ERROR")
            unit.delete_one(name, {"_id": before[key]["_id"]})
        for key, record in after.items():
            if key not in before:
                unit.insert_one(name, record)
            elif record != before[key]:
                if name == "allocated_ids":
                    _fail("INTERNAL_ERROR")
                if not unit.replace_one(name, {"_id": before[key]["_id"]}, record):
                    _fail("STORAGE_CORRUPT")


class GraphStorageAdapter:
    """Server-side storage authority. Backend must provide atomic snapshot transactions."""

    def __init__(self, backend, *, query_mode="verified"):
        if type(query_mode) is not str or query_mode not in ("verified", "indexed"):
            _fail("INVALID_ARGUMENT")
        self._backend, self._query_mode = backend, query_mode

    def create_graph(self, graph_id, *, layout="C", profile="initial-general", registry=None,
                     schema_ref=None, operations=None):
        graph_id, layout = identifier(graph_id), _layout(layout)
        if profile not in _PROFILES:
            _fail("UNSUPPORTED_FEATURE")
        if schema_ref is None:
            if registry is not None:
                _fail("INVALID_ARGUMENT")
            schema = None
        else:
            if type(registry) is not SchemaRegistry:
                _fail("INVALID_ARGUMENT")
            schema = registry.resolve(schema_ref)
        commands = _commands([] if operations is None else operations)

        def work(unit):
            if unit.find_one("graphs", {"_id": graph_id}) is not None:
                _fail("DUPLICATE_GRAPH_ID")
            if any(unit.find(name, {"graphId": graph_id}) for name in _COLLECTIONS):
                _fail()
            if schema is not None:
                definition = {"_id": schema.ref, "definition": schema.to_json()}
                existing = unit.find_one("schemas", {"_id": schema.ref})
                if existing is None:
                    unit.insert_one("schemas", definition)
                elif existing != definition:
                    _fail("SCHEMA_VERSION_CONFLICT")
            core, owner = _candidate(graph_id, profile, schema)
            _, values = _stage(owner, commands, "0")
            snapshot = _export(core, owner, schema)
            _persist(unit, *_physical(snapshot, layout))
            return SimpleNamespace(graphId=graph_id, revision=snapshot.revision, values=values)
        return self._backend.transact(work, write=True)

    def load_checkpoint(self, graph_id):
        """Privileged backup/validation representation, including retired IDs."""
        graph_id = identifier(graph_id)
        return self._backend.transact(lambda unit: _read(unit, graph_id)[0])

    def load_graph(self, graph_id):
        """Detached read-only observation; never export the ledger to clients."""
        wire = _parse(self.load_checkpoint(graph_id).to_json())
        wire["payloadKind"] = "fullGraph"
        for key in _CHECKPOINT:
            wire.pop(key)
        return decode_query(_dump(wire), trusted_embedded=True)

    def load_entity(self, graph_id, key):
        if self._query_mode == "indexed":
            graph_id = identifier(graph_id)
            return self._backend.transact(lambda unit: _IndexedReader(unit, graph_id).lookup(key))
        return self.load_graph(graph_id).lookup(key)

    def load_partial_graph(self, graph_id, keys, *, scope_id, scope_version):
        if self._query_mode == "indexed":
            graph_id = identifier(graph_id)
            def work(unit):
                reader = _IndexedReader(unit, graph_id)
                return reader.partial(reader.chosen(keys), scope_id, scope_version)
            return self._backend.transact(work)
        return self.load_graph(graph_id).extract_subgraph(keys, scope_id=scope_id, scope_version=scope_version)

    def load_adjacency(self, graph_id, key, direction, *, edge_filter=None, entity_filter=None):
        if edge_filter is None:
            edge_filter = {}
        if entity_filter is None:
            entity_filter = {}
        if self._query_mode == "indexed":
            graph_id = identifier(graph_id)
            return self._backend.transact(lambda unit: _IndexedReader(unit, graph_id).adjacency(
                key, direction, edge_filter, entity_filter))
        return self.load_graph(graph_id).adjacency(key, direction, edge_filter=edge_filter, entity_filter=entity_filter)

    def select_entities(self, graph_id, filter=None):
        if filter is None:
            filter = {}
        _filter(filter)
        # General/nonselective scans retain complete validation.
        if self._query_mode == "indexed" and ("kind" in filter or
                type(filter.get("attrsEq", {}).get("type")) is str):
            graph_id = identifier(graph_id)
            return self._backend.transact(lambda unit: _IndexedReader(unit, graph_id).select(filter))
        return self.load_graph(graph_id).select(filter)

    def get_revision(self, graph_id):
        return self.load_checkpoint(graph_id).revision

    def commit(self, graph_id, operations, *, expected_revision):
        graph_id, base = identifier(graph_id), _revision(expected_revision)
        commands = _commands(operations)

        def work(unit):
            snap, old_meta, old_rows = _read(unit, graph_id)
            if snap.revision != base:
                _fail("REVISION_CONFLICT")
            schema = getattr(snap, "_schema", None)
            core, owner = _candidate(graph_id, old_meta["structuralProfile"], schema, snap)
            result, values = _stage(owner, commands, base)
            if result.changed:
                new = _export(core, owner, schema)
                _persist(unit, *_physical(new, old_meta["layout"]), old_meta, old_rows)
            return SimpleNamespace(graphId=graph_id, baseRevision=base, revision=result.revision,
                                   changed=result.changed, values=values)
        return self._backend.transact(work, write=True)

    def change_layout(self, graph_id, layout, *, expected_revision):
        graph_id, layout = identifier(graph_id), _layout(layout)
        base = _revision(expected_revision)

        def work(unit):
            snap, old_meta, old_rows = _read(unit, graph_id)
            if snap.revision != base:
                _fail("REVISION_CONFLICT")
            changed = old_meta["layout"] != layout
            if changed:
                _persist(unit, *_physical(snap, layout), old_meta, old_rows)
            return SimpleNamespace(graphId=graph_id, revision=base, changed=changed, layout=layout)
        return self._backend.transact(work, write=True)
