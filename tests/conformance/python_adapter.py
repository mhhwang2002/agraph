"""Execute fixture inputs against the real Python P1 core."""
import json
import math
import re
import struct
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from agraph import AGraph, GraphError, EntityRef, date_time

SAFE = 2**53 - 1
CHECKS = {"metadata", "identity", "incidence", "profile", "values",
          "duplicate-edge", "ledger", "dependency-dag", "adjacency-derived"}


def native(recipe):
    kind = recipe["kind"]
    if kind == "unsafeInteger":
        return int(recipe["decimal"])
    if kind in {"nan", "positiveInfinity", "negativeInfinity"}:
        return float({"nan": "nan", "positiveInfinity": "inf", "negativeInfinity": "-inf"}[kind])
    if kind == "unsupportedBinary":
        return b"binary"
    if kind == "function":
        return lambda: None
    if kind == "cyclicList":
        value = []
        value.append(value)
        return value
    if kind == "undefinedLike":
        return object()
    if kind == "nonStringMapKey":
        return {1: "value"}
    if kind == "naiveDateTime":
        return datetime(2026, 1, 1)
    if kind == "fractionalMillisecondDateTime":
        return datetime(2026, 1, 1, microsecond=1, tzinfo=timezone.utc)
    if kind == "outOfRangeDateTime":
        return datetime(1, 1, 1, tzinfo=timezone(timedelta(hours=1)))
    if kind == "invalidDateTime":
        return date_time("2026-02-30T00:00:00Z")
    raise RuntimeError(f"Unknown recipe: {kind}")


def decode(value):
    if type(value) is list:
        return [decode(v) for v in value]
    if type(value) is dict:
        kind = value.get("$fixture")
        if kind == "float64":
            return struct.unpack(">d", bytes.fromhex(value["bits"]))[0]
        if kind == "datetime":
            return date_time(value["iso"])
        if kind == "entityRef":
            return EntityRef(value["graphId"], value["id"])
        if kind == "native":
            return native(value)
        if kind == "literal":
            return {k: decode(v) for k, v in value["value"].items()}
        return {k: decode(v) for k, v in value.items()}
    return value


def normalize(value):
    if type(value) is float:
        assert math.isfinite(value)
        if value.is_integer() and abs(value) <= SAFE:
            return int(value)
        return {"$fixture": "float64", "bits": struct.pack(">d", value).hex()}
    if type(value) is datetime:
        return {"$fixture": "datetime", "iso": value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")}
    if type(value) is list:
        return [normalize(v) for v in value]
    if type(value) is dict:
        data = {k: normalize(v) for k, v in value.items()}
        return {"$fixture": "literal", "value": data} if "$fixture" in data else data
    return value


def record(value):
    return None if value is None else value | {"attrs": normalize(value["attrs"])}


def result_data(op, result):
    data = vars(result).copy() if isinstance(result, SimpleNamespace) else dict(result)
    value = data.get("value")
    if op in {"AddVertex", "AddEdge", "GetEntity", "UpdateAttributes", "SetAttribute", "RemoveAttribute"}:
        data["value"] = record(value)
    elif op in {"SelectEntities", "OutEdges", "InEdges", "Neighbors"}:
        data["value"] = [record(r) for r in value]
    elif op == "InspectEndpoints":
        data["value"] = {k: record(r) for k, r in value.items()}
    elif op == "GetGraphInfo":
        assert value["capabilities"] == AGraph.describe_capabilities()
        data["value"] = {k: value[k] for k in ("profile", "valueProfile", "schema", "entityCount", "vertexCount", "edgeCount")}
    elif op == "Validate":
        assert set(value["checked"]) >= CHECKS
        data["value"] = {k: value[k] for k in ("status", "violations", "unknownChecks")}
    return data


def observe(graph):
    info = graph.info()
    records = graph.select_entities()
    assert info.context == records.context == graph.info().context
    return {k: info.value[k] for k in ("profile", "valueProfile", "schema")} | dict(
        graphId=info.context["graphId"], revision=info.context["revision"],
        records=[record(r) for r in records.value], allocated=graph._ledger.copy())


class CandidateSequence:
    def __init__(self, candidates):
        self._candidates = iter(candidates)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return next(self._candidates)


def probe_default_uuid(count):
    graph, other = AGraph.create(), AGraph.create()
    graph_ids = [g.info().context["graphId"] for g in (graph, other)]
    records = [graph.add_vertex().value for _ in range(count)]
    ids = [r["id"] for r in records]
    v4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", re.IGNORECASE)
    return dict(validV4=all(v4.fullmatch(i) is not None for i in ids + graph_ids),
                unique=len(set(ids)) == count,
                lookupMatches=all(graph.get_entity(r["id"]).value == r for r in records),
                graphIdsUnique=len(set(graph_ids)) == len(graph_ids))


def mutate_path(obj, path, value):
    for p in path[:-1]:
        obj = getattr(obj, p) if isinstance(obj, SimpleNamespace) else obj[p]
    if isinstance(obj, SimpleNamespace):
        setattr(obj, path[-1], value)
    else:
        obj[path[-1]] = value


def run(steps):
    graphs, generators, tokens, saved, inputs = {}, {}, {}, {}, {}
    for step in steps:
        op, handle, args = step["op"], step["graph"], step["args"].copy()
        try:
            if "expectedRevision" in args:
                token = args.pop("expectedRevision")
                args["expected_revision"] = tokens[handle][token[1:]] if token.startswith("@") else token
            if "attrs" in args:
                args["attrs"] = decode(args["attrs"])
            if "patch" in args and "set" in args["patch"]:
                args["patch"] = args["patch"] | {"set": decode(args["patch"]["set"])}
            if op == "SetAttribute":
                args["value"] = decode(args["value"])
            if "filter" in args and "attrsEq" in args["filter"]:
                args["filter"] = args["filter"] | {"attrsEq": decode(args["filter"]["attrsEq"])}
            if "saveInputAs" in step:
                inputs[step["saveInputAs"]] = args["attrs"] if "attrs" in args else args["patch"]["set"]
            if op == "CreateGraph":
                options = {k2: args[k1] for k1, k2 in (("graphId", "graph_id"), ("profile", "profile"), ("valueProfile", "value_profile")) if k1 in args}
                generator = None
                if "entityCandidates" in args:
                    generator = CandidateSequence(args["entityCandidates"])
                    options["entity_id_generator"] = generator
                graph = AGraph.create(**options)
                graphs[handle] = graph
                if generator is not None:
                    generators[handle] = generator
                raw = {"value": {"graphId": graph.info().context["graphId"]}}
            elif op == "DescribeCapabilities":
                c = AGraph.describe_capabilities()
                raw = {"value": dict(apiVersion=c["apiVersion"], requiredOperations=c["operations"],
                                     requiredProfiles=c["profiles"], requiredValueProfile=c["valueProfiles"][0])}
            elif op == "ProbeAllocatorCalls":
                raw = {"value": generators[handle].calls}
            elif op == "ProbeDefaultUuid":
                raw = {"value": probe_default_uuid(args["count"])}
            elif op == "ProbeSavedResult":
                old_op, obj, observation = saved[args["name"]]
                raw = {"value": {"stable": json.dumps(result_data(old_op, obj), sort_keys=True) == json.dumps(observation, sort_keys=True)}}
            elif op in ("ProbeInputAlias", "ProbeReturnedAlias"):
                graph = graphs[handle]
                before = observe(graph)
                obj = inputs[args["name"]] if op == "ProbeInputAlias" else saved[args["name"]][1]
                try:
                    mutate_path(obj, args["path"], args["replacement"])
                except (AttributeError, TypeError):
                    pass  # A read-only returned value is also correct.
                raw = {"value": {"graphUnchanged": json.dumps(observe(graph), sort_keys=True) == json.dumps(before, sort_keys=True)}}
            else:
                graph = graphs[handle]
                if op == "ContentEquals":
                    options = {"compare_local_ids": args["compareLocalIds"]} if "compareLocalIds" in args else {}
                    raw = {"value": graph.content_equals(graphs[args["otherGraph"]], **options)}
                else:
                    method = {
                        "InspectEndpoints": graph.inspect_endpoints, "GetGraphInfo": graph.info,
                        "AddVertex": graph.add_vertex, "AddEdge": graph.add_edge,
                        "RemoveEntity": graph.remove_entity, "GetEntity": graph.get_entity,
                        "ContainsEntity": graph.has_entity, "SelectEntities": graph.select_entities,
                        "Validate": graph.validate, "UpdateAttributes": graph.update_attributes,
                        "SetAttribute": graph.set_attribute, "RemoveAttribute": graph.remove_attribute,
                        "OutEdges": graph.out_edges, "InEdges": graph.in_edges, "Neighbors": graph.neighbors,
                        "ReconnectEdge": graph.reconnect_edge, "BeginTransaction": graph.begin_transaction,
                    }[op]
                    raw = method(**args)
            result = result_data(op, raw)
            if "saveResultAs" in step:
                # Store the actual returned object and an independent normalized observation.
                saved[step["saveResultAs"]] = (op, raw, json.loads(json.dumps(result)))
            result["outcome"] = "accepted"
        except GraphError as exc:
            result = dict(outcome="rejected", code=exc.code)
        states = {h: observe(g) for h, g in graphs.items()}
        for h, state in states.items():
            known = tokens.setdefault(h, {})
            if state["revision"] not in known.values():
                known[f"r{len(known)}"] = state["revision"]
        yield dict(id=step["id"], result=result, states=states)


def trace(path):
    suite = json.loads(Path(path).read_text(encoding="utf-8"))
    capabilities = AGraph.describe_capabilities()
    scenarios = []
    for case in suite["scenarios"]:
        inputs = [{k: v for k, v in step.items() if k != "expect"} for step in case["steps"]]
        proc = subprocess.run([sys.executable, "-B", __file__], input=json.dumps(inputs),
                              text=True, capture_output=True, check=True)
        scenarios.append(dict(id=case["id"], status="executed", steps=json.loads(proc.stdout)))
    return dict(traceFormat="agraph-conformance-trace", fixtureVersion=suite["fixtureVersion"],
                implementation="python-agraph-p1", capabilities=capabilities, scenarios=scenarios)


if __name__ == "__main__":
    print(json.dumps(trace(sys.argv[1]) if len(sys.argv) > 1 else list(run(json.load(sys.stdin)))))
