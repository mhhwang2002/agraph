"""Strict agraph-json 1.0 codec. Decoding never creates a writable authority."""
import json
import re
import struct
from dataclasses import dataclass
from datetime import datetime
from math import isfinite

if __package__:
    from .agraph import AGraph, GraphError, _SAFE, _scalar, _value, identifier, date_time
else:
    from agraph import AGraph, GraphError, _SAFE, _scalar, _value, identifier, date_time

# Local resource bounds, not restrictions on the abstract graph model.
MAX_BYTES = 4 * 1024 * 1024
MAX_DEPTH = 64
_COMMON = {"format", "formatVersion", "valueProfile", "structuralProfile", "graphId",
           "revision", "payloadKind", "domainSchema", "scope", "entities"}
_CHECKPOINT = {"allocationLedger", "revisionIssuer", "capabilities"}


def _fail(code="INVALID_PAYLOAD"):
    raise GraphError(code)


def _exact(obj, fields):
    if type(obj) is not dict or set(obj) != fields:
        _fail()


def _wire_id(value):
    if type(value) is not str:
        _fail()
    return identifier(value)


def _nonempty(value):
    if not _scalar(value) or not value:
        _fail()


def _integer(token):
    magnitude = token.lstrip("-")
    if len(magnitude) > 16 or (len(magnitude) == 16 and magnitude > str(_SAFE)):
        _fail()
    result = int(token)
    if abs(result) > _SAFE:
        _fail()
    return result


def _pairs(pairs):
    result = {}
    for k, v in pairs:
        if not _scalar(k) or k in result:
            _fail()
        result[k] = v
    return result


def _parse(source):
    if type(source) is bytes:
        if len(source) > MAX_BYTES:
            _fail()
        try:
            source = source.decode("utf-8", errors="strict")
        except UnicodeError:
            _fail()
    if type(source) is not str or not _scalar(source) or source.startswith("\ufeff"):
        _fail()
    if len(source.encode("utf-8")) > MAX_BYTES:
        _fail()
    # Limit nesting before the host parser can allocate recursive containers.
    depth = 0
    in_string = escaped = False
    for c in source:
        if in_string:
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"':
                in_string = False
        elif c == '"':
            in_string = True
        elif c in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                _fail()
        elif c in "]}":
            depth -= 1
    try:
        obj = json.loads(source, object_pairs_hook=_pairs, parse_int=_integer,
                         parse_float=lambda _: _fail(), parse_constant=lambda _: _fail())
    except GraphError:
        raise
    except (ValueError, RecursionError, UnicodeError):
        _fail()
    pending = [obj]
    while pending:
        v = pending.pop()
        if type(v) is str and not _scalar(v):
            _fail()
        elif type(v) is dict:
            pending.extend(v.values())
        elif type(v) is list:
            pending.extend(v)
    return obj


def _encode_value(v):
    if type(v) is datetime:
        return {"$agraph": "datetime", "value": v.isoformat(timespec="milliseconds").replace("+00:00", "Z")}
    if type(v) is float:
        if v.is_integer() and abs(v) <= _SAFE:
            return int(v)
        return {"$agraph": "float64", "bits": struct.pack(">d", v).hex()}
    if type(v) is dict:
        pairs = [[k, _encode_value(v[k])] for k in sorted(v)]
        return {"$agraph": "map", "entries": pairs} if "$agraph" in v else dict(pairs)
    if type(v) is list:
        return [_encode_value(x) for x in v]
    return v


def _decode_value(v):
    if type(v) is list:
        return [_decode_value(x) for x in v]
    if type(v) is not dict:
        return v
    if "$agraph" not in v:
        return {k: _decode_value(x) for k, x in v.items()}
    tag = v["$agraph"]
    if tag == "map":
        _exact(v, {"$agraph", "entries"})
        if type(v["entries"]) is not list:
            _fail()
        result = {}
        for pair in v["entries"]:
            if type(pair) is not list or len(pair) != 2 or not _scalar(pair[0]) or pair[0] in result:
                _fail()
            result[pair[0]] = _decode_value(pair[1])
        return result
    if tag == "float64":
        _exact(v, {"$agraph", "bits"})
        bits = v["bits"]
        if type(bits) is not str or not re.fullmatch(r"[0-9a-f]{16}", bits):
            _fail()
        n = struct.unpack(">d", bytes.fromhex(bits))[0]
        if not isfinite(n):
            _fail("INVALID_ATTRIBUTE_VALUE")
        return int(n) if n.is_integer() and abs(n) <= _SAFE else n
    if tag == "datetime":
        _exact(v, {"$agraph", "value"})
        s = v["value"]
        if type(s) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z", s):
            _fail()
        return date_time(s)
    _fail()


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def encode_value(value):
    """Encode a native portable value as JSON text."""
    try:
        text = _dump(_encode_value(_value(value)))
        _parse(text)
        return text
    except RecursionError:
        _fail()


def decode_value(source):
    """Decode a standalone value token using exactly the graph value grammar."""
    return _decode_value(_parse(source))


def _validate_records(records, profile):
    edges = [r for r in records.values() if r["kind"] == "edge"]
    edge_ids = {e["id"] for e in edges}
    deps, reverse, signatures = {}, {}, set()
    for e in edges:
        src, dst = e["src"], e["dst"]
        if src not in records or dst not in records:
            _fail("INVALID_ENDPOINT")
        if profile == "vertex-only" and (src in edge_ids or dst in edge_ids):
            _fail("INVALID_ENDPOINT")
        sig = (src, dst, _dump(_encode_value(e["attrs"])))
        if sig in signatures:
            _fail("DUPLICATE_EDGE")
        signatures.add(sig)
        deps[e["id"]] = {src, dst} & edge_ids
        for target in deps[e["id"]]:
            reverse.setdefault(target, []).append(e["id"])
    ready = [i for i, d in deps.items() if not d]
    count = 0
    while ready:
        i = ready.pop()
        count += 1
        for d in reverse.get(i, ()):
            deps[d].remove(i)
            if not deps[d]:
                ready.append(d)
    if count != len(edges):
        _fail("UNSUPPORTED_FEATURE")


def _decimal(value):
    return type(value) is str and re.fullmatch(r"0|[1-9][0-9]*", value) is not None


def _validate_checkpoint(obj, records):
    ledger = obj["allocationLedger"]
    _exact(ledger, {"strategy", "entries"})
    _nonempty(ledger["strategy"])
    if ledger["strategy"] != "explicit-v1":
        _fail("UNSUPPORTED_FEATURE")
    if type(ledger["entries"]) is not list:
        _fail()
    allocated = {}
    for entry in ledger["entries"]:
        _exact(entry, {"id", "kind"})
        i = _wire_id(entry["id"])
        if i in allocated or entry["kind"] not in ("vertex", "edge"):
            _fail()
        allocated[i] = entry["kind"]
    if any(allocated.get(i) != r["kind"] for i, r in records.items()):
        _fail()
    issuer = obj["revisionIssuer"]
    _exact(issuer, {"strategy", "next"})
    _nonempty(issuer["strategy"])
    if issuer["strategy"] != "local-counter-v1":
        _fail("UNSUPPORTED_FEATURE")
    rev, nxt = obj["revision"], issuer["next"]
    # Decimal strings compare without host integer length/precision limits.
    if not _decimal(rev) or not _decimal(nxt) or (len(nxt), nxt) <= (len(rev), rev):
        _fail()
    caps = obj["capabilities"]
    if type(caps) is not list or any(not _scalar(c) or not c for c in caps) or len(set(caps)) != len(caps):
        _fail()
    if caps:
        _fail("UNSUPPORTED_FEATURE")
    return [{"id": i, "kind": allocated[i]} for i in sorted(allocated)]


def _normalize(obj):
    if type(obj) is not dict or not _COMMON - {"entities"} <= obj.keys():
        _fail()
    if obj["format"] != "agraph-json":
        _fail()
    for k in ("formatVersion", "valueProfile", "structuralProfile", "payloadKind"):
        _nonempty(obj[k])
    if obj["formatVersion"] != "1.0" or obj["valueProfile"] != "portable-v1" or obj["structuralProfile"] not in ("initial-general", "vertex-only"):
        _fail("UNSUPPORTED_FEATURE")
    kind = obj["payloadKind"]
    if kind in ("partialGraph", "partialView", "delta"):
        _fail("UNSUPPORTED_FEATURE")
    if kind not in ("fullGraph", "checkpoint"):
        _fail()
    schema = obj["domainSchema"]
    if schema is not None:
        _exact(schema, {"id", "version"})
        _nonempty(schema["id"])
        _nonempty(schema["version"])
        _fail("UNSUPPORTED_FEATURE")
    _exact(obj, _COMMON | (_CHECKPOINT if kind == "checkpoint" else set()))
    _wire_id(obj["graphId"])
    _nonempty(obj["revision"])
    _exact(obj["scope"], {"kind"})
    if obj["scope"]["kind"] != "full" or type(obj["entities"]) is not list:
        _fail()
    records = {}
    for r in obj["entities"]:
        if type(r) is not dict or r.get("kind") not in ("vertex", "edge"):
            _fail()
        _exact(r, {"id", "kind", "attrs"} | ({"src", "dst"} if r["kind"] == "edge" else set()))
        i = _wire_id(r["id"])
        if i in records:
            _fail()
        attrs = _decode_value(r["attrs"])
        if type(attrs) is not dict:
            _fail()
        record = {"id": i, "kind": r["kind"], "attrs": attrs}
        if r["kind"] == "edge":
            record.update(src=_wire_id(r["src"]), dst=_wire_id(r["dst"]))
        records[i] = record
    _validate_records(records, obj["structuralProfile"])
    if kind == "checkpoint":
        obj["allocationLedger"] = {"strategy": "explicit-v1", "entries": _validate_checkpoint(obj, records)}
    obj["entities"] = [dict(records[i], attrs=_encode_value(records[i]["attrs"])) for i in sorted(records)]
    return obj


@dataclass(frozen=True)
class GraphSnapshot:
    """Read-only detached representation, not a graph authority or registry entry."""
    _wire: str

    def __post_init__(self):
        canonical = _dump(_normalize(_parse(self._wire)))
        _parse(canonical)
        object.__setattr__(self, "_wire", canonical)

    def to_json(self):
        return self._wire

    @property
    def graph_id(self):
        return _parse(self._wire)["graphId"]

    @property
    def revision(self):
        return _parse(self._wire)["revision"]

    @property
    def payload_kind(self):
        return _parse(self._wire)["payloadKind"]

    @property
    def entities(self):
        return [dict(r, attrs=_decode_value(r["attrs"])) for r in _parse(self._wire)["entities"]]

    def get_entity(self, entity_id):
        i = identifier(entity_id)
        return next((r for r in self.entities if r["id"] == i), None)


def decode(source):
    """Validate the full candidate and normalize it, without allocating IDs."""
    return GraphSnapshot(source)


def encode(graph, *, checkpoint=False):
    """Export from a trusted local AGraph or validated read-only snapshot."""
    if type(checkpoint) is not bool:
        _fail("INVALID_ARGUMENT")
    if type(graph) is GraphSnapshot:
        obj = _normalize(_parse(graph.to_json()))
        if checkpoint and obj["payloadKind"] != "checkpoint":
            _fail("UNSUPPORTED_FEATURE")
        if not checkpoint:
            obj["payloadKind"] = "fullGraph"
            for k in _CHECKPOINT:
                obj.pop(k, None)
    elif type(graph) is AGraph:
        if graph.validate().value["status"] != "valid":
            _fail()
        info = graph.info()
        obj = dict(format="agraph-json", formatVersion="1.0", valueProfile="portable-v1",
                   structuralProfile=info.value["profile"], graphId=info.context["graphId"],
                   revision=info.context["revision"], payloadKind="checkpoint" if checkpoint else "fullGraph",
                   domainSchema=None, scope={"kind": "full"},
                   entities=[dict(r, attrs=_encode_value(r["attrs"])) for r in
                             graph.select_entities(order="id-asc").value])
        if checkpoint:
            # Local trusted export; never expose via an unprotected network API.
            obj.update(allocationLedger={"strategy": "explicit-v1", "entries": [
                {"id": i, "kind": k} for i, k in sorted(graph._ledger.items())]},
                revisionIssuer={"strategy": "local-counter-v1", "next": str(int(obj["revision"]) + 1)},
                capabilities=[])
    else:
        _fail("INVALID_ARGUMENT")
    # Encoder must produce data the strict decoder actually admits.
    return decode(_dump(obj)).to_json()
