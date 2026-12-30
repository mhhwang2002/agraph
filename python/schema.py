"""P4 reference schema compiler and full-graph validator (read-only)."""
from dataclasses import dataclass
from datetime import datetime
import json
import re

if __package__:
    from .agraph import AGraph, GraphError, _attrs, _equal, _scalar, _SAFE
    from .interchange import GraphSnapshot, _parse, _decode_value, _encode_value
else:
    from agraph import AGraph, GraphError, _attrs, _equal, _scalar, _SAFE
    from interchange import GraphSnapshot, _parse, _decode_value, _encode_value


class SchemaError(GraphError):
    """Compile/registry diagnostic; code remains the common API code."""

    def __init__(self, code, path=(), rule="grammar", stage="compile"):
        super().__init__(code)
        self.path = list(path)
        self.rule = rule
        self.stage = stage


def _require(condition, path, rule="grammar", code="INVALID_ARGUMENT"):
    if not condition:
        raise SchemaError(code, path, rule)


def _shape(obj, required, optional, path):
    _require(type(obj) is dict, path)
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    _require(not missing, path + [min(missing)] if missing else path, "requiredField")
    _require(not extra, path + [min(extra)] if extra else path, "unknownField")


def _array(value, path, nonempty=False):
    _require(type(value) is list and (not nonempty or bool(value)), path)


def _symbol(value, path):
    _require(type(value) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is not None,
             path, "symbol")


def _nonempty(value, path):
    _require(type(value) is str and bool(value), path, "identifier")


def _bool(value, path):
    _require(type(value) is bool, path, "boolean")


def _count(value, path):
    _require(type(value) is int and 0 <= value <= _SAFE, path, "count")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _encoded(value, path):
    try:
        return _encode_value(_decode_value(value))
    except GraphError as exc:
        raise SchemaError("INVALID_ARGUMENT", path, "encodedValue") from exc


def _number(value):
    return type(value) in (int, float)


def _integer(value):
    return _number(value) and abs(value) <= _SAFE and int(value) == value


def _value_issue(spec, value, path):
    """Return the first failed value predicate; value is already Core-admitted."""
    t = spec["type"]
    if value is None:
        if t != "null" and not spec.get("nullable", False):
            return (path, "nullable")
    else:
        valid = {
            "any": True, "null": False, "boolean": type(value) is bool,
            "string": type(value) is str, "integer": _integer(value),
            "number": _number(value), "datetime": type(value) is datetime,
            "list": type(value) is list, "map": type(value) is dict,
        }[t]
        if not valid:
            return (path, "type")
        if t in ("integer", "number", "datetime"):
            for op in ("min", "max"):
                if op in spec:
                    bound = _decode_value(spec[op])
                    if (op == "min" and value < bound) or (op == "max" and value > bound):
                        return (path, op)
        size_options = {"string": ("minLength", "maxLength"),
                        "list": ("minItems", "maxItems"), "map": ("minEntries", "maxEntries")}
        if t in size_options:
            lo, hi = size_options[t]
            if lo in spec and len(value) < spec[lo]:
                return (path, lo)
            if hi in spec and len(value) > spec[hi]:
                return (path, hi)
        if t == "list":
            for i, item in enumerate(value):
                violation = _value_issue(spec["items"], item, path + [i])
                if violation:
                    return violation
        elif t == "map":
            if "values" in spec:
                for key in sorted(value):
                    violation = _value_issue(spec["values"], value[key], path + [key])
                    if violation:
                        return violation
            elif "properties" in spec:
                violation = _property_issue(spec["properties"], spec["additionalKeys"], value, path)
                if violation:
                    return violation
    if "enum" in spec and not any(_equal(value, _decode_value(v)) for v in spec["enum"]):
        return (path, "enum")
    return None


def _property_issue(properties, additional, value, path, *, incomplete=False):
    for key in sorted(properties):
        decl = properties[key]
        if key not in value:
            if decl["required"] and not incomplete:
                return (path + [key], "required")
        else:
            violation = _value_issue(decl["value"], value[key], path + [key])
            if violation:
                return violation
    if not additional:
        for key in sorted(value):
            if key not in properties:
                return (path + [key], "additionalAttributes")
    return None


_OPTIONS = {
    "any": (), "null": (), "boolean": (), "string": ("minLength", "maxLength"),
    "integer": ("min", "max"), "number": ("min", "max"), "datetime": ("min", "max"),
    "list": ("items", "minItems", "maxItems"),
    "map": ("values", "properties", "additionalKeys", "minEntries", "maxEntries"),
}


def _compile_property(decl, path, nested=False):
    _shape(decl, ("value", "required"), () if nested else ("default",), path)
    _bool(decl["required"], path + ["required"])
    out = {"required": decl["required"], "value": _compile_value(decl["value"], path + ["value"])}
    if "default" in decl:
        out["default"] = _encoded(decl["default"], path + ["default"])
        _require(_value_issue(out["value"], _decode_value(out["default"]), []) is None,
                 path + ["default"], "default")
    return out


def _compile_properties(value, path, nested=False):
    _require(type(value) is dict, path)
    if not nested:
        _require("type" not in value, path + ["type"], "reservedType")
    return {key: _compile_property(decl, path + [key], nested)
            for key, decl in value.items()}


def _compile_value(spec, path):
    _require(type(spec) is dict and type(spec.get("type")) is str and spec["type"] in _OPTIONS,
             path + ["type"], "valueType")
    t = spec["type"]
    _shape(spec, ("type",), _OPTIONS[t] + ("enum",) + (() if t == "null" else ("nullable",)), path)
    out = {"type": t}
    if t != "null":
        _bool(spec.get("nullable", False), path + ["nullable"])
        out["nullable"] = spec.get("nullable", False)
    for lo, hi in (("minLength", "maxLength"), ("minItems", "maxItems"), ("minEntries", "maxEntries")):
        for name in (lo, hi):
            if name in spec:
                _count(spec[name], path + [name])
                out[name] = spec[name]
        if lo in out and hi in out:
            _require(out[lo] <= out[hi], path + [hi], "bounds")
    if t in ("integer", "number", "datetime"):
        for name in ("min", "max"):
            if name not in spec:
                continue
            out[name] = _encoded(spec[name], path + [name])
            v = _decode_value(out[name])
            valid = (_integer(v) if t == "integer" else _number(v) if t == "number"
                     else type(v) is datetime)
            _require(valid, path + [name], "boundType")
        if "min" in out and "max" in out:
            _require(_decode_value(out["min"]) <= _decode_value(out["max"]), path + ["max"], "bounds")
    if t == "list":
        _require("items" in spec, path + ["items"], "requiredField")
        out["items"] = _compile_value(spec["items"], path + ["items"])
    elif t == "map":
        _require(not ("values" in spec and "properties" in spec), path, "mapMode")
        _require(("properties" in spec) == ("additionalKeys" in spec), path, "mapMode")
        if "values" in spec:
            out["values"] = _compile_value(spec["values"], path + ["values"])
        elif "properties" in spec:
            _bool(spec["additionalKeys"], path + ["additionalKeys"])
            out["properties"] = _compile_properties(spec["properties"], path + ["properties"], True)
            out["additionalKeys"] = spec["additionalKeys"]
    if "enum" in spec:
        _array(spec["enum"], path + ["enum"], True)
        enum = {}
        for i, raw in enumerate(spec["enum"]):
            p = path + ["enum", i]
            v = _encoded(raw, p)
            _require(_value_issue(out, _decode_value(v), []) is None, p, "enumMember")
            key = _canonical(v)
            _require(key not in enum, p, "duplicateEnum")
            enum[key] = v
        out["enum"] = [enum[k] for k in sorted(enum)]
    return out


def _selector(value, types, policy, path, concrete=False):
    _shape(value, ("kind", "type") if concrete else ("kind",), () if concrete else ("type",), path)
    _require(value["kind"] in ("vertex", "edge"), path + ["kind"], "kind")
    if "type" in value:
        name = value["type"]
        if name is None:
            _require(not concrete and policy == "optional", path + ["type"], "typeReference")
        else:
            _symbol(name, path + ["type"])
            _require(name in types and types[name]["kind"] == value["kind"],
                     path + ["type"], "typeReference")
    return value


def _set_list(values, path, rule):
    result = {}
    for i, entry in enumerate(values):
        key = _canonical(entry)
        _require(key not in result, path + [i], rule)
        result[key] = entry
    return [result[key] for key in sorted(result)]


def _compile(document):
    try:
        raw = _parse(document)
    except GraphError as exc:
        raise SchemaError("INVALID_ARGUMENT", [], "strictJson") from exc
    _shape(raw, ("schemaFormat", "schemaFormatVersion", "definition"), (), [])
    _require(raw["schemaFormat"] == "agraph-schema", ["schemaFormat"], "format")
    _require(raw["schemaFormatVersion"] == "1.0", ["schemaFormatVersion"], "version", "UNSUPPORTED_FEATURE")
    d, p = raw["definition"], ["definition"]
    _shape(d, ("id", "version", "valueProfile", "typePolicy", "typeChanges", "types"),
           ("cardinality", "pairMultiplicity", "typeTransitions"), p)
    for k in ("id", "version"):
        _nonempty(d[k], p + [k])
    _require(d["valueProfile"] == "portable-v1", p + ["valueProfile"], "profile", "UNSUPPORTED_FEATURE")
    _require(d["typePolicy"] in ("optional", "required"), p + ["typePolicy"], "typePolicy")
    _require(d["typeChanges"] in ("allow", "forbid"), p + ["typeChanges"], "typeChanges")
    _require(type(d["types"]) is dict, p + ["types"])
    types = {}
    for name, decl in d["types"].items():
        q = p + ["types", name]
        _symbol(name, q)
        _shape(decl, ("kind", "attributes", "additionalAttributes"), ("endpoints",), q)
        _require(decl["kind"] in ("vertex", "edge"), q + ["kind"], "kind")
        _bool(decl["additionalAttributes"], q + ["additionalAttributes"])
        types[name] = {"kind": decl["kind"], "additionalAttributes": decl["additionalAttributes"],
                       "attributes": _compile_properties(decl["attributes"], q + ["attributes"])}
        _require(decl["kind"] == "edge" or "endpoints" not in decl, q + ["endpoints"], "edgeOnly")
    for name, decl in d["types"].items():
        if "endpoints" not in decl:
            continue
        q = p + ["types", name, "endpoints"]
        _array(decl["endpoints"], q, True)
        pairs = []
        for i, pair in enumerate(decl["endpoints"]):
            r = q + [i]
            _shape(pair, ("src", "dst"), (), r)
            pairs.append({k: _selector(pair[k], types, d["typePolicy"], r + [k]) for k in ("src", "dst")})
        types[name]["endpoints"] = _set_list(pairs, q, "duplicateEndpointPair")
    out = {k: d[k] for k in ("id", "version", "valueProfile", "typePolicy", "typeChanges")}
    out["types"] = types
    ids = set()
    for rules in ("cardinality", "pairMultiplicity"):
        card = rules == "cardinality"
        q = p + [rules]
        values = d.get(rules, [])
        _array(values, q)
        compiled = []
        for i, rule in enumerate(values):
            r = q + [i]
            _shape(rule, ("id", "on", "edgeType", "direction", "min", "max") if card
                   else ("id", "edgeType", "max"), ("count",) if card else (), r)
            _symbol(rule["id"], r + ["id"])
            _require(rule["id"] not in ids, r + ["id"], "duplicateRule")
            ids.add(rule["id"])
            _symbol(rule["edgeType"], r + ["edgeType"])
            _require(rule["edgeType"] in types and types[rule["edgeType"]]["kind"] == "edge",
                     r + ["edgeType"], "typeReference")
            v = dict(rule)
            if card:
                v["on"] = _selector(rule["on"], types, d["typePolicy"], r + ["on"], True)
                _require(rule["direction"] in ("incoming", "outgoing"), r + ["direction"], "direction")
                v["count"] = rule.get("count", "edges")
                _require(v["count"] in ("edges", "distinctEntities"), r + ["count"], "countMode")
                _count(rule["min"], r + ["min"])
            if not card or rule["max"] is not None:
                _count(rule["max"], r + ["max"])
                if card:
                    _require(rule["min"] <= rule["max"], r + ["max"], "bounds")
            compiled.append(v)
        out[rules] = sorted(compiled, key=lambda v: v["id"])
    if "typeTransitions" in d:
        q = p + ["typeTransitions"]
        _require(d["typeChanges"] == "allow", q, "typeChanges")
        _array(d["typeTransitions"], q)
        for i, transition in enumerate(d["typeTransitions"]):
            r = q + [i]
            _shape(transition, ("from", "to"), (), r)
            target, source = transition["to"], transition["from"]
            _symbol(target, r + ["to"])
            _require(target in types, r + ["to"], "typeReference")
            if source is None:
                _require(d["typePolicy"] == "optional", r + ["from"], "typeReference")
            else:
                _symbol(source, r + ["from"])
                _require(source in types and types[source]["kind"] == types[target]["kind"],
                         r + ["from"], "typeReference")
        out["typeTransitions"] = _set_list(d["typeTransitions"], q, "duplicateTransition")
    return {"schemaFormat": "agraph-schema", "schemaFormatVersion": "1.0", "definition": out}


@dataclass(frozen=True, init=False)
class CompiledSchema:
    """Immutable normalized JSON-backed definition; no caller-owned IR aliases."""
    _wire: str

    def __init__(self, document):
        wire = _canonical(_compile(document))
        try:
            _parse(wire)
        except GraphError as exc:
            raise SchemaError("INVALID_ARGUMENT", [], "normalizedLimit") from exc
        object.__setattr__(self, "_wire", wire)

    def to_json(self):
        return self._wire

    @property
    def definition(self):
        return json.loads(self._wire)["definition"]

    @property
    def ref(self):
        d = self.definition
        return {"id": d["id"], "version": d["version"]}

    def materialize_defaults(self, kind, attrs):
        """Prepare detached creation attributes; does not mutate or validate a Graph."""
        if type(kind) is not str or kind not in ("vertex", "edge"):
            raise GraphError("INVALID_ARGUMENT")
        result = _attrs(attrs)
        name = result.get("type")
        decl = self.definition["types"].get(name) if type(name) is str else None
        if decl and decl["kind"] == kind:
            for key, prop in decl["attributes"].items():
                if key not in result and "default" in prop:
                    result[key] = _decode_value(prop["default"])
        return result


def compile_schema(document):
    return CompiledSchema(document)


class SchemaRegistry:
    """In-memory local publication. Publishing does not activate a Graph."""

    def __init__(self):
        self._schemas = {}

    def publish(self, document):
        schema = compile_schema(document)
        ref = schema.ref
        key = (ref["id"], ref["version"])
        current = self._schemas.get(key)
        if current is not None:
            if current.to_json() != schema.to_json():
                raise SchemaError("INVALID_ARGUMENT", ["definition"], "publishedConflict", "publish")
            return current
        self._schemas[key] = schema
        return schema

    def resolve(self, ref):
        if type(ref) is not dict or any(type(k) is not str for k in ref) or set(ref) != {"id", "version"} or any(
            not _scalar(v) or not v for v in ref.values()
        ):
            raise SchemaError("INVALID_ARGUMENT", [], "schemaRef", "resolve")
        try:
            return self._schemas[ref["id"], ref["version"]]
        except KeyError:
            raise SchemaError("UNSUPPORTED_FEATURE", [], "unresolvedSchema", "resolve") from None


def _matches(selector, record):
    return record["kind"] == selector["kind"] and (
        "type" not in selector or (selector["type"] is None and "type" not in record["attrs"])
        or ("type" in record["attrs"] and record["attrs"]["type"] == selector["type"]
            and selector["type"] is not None)
    )


def _possible(selector, record):
    """False only when observable information contradicts a selector."""
    if record is None:
        return True
    if record["kind"] != selector["kind"]:
        return False
    if ("type" not in record["attrs"] and
            record.get("attrsCompleteness") == "partial"):
        return True
    return _matches(selector, record)


def _validate_records(records, definition, bounds=None):
    # Supplying bounds opts into conservative evidence from a scoped observation.
    scoped = bounds is not None
    by_id = {r["id"]: r for r in records}
    types = definition["types"]
    issues = []
    def issue(code, record, rule, path):
        issues.append({"code": code, "entityId": record["id"], "rule": rule,
                       "path": path, "stage": "validate"})

    for r in records:
        attrs = r["attrs"]
        incomplete = scoped and r.get("attrsCompleteness") == "partial"
        if "type" not in attrs:
            if definition["typePolicy"] == "required" and not incomplete:
                issue("SCHEMA_VIOLATION", r, "requiredType", ["type"])
            continue
        name = attrs["type"]
        typ = types.get(name) if type(name) is str else None
        if typ is None or typ["kind"] != r["kind"]:
            issue("SCHEMA_VIOLATION", r, "entityType", ["type"])
            continue
        violation = _property_issue(typ["attributes"], typ["additionalAttributes"],
                                    {k: v for k, v in attrs.items() if k != "type"}, [],
                                    incomplete=incomplete)
        if violation:
            issue("SCHEMA_VIOLATION", r, violation[1], violation[0])
        if "endpoints" in typ and not any(
            _possible(pair["src"], by_id.get(r.get("src"))) and
            _possible(pair["dst"], by_id.get(r.get("dst")))
            for pair in typ["endpoints"]
        ):
            issue("SCHEMA_VIOLATION", r, "endpoints", [])
    edges = [r for r in records if r["kind"] == "edge" and type(r["attrs"].get("type")) is str]
    for rule in definition["cardinality"]:
        outgoing = rule["direction"] == "outgoing"
        side, other = ("src", "dst") if outgoing else ("dst", "src")
        counts = {}
        for e in edges:
            if e["attrs"]["type"] == rule["edgeType"] and side in e:
                if rule["count"] == "edges" or other in e:
                    counts.setdefault(e[side], []).append(e.get(other))
        for r in records:
            if not _matches(rule["on"], r):
                continue
            # A selector for an untyped record is not proven by omitted view attrs.
            if (scoped and r.get("attrsCompleteness") == "partial" and
                    "type" not in r["attrs"] and "type" in rule["on"]):
                continue
            items = counts.get(r["id"], [])
            n = len(set(items)) if rule["count"] == "distinctEntities" else len(items)
            over = rule["max"] is not None and n > rule["max"]
            if (not scoped and n < rule["min"]) or over:
                issue("CARDINALITY_VIOLATION", r, rule["id"], [])
            if scoped:
                bounds.append({"entityId": r["id"], "rule": rule["id"], "observed": n,
                               "minStatus": "valid" if n >= rule["min"] else "unknown",
                               "maxStatus": "invalid" if over else
                               ("valid" if rule["max"] is None else "unknown")})
    for rule in definition["pairMultiplicity"]:
        pairs = {}
        for e in edges:
            if e["attrs"]["type"] == rule["edgeType"] and "src" in e and "dst" in e:
                pairs.setdefault((e["src"], e["dst"]), []).append(e)
        for group in pairs.values():
            if len(group) > rule["max"]:
                for e in group:
                    issue("CARDINALITY_VIOLATION", e, rule["id"], [])
    return issues


def validate_graph(graph, schema):
    """Read-only full validation; never activates schema or fills defaults."""
    if type(schema) is not CompiledSchema:
        raise GraphError("INVALID_ARGUMENT")
    if type(graph) is AGraph:
        if graph.validate().value["status"] != "valid":
            raise GraphError("INVALID_ARGUMENT")
        read = graph.select_entities(order="id-asc")
        records, context = read.value, read.context
    elif type(graph) is GraphSnapshot:
        records = graph.entities
        context = {"graphId": graph.graph_id, "revision": graph.revision,
                   "scope": {"kind": "full"}, "completeness": "complete"}
    else:
        raise GraphError("INVALID_ARGUMENT")
    issues = _validate_records(records, schema.definition)
    return {"status": "invalid" if issues else "valid", "schema": schema.ref,
            "context": context, "issues": issues}
