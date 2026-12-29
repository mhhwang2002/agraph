"""Run one structural scenario in a fresh process."""
import json
import re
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


class CandidateSequence:
    """A finite test-only candidate source with observed invocation count."""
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


def run(steps):
    graphs = {}
    generators = {}
    for step in steps:
        op, handle, args = step["op"], step["graph"], step["args"]
        try:
            if op == "CreateGraph":
                options = {}
                if "graphId" in args:
                    options["graph_id"] = args["graphId"]
                if "profile" in args:
                    options["profile"] = args["profile"]
                generator = None
                if "entityCandidates" in args:
                    generator = CandidateSequence(args["entityCandidates"])
                    options["entity_id_generator"] = generator
                graph = AGraph.create(**options)
                graphs[handle] = graph
                if generator is not None:
                    generators[handle] = generator
                result = {"value": {"graphId": graph.info().context["graphId"]}}
            elif op == "ProbeAllocatorCalls":
                result = {"value": generators[handle].calls}
            elif op == "ProbeDefaultUuid":
                result = {"value": probe_default_uuid(args["count"])}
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

