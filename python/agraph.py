"""In-memory graph, initial structural subset."""
from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

_DEFAULT = object()
_graph_ids = set()
_MAX_ID_CANDIDATES = 16


class GraphError(ValueError):
    pass


def identifier(value):
    if not isinstance(value, str) or not value or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise GraphError("INVALID_ID")
    return value


def _uuid_candidate():
    return str(uuid4())


def _automatic_id(generator, is_allocated):
    """Select an unallocated candidate without changing committed state."""
    for _ in range(_MAX_ID_CANDIDATES):
        try:
            candidate = identifier(generator())
        except Exception as exc:
            # A broken trusted generator cannot provide a safe candidate.
            raise GraphError("ID_ALLOCATION_FAILED") from exc
        if not is_allocated(candidate):
            return candidate
    raise GraphError("ID_ALLOCATION_FAILED")


class AGraph:
    @staticmethod
    def describe_capabilities():
        return dict(apiVersion="0.1.0", implementationVersion="0.1.0-dev",
                    profiles=["initial-general", "vertex-only"], valueProfiles=[],
                    features=[], operations=['CreateGraph', 'DescribeCapabilities', 'GetGraphInfo', 'AddVertex', 'AddEdge', 'GetEntity', 'ContainsEntity', 'RemoveEntity', 'SelectEntities', 'InspectEndpoints', 'Validate'])

    def inspect_endpoints(self, key):
        edge = self._records.get(identifier(key))
        if not edge:
            raise GraphError("ENTITY_NOT_FOUND")
        if edge["kind"] != "edge":
            raise GraphError("INVALID_ENTITY_KIND")
        return self._read(dict(source=self._records[edge["src"]],
                               destination=self._records[edge["dst"]]))

    @classmethod
    def create(cls, *, graph_id=_DEFAULT, profile="initial-general",
               graph_id_generator=_uuid_candidate, entity_id_generator=_uuid_candidate):
        """Generator callbacks are trusted synchronous local configuration."""
        return cls(graph_id, profile, graph_id_generator=graph_id_generator,
                   entity_id_generator=entity_id_generator)

    def __init__(self, graph_id, profile, *, graph_id_generator=_uuid_candidate,
                 entity_id_generator=_uuid_candidate):
        if profile not in ("initial-general", "vertex-only"):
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
        self._records = {}
        self._ledger = {}
        self._revision = str(uuid4())
        _graph_ids.add(self._id)

    def _read(self, value):
        return SimpleNamespace(value=deepcopy(value), context=dict(
            graphId=self._id, revision=self._revision, scope={"kind": "full"},
            completeness="complete"))

    def info(self):
        edges = sum(r["kind"] == "edge" for r in self._records.values())
        return self._read(dict(profile=self._profile, valueProfile="portable-v1",
                               schema=None, entityCount=len(self._records),
                               vertexCount=len(self._records)-edges, edgeCount=edges))

    def select_entities(self, *, order=None):
        records = list(self._records.values())
        if order == 'id-asc':
            records.sort(key=lambda r: r['id'])
        elif order is not None:
            raise GraphError('INVALID_ARGUMENT')
        return self._read(records)

    def get_entity(self, key):
        return self._read(self._records.get(identifier(key)))

    def has_entity(self, key):
        return self._read(identifier(key) in self._records)

    def _commit(self, records, ledger, value):
        result = SimpleNamespace(graphId=self._id, baseRevision=self._revision,
                                 revision=str(uuid4()), changed=True, value=deepcopy(value))
        self._records, self._ledger, self._revision = records, ledger, result.revision
        return result

    def add_vertex(self, attrs=_DEFAULT, *, id=_DEFAULT):
        return self._add(id, attrs, {})

    def add_edge(self, src, dst, attrs=_DEFAULT, *, id=_DEFAULT):
        return self._add(id, attrs, dict(src=identifier(src), dst=identifier(dst)))

    def _add(self, key, attrs, endpoints):
        if self._allocating:
            raise GraphError("INVALID_ARGUMENT")
        if key is _DEFAULT:
            self._allocating = True
            try:
                key = _automatic_id(self._entity_id_generator, lambda i: i in self._ledger)
            finally:
                self._allocating = False
        else:
            key = identifier(key)
            if key in self._records:
                raise GraphError("DUPLICATE_ENTITY_ID")
            if key in self._ledger:
                raise GraphError("ENTITY_ID_REUSED")
        if key in endpoints.values():
            raise GraphError("UNSUPPORTED_FEATURE")
        for target in endpoints.values():
            record = self._records.get(target)
            if not record or (self._profile == "vertex-only" and record["kind"] != "vertex"):
                raise GraphError("INVALID_ENDPOINT")
        if attrs is _DEFAULT:
            attrs = {}
        if type(attrs) is not dict:
            raise GraphError("INVALID_ATTRIBUTE_VALUE")
        if attrs:
            raise GraphError("UNSUPPORTED_FEATURE")
        if endpoints and any(r.get("src") == endpoints["src"] and r["dst"] == endpoints["dst"]
                             for r in self._records.values()):
            raise GraphError("DUPLICATE_EDGE")
        kind = "edge" if endpoints else "vertex"
        record = dict(id=key, kind=kind, attrs={}, **endpoints)
        return self._commit(self._records | {key: record}, self._ledger | {key: kind}, record)

    def remove_entity(self, key):
        if self._allocating:
            raise GraphError("INVALID_ARGUMENT")
        if identifier(key) not in self._records:
            raise GraphError("ENTITY_NOT_FOUND")
        deleted = {key}
        # Edges always follow their endpoints in insertion order.
        for i, r in self._records.items():
            if r.get("src") in deleted or r.get("dst") in deleted:
                deleted.add(i)
        remaining = {i: r for i, r in self._records.items() if i not in deleted}
        return self._commit(remaining, self._ledger, {"deletedIds": sorted(deleted)})

    def validate(self):
        seen, pairs, violations = set(), set(), []
        for i, r in self._records.items():
            if i != r["id"] or self._ledger.get(i) != r["kind"]:
                violations.append("identity")
            if r["kind"] == "edge":
                pair = r["src"], r["dst"]
                if pair in pairs or not seen.issuperset(pair):
                    violations.append("incidence")
                if self._profile == "vertex-only" and any(self._ledger.get(k) != "vertex" for k in pair):
                    violations.append("profile")
                pairs.add(pair)
            seen.add(i)
        return self._read(dict(status="invalid" if violations else "valid",
                               checked=["identity", "incidence", "profile"],
                               violations=violations, unknownChecks=[]))

