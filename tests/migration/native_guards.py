"""Python-specific guard cases for trusted-local P4-05 API."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"python"))
from agraph import GraphError
from schema import SchemaRegistry
from transaction import TransactionalGraph
from interchange import encode
from typed_interchange import decode_typed,encode_typed
def reject(code,fn):
    try:fn()
    except GraphError as e:assert e.code==code,(code,e.code)
    else:raise AssertionError(code)
d=json.loads(Path(__file__).with_name("schemas.json").read_text())
r=SchemaRegistry();v1=r.publish(json.dumps(d["v1"]));v3=r.publish(json.dumps(d["v3"]))
g=TransactionalGraph.create(graph_id="native-guard");g.activate_schema(r,v1.ref);g.add_vertex({"type":"A"},id="a")
plan=[{"from":"A","to":"D"}]
m=g.begin_migration(r,v3.ref,source_ref=v1.ref,type_mapping=plan);plan.clear()
m.map_type("a","D",{"set":{"score":3}});m.commit()
wire=encode_typed(g,embed_schema=True);snap=decode_typed(wire,registry=r)
reject("INVALID_ARGUMENT",lambda:encode(snap))
reject("UNSUPPORTED_FEATURE",lambda:encode_typed(snap,checkpoint=True))
reject("INVALID_ARGUMENT",lambda:decode_typed(wire,trusted_embedded=1))
reject("INVALID_ARGUMENT",lambda:decode_typed(wire,registry={}))
assert snap.domain_schema==v3.ref
ref=snap.domain_schema;ref["version"]="wrong";assert snap.domain_schema==v3.ref
schema=snap.schema_definition;schema["definition"]["version"]="wrong";assert snap.schema_definition["definition"]["version"]=="3"
t=g.begin_transaction()
reject("INVALID_ARGUMENT",lambda:t.change_type())
assert t.state=="aborted"
print("Python P4-05 native guards PASS")
