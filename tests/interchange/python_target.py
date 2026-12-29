"""Run actual Python codec operations for the shared test runner."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from agraph import AGraph, GraphError, EntityRef, date_time
from interchange import decode, encode, decode_value, encode_value, MAX_BYTES


def rejects(code, action):
    try:
        action()
    except GraphError as exc:
        assert exc.code == code, (exc.code, code)
    else:
        raise AssertionError(f"Expected {code}")


def native():
    graph = AGraph.create(graph_id="NativeSports")
    graph.add_vertex({"$agraph": "ordinary", "__proto__": {"keep": True},
                      "date": date_time("2024-02-29T12:00:00.123-05:00"),
                      "list": [10.0, True, None, 1.5, float(2**53)], "name": "홍길동"}, id="P")
    graph.add_vertex(id="S")
    graph.add_edge("P","S", {"score":10.0}, id="e")
    graph.add_edge("e","S", id="e2")
    graph.add_vertex(id="old")
    graph.add_edge("old","P",id="old-edge")
    graph.remove_entity("old")
    rejects("INVALID_ENDPOINT", lambda: graph.add_edge("P","absent",id="never"))
    rejects("ENTITY_ID_REUSED", lambda: graph.add_vertex(id="old"))
    full, checkpoint = encode(graph), encode(graph,checkpoint=True)
    copy = decode(full)
    same = decode(checkpoint)
    assert copy.graph_id == same.graph_id == "NativeSports"
    assert copy.revision == same.revision == "7"
    assert not hasattr(copy, "add_vertex") and not hasattr(same, "add_vertex")
    assert not hasattr(copy, "_ledger") and not hasattr(same, "_ledger")
    rejects("UNSUPPORTED_FEATURE", lambda: encode(copy,checkpoint=True))
    rejects("DUPLICATE_GRAPH_ID", lambda: AGraph.create(graph_id=copy.graph_id))
    imported = copy.get_entity("P")["attrs"]
    assert imported["date"] == graph.get_entity("P").value["attrs"]["date"]
    assert imported["list"] == [10, True, None, 1.5, float(2**53)]
    malformed = json.loads(full)
    malformed["entities"].append(malformed["entities"][0])
    rejects("INVALID_PAYLOAD", lambda: decode(json.dumps(malformed)))
    copy.get_entity("P")["attrs"]["list"].append(123)
    assert len(copy.get_entity("P")["attrs"]["list"]) == 5
    assert encode(copy) == full
    assert encode(same,checkpoint=True) == checkpoint
    assert encode(same) == full
    assert encode(graph,checkpoint=True) == checkpoint
    # Failed candidate was never added to the checkpoint ledger.
    assert "never" not in {e["id"] for e in json.loads(checkpoint)["allocationLedger"]["entries"]}
    assert json.loads(full).get("allocationLedger") is None
    cycle=[]; cycle.append(cycle)
    rejects("INVALID_ATTRIBUTE_VALUE",lambda:encode_value(cycle))
    rejects("INVALID_ATTRIBUTE_VALUE",lambda:encode_value(2**53))
    rejects("INVALID_ATTRIBUTE_VALUE",lambda:encode_value(float("inf")))
    rejects("LOGICAL_REFERENCE_NOT_ALLOWED",lambda:encode_value(EntityRef("NativeSports","P")))
    rejects("INVALID_PAYLOAD",lambda:decode_value(b" "*(MAX_BYTES+1)))
    class Bad(dict):
        def items(self): raise AssertionError("Callback executed")
    rejects("INVALID_ATTRIBUTE_VALUE",lambda:encode_value(Bad(x=1)))
    return {"fullGraph":full,"checkpoint":checkpoint,"localGuards":"PASS"}


def evaluate(case):
    wire=case["wire"]
    if case.get("encoding")=="hex":
        wire=bytes.fromhex(wire)
    try:
        if case["subject"]=="value":
            encoded=encode_value(decode_value(wire))
        else:
            snapshot=decode(wire)
            encoded=encode(snapshot,checkpoint=snapshot.payload_kind=="checkpoint")
        return {"id":case["id"],"wire":encoded}
    except GraphError as exc:
        return {"id":case["id"],"error":exc.code}


request=json.load(sys.stdin)
print(json.dumps({"target":"python","cases":[evaluate(c) for c in request["cases"]],
                  **({"native":native()} if request.get("native") else {})},ensure_ascii=True))
