"""RUN-013: verified vs indexed reads on the same isolated actual MongoDB.

No existing URI accepted. Paired warm samples, same revision and payloads.
The timed calls include PyMongo transactions, decoding and scoped checks.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import socket
import statistics
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.mongo_backend import MongoStorageAdapter
from python.storage import GraphStorageAdapter, _field
from python.agraph import EntityRef
from benchmark_layouts import workload, player_id, timed, ensure, explain, fingerprint
from run_local_replica_set import wait_for
from mongo_integration import code, run as prior_integration
from test_storage import demo, vertex
from test_pushdown import ops

METRICS = ("point", "partial", "adjacency", "selection")
GRAPH = "sports"
MODES = ("verified", "indexed")


def semantic_checks(client):
    checks = []
    def check(condition, message):
        ensure(condition, message)
        checks.append(message)
    for layout in ("B","C"):
        name = "agraph_pushdown_semantic_" + uuid4().hex
        db = client[name]
        try:
            a = MongoStorageAdapter(db)
            b = MongoStorageAdapter(db, query_mode="indexed")
            a.create_graph("g", layout=layout, operations=ops())
            a.create_graph("other", layout=layout, operations=[vertex("p", other=True)])
            a.commit("g", [{"op":"remove_entity","key":"retired"}], expected_revision="1")
            for key in ("p","f","retired","never"):
                check(a.load_entity("g",key) == b.load_entity("g",key), f"{layout} lookup {key}")
            check(code("CROSS_GRAPH_REFERENCE",lambda:b.load_entity("g",EntityRef("other","p"))),
                  f"{layout} foreign graph rejection")
            for ids in ([],["f"],["loop"],["f","p","f"]):
                def read(s):return s.load_partial_graph("g",ids,scope_id="client",scope_version="1").to_json()
                check(read(a)==read(b), f"{layout} closure {ids}")
            for direction in ("out","in","both"):
                for key in ("p","e"):
                    check(a.load_adjacency("g",key,direction)==b.load_adjacency("g",key,direction),
                          f"{layout} adjacency {key} {direction}")
            for f in ({"kind":"vertex"},{"attrsEq":{"type":"Player"}},
                      {"attrsEq":{"type":"Player","score":10.0}},{"attrsEq":{"type":["Player"]}}):
                check(a.select_entities("g",f)==b.select_entities("g",f), f"{layout} selection {f}")
            # Pin a real read transaction by reading metadata, then commit in
            # another session before its data/ledger queries. No test double.
            class InterleavingBackend:
                def __init__(self, mutation):
                    self.mutation = mutation
                    self.done = False
                def transact(self, work, *, write=False):
                    def callback(unit):
                        outer = self
                        class Proxy:
                            def __getattr__(self, k):return getattr(unit,k)
                            def find_one(self, name, q):
                                row=unit.find_one(name,q)
                                if name=="graphs" and not outer.done:
                                    outer.done=True
                                    outer.mutation()
                                return row
                        return work(Proxy())
                    return b._backend.transact(callback,write=write)
            before=a.load_entity("g","p")
            switching=InterleavingBackend(lambda:a.commit("g",[
                {"op":"set_attribute","key":"p","name":"test","value":True}],expected_revision="2"))
            check(GraphStorageAdapter(switching,query_mode="indexed").load_entity("g","p")==before and switching.done,
                  f"{layout} snapshot across concurrent committed attribute update")
            check(b.load_entity("g","p")["context"]["revision"]=="3" and
                  b.load_entity("g","p")["value"]["entity"]["attrs"]["test"] is True,
                  f"{layout} next snapshot sees commit")
            before=a.load_partial_graph("g",["f"],scope_id="s",scope_version="1").to_json()
            switching=InterleavingBackend(lambda:a.change_layout("g","C" if layout=="B" else "B",expected_revision="3"))
            snap=GraphStorageAdapter(switching,query_mode="indexed").load_partial_graph("g",["f"],scope_id="s",scope_version="1")
            check(snap.to_json()==before and switching.done, f"{layout} snapshot across committed layout switch")
            check(b.load_partial_graph("g",["f"],scope_id="s",scope_version="1").to_json()==before,
                  f"{layout} next snapshot after physical layout switch")
            # Actual typed schema and P4 interoperability.
            reg,ref,cmd=demo()
            a.create_graph("typed",layout=layout,registry=reg,schema_ref=ref,operations=cmd)
            check(a.load_entity("typed","P001")==b.load_entity("typed","P001"),f"{layout} typed point")
            edge_id=next(r["id"] for r in a.load_graph("typed").entities if r["kind"]=="edge")
            partial=b.load_partial_graph("typed",[edge_id],scope_id="s",scope_version="1")
            check(partial.to_json()==a.load_partial_graph("typed",[edge_id],scope_id="s",scope_version="1").to_json(),
                  f"{layout} typed partial parity")
            script="""import {decodeQuery} from './javascript/query.mjs';
            let data=''; for await(const x of process.stdin) data+=x;
            process.stdout.write(decodeQuery(data,{trustedEmbedded:true}).toJSONText());"""
            js=subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT,
                                       input=partial.to_json(),text=True)
            check(json.loads(js)==json.loads(partial.to_json()),f"{layout} typed Node decode")
            check(a.select_entities("typed",{"attrsEq":{"type":"Player"}})==
                  b.select_entities("typed",{"attrsEq":{"type":"Player"}}),f"{layout} typed selection")
            # In actual DB, corrupt one touched ledger entry; strict and
            # scoped read both reject. The graph is disposable.
            db.agraph_allocated_ids.delete_one({"graphId":"g","id":"p"})
            check(code("STORAGE_CORRUPT",lambda:b.load_entity("g","f")),f"{layout} touched ledger loss rejected")
            check(code("STORAGE_CORRUPT",lambda:a.load_checkpoint("g")),f"{layout} full audit rejects loss")
        finally:
            client.drop_database(name)
    return checks


def run_trial(client, monitor, n, layout, repeats):
    dbname="agraph_pushdown_" + uuid4().hex
    db=client[dbname]
    try:
        stores={"verified":MongoStorageAdapter(db),"indexed":MongoStorageAdapter(db,query_mode="indexed")}
        stores["verified"].create_graph(GRAPH,layout=layout,operations=workload(n))
        before=fingerprint(json.loads(stores["verified"].load_checkpoint(GRAPH).to_json()))
        def call(store, metric, i):
            if metric=="point":return store.load_entity(GRAPH,player_id(i%n))
            if metric=="partial":return store.load_partial_graph(GRAPH,[f"e{i:06d}-0"],
                        scope_id="benchmark",scope_version="1").to_json()
            if metric=="adjacency":return store.load_adjacency(GRAPH,player_id(i%n),"out")
            if metric=="selection":return store.select_entities(GRAPH,{"kind":"vertex","attrsEq":{"type":"Player"}})
            raise AssertionError(metric)
        def validate(metric,value,i):
            if metric=="point":
                ensure(value["value"]["entity"]["id"]==player_id(i%n),"point result")
            elif metric=="partial":
                wire=json.loads(value)
                ensure({e["id"] for e in wire["entities"]}==
                       {f"e{i:06d}-0",player_id(i%n),f"m{i:06d}"},"closure")
            elif metric=="adjacency":
                ensure(len(value["value"]["edgeIds"])==4 and len(value["value"]["neighborIds"])==4,"incidence")
            else:
                ensure(len(value["value"]["matches"])==n and not value["value"]["unknownIds"],"selection")
        samples={m:{mode:[] for mode in MODES} for m in METRICS}
        transfers={}
        for m in METRICS:
            base=None
            transfers[m]={}
            for mode in MODES:
                monitor.reset()
                value=call(stores[mode],m,0)
                transfers[m][mode]=monitor.finish()
                validate(m,value,0)
                ensure(base is None or value==base,"diagnostic parity")
                base=value
                ensure(transfers[m][mode]["snapshotTransactions"]==1 and transfers[m][mode]["transactionIds"]==1,"single snapshot transaction")
        for i in range(repeats):
            for m in (METRICS if i%2==0 else METRICS[::-1]):
                vals={}
                for mode in (MODES if i%2==0 else MODES[::-1]):
                    ms,value=timed(lambda:call(stores[mode],m,i))
                    samples[m][mode].append(ms)
                    validate(m,value,i)
                    vals[mode]=value
                ensure(vals["verified"]==vals["indexed"],f"paired {m} parity")
        after=fingerprint(json.loads(stores["verified"].load_checkpoint(GRAPH).to_json()))
        ensure(before==after,"read must not mutate")
        edge_name="agraph_edges" if layout=="B" else "agraph_entities"
        vertex_name="agraph_vertices" if layout=="B" else "agraph_entities"
        queries={
            "point":explain(db,vertex_name,{"graphId":GRAPH,"id":{"$in":[player_id(0)]}}),
            "ledger":explain(db,"agraph_allocated_ids",{"graphId":GRAPH,"id":{"$in":[player_id(0)]}}),
            "adjacency":explain(db,edge_name,{"graphId":GRAPH,"src":player_id(0),"kind":"edge"}),
            "selection":explain(db,vertex_name,{"graphId":GRAPH,"kind":"vertex","$or":[
                {"attrs.type":"Player"},{"attrs."+_field("$agraph"):"map"}]})}
        summary={}
        for m, data in samples.items():
            row={k:{"medianMs":statistics.median(v),"minMs":min(v),"maxMs":max(v)} for k,v in data.items()}
            ratios=[v/i for v,i in zip(data["verified"],data["indexed"])]
            row["pairedSpeedup"]={"median":statistics.median(ratios),"min":min(ratios),"max":max(ratios)}
            summary[m]=row
        return {"players":n,"entities":7*n,"layout":layout,"samplesMs":samples,
                "summary":summary,"transfers":transfers,"explain":queries,"checkpointDigest":before}
    finally:
        client.drop_database(dbname)


def run(args):
    from pymongo import MongoClient, version
    from pymongo.errors import PyMongoError
    from pymongo.monitoring import CommandListener

    class Monitor(CommandListener):
        def __init__(self):
            self.active=False
        def reset(self):
            self.active=True
            self.pending={}
            self.counts={}
            self.finds=0
            self.transactions=set()
            self.snapshots=0
        def started(self,event):
            if not self.active:return
            c=event.command
            if event.command_name in ("find","getMore"):
                self.pending[event.request_id]=event.command_name
                self.finds+=event.command_name=="find"
                if c.get("startTransaction") is True and c.get("readConcern",{}).get("level")=="snapshot":
                    self.snapshots+=1
                self.transactions.add((str(c.get("lsid")),str(c.get("txnNumber"))))
        def succeeded(self,event):
            if not self.active or event.request_id not in self.pending:return
            self.pending.pop(event.request_id)
            cursor=event.reply["cursor"]
            name=cursor["ns"].split(".",1)[1]
            self.counts[name]=self.counts.get(name,0)+len(cursor.get("firstBatch",cursor.get("nextBatch",[])))
        def failed(self,event):
            if self.active:self.pending.pop(event.request_id,None)
        def finish(self):
            self.active=False
            ensure(not self.pending,"pending diagnostic commands")
            return {"findCommands":self.finds,"snapshotTransactions":self.snapshots,
                    "transactionIds":len(self.transactions),"documents":self.counts,
                    "totalDocuments":sum(self.counts.values())}

    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    dbpath=output/"db";dbpath.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    name="agraph-push-"+uuid4().hex[:12]
    direct=f"mongodb://127.0.0.1:{port}/?directConnection=true"
    uri=f"mongodb://127.0.0.1:{port}/?replicaSet={name}"
    command=[str(args.mongod.resolve(strict=True)),"--bind_ip","127.0.0.1","--port",str(port),
             "--replSet",name,"--dbpath",str(dbpath),"--wiredTigerCacheSizeGB","0.25",
             "--nounixsocket","--logpath",str(output/"mongod.log")]
    report={"run":"RUN-013","status":"FAIL","python":sys.version.split()[0],"pymongo":version,
            "platform":platform.platform(),"topology":"single-member replica set / localhost",
            "cacheGB":0.25,"sizesPlayers":args.players,"pairedSamples":args.repeats,
            "trials":[],"semanticChecks":[]}
    process=None
    try:
        with (output/"stdout.log").open("wb") as stream:
            process=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT)
        with MongoClient(direct,serverSelectionTimeoutMS=750,connectTimeoutMS=750) as c:
            def ping():
                if process.poll() is not None:raise RuntimeError("mongod exited")
                try:return c.admin.command("ping")["ok"]==1
                except PyMongoError:return False
            wait_for(ping,40,"mongod did not respond")
            ensure(c.admin.command("serverStatus").get("pid")==process.pid,"unexpected listener")
            c.admin.command("replSetInitiate",{"_id":name,"members":[{"_id":0,"host":f"127.0.0.1:{port}"}]})
            def primary():
                try:
                    h=c.admin.command("hello");return h.get("setName")==name and h.get("isWritablePrimary") is True
                except PyMongoError:return False
            wait_for(primary,60,"no PRIMARY")
            report["mongo"]=c.server_info()["version"]
        print("PRIMARY ready",report["mongo"],flush=True)
        monitor=Monitor()
        with MongoClient(uri,serverSelectionTimeoutMS=5000,event_listeners=[monitor]) as client:
            report["semanticChecks"]=semantic_checks(client)
            print(f"Actual indexed semantic checks: {len(report['semanticChecks'])} PASS",flush=True)
            for n in args.players:
                refs=[]
                for layout in ("B","C"):
                    trial=run_trial(client,monitor,n,layout,args.repeats)
                    refs.append(trial["checkpointDigest"])
                    report["trials"].append(trial)
                    print(f"N={7*n} {layout}: "+", ".join(
                        f"{m}: {trial['summary'][m]['verified']['medianMs']:.2f} -> {trial['summary'][m]['indexed']['medianMs']:.2f} ms" for m in METRICS),flush=True)
                    (output/"partial.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
                ensure(len(set(refs))==1,"logical B/C mismatch")
        report["logicalParity"]="PASS"
        report["status"]="PASS"
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill();process.wait(timeout=20)
        report["serverExitCode"]=None if process is None else process.returncode
        paths=["python/storage.py","python/mongo_backend.py","python/query.py","tests/storage/benchmark_pushdown.py",
               "tests/storage/test_pushdown.py","tests/storage/benchmark_layouts.py"]
        report["sourceSha256"]={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in paths}
        (output/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        print("Pushdown benchmark",report["status"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mongod",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--players",type=int,nargs="+",default=[20,100,300])
    p.add_argument("--repeats",type=int,default=5)
    args=p.parse_args()
    if any(n<4 for n in args.players) or len(set(args.players))!=len(args.players) or args.repeats<1:
        p.error("distinct player counts >=4 and positive repeats required")
    run(args)
