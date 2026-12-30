"""Actual P4-05 target. No expected results are provided to this process."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"python"))
from agraph import GraphError
from schema import SchemaRegistry
from transaction import TransactionalGraph,capture_transaction_ledger
from typed_interchange import encode_typed,decode_typed

HERE=Path(__file__).resolve().parent
SCHEMAS=json.loads((HERE/"schemas.json").read_text())
DEMO=json.loads((HERE.parent/"schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf8"))
def registries():
    result={}
    for name,d in SCHEMAS.items():
        r=SchemaRegistry();schema=r.publish(json.dumps(d));result[name]=(r,schema.ref)
    return result
REG=registries()
def normalize(v):
    if hasattr(v,"__dict__"):return normalize(vars(v))
    if type(v) is list:return [normalize(i) for i in v]
    if type(v) is dict:return {k:normalize(x) for k,x in v.items()}
    return v

def scenario(c):
    g=TransactionalGraph.create(graph_id="p405-"+c["id"]);handles={};trace=[]
    for step in c["steps"]:
        op=step["op"];args=step.get("args",[]);kw=step.get("kw",{})
        target=handles[step["tx"]] if "tx" in step else g
        got={}
        try:
            if op=="activate":
                r,ref=REG[step["reg"]];res=g.activate_schema(r,ref,**kw)
            elif op=="migration":
                r,ref=REG[step["reg"]];h=g.begin_migration(r,ref,**kw);handles[step["handle"]]=h;res={"state":h.state}
            elif op=="begin":
                h=g.begin_transaction(**kw);handles[step["handle"]]=h;res={"state":h.state}
            elif op=="add_vertex":res=target.add_vertex(args[1],id=args[0],**kw)
            elif op=="add_edge":res=target.add_edge(args[1],args[2],args[3],id=args[0],**kw)
            elif op=="read":res=target.get_entity(*args)
            elif op=="encode":res=json.loads(encode_typed(g,**kw))
            else:res=getattr(target,op)(*args,**kw)
            got["result"]=normalize(res)
        except GraphError as e:got["error"]=e.code
        info=g.info();got["authority"]={"revision":info.context["revision"],"schema":info.value["schema"],
            "records":g.select_entities(order="id-asc").value,"ledger":capture_transaction_ledger(g)}
        got["handles"]={k:t.state for k,t in handles.items()}
        trace.append(got)
    return trace

def wire(c):
    r=REG[c["registry"]][0] if c.get("registry") else None
    try:
        snap=decode_typed(c["source"],registry=r,trusted_embedded=c.get("trusted_embedded",False))
        return {"wire":snap.to_json(),"readonly":not hasattr(snap,"add_vertex")}
    except GraphError as e:return {"error":e.code}

def native():
    r=SchemaRegistry();schema=r.publish((HERE.parent/"schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_text(encoding="utf8"))
    g=TransactionalGraph.create(graph_id=DEMO["graphId"]);g.activate_schema(r,schema.ref);t=g.begin_transaction()
    for record in DEMO["entities"]:
        if record["kind"]=="vertex":t.add_vertex(record["attrs"],id=record["id"])
        else:t.add_edge(record["src"],record["dst"],record["attrs"],id=record["id"])
    t.add_vertex({"type":"Player","names":{"en":"Temporary"}},id="retired-demo")
    t.remove_entity("retired-demo");t.commit()
    full=encode_typed(g,embed_schema=True)
    checkpoint=encode_typed(g,checkpoint=True,embed_schema=True)
    snap=decode_typed(checkpoint,registry=r)
    assert not hasattr(snap,"add_vertex")
    first=snap.entities[0];first["attrs"]["tampered"]=True
    assert "tampered" not in snap.entities[0]["attrs"]
    assert json.loads(encode_typed(snap,embed_schema=True))==json.loads(full)
    assert json.loads(encode_typed(snap,checkpoint=True,embed_schema=True))==json.loads(checkpoint)
    return {"full":full,"checkpoint":checkpoint}
def route(source):
    obj=json.loads(source)
    embedded="schemaDefinition" in obj
    r=None if embedded else REG["v1"][0]
    s=decode_typed(source,registry=r,trusted_embedded=embedded)
    return encode_typed(s,checkpoint=s.payload_kind=="checkpoint",embed_schema=embedded)
if __name__=="__main__":
    inp=json.load(sys.stdin)
    print(json.dumps({"traces":[scenario(c) for c in inp.get("scenarios",[])],
                      "wires":[wire(c) for c in inp.get("wires",[])],
                      "native":native() if inp.get("native") else {},
                      "roundTrips":[route(x) for x in inp.get("routes",[])]},ensure_ascii=False))
