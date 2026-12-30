"""AGraph in-memory P1 core (single synchronous local authority)."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import wraps
from inspect import signature
from math import isfinite
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

_DEFAULT = object()
_graph_ids = set()
_graph_reference_types = set()
_MAX_ID_CANDIDATES = 16
_SAFE = 2**53 - 1
_PROFILES = ("initial-general", "vertex-only")
_OPERATIONS = ("CreateGraph", "DescribeCapabilities", "GetGraphInfo", "AddVertex",
               "AddEdge", "GetEntity", "ContainsEntity", "UpdateAttributes",
               "SetAttribute", "RemoveAttribute", "RemoveEntity", "SelectEntities",
               "OutEdges", "InEdges", "Neighbors", "InspectEndpoints", "ContentEquals", "Validate")


class GraphError(ValueError):
    @property
    def code(self):
        return str(self)


AGraphError = GraphError


@dataclass(frozen=True)
class EntityRef:
    graphId: str
    id: str

    def __post_init__(self):
        identifier(self.graphId)
        identifier(self.id)


def _binding(method):
    """Map invalid Python call shapes to the common argument error."""
    sig = signature(method)

    @wraps(method)
    def checked(*args, **kwargs):
        try:
            sig.bind(*args, **kwargs)
        except TypeError as exc:
            raise GraphError("INVALID_ARGUMENT") from exc
        return method(*args, **kwargs)

    return checked


def _scalar(value):
    return type(value) is str and not any(0xD800 <= ord(c) <= 0xDFFF for c in value)


def identifier(value):
    if not _scalar(value) or not value:
        raise GraphError("INVALID_ID")
    return value


def _uuid_candidate():
    return str(uuid4())


def _automatic_id(generator, is_allocated):
    for _ in range(_MAX_ID_CANDIDATES):
        try:
            candidate = identifier(generator())
        except Exception as exc:
            raise GraphError("ID_ALLOCATION_FAILED") from exc
        if not is_allocated(candidate):
            return candidate
    raise GraphError("ID_ALLOCATION_FAILED")


def _utc(value):
    if type(value) is not datetime or type(value.tzinfo) not in (timezone, ZoneInfo):
        raise GraphError("INVALID_ATTRIBUTE_VALUE")
    try:
        utc = value.astimezone(timezone.utc)
        if utc.microsecond % 1000:
            raise ValueError()
        return utc
    except (ValueError, OverflowError) as exc:
        raise GraphError("INVALID_ATTRIBUTE_VALUE") from exc


def date_time(iso):
    """Explicit ISO instant construction; reject sub-ms or invalid instants."""
    import re
    match = type(iso) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.([0-9]+))?(?:Z|[+-][0-9]{2}:[0-9]{2})", iso)
    if not match or any(c != "0" for c in (match.group(1) or "")[3:]):
        raise GraphError("INVALID_ATTRIBUTE_VALUE")
    if not iso.endswith("Z") and (int(iso[-5:-3]) > 23 or int(iso[-2:]) > 59):
        raise GraphError("INVALID_ATTRIBUTE_VALUE")
    try:
        return _utc(datetime.fromisoformat(iso.replace("Z", "+00:00")))
    except (ValueError, OverflowError) as exc:
        raise GraphError("INVALID_ATTRIBUTE_VALUE") from exc


def _value(value, active=None):
    """Admit and detach a portable tree; never call arbitrary conversions."""
    t = type(value)
    if t is EntityRef or t is AGraph or any(t is cls for cls in _graph_reference_types):
        raise GraphError("LOGICAL_REFERENCE_NOT_ALLOWED")
    if value is None or t is bool:
        return value
    if t is int and abs(value) <= _SAFE:
        return value
    if t is float and isfinite(value):
        return value
    if t is str and _scalar(value):
        return value
    if t is datetime:
        return _utc(value)
    if t in (dict, list):
        active = set() if active is None else active
        if id(value) in active:
            raise GraphError("INVALID_ATTRIBUTE_VALUE")
        active.add(id(value))
        try:
            if t is list:
                return [_value(v, active) for v in value]
            if not all(_scalar(k) for k in value):
                raise GraphError("INVALID_ATTRIBUTE_VALUE")
            return {k: _value(v, active) for k, v in value.items()}
        except RecursionError as exc:
            raise GraphError("INVALID_ATTRIBUTE_VALUE") from exc
        finally:
            active.remove(id(value))
    raise GraphError("INVALID_ATTRIBUTE_VALUE")


def _attrs(value):
    if type(value) is not dict:
        raise GraphError("INVALID_ATTRIBUTE_VALUE")
    return _value(value)


def _equal(a, b):
    if type(a) in (int, float) and type(b) in (int, float):
        return a == b
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(_equal(v, b[k]) for k, v in a.items())
    if type(a) is list:
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return a == b


def _keys(value):
    if type(value) is not list or not all(_scalar(k) for k in value):
        raise GraphError("INVALID_ARGUMENT")
    return value


def _shape(value, allowed):
    if type(value) is not dict or any(type(k) is not str or k not in allowed for k in value):
        raise GraphError("INVALID_ARGUMENT")
    return value


def _filter(value, *, observation=False):
    if value is _DEFAULT:
        value = {}
    f = _shape(value, {"kind", "attrsEq", "hasAttrs", "missingAttrs"})
    if "kind" in f and (type(f["kind"]) is not str or f["kind"] not in ("vertex", "edge")):
        raise GraphError("INVALID_ARGUMENT")
    try:
        eq = _attrs(f.get("attrsEq", {}))
    except GraphError as exc:
        raise GraphError("INVALID_ARGUMENT") from exc
    has = _keys(f.get("hasAttrs", []))
    missing = _keys(f.get("missingAttrs", []))
    def predicate(r):
        attrs = r["attrs"]
        partial = observation and r.get("attrsCompleteness") == "partial"
        tests = [("kind" not in f or r["kind"] == f["kind"])]
        tests.extend(_equal(attrs[k], v) if k in attrs else (None if partial else False)
                     for k, v in eq.items())
        tests.extend(True if k in attrs else (None if partial else False) for k in has)
        tests.extend(False if k in attrs else (None if partial else True) for k in missing)
        return False if False in tests else (None if None in tests else True)
    return predicate


def _order(order):
    if type(order) is not str or order not in ("unspecified", "id-asc"):
        raise GraphError("INVALID_ARGUMENT")


class AGraph:
    @staticmethod
    @_binding
    def describe_capabilities():
        return dict(apiVersion="0.1.0", implementationVersion="0.1.0-dev",
                    profiles=list(_PROFILES), valueProfiles=["portable-v1"],
                    features=[], operations=list(_OPERATIONS))

    @classmethod
    @_binding
    def create(cls, *, graph_id=_DEFAULT, profile="initial-general", value_profile="portable-v1",
               graph_id_generator=_uuid_candidate, entity_id_generator=_uuid_candidate):
        return cls(graph_id, profile, value_profile=value_profile,
                   graph_id_generator=graph_id_generator, entity_id_generator=entity_id_generator)

    def __init__(self, graph_id, profile, *, value_profile="portable-v1",
                 graph_id_generator=_uuid_candidate, entity_id_generator=_uuid_candidate):
        if type(profile) is not str or profile not in _PROFILES or type(value_profile) is not str or value_profile != "portable-v1":
            raise GraphError("UNSUPPORTED_FEATURE")
        if not callable(graph_id_generator) or not callable(entity_id_generator):
            raise GraphError("INVALID_ARGUMENT")
        if graph_id is _DEFAULT:
            self._id = _automatic_id(graph_id_generator, _graph_ids.__contains__)
        else:
            self._id = identifier(graph_id)
            if self._id in _graph_ids:
                raise GraphError("DUPLICATE_GRAPH_ID")
        self._profile = profile
        self._entity_id_generator = entity_id_generator
        self._allocating = False
        self._creation_defaults = None
        self._schema_bound = False
        self._records = {}
        self._ledger = {}
        self._revision = "0"
        _graph_ids.add(self._id)

    def _key(self, key):
        if type(key) is EntityRef:
            graph_id, key = key.graphId, key.id
        elif type(key) is dict:
            if not all(type(k) is str for k in key) or set(key) != {"graphId", "id"}:
                raise GraphError("INVALID_ID")
            graph_id, key = identifier(key["graphId"]), identifier(key["id"])
        else:
            return identifier(key)
        if graph_id != self._id:
            raise GraphError("CROSS_GRAPH_REFERENCE")
        return identifier(key)

    def _target(self, key, kind=None):
        record = self._records.get(key)
        if record is None:
            raise GraphError("ENTITY_NOT_FOUND")
        if kind is not None and record["kind"] != kind:
            raise GraphError("INVALID_ENTITY_KIND")
        return record

    def _read(self, value):
        return SimpleNamespace(value=deepcopy(value), context=dict(
            graphId=self._id, revision=self._revision, scope={"kind": "full"},
            completeness="complete"))

    @_binding
    def info(self):
        edges = sum(r["kind"] == "edge" for r in self._records.values())
        return self._read(dict(profile=self._profile, valueProfile="portable-v1", schema=None,
                               capabilities=self.describe_capabilities(),
                               entityCount=len(self._records), vertexCount=len(self._records)-edges,
                               edgeCount=edges))

    @staticmethod
    def _expected(expected):
        if expected is not _DEFAULT and type(expected) is not str:
            raise GraphError("INVALID_ARGUMENT")

    def _mutation(self, expected):
        if self._allocating:
            raise GraphError("INVALID_ARGUMENT")
        if expected is not _DEFAULT and expected != self._revision:
            raise GraphError("REVISION_CONFLICT")

    def _commit(self, records, ledger, value, *, changed=True):
        revision = str(int(self._revision) + 1) if changed else self._revision
        try:
            detached = deepcopy(value)
        except RecursionError as exc:
            raise GraphError("INVALID_ATTRIBUTE_VALUE") from exc
        result = SimpleNamespace(graphId=self._id, baseRevision=self._revision,
                                 revision=revision, changed=changed, value=detached)
        self._records, self._ledger, self._revision = records, ledger, revision
        return result

    def _check_duplicate(self, record, exclude=None):
        if record["kind"] == "edge" and any(
            i != exclude and r["kind"] == "edge" and r["src"] == record["src"]
            and r["dst"] == record["dst"] and _equal(r["attrs"], record["attrs"])
            for i, r in self._records.items()
        ):
            raise GraphError("DUPLICATE_EDGE")

    @_binding
    def add_vertex(self, attrs=_DEFAULT, *, id=_DEFAULT, expected_revision=_DEFAULT):
        self._expected(expected_revision)
        return self._add(id, attrs, {}, expected_revision)

    @_binding
    def add_edge(self, src, dst, attrs=_DEFAULT, *, id=_DEFAULT, expected_revision=_DEFAULT):
        self._expected(expected_revision)
        return self._add(id, attrs, dict(src=self._key(src), dst=self._key(dst)), expected_revision)

    def _add(self, key, attrs, endpoints, expected):
        if key is not _DEFAULT:
            key = identifier(key)
        self._mutation(expected)
        if key is _DEFAULT:
            self._allocating = True
            try:
                key = _automatic_id(self._entity_id_generator, self._ledger.__contains__)
            finally:
                self._allocating = False
        elif key in self._records:
            raise GraphError("DUPLICATE_ENTITY_ID")
        elif key in self._ledger:
            raise GraphError("ENTITY_ID_REUSED")
        if key in endpoints.values():
            raise GraphError("UNSUPPORTED_FEATURE")
        for target in endpoints.values():
            record = self._records.get(target)
            if not record or (self._profile == "vertex-only" and record["kind"] != "vertex"):
                raise GraphError("INVALID_ENDPOINT")
        kind = "edge" if endpoints else "vertex"
        admitted = _attrs({} if attrs is _DEFAULT else attrs)
        if self._creation_defaults is not None:
            admitted = self._creation_defaults(kind, admitted)
        record = dict(id=key, kind=kind, attrs=admitted, **endpoints)
        self._check_duplicate(record)
        return self._commit(self._records | {key: record}, self._ledger | {key: kind}, record)

    @_binding
    def get_entity(self, key):
        return self._read(self._records.get(self._key(key)))

    @_binding
    def has_entity(self, key):
        return self._read(self._key(key) in self._records)

    @_binding
    def update_attributes(self, key, patch, *, expected_revision=_DEFAULT):
        return self._patch_attributes(key, patch, expected_revision)

    def _patch_attributes(self, key, patch, expected_revision, target_type=_DEFAULT, authorize=None):
        self._expected(expected_revision)
        patch = _shape(patch, {"set", "remove"})
        remove = _keys(patch.get("remove", []))
        set_map = patch.get("set", {})
        if type(set_map) is not dict:
            raise GraphError("INVALID_ARGUMENT")
        # Compare only actual string keys: do not invoke custom key equality.
        set_keys = {k for k in set_map if type(k) is str}
        if len(set(remove)) != len(remove) or any(k in set_keys for k in remove):
            raise GraphError("INVALID_ARGUMENT")
        key = self._key(key)
        self._mutation(expected_revision)
        old = self._target(key)
        attrs = _attrs(set_map)
        if any(k not in old["attrs"] for k in remove):
            raise GraphError("ATTRIBUTE_NOT_FOUND")
        if (self._schema_bound or target_type is not _DEFAULT) and ("type" in attrs or "type" in remove):
            raise GraphError("SCHEMA_VIOLATION")
        candidate = {k: v for k, v in old["attrs"].items() if k not in remove} | attrs
        if target_type is not _DEFAULT:
            authorize(old, target_type)
            candidate["type"] = target_type
        if _equal(old["attrs"], candidate):
            return self._commit(self._records, self._ledger, old, changed=False)
        record = old | {"attrs": candidate}
        self._check_duplicate(record, key)
        return self._commit(self._records | {key: record}, self._ledger, record)

    @_binding
    def set_attribute(self, key, name, value, *, expected_revision=_DEFAULT):
        if not _scalar(name):
            raise GraphError("INVALID_ARGUMENT")
        return self.update_attributes(key, {"set": {name: value}}, expected_revision=expected_revision)

    @_binding
    def remove_attribute(self, key, name, *, expected_revision=_DEFAULT):
        return self.update_attributes(key, {"remove": [name]}, expected_revision=expected_revision)

    @_binding
    def remove_entity(self, key, *, expected_revision=_DEFAULT):
        self._expected(expected_revision)
        key = self._key(key)
        self._mutation(expected_revision)
        self._target(key)
        # Follow reverse dependencies to a fixed point; do not rely on insertion order.
        dependents = {}
        for i, r in self._records.items():
            if r["kind"] == "edge":
                for endpoint in (r["src"], r["dst"]):
                    dependents.setdefault(endpoint, set()).add(i)
        deleted, work = {key}, [key]
        while work:
            for i in dependents.get(work.pop(), ()):
                if i not in deleted:
                    deleted.add(i)
                    work.append(i)
        remaining = {i: r for i, r in self._records.items() if i not in deleted}
        return self._commit(remaining, self._ledger, {"deletedIds": sorted(deleted)})

    def _query(self, records, filter, order):
        predicate = _filter(filter)
        _order(order)
        result = [r for r in records if predicate(r)]
        if order == "id-asc":
            result.sort(key=lambda r: r["id"])
        return self._read(result)

    @_binding
    def select_entities(self, filter=_DEFAULT, *, order="unspecified"):
        return self._query(self._records.values(), filter, order)

    def _incidence(self, key, direction, filter, order, neighbors=False):
        predicate = _filter(filter)
        _order(order)
        if type(direction) is not str or direction not in ("out", "in", "both"):
            raise GraphError("INVALID_ARGUMENT")
        key = self._key(key)
        self._target(key)
        selected = {}
        for r in self._records.values():
            if r["kind"] != "edge" or not predicate(r):
                continue
            if direction in ("out", "both") and r["src"] == key:
                item = self._records[r["dst"]] if neighbors else r
                selected[item["id"]] = item
            if direction in ("in", "both") and r["dst"] == key:
                item = self._records[r["src"]] if neighbors else r
                selected[item["id"]] = item
        return self._query(selected.values(), _DEFAULT, order)

    @_binding
    def out_edges(self, key, filter=_DEFAULT, *, order="unspecified"):
        return self._incidence(key, "out", filter, order)

    @_binding
    def in_edges(self, key, filter=_DEFAULT, *, order="unspecified"):
        return self._incidence(key, "in", filter, order)

    @_binding
    def neighbors(self, key, direction, filter=_DEFAULT, *, order="unspecified"):
        return self._incidence(key, direction, filter, order, True)

    @_binding
    def inspect_endpoints(self, key):
        edge = self._target(self._key(key), "edge")
        return self._read(dict(source=self._records[edge["src"]], destination=self._records[edge["dst"]]))

    @_binding
    def content_equals(self, other, *, compare_local_ids=False):
        if type(other) is not AGraph or type(compare_local_ids) is not bool:
            raise GraphError("INVALID_ARGUMENT")
        if self._id != other._id and not compare_local_ids:
            raise GraphError("INCOMPARABLE_ID_SPACE")
        return _equal(self._records, other._records)

    def reconnect_edge(self, *args, **kwargs):
        raise GraphError("UNSUPPORTED_FEATURE")

    def begin_transaction(self, *args, **kwargs):
        raise GraphError("UNSUPPORTED_FEATURE")

    @_binding
    def validate(self):
        checks = ["metadata", "identity", "incidence", "profile", "values",
                  "duplicate-edge", "ledger", "dependency-dag", "adjacency-derived"]
        violations = set()
        try:
            identifier(self._id)
            if self._profile not in _PROFILES or (self._id not in _graph_ids and
                    not getattr(self, "_storage_candidate", False)) or not (
                type(self._revision) is str and self._revision.isascii() and self._revision.isdecimal()
            ):
                violations.add("metadata")
        except GraphError:
            violations.add("metadata")
        for k, kind in self._ledger.items():
            try:
                identifier(k)
                if kind not in ("vertex", "edge"):
                    violations.add("ledger")
            except GraphError:
                violations.add("ledger")
        edges = []
        for k, r in self._records.items():
            try:
                identifier(k)
                kind = r["kind"]
                if r["id"] != k or kind not in ("vertex", "edge") or set(r) != (
                    {"id", "kind", "attrs", "src", "dst"} if kind == "edge" else {"id", "kind", "attrs"}
                ):
                    violations.add("identity")
                if self._ledger.get(k) != kind:
                    violations.add("ledger")
                try:
                    _attrs(r["attrs"])
                except GraphError:
                    violations.add("values")
                if kind == "edge":
                    if any(self._records.get(r[p]) is None for p in ("src", "dst")):
                        violations.add("incidence")
                    elif self._profile == "vertex-only" and any(self._records[r[p]]["kind"] != "vertex" for p in ("src", "dst")):
                        violations.add("profile")
                    if any(e["src"] == r["src"] and e["dst"] == r["dst"] and _equal(e["attrs"], r["attrs"]) for e in edges):
                        violations.add("duplicate-edge")
                    edges.append(r)
            except (GraphError, KeyError, TypeError, RecursionError):
                violations.add("identity")
        # No stored adjacency index; dependencies among Edge entities must be acyclic.
        unknown = []
        if not ({"identity", "incidence"} & violations):
            edge_ids = {e["id"] for e in edges}
            deps = {e["id"]: {e[p] for p in ("src", "dst")} & edge_ids for e in edges}
            reverse = {}
            for e, targets in deps.items():
                for t in targets:
                    reverse.setdefault(t, []).append(e)
            ready = [i for i, d in deps.items() if not d]
            count = 0
            while ready:
                i = ready.pop()
                count += 1
                for dependent in reverse.get(i, ()):
                    deps[dependent].remove(i)
                    if not deps[dependent]:
                        ready.append(dependent)
            if count != len(edges):
                violations.add("dependency-dag")
        else:
            checks.remove("dependency-dag")
            unknown.append("dependency-dag")
        return self._read(dict(status="invalid" if violations else "valid",
                               checked=checks, violations=sorted(violations), unknownChecks=unknown))
