"""Run one structural scenario in a fresh process."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from agraph import AGraph, GraphError


def observe(graph):
    info = graph.info()
    records = graph.select_entities()
    assert info.context == records.context == graph.info().context
    return {k: info.value[k] for k in ("profile", "valueProfile", "schema")} | dict(
        graphId=info.context["graphId"], revision=info.context["revision"],
        records=records.value, allocated=graph._ledger.copy())


def run(steps):
    graphs = {}
    for step in steps:
        op, handle, args = step["op"], step["graph"], step["args"]
        try:
            if op == "CreateGraph":
                graph = AGraph.create(graph_id=args["graphId"], profile=args.get("profile", "initial-general"))
                graphs[handle] = graph
                result = {"value": {"graphId": graph.info().context["graphId"]}}
            else:
                graph = graphs[handle]
                method = {
                    "InspectEndpoints": graph.inspect_endpoints,
                    "GetGraphInfo": graph.info, "AddVertex": graph.add_vertex,
                    "AddEdge": graph.add_edge, "RemoveEntity": graph.remove_entity,
                    "GetEntity": graph.get_entity, "ContainsEntity": graph.has_entity,
                    "SelectEntities": graph.select_entities, "Validate": graph.validate,
                }[op]
                result = vars(method(**args))
                if op == "Validate":
                    assert set(result["value"].pop("checked")) >= {"identity", "incidence", "profile"}
            result["outcome"] = "accepted"
        except GraphError as exc:
            result = dict(outcome="rejected", code=str(exc))
        yield dict(id=step["id"], result=result, states={h: observe(g) for h, g in graphs.items()})


if __name__ == "__main__":
    print(json.dumps(list(run(json.load(sys.stdin)))))

