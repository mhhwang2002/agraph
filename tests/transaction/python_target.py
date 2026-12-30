"""Run input-only transaction scenarios and report real authority state."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from agraph import GraphError
from schema import SchemaRegistry
from transaction import TransactionalGraph, capture_transaction_ledger
from interchange import encode, encode_value

HERE = Path(__file__).resolve().parent
DEMO = json.loads((HERE.parent / "schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf-8"))["entities"]
SCHEMA = json.loads((HERE.parent / "schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_text(encoding="utf-8"))

def normalize(obj):
    if hasattr(obj, "__dict__"):
        return normalize(vars(obj))
    if type(obj) is dict:
        return {k: normalize(v) for k, v in obj.items()}
    if type(obj) is list:
        return [normalize(v) for v in obj]
    return obj

def run(case):
    generated = iter(case.get("generated", []))
    options = {"graph_id": "tx-" + case["id"], "profile": case.get("profile", "initial-general")}
    if "generated" in case:
        options["entity_id_generator"] = lambda: next(generated)
    graph = TransactionalGraph.create(**options)
    registries = {}
    for name, variation in {"demo":"demo", "same":"demo", "conflict":"conflict", "v2":"v2"}.items():
        doc = json.loads(json.dumps(SCHEMA))
        if variation == "conflict":
            doc["definition"]["types"]["Player"]["attributes"]["active"]["default"] = False
        if variation == "v2":
            doc["definition"]["version"] = "demo-3"
        reg = SchemaRegistry()
        registries[name] = (reg, reg.publish(json.dumps(doc)).ref)
    handles, results = {}, []
    for step in case["steps"]:
        op, args, kwargs = step["op"], step.get("args", []), step.get("kwargs", {})
        target = graph if "tx" not in step else handles[step["tx"]]
        outcome = {}
        try:
            if op == "begin":
                handle = graph.begin_transaction(**kwargs)
                handles[step["name"]] = handle
                result = {"state":handle.state}
            elif op == "activate":
                registry, ref = registries[step.get("registry", "demo")]
                result = graph.activate_schema(registry, step.get("ref", ref), **kwargs)
            elif op == "load_demo":
                for r in DEMO:
                    attrs = r["attrs"]
                    if r["kind"] == "vertex":
                        target.add_vertex(attrs, id=r["id"])
                    else:
                        target.add_edge(r["src"], r["dst"], attrs, id=r["id"])
                result = {"loaded":len(DEMO)}
            elif op == "encode":
                result = encode(target)
            else:
                result = getattr(target, op)(*args, **kwargs)
            outcome["result"] = normalize(result)
        except GraphError as err:
            outcome["error"] = err.code
            if hasattr(err, "issues"):
                outcome["schema"] = err.schema
                outcome["issues"] = sorted(err.issues, key=lambda i: (i["entityId"], i["code"], i["rule"], str(i["path"])))
        info = graph.info()
        outcome["authority"] = {"revision":info.context["revision"], "schema":info.value["schema"],
            "records":graph.select_entities(order="id-asc").value, "ledger":capture_transaction_ledger(graph)}
        outcome["handles"] = {k:v.state for k,v in handles.items()}
        results.append(outcome)
    return results

if __name__ == "__main__":
    print(json.dumps([run(c) for c in json.load(sys.stdin)], ensure_ascii=False))
