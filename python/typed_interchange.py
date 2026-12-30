"""P4 opt-in schema-aware full Graph/checkpoint codec; never restores authority."""
from dataclasses import dataclass

if __package__:
    from .agraph import GraphError, _scalar
    from .interchange import decode, _parse, _dump, _encode_value, _CHECKPOINT
    from .schema import SchemaRegistry, compile_schema, validate_graph
    from .transaction import TransactionalGraph, capture_active_schema, capture_transaction_ledger, DomainError
else:
    from agraph import GraphError, _scalar
    from interchange import decode, _parse, _dump, _encode_value, _CHECKPOINT
    from schema import SchemaRegistry, compile_schema, validate_graph
    from transaction import TransactionalGraph, capture_active_schema, capture_transaction_ledger, DomainError


def _fail(code="INVALID_PAYLOAD"):
    raise GraphError(code)


def _check_ref(obj):
    if type(obj) is not dict or "domainSchema" not in obj:
        _fail()
    ref = obj["domainSchema"]
    if ref is None:
        if "schemaDefinition" in obj:
            _fail()
        _fail("UNSUPPORTED_FEATURE")
    if type(ref) is not dict or set(ref) != {"id", "version"} or any(not _scalar(v) or not v for v in ref.values()):
        _fail()
    return ref


def _resolve(obj, registry, trusted_embedded):
    ref = _check_ref(obj)
    embedded = None
    if "schemaDefinition" in obj:
        try:
            embedded = compile_schema(_dump(obj["schemaDefinition"]))
        except GraphError as exc:
            _fail("UNSUPPORTED_FEATURE" if exc.code == "UNSUPPORTED_FEATURE" else "INVALID_PAYLOAD")
        if embedded.ref != ref:
            _fail("SCHEMA_VERSION_CONFLICT")
    if registry is not None:
        resolved = SchemaRegistry.resolve(registry, ref)
        if embedded is not None and resolved.to_json() != embedded.to_json():
            _fail("SCHEMA_VERSION_CONFLICT")
        return resolved
    if not trusted_embedded or embedded is None:
        _fail("UNSUPPORTED_FEATURE")
    return embedded


_TOKEN = object()


@dataclass(frozen=True, init=False)
class TypedGraphSnapshot:
    """Detached verified snapshot; schema metadata is never exposed as untyped."""

    _wire: str

    def __init__(self, core, schema, wire, token):
        if token is not _TOKEN:
            _fail("INVALID_ARGUMENT")
        object.__setattr__(self, "_core", core)
        object.__setattr__(self, "_schema", schema)
        object.__setattr__(self, "_wire", wire)

    @property
    def graph_id(self):
        return self._core.graph_id

    @property
    def revision(self):
        return self._core.revision

    @property
    def payload_kind(self):
        return self._core.payload_kind

    @property
    def domain_schema(self):
        return self._schema.ref

    @property
    def schema_definition(self):
        return _parse(self._schema.to_json())

    @property
    def entities(self):
        return self._core.entities

    def get_entity(self, entity_id):
        return self._core.get_entity(entity_id)

    def validate_schema(self, schema):
        return validate_graph(self._core, schema)

    def to_json(self):
        return self._wire


def decode_typed(source, *, registry=None, trusted_embedded=False):
    """Resolve exact contract and validate the complete candidate without mutation.

    Embedded-only trust must be chosen by a caller who has excluded identity
    conflicts in its trust domain. A provided registry is always authoritative.
    """
    if type(trusted_embedded) is not bool or (registry is not None and type(registry) is not SchemaRegistry):
        _fail("INVALID_ARGUMENT")
    obj = _parse(source)
    _check_ref(obj)
    # Reuse the strict legacy Core codec internally. Never expose this projection.
    projection = dict(obj, domainSchema=None)
    projection.pop("schemaDefinition", None)
    core = decode(_dump(projection))
    schema = _resolve(obj, registry, trusted_embedded)
    issues = validate_graph(core, schema)["issues"]
    if issues:
        raise DomainError(schema, issues, "decode")
    payload = _parse(core.to_json())
    payload["domainSchema"] = schema.ref
    if "schemaDefinition" in obj:
        payload["schemaDefinition"] = _parse(schema.to_json())
    canonical = _dump(payload)
    _parse(canonical)
    return TypedGraphSnapshot(core, schema, canonical, _TOKEN)


def encode_typed(graph, *, checkpoint=False, embed_schema=False):
    """Export a committed typed authority or validated typed snapshot."""
    if type(checkpoint) is not bool or type(embed_schema) is not bool:
        _fail("INVALID_ARGUMENT")
    if type(graph) is TypedGraphSnapshot:
        schema = graph._schema
        payload = _parse(graph.to_json())
        if checkpoint and payload["payloadKind"] != "checkpoint":
            _fail("UNSUPPORTED_FEATURE")
        if not checkpoint:
            payload["payloadKind"] = "fullGraph"
            for key in _CHECKPOINT:
                payload.pop(key, None)
    elif type(graph) is TransactionalGraph:
        schema = capture_active_schema(graph)
        if schema is None:
            _fail("UNSUPPORTED_FEATURE")
        if graph.validate().value["status"] != "valid":
            _fail()
        info = graph.info()
        payload = dict(format="agraph-json", formatVersion="1.0", valueProfile="portable-v1",
                       structuralProfile=info.value["profile"], graphId=info.context["graphId"],
                       revision=info.context["revision"], payloadKind="checkpoint" if checkpoint else "fullGraph",
                       domainSchema=schema.ref, scope={"kind": "full"},
                       entities=[dict(r, attrs=_encode_value(r["attrs"])) for r in
                                 graph.select_entities(order="id-asc").value])
        if checkpoint:
            payload.update(allocationLedger={"strategy": "explicit-v1", "entries": capture_transaction_ledger(graph)},
                           revisionIssuer={"strategy": "local-counter-v1", "next": str(int(payload["revision"])+1)},
                           capabilities=[])
    else:
        _fail("INVALID_ARGUMENT")
    payload.pop("schemaDefinition", None)
    if embed_schema:
        payload["schemaDefinition"] = _parse(schema.to_json())
    # The exact locally pinned contract is sufficient to check our own export.
    registry = SchemaRegistry()
    registry.publish(schema.to_json())
    return decode_typed(_dump(payload), registry=registry).to_json()
