"""Language-native alias, allocation callback, and profile guards."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"python"))
from agraph import AGraph, GraphError
from transaction import TransactionalGraph, capture_transaction_ledger
from schema import SchemaRegistry
from interchange import encode

def reject(code, f):
    try:
        f()
    except GraphError as exc:
        assert exc.code==code,(code,exc.code)
    else:
        raise AssertionError(code)

def main():
    legacy=AGraph.create(graph_id="native-legacy")
    assert legacy.describe_capabilities()["features"]==[]
    reject("UNSUPPORTED_FEATURE",legacy.begin_transaction)
    g=TransactionalGraph.create(graph_id="native-alias")
    t=g.begin_transaction()
    attrs={"list":[{"a":1}]}
    r=t.add_vertex(attrs,id="a")
    attrs["list"][0]["a"]=99
    r.value["attrs"]["list"][0]["a"]=88
    read=t.get_entity("a")
    read.value["attrs"]["list"][0]["a"]=77
    assert t.get_entity("a").value["attrs"]["list"][0]["a"]==1
    assert g.get_entity("a").value is None
    t.commit()
    assert g.get_entity("a").value["attrs"]["list"][0]["a"]==1
    ledger=capture_transaction_ledger(g)
    ledger[0]["kind"]="edge"
    assert capture_transaction_ledger(g)==[{"id":"a","kind":"vertex"}]
    assert "transactions" in g.info().value["capabilities"]["features"]
    reject("INVALID_ARGUMENT",lambda:encode(g))
    reject("LOGICAL_REFERENCE_NOT_ALLOWED",lambda:g.add_vertex({"graph":g},id="ref"))
    doc=json.loads((HERE.parent/"schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_text(encoding="utf-8"))
    doc["definition"]["types"]["Player"]["attributes"]["aliases"]={"required":False,"value":{"type":"list","items":{"type":"string"}},"default":["alias"]}
    reg=SchemaRegistry()
    schema=reg.publish(json.dumps(doc))
    typed=TransactionalGraph.create(graph_id="native-default")
    typed.activate_schema(reg,schema.ref)
    tx=typed.begin_transaction()
    player={"type":"Player","names":{"en":"A"}}
    first=tx.add_vertex(player,id="p")
    first.value["attrs"]["aliases"].append("wrong")
    second=tx.add_vertex(player,id="q")
    assert second.value["attrs"]["aliases"]==["alias"]
    tx.commit()
    assert typed.get_entity("p").value["attrs"]["aliases"]==["alias"]
    schema.definition["types"].clear()
    assert typed.validate().value["status"]=="valid"
    # A caught reentrant attempt neither changes authority nor aborts the outer stage.
    def generator():
        reject("INVALID_ARGUMENT",lambda:authority.add_vertex({},id="intruder"))
        reject("INVALID_ARGUMENT",active.commit)
        reject("INVALID_ARGUMENT",active.rollback)
        assert authority.info().value["entityCount"]==0
        return "generated"
    authority=TransactionalGraph.create(graph_id="native-reentry",entity_id_generator=generator)
    active=authority.begin_transaction()
    active.add_vertex()
    assert active.state=="open" and authority.info().value["entityCount"]==0
    active.commit()
    assert authority.has_entity("generated").value and not authority.has_entity("intruder").value
    # Uncaught callback failure aborts and consumes no committed ID.
    def bad_generator():
        return bad.add_vertex({},id="intruder")
    bad=TransactionalGraph.create(graph_id="native-reentry-bad",entity_id_generator=bad_generator)
    failed=bad.begin_transaction()
    reject("ID_ALLOCATION_FAILED",failed.add_vertex)
    assert failed.state=="aborted" and capture_transaction_ledger(bad)==[]
    assert bad.info().context["revision"]=="0"
    print("Python native guards PASS")
if __name__=="__main__":
    main()
