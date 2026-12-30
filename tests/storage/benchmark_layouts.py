"""Reproducible B/C layout benchmark on an isolated real MongoDB replica set.

The public AGraph API path and lower-level indexed DB reads are intentionally
measured separately. Raw reads are diagnostics, NOT AGraph observation APIs.
No external database URI is accepted; only the spawned local mongod is used.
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
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.agraph import date_time
from python.mongo_backend import MongoStorageAdapter
from run_local_replica_set import wait_for


GRAPH = "sports"
COLLECTIONS = ("graphs", "schemas", "vertices", "edges", "entities", "allocated_ids")
API_METRICS = ("create", "update_one", "full_graph", "entity", "partial_graph")
RAW_METRICS = ("raw_entity", "raw_out_edges", "raw_vertices", "raw_all_entities")


def player_id(i):
    return f"p{i:06d}"


def workload(n):
    """Exactly n players, 2n matches, 4n PlayedIn edges; all IDs deterministic."""
    commands = [{"op": "add_vertex", "id": player_id(i),
                 "attrs": {"type": "Player", "names": {"ko": f"선수 {i}", "en": f"Player {i}"},
                           "active": True, "ranking": 1000 + i}} for i in range(n)]
    for i in range(2*n):
        commands.append({"op": "add_vertex", "id": f"m{i:06d}",
                         "attrs": {"type": "SinglesMatch", "playedAt": date_time("2026-12-29T12:00:00Z"),
                                   "sport": "Tennis", "round": i % 8}})
    for i in range(2*n):
        for j, player in enumerate((i % n, (i + n//2 + 1) % n)):
            commands.append({"op": "add_edge", "id": f"e{i:06d}-{j}", "src": player_id(player),
                             "dst": f"m{i:06d}", "attrs": {"type": "PlayedIn", "score": [6, 4] if j == 0 else [4, 6]}})
    return commands


def timed(f):
    start = time.perf_counter_ns()
    value = f()
    return (time.perf_counter_ns()-start)/1e6, value


def measure(samples, f, verify, count):
    for i in range(count):
        elapsed, value = timed(lambda: f(i))
        verify(value, i)  # Outside timer; no silent failed samples.
        samples.append(elapsed)


def ensure(condition, message):
    if not condition:
        raise AssertionError(message)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def index_names(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "indexName":
                yield v
            else:
                yield from index_names(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from index_names(v)


def explain(db, name, query):
    r = db.command("explain", {"find": name, "filter": query}, verbosity="executionStats")
    s = r["executionStats"]
    return {"indexes": sorted(set(index_names(r["queryPlanner"]["winningPlan"]))),
            "returned": s["nReturned"], "docsExamined": s["totalDocsExamined"],
            "keysExamined": s["totalKeysExamined"]}


def one_trial(client, n, layout, commands, repeat, reads, raw_reads):
    dbname = "agraph_benchmark_" + uuid4().hex
    db = client[dbname]
    metrics = {k: [] for k in API_METRICS + RAW_METRICS}
    try:
        store = MongoStorageAdapter(db)  # Provisioning excluded.
        ms, creation = timed(lambda: store.create_graph(GRAPH, layout=layout, operations=commands))
        ensure(creation.revision == "1", "initial revision")
        metrics["create"].append(ms)
        checkpoint = json.loads(store.load_checkpoint(GRAPH).to_json())
        ensure(len(checkpoint["entities"]) == 7*n, "entity count")
        ensure(len(checkpoint["allocationLedger"]["entries"]) == 7*n, "ledger count")
        start_digest = fingerprint(checkpoint)
        update = {"op": "set_attribute", "key": player_id(0), "name": "ranking", "value": 2000}
        ms, changed = timed(lambda: store.commit(GRAPH, [update], expected_revision="1"))
        ensure(changed.changed and changed.revision == "2", "update revision")
        metrics["update_one"].append(ms)
        after = json.loads(store.load_checkpoint(GRAPH).to_json())
        end_digest = fingerprint(after)
        ensure(next(r for r in after["entities"] if r["id"] == player_id(0))["attrs"]["ranking"] == 2000,
               "update value")
        del checkpoint, after
        vertex_collection = db.agraph_vertices if layout == "B" else db.agraph_entities
        edge_collection = db.agraph_edges if layout == "B" else db.agraph_entities

        def validate_full(value, i):
            ensure(len(value.entities) == 7*n and value.context["revision"] == "2", "full graph")
        def validate_entity(value, i):
            ensure(value["value"]["status"] == "present" and
                   value["value"]["entity"]["id"] == player_id(i % n), "entity")
        def validate_partial(value, i):
            ensure({r["id"] for r in value.entities} ==
                   {f"e{i:06d}-0", player_id(i % n), f"m{i:06d}"} and
                   value.context["revision"] == "2", "partial closure")
        def validate_raw_entity(value, i):
            ensure(value and value["id"] == player_id(i % n) and value["kind"] == "vertex", "raw entity")
        def validate_raw_out_edges(value, i):
            ensure(len(value) == 4 and all(r["src"] == player_id(i % n) for r in value), "raw edges")
        def validate_raw_vertices(value, i):
            ensure(len(value) == 3*n and all(r["kind"] == "vertex" for r in value), "raw vertices")
        def validate_raw_all(value, i):
            ensure(len(value) == 7*n and len({r["id"] for r in value}) == 7*n, "raw records")

        operations = [
            ("full_graph", lambda i: store.load_graph(GRAPH), validate_full, reads),
            ("entity", lambda i: store.load_entity(GRAPH, player_id(i % n)), validate_entity, reads),
            ("partial_graph", lambda i: store.load_partial_graph(GRAPH, [f"e{i:06d}-0"],
                scope_id="benchmark", scope_version="1"), validate_partial, reads),
            ("raw_entity", lambda i: vertex_collection.find_one({"graphId": GRAPH, "id": player_id(i % n)}),
                validate_raw_entity, raw_reads),
            ("raw_out_edges", lambda i: list(edge_collection.find({"graphId": GRAPH, "src": player_id(i % n)})),
                validate_raw_out_edges, raw_reads),
            ("raw_vertices", lambda i: list(vertex_collection.find({"graphId": GRAPH, "kind": "vertex"})),
                validate_raw_vertices, reads),
            ("raw_all_entities", lambda i: (list(vertex_collection.find({"graphId": GRAPH})) +
                list(edge_collection.find({"graphId": GRAPH}))) if layout == "B" else
                list(vertex_collection.find({"graphId": GRAPH})), validate_raw_all, reads),
        ]
        # A single warm-up per operation; vary order in paired replicates.
        if repeat % 2:
            operations.reverse()
        for key, operation, verify, count in operations:
            verify(operation(0), 0)
            measure(metrics[key], operation, verify, count)

        # Explain & collection statistics are outside timers. The fsync applies
        # only to this benchmark's isolated server, never an external database.
        queries = {
            "raw_entity": explain(db, vertex_collection.name, {"graphId": GRAPH, "id": player_id(0)}),
            "raw_out_edges": explain(db, edge_collection.name, {"graphId": GRAPH, "src": player_id(0)}),
            "raw_vertices": explain(db, vertex_collection.name, {"graphId": GRAPH, "kind": "vertex"}),
        }
        client.admin.command("fsync")
        stats = {}
        for name in COLLECTIONS:
            s = db.command("collStats", "agraph_" + name, scale=1)
            stats[name] = {k: int(s[k]) for k in ("count", "size", "storageSize", "totalIndexSize")}
        ensure(stats["allocated_ids"]["count"] == 7*n, "physical ledger")
        ensure(stats["graphs"]["count"] == 1, "physical graph metadata")
        if layout == "B":
            ensure(stats["vertices"]["count"] == 3*n and stats["edges"]["count"] == 4*n and
                   stats["entities"]["count"] == 0, "physical B")
        else:
            ensure(stats["entities"]["count"] == 7*n and stats["vertices"]["count"] == 0 and
                   stats["edges"]["count"] == 0, "physical C")
        return {"players": n, "vertices": 3*n, "edges": 4*n, "entities": 7*n, "layout": layout,
                "repeat": repeat, "initialDigest": start_digest, "updatedDigest": end_digest,
                "sampleMs": metrics, "queries": queries, "collections": stats}
    finally:
        client.drop_database(dbname)


def summarize(trials, sizes):
    out = []
    for n in sizes:
        relevant = [t for t in trials if t["players"] == n]
        row = {"players": n, "vertices":3*n, "edges":4*n, "entities":7*n,
               "timings":{}, "space":{}}
        for k in API_METRICS + RAW_METRICS:
            grouped = {l: [statistics.median(t["sampleMs"][k]) for t in relevant if t["layout"] == l]
                       for l in ("B", "C")}
            paired = [c/b for b,c in zip(grouped["B"], grouped["C"])]
            entry = {l: {"medianMs": statistics.median(v), "minMs": min(v), "maxMs": max(v),
                         "trialMediansMs": v} for l,v in grouped.items()}
            entry["pairedRatioCOverB"] = {"median":statistics.median(paired),"min":min(paired),"max":max(paired)}
            row["timings"][k] = entry
        for key in ("count","size","storageSize","totalIndexSize"):
            row["space"][key] = {l: statistics.median(
                sum(d[key] for d in t["collections"].values()) for t in relevant if t["layout"] == l)
                for l in ("B","C")}
        row["explain"] = {l: next(t["queries"] for t in relevant if t["layout"] == l) for l in ("B","C")}
        out.append(row)
    return out


def run(args):
    from pymongo import MongoClient, version
    from pymongo.errors import PyMongoError
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    dbpath = output / "db"
    dbpath.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    name = "agraph-bench-" + uuid4().hex[:12]
    direct_uri = f"mongodb://127.0.0.1:{port}/?directConnection=true"
    uri = f"mongodb://127.0.0.1:{port}/?replicaSet={name}"
    command = [str(args.mongod.resolve(strict=True)), "--bind_ip", "127.0.0.1", "--port", str(port),
               "--replSet", name, "--dbpath", str(dbpath), "--wiredTigerCacheSizeGB", "0.25",
               "--nounixsocket", "--logpath", str(output/"mongod.log")]
    report = {"run":"RUN-012","status":"FAIL","platform":platform.platform(),
              "python":sys.version.split()[0], "pymongo":version, "cpuCount":__import__("os").cpu_count(),
              "topology":"single-member replica set / localhost", "wiredTigerCacheGB":0.25,
              "sizesPlayers":args.players,"pairedRepeats":args.repeats, "apiReadSamplesPerTrial":args.reads,
              "rawPointAndAdjacencySamplesPerTrial":args.raw_reads,
              "rawScanSamplesPerTrial":args.reads,"trials":[]}
    process = None
    try:
        with (output/"stdout.log").open("wb") as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        with MongoClient(direct_uri, serverSelectionTimeoutMS=750, connectTimeoutMS=750) as client:
            def ping():
                if process.poll() is not None:
                    raise RuntimeError("mongod exited")
                try: return client.admin.command("ping")["ok"] == 1
                except PyMongoError: return False
            wait_for(ping,40,"mongod did not respond")
            ensure(client.admin.command("serverStatus").get("pid") == process.pid, "unexpected listener")
            client.admin.command("replSetInitiate", {"_id":name,"members":[{"_id":0,"host":f"127.0.0.1:{port}"}]})
            def primary():
                try:
                    h = client.admin.command("hello")
                    return h.get("setName")==name and h.get("isWritablePrimary") is True
                except PyMongoError: return False
            wait_for(primary,60,"no PRIMARY")
            report["mongo"]=client.server_info()["version"]
        print("PRIMARY ready:",report["mongo"],flush=True)
        with MongoClient(uri,serverSelectionTimeoutMS=5000) as client:
            # Tiny untimed B/C warm-up before the measured trials.
            for layout in ("B","C"):
                one_trial(client,4,layout,workload(4),0,1,1)
            for n in args.players:
                cmds = workload(n)
                references = None
                for i in range(args.repeats):
                    for layout in (("B","C") if i%2==0 else ("C","B")):
                        t = one_trial(client,n,layout,cmds,i,args.reads,args.raw_reads)
                        hashes = t["initialDigest"],t["updatedDigest"]
                        if references is None: references = hashes
                        ensure(hashes==references,"logical B/C checkpoint mismatch across trials")
                        report["trials"].append(t)
                        print(f"N={7*n:5d} pair={i+1} {layout}: create={t['sampleMs']['create'][0]:.2f} ms; full={statistics.median(t['sampleMs']['full_graph']):.2f} ms; equal=True",flush=True)
                        (output/"partial-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        report["summary"]=summarize(report["trials"],args.players)
        report["logicalEquality"]="PASS"
        report["status"]="PASS"
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try: process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=20)
        report["serverExitCode"]=None if process is None else process.returncode
        paths = ["python/agraph.py","python/storage.py","python/mongo_backend.py","tests/storage/benchmark_layouts.py"]
        report["sourceSha256"]={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in paths}
        (output/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("Benchmark:",report["status"],flush=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mongod",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path,help="New directory")
    p.add_argument("--players",type=int,nargs="+",default=[20,100,300])
    p.add_argument("--repeats",type=int,default=6)
    p.add_argument("--reads",type=int,default=3)
    p.add_argument("--raw-reads",type=int,default=24)
    args=p.parse_args()
    if any(n<4 for n in args.players) or len(set(args.players))!=len(args.players) or min(args.repeats,args.reads,args.raw_reads)<1:
        p.error("positive sample counts, distinct player counts >=4 required")
    run(args)
