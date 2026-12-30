"""Opt-in P4 synchronous local transactional authority."""
from types import SimpleNamespace

if __package__:
    from .agraph import AGraph, GraphError, _DEFAULT, _binding, _equal, _graph_reference_types, _scalar, _shape
    from .schema import SchemaRegistry, validate_graph
else:
    from agraph import AGraph, GraphError, _DEFAULT, _binding, _equal, _graph_reference_types, _scalar, _shape
    from schema import SchemaRegistry, validate_graph


class DomainError(GraphError):
    """Detached diagnostics from a rejected final domain validation."""

    def __init__(self, schema, issues, stage):
        code = "SCHEMA_VIOLATION" if any(i["code"] == "SCHEMA_VIOLATION" for i in issues) else "CARDINALITY_VIOLATION"
        super().__init__(code)
        self.schema = schema.ref
        self.issues = [dict(i, stage=stage) for i in issues]


def _fork(core, schema):
    # Records are immutable internally; every Core write replaces its map/record.
    candidate = object.__new__(AGraph)
    candidate.__dict__ = core.__dict__.copy()
    candidate._records = core._records.copy()
    candidate._ledger = core._ledger.copy()
    candidate._schema_bound = schema is not None
    candidate._creation_defaults = None if schema is None else schema.materialize_defaults
    return candidate


def _validate_candidate(candidate, schema, stage):
    if candidate.validate().value["status"] != "valid":
        raise GraphError("INTERNAL_ERROR")
    if schema is not None:
        result = validate_graph(candidate, schema)
        if result["issues"]:
            raise DomainError(schema, result["issues"], stage)


def _schema_from(registry, ref):
    if type(registry) is not SchemaRegistry:
        raise GraphError("INVALID_ARGUMENT")
    return SchemaRegistry.resolve(registry, ref)


def _check_source(schema, source_ref):
    if source_ref is _DEFAULT:
        return
    if source_ref is not None:
        _shape(source_ref, {"id", "version"})
        if set(source_ref) != {"id", "version"} or any(not _scalar(v) or not v for v in source_ref.values()):
            raise GraphError("INVALID_ARGUMENT")
    if source_ref != (None if schema is None else schema.ref):
        raise GraphError("SCHEMA_VERSION_CONFLICT")


def _assert_new_contract(source, target):
    if source is not None and source.ref == target.ref and source.to_json() != target.to_json():
        raise GraphError("SCHEMA_VERSION_CONFLICT")


def _type_target(record, target, definition):
    if not _scalar(target) or not target:
        raise GraphError("SCHEMA_VIOLATION")
    declaration = definition["types"].get(target)
    if declaration is None or declaration["kind"] != record["kind"]:
        raise GraphError("SCHEMA_VIOLATION")


def _authorize_change(schema, record, target):
    if schema is None:
        raise GraphError("UNSUPPORTED_FEATURE")
    definition = schema.definition
    _type_target(record, target, definition)
    old = record["attrs"].get("type")
    if old == target:
        return
    if definition["typeChanges"] != "allow":
        raise GraphError("SCHEMA_VIOLATION")
    if old is None:
        if "type" in record["attrs"] or definition["typePolicy"] != "optional":
            raise GraphError("SCHEMA_VIOLATION")
    elif type(old) is not str or old not in definition["types"] or definition["types"][old]["kind"] != record["kind"]:
        raise GraphError("SCHEMA_VIOLATION")
    if "typeTransitions" in definition and {"from": old, "to": target} not in definition["typeTransitions"]:
        raise GraphError("SCHEMA_VIOLATION")


def _mapping(source, target, mapping):
    if type(mapping) is not list:
        raise GraphError("INVALID_ARGUMENT")
    source_def, target_def = source.definition, target.definition
    allowed = set()
    for pair in mapping:
        _shape(pair, {"from", "to"})
        if set(pair) != {"from", "to"}:
            raise GraphError("INVALID_ARGUMENT")
        a, b = pair["from"], pair["to"]
        if (a is not None and (not _scalar(a) or not a)) or not _scalar(b) or not b:
            raise GraphError("INVALID_ARGUMENT")
        if a == b or b not in target_def["types"] or (a is None and source_def["typePolicy"] != "optional"):
            raise GraphError("SCHEMA_VIOLATION")
        if a is not None and (a not in source_def["types"] or source_def["types"][a]["kind"] != target_def["types"][b]["kind"]):
            raise GraphError("SCHEMA_VIOLATION")
        if (a, b) in allowed:
            raise GraphError("INVALID_ARGUMENT")
        allowed.add((a, b))
    return frozenset(allowed)


def _publish(core, candidate, base, value, schema_changed=False):
    core._mutation(base)
    changed = schema_changed or not _equal(core._records, candidate._records) or core._ledger != candidate._ledger
    return core._commit(candidate._records if changed else core._records,
                        candidate._ledger if changed else core._ledger, value, changed=changed)


_READS = ("get_entity", "has_entity", "select_entities", "out_edges", "in_edges",
          "neighbors", "inspect_endpoints")
_WRITES = ("add_vertex", "add_edge", "update_attributes", "set_attribute",
           "remove_attribute", "remove_entity")


class TransactionalGraph:
    """Single local authority. P1 AGraph remains a separate untyped profile."""

    def __init__(self, **options):
        self.__core = AGraph.create(**options)
        self.__schema = None
        self.__contracts = {}
        self.__busy = False

    @classmethod
    def create(cls, **options):
        return cls(**options)

    @staticmethod
    def describe_capabilities():
        result = AGraph.describe_capabilities()
        result["features"] = ["typed-schema", "transactions"]
        result["operations"] += ["BeginTransaction", "Commit", "Rollback", "ActivateSchema", "ChangeType", "BeginMigration", "MapType"]
        return result

    def info(self):
        read = self.__core.info()
        read.value["schema"] = None if self.__schema is None else self.__schema.ref
        read.value["capabilities"] = self.describe_capabilities()
        return read

    def validate(self):
        read = self.__core.validate()
        if self.__schema is not None and read.value["status"] == "valid":
            report = validate_graph(self.__core, self.__schema)
            read.value["schemaIssues"] = report["issues"]
            read.value["checked"].append("active-schema")
            if report["issues"]:
                read.value["status"] = "invalid"
        return read

    def validate_schema(self, schema):
        return validate_graph(self.__core, schema)

    def _exclusive(self, work):
        if self.__busy:
            raise GraphError("INVALID_ARGUMENT")
        self.__busy = True
        try:
            return work()
        finally:
            self.__busy = False

    @_binding
    def begin_transaction(self, *, base_revision=_DEFAULT):
        def work():
            self.__core._expected(base_revision)
            self.__core._mutation(base_revision)
            return Transaction(self, self.__core, self.__schema, _TOKEN)
        return self._exclusive(work)

    def __check_contract(self, target):
        key = (target.ref["id"], target.ref["version"])
        known = self.__contracts.get(key)
        if known is not None and known != target.to_json():
            raise GraphError("SCHEMA_VERSION_CONFLICT")

    def __remember_contract(self, schema):
        self.__contracts[(schema.ref["id"], schema.ref["version"])] = schema.to_json()

    @_binding
    def activate_schema(self, registry, ref, *, expected_revision=_DEFAULT, source_ref=_DEFAULT):
        def work():
            self.__core._expected(expected_revision)
            self.__core._mutation(expected_revision)
            _check_source(self.__schema, source_ref)
            schema = _schema_from(registry, ref)
            _assert_new_contract(self.__schema, schema)
            self.__check_contract(schema)
            if self.__schema is not None and self.__schema.ref != schema.ref and source_ref is _DEFAULT:
                raise GraphError("UNSUPPORTED_FEATURE")
            candidate = _fork(self.__core, None)
            _validate_candidate(candidate, schema, "activate")
            result = _publish(self.__core, candidate, self.__core._revision,
                              {"schema": schema.ref}, self.__schema is None or self.__schema.ref != schema.ref)
            self.__schema = schema
            self.__remember_contract(schema)
            return result
        return self._exclusive(work)

    @_binding
    def change_type(self, key, target_type, patch=_DEFAULT, *, expected_revision=_DEFAULT):
        def work():
            if self.__schema is None:
                raise GraphError("UNSUPPORTED_FEATURE")
            base = self.__core._revision
            candidate = _fork(self.__core, self.__schema)
            staged = candidate._patch_attributes(key, {} if patch is _DEFAULT else patch,
                        expected_revision, target_type, lambda record, target: _authorize_change(self.__schema, record, target))
            _validate_candidate(candidate, self.__schema, "commit")
            return _publish(self.__core, candidate, base, staged.value)
        return self._exclusive(work)

    @_binding
    def begin_migration(self, registry, ref, *, source_ref, base_revision=_DEFAULT, type_mapping=_DEFAULT):
        def work():
            self.__core._expected(base_revision)
            self.__core._mutation(base_revision)
            _check_source(self.__schema, source_ref)
            if self.__schema is None:
                raise GraphError("UNSUPPORTED_FEATURE")
            target = _schema_from(registry, ref)
            _assert_new_contract(self.__schema, target)
            self.__check_contract(target)
            if self.__schema.ref == target.ref:
                raise GraphError("INVALID_ARGUMENT")
            allowed = _mapping(self.__schema, target, [] if type_mapping is _DEFAULT else type_mapping)
            return Transaction(self, self.__core, target, _TOKEN, migration=allowed)
        return self._exclusive(work)

    def _finish_migration(self, schema, candidate, base):
        # Called only under the authority's exclusive synchronous publication boundary.
        self.__check_contract(schema)
        result = _publish(self.__core, candidate, base, {"schema": schema.ref}, True)
        self.__schema = schema
        self.__remember_contract(schema)
        return result

    def _read_operation(self, name, args, kwargs):
        return getattr(self.__core, name)(*args, **kwargs)

    def _direct_operation(self, name, args, kwargs):
        def work():
            base = self.__core._revision
            candidate = _fork(self.__core, self.__schema)
            # Core performs the original per-call shape/ID/revision checks.
            staged = getattr(candidate, name)(*args, **kwargs)
            _validate_candidate(candidate, self.__schema, "commit")
            return _publish(self.__core, candidate, base, staged.value)
        return self._exclusive(work)

    def content_equals(self, other, *, compare_local_ids=False):
        if type(other) is not TransactionalGraph:
            raise GraphError("INVALID_ARGUMENT")
        return self.__core.content_equals(other.__core, compare_local_ids=compare_local_ids)

    def reconnect_edge(self, *args, **kwargs):
        raise GraphError("UNSUPPORTED_FEATURE")


_TOKEN = object()


class Transaction:
    """Private candidate, with an explicit one-way lifecycle."""

    def __init__(self, owner, core, schema, token=None, *, migration=None):
        if token is not _TOKEN:
            raise GraphError("INVALID_ARGUMENT")
        self.__owner = owner
        self.__core = core
        self.__schema = schema
        self.__candidate = _fork(core, schema)
        self.__base = core._revision
        self.__id = core._id
        self.__state = "open"
        self.__mapping = migration
        self.__original = core._records.copy() if migration is not None else None
        self.__mapped = set()

    @property
    def state(self):
        return self.__state

    def __require_open(self):
        if self.__state != "open":
            raise GraphError("TRANSACTION_ABORTED" if self.__state == "aborted" else "TRANSACTION_CLOSED")

    def __finish(self, state):
        self.__state = state
        self.__candidate = None
        self.__schema = None
        self.__core = None
        self.__mapping = None
        self.__original = None
        self.__mapped.clear()

    def __run(self, work):
        self.__require_open()
        def guarded():
            try:
                return work()
            except Exception:
                self.__finish("aborted")
                raise
        return self.__owner._exclusive(guarded)

    def _operation(self, name, args, kwargs, read):
        def work():
            if "expected_revision" in kwargs:
                raise GraphError("INVALID_ARGUMENT")
            result = getattr(self.__candidate, name)(*args, **kwargs)
            if read:
                context = dict(result.context)
                context.pop("revision")
                context.update(baseRevision=self.__base, staged=True)
                return SimpleNamespace(status="staged", value=result.value, context=context)
            return SimpleNamespace(status="staged", graphId=self.__id, baseRevision=self.__base,
                                   changed=result.changed, value=result.value)
        return self.__run(work)

    def __change(self, key, target_type, patch=_DEFAULT, *, migration=False):
        def authorize(record, target):
            if not migration:
                _authorize_change(self.__schema, record, target)
                return
            original = self.__original.get(record["id"])
            _type_target(record, target, self.__schema.definition)
            if original is None or record["id"] in self.__mapped:
                raise GraphError("SCHEMA_VIOLATION")
            old = original["attrs"].get("type")
            if old != record["attrs"].get("type") or (old, target) not in self.__mapping:
                raise GraphError("SCHEMA_VIOLATION")
        if (self.__mapping is not None) != migration or self.__schema is None:
            raise GraphError("UNSUPPORTED_FEATURE")
        result = self.__candidate._patch_attributes(key, {} if patch is _DEFAULT else patch,
                                                   _DEFAULT, target_type, authorize)
        if migration:
            self.__mapped.add(result.value["id"])
        return SimpleNamespace(status="staged", graphId=self.__id, baseRevision=self.__base,
                               changed=result.changed, value=result.value)

    def change_type(self, *args, **kwargs):
        def work():
            if "migration" in kwargs:
                raise GraphError("INVALID_ARGUMENT")
            try:
                from inspect import signature
                signature(self.__change).bind(*args, **kwargs)
            except TypeError as exc:
                raise GraphError("INVALID_ARGUMENT") from exc
            return self.__change(*args, **kwargs)
        return self.__run(work)

    def map_type(self, *args, **kwargs):
        def work():
            if "migration" in kwargs:
                raise GraphError("INVALID_ARGUMENT")
            try:
                from inspect import signature
                signature(self.__change).bind(*args, **kwargs, migration=True)
            except TypeError as exc:
                raise GraphError("INVALID_ARGUMENT") from exc
            return self.__change(*args, **kwargs, migration=True)
        return self.__run(work)

    def commit(self, *args, **kwargs):
        def work():
            if args or kwargs:
                raise GraphError("INVALID_ARGUMENT")
            self.__core._mutation(self.__base)
            _validate_candidate(self.__candidate, self.__schema, "commit")
            if self.__mapping is None:
                result = _publish(self.__core, self.__candidate, self.__base,
                                  {"schema": None if self.__schema is None else self.__schema.ref})
            else:
                result = self.__owner._finish_migration(self.__schema, self.__candidate, self.__base)
            self.__finish("closed")
            return result
        return self.__run(work)

    def rollback(self, *args, **kwargs):
        def work():
            if args or kwargs:
                raise GraphError("INVALID_ARGUMENT")
            self.__finish("closed")
            return SimpleNamespace(status="rolledBack", graphId=self.__id, baseRevision=self.__base)
        return self.__run(work)


def _authority_method(name, read):
    def method(self, *args, **kwargs):
        operation = self._read_operation if read else self._direct_operation
        return operation(name, args, kwargs)
    method.__name__ = name
    return method


def _transaction_method(name, read):
    def method(self, *args, **kwargs):
        return self._operation(name, args, kwargs, read)
    method.__name__ = name
    return method


for _name in _READS + _WRITES:
    setattr(TransactionalGraph, _name, _authority_method(_name, _name in _READS))
    setattr(Transaction, _name, _transaction_method(_name, _name in _READS))

_graph_reference_types.add(TransactionalGraph)


def capture_transaction_ledger(graph):
    """Detached local test/adapter evidence, never a public network query."""
    if type(graph) is not TransactionalGraph:
        raise GraphError("INVALID_ARGUMENT")
    return [{"id": i, "kind": k} for i, k in sorted(graph._TransactionalGraph__core._ledger.items())]

def capture_active_schema(graph):
    """Trusted local codec access to the immutable active contract."""
    if type(graph) is not TransactionalGraph:
        raise GraphError("INVALID_ARGUMENT")
    return graph._TransactionalGraph__schema
