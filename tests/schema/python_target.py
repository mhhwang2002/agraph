"""Execute only fixture inputs against the real Python Core/Schema implementation."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from agraph import AGraph, GraphError
from interchange import encode, decode, encode_value, decode_value
from schema import compile_schema, SchemaRegistry, SchemaError, validate_graph


def dump(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def native(v):
    return decode_value(dump(v))


def add_record(graph, record):
    attrs = native(record["attrs"])
    if record["kind"] == "vertex":
        graph.add_vertex(attrs, id=record["id"])
    else:
        graph.add_edge(record["src"], record["dst"], attrs, id=record["id"])


def execute(case, schemas, demo):
    op = case["op"]
    source = case.get("document", dump(schemas[case.get("schema", "empty")]))
    schema = compile_schema(source)
    if op == "compile":
        wire = schema.to_json()
        assert compile_schema(wire).to_json() == wire
        # Public data is detached; no caller can mutate the published IR.
        schema.definition["types"].clear()
        schema.ref["id"] = "wrong"
        assert schema.to_json() == wire
        return {"ref": schema.ref, "normalized": json.loads(wire)}
    if op == "registry":
        registry = SchemaRegistry()
        s1 = registry.publish(source)
        s2 = registry.publish(dump(case["equivalent"]))
        try:
            registry.publish(dump(case["conflict"]))
        except SchemaError as exc:
            conflict = exc.code
        else:
            conflict = None
        try:
            registry.resolve({"id":s1.ref["id"],"version":"missing"})
        except SchemaError as exc:
            unresolved = exc.code
        else:
            unresolved = None
        s3 = registry.publish(dump(case["version2"]))
        return {"same":s1 is s2 and registry.resolve(s1.ref) is s1,
                "conflict":conflict,"unresolved":unresolved,"version2":s3.ref}
    if op == "defaults":
        attrs = native(case["attrs"])
        before = encode_value(attrs)
        first = schema.materialize_defaults(case["kind"], attrs)
        wire = encode_value(first)
        # A second materialization must not share either caller or default objects.
        for v in first.values():
            if type(v) is dict:
                v["mutation-probe"] = True
            elif type(v) is list:
                v.append("mutation-probe")
        assert encode_value(attrs) == before
        assert encode_value(schema.materialize_defaults(case["kind"], attrs)) == wire
        return {"attrs": json.loads(wire)}
    if op != "validate":
        raise AssertionError(op)
    if case.get("base") == "demo":
        assert demo["domainSchema"] == schema.ref
        records = demo["entities"]
    else:
        records = case["records"]
    if case["source"] == "snapshot":
        # P2 still supports only untyped wire. This is an explicit test projection;
        # the original demo and its schema ref are not overwritten or activated.
        assert not case.get("ops")
        payload = dict(demo, domainSchema=None)
        graph = decode(dump(payload))
        before = graph.to_json()
        result = validate_graph(graph, schema)
        assert graph.to_json() == before
        assert result["context"]["revision"] == demo["revision"]
    else:
        graph = AGraph.create(graph_id="p4:"+case["id"], profile=case.get("profile","initial-general"))
        for record in records:
            add_record(graph,record)
        for change in case.get("ops",[]):
            if change["op"] == "add":
                add_record(graph,change["record"])
            elif change["op"] == "remove":
                graph.remove_entity(change["id"])
            elif change["op"] == "update":
                patch = {}
                if "set" in change: patch["set"] = native(change["set"])
                if "remove" in change: patch["remove"] = change["remove"]
                graph.update_attributes(change["id"],patch)
            else:
                raise AssertionError(change)
        before = encode(graph,checkpoint=True)
        result = validate_graph(graph,schema)
        assert encode(graph,checkpoint=True) == before
        assert graph.info().value["schema"] is None
        assert result["context"] == graph.info().context
    return result


def main():
    request=json.load(sys.stdin)
    schemas,demo=request["schemas"],request["demo"]
    result=[]
    for case in request["cases"]:
        try:
            actual=execute(case,schemas,demo)
        except GraphError as exc:
            actual={"error":exc.code}
            if isinstance(exc, SchemaError):
                actual.update(rule=exc.rule,path=exc.path,stage=exc.stage)
        result.append({"id":case["id"],**actual})
    # Direct native 10.0 is a logical integer; untyped Core remains untyped.
    graph = AGraph.create()
    test_schema = compile_schema(dump(schemas["values"]))
    graph.add_vertex({"type":"Value","requiredDefault":True,"n":10.0},id="probe")
    assert validate_graph(graph,test_schema)["status"] == "valid"
    graph.update_attributes("probe",{"set":{"type":{"ordinary":"map"}}})
    assert graph.validate().value["status"] == "valid"
    assert validate_graph(graph,test_schema)["status"] == "invalid"
    assert compile_schema(dump(schemas["empty"]).encode("utf-8")).ref["id"] == "Empty"
    try:
        decode(dump(demo))
    except GraphError as exc:
        assert exc.code == "UNSUPPORTED_FEATURE"
    else:
        raise AssertionError("P2 typed interchange must remain unsupported")
    # Applying a schema default before the Core's duplicate check produces
    # the same semantic Edge, not an artificially distinct Edge.
    t = compile_schema(dump(schemas["edgeRules"]))
    g = AGraph.create()
    g.add_vertex({"type":"V"},id="A")
    g.add_vertex({"type":"V"},id="B")
    g.add_edge("A","B",{"type":"Link"},id="L")
    g.add_edge("L","L",t.materialize_defaults("edge",{"type":"Note"}),id="N")
    try:
        g.add_edge("L","L",t.materialize_defaults("edge",{"type":"Note","label":"x"}),id="N2")
    except GraphError as exc:
        assert exc.code == "DUPLICATE_EDGE"
    else:
        raise AssertionError("Default-induced semantic duplicate admitted")
    print(json.dumps({"target":"python","cases":result,"nativeGuards":"PASS"},ensure_ascii=True))


if __name__ == "__main__":
    main()
