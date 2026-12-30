"""Actual Python query target; no expected results are received."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"python"))
from agraph import AGraph, EntityRef, GraphError, date_time
from interchange import encode, decode, _encode_value
from typed_interchange import encode_typed
from transaction import TransactionalGraph, capture_transaction_ledger
from schema import SchemaRegistry
from query import capture_query, decode_query
HERE=Path(__file__).resolve().parent
SCHEMA=(HERE.parent/"schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_text(encoding="utf8")
DEMO=json.loads((HERE.parent/"schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf8"))
REG=SchemaRegistry(); COMPILED=REG.publish(SCHEMA)
def reject(code,fn):
    try:fn()
    except GraphError as e:assert e.code==code,(code,e.code)
    else:raise AssertionError(code)
def snap_result(s):
    obj=json.loads(s.to_json())
    return {"wire":obj,"entityIds":[r["id"] for r in s.entities],"kind":s.context["payloadKind"],
            "context":s.context,"readonly":not hasattr(s,"add_vertex")}
def case(c,graphs):
    try:
        source=c.get("raw",json.dumps(graphs[c["source"]],ensure_ascii=False))
        s=decode_query(source,registry=REG if c.get("registry",True) else None,trusted_embedded=c.get("trustedEmbedded",False))
        original=s.to_json()
        op=c["op"]
        if op=="decode":return snap_result(s)
        kwargs={ {"edgeFilter":"edge_filter","entityFilter":"entity_filter","scopeId":"scope_id","scopeVersion":"scope_version"}.get(k,k):v for k,v in c["kw"].items()}
        result=getattr(s,op)(*c["args"],**kwargs)
        assert s.to_json()==original
        if op in ("extract_subgraph","project_view"):
            out=snap_result(result)
            if op=="project_view":out["viewRecords"]=out["wire"]["entities"]
            return out
        out={"result":_encode_value(result)}
        if op=="select":
            out.update(matchIds=[r["id"] for r in result["value"]["matches"]],unknownIds=result["value"]["unknownIds"])
        if op=="validate_schema":out.update(bounds=result["cardinalityBounds"],issueRules=sorted({i["rule"] for i in result["issues"]}))
        return out
    except GraphError as e:return {"error":e.code}
def native():
    g=TransactionalGraph.create(graph_id=DEMO["graphId"]);g.activate_schema(REG,COMPILED.ref)
    tx=g.begin_transaction()
    for r in DEMO["entities"]:
        if r["kind"]=="vertex":tx.add_vertex(r["attrs"],id=r["id"])
        else:tx.add_edge(r["src"],r["dst"],r["attrs"],id=r["id"])
    tx.commit()
    pre=encode_typed(g,checkpoint=True);ledger=capture_transaction_ledger(g)
    s=capture_query(g);assert s.context["revision"]=="2"
    assert s.lookup(EntityRef(DEMO["graphId"],"P001"))["value"]["entity"]["attrs"]["names"]["ko"]=="김민수"
    p=s.extract_subgraph(["E010","E011","E012"],scope_id="singles",scope_version="1")
    d=s.extract_subgraph(["E018","E019","E020","E021","E022","E023"],scope_id="doubles",scope_version="1")
    v=s.project_view([{"key":"P001","attrs":["names"]},{"key":"E010","attrs":["scores"],"endpoints":["src"]}],scope_id="public",scope_version="1")
    assert encode_typed(g,checkpoint=True)==pre and capture_transaction_ledger(g)==ledger
    p.entities[0]["attrs"]["scores"]=[99];p.context["scope"]["scopeId"]="tampered"
    assert p.context["scope"]["scopeId"]=="singles" and p.lookup("E010")["value"]["entity"]["attrs"]["scores"]==[6,4,6]
    reject("INVALID_ARGUMENT",lambda:encode(p))
    reject("INVALID_ARGUMENT",lambda:encode_typed(p))
    reject("UNSUPPORTED_FEATURE",lambda:decode(p.to_json()))
    tx=g.begin_transaction();tx.set_attribute("P001","active",False)
    reject("INVALID_ARGUMENT",lambda:capture_query(tx))
    assert capture_query(g).attribute("P001","active")["value"]["value"] is True
    tx.commit();assert capture_query(g).context["revision"]=="3" and s.context["revision"]=="2"
    assert s.attribute("P001","active")["value"]["value"] is True
    assert capture_query(g).attribute("P001","active")["value"]["value"] is False
    assert capture_transaction_ledger(g)==ledger
    # Untyped authority and detached mutable values.
    u=AGraph.create(graph_id="query-native-untyped");u.add_vertex({"t":date_time("2026-12-29T00:00:00Z"),"list":[1]},id="A")
    full=capture_query(u);full.lookup("A")["value"]["entity"]["attrs"]["list"].append(2)
    assert full.lookup("A")["value"]["entity"]["attrs"]["list"]==[1]
    t=TransactionalGraph.create(graph_id="query-native-untyped-tx");t.add_vertex({},id="a")
    assert capture_query(t).lookup("a")["value"]["status"]=="present"
    return {"singles":snap_result(p),"doubles":snap_result(d),"view":snap_result(v),"full":snap_result(s),"untyped":snap_result(full)}
def main():
    payload=json.load(sys.stdin)
    if "roundTrips" in payload:return {"roundTrips":[snap_result(decode_query(json.dumps(o),registry=REG)) for o in payload["roundTrips"]]}
    return {"cases":[case(c,payload["graphs"]) for c in payload["cases"]],"native":native()}
if __name__=="__main__":
    print(json.dumps(main(),ensure_ascii=False))
