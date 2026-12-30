"""Launch an isolated real MongoDB, run integration and crash/restart checks.

Requires a caller-provided official mongod executable and PyMongo. This runner
never connects to an existing server, opens only a loopback listener, and uses
a new database directory. It deliberately kills only its own mongod process.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.mongo_backend import MongoStorageAdapter
from python.storage import GraphStorageAdapter
from mongo_integration import code, require
from test_storage import vertex, edge


def wait_for(check, timeout, message):
    stop = time.monotonic() + timeout
    while time.monotonic() < stop:
        if check():
            return
        time.sleep(.2)
    raise RuntimeError(message)


def pause_before_commit(uri, dbname, marker):
    """Worker that issues actual Mongo transaction writes but never commits them."""
    from pymongo import MongoClient
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        store = MongoStorageAdapter(client[dbname])

        class PausingBackend:
            def transact(self, work, *, write=False):
                def pause(unit):
                    result = work(unit)
                    marker.write_text("writes issued; commit not called\n", encoding="utf-8")
                    # Terminated by the parent. Never let the callback return.
                    while True:
                        time.sleep(1)
                return store._backend.transact(pause, write=write)

        GraphStorageAdapter(PausingBackend()).commit("restart", [
            vertex("uncommitted"), edge("uncommitted-edge", "uncommitted", "q")
        ], expected_revision="2")


def run(executable, output):
    from pymongo import MongoClient, version as driver_version
    from pymongo.errors import PyMongoError
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    dbpath = output / "db"
    dbpath.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    name = "agraph-test-" + uuid4().hex[:12]
    direct_uri = f"mongodb://127.0.0.1:{port}/?directConnection=true"
    uri = f"mongodb://127.0.0.1:{port}/?replicaSet={name}"
    report = {"topology": "single-member replica set on loopback",
              "driverVersion": driver_version, "status": "FAIL",
              "integrationChecks": [], "crashChecks": []}
    process = worker = None

    def start(suffix, initialize):
        nonlocal process
        log = output / f"mongod-{suffix}.log"
        command = [str(executable), "--bind_ip", "127.0.0.1", "--port", str(port),
                   "--replSet", name, "--dbpath", str(dbpath), "--wiredTigerCacheSizeGB", "0.25",
                   "--nounixsocket", "--logpath", str(log)]
        with (output / f"stdout-{suffix}.log").open("wb") as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT)
        with MongoClient(direct_uri, serverSelectionTimeoutMS=750, connectTimeoutMS=750) as client:
            def ping():
                if process.poll() is not None:
                    raise RuntimeError(f"mongod exited {process.returncode}; see {log.name}")
                try:
                    client.admin.command("ping")
                    return True
                except PyMongoError:
                    return False
            wait_for(ping, 40, "mongod did not respond")
            # The ephemeral port was released before mongod bound it. Verify
            # the server belongs to this runner before issuing any writes.
            if client.admin.command("serverStatus").get("pid") != process.pid:
                raise RuntimeError("Unexpected process listening on test port")
            if initialize:
                client.admin.command("replSetInitiate", {"_id": name, "members": [
                    {"_id": 0, "host": f"127.0.0.1:{port}"}]})
            def primary():
                try:
                    hello = client.admin.command("hello")
                    return hello.get("setName") == name and hello.get("isWritablePrimary") is True
                except PyMongoError:
                    return False
            wait_for(primary, 60, "Replica set did not elect a PRIMARY")
            report["mongoVersion"] = client.server_info()["version"]
            report["memberCount"] = len(client.admin.command("hello")["hosts"])
            print("PRIMARY ready:", report["mongoVersion"], suffix, flush=True)

    def crash_check(condition, description):
        require(condition, description)
        report["crashChecks"].append(description)

    try:
        start("initial", initialize=True)
        env = dict(os.environ, AGRAPH_MONGO_URI=uri)
        result = subprocess.run([sys.executable, "-B", "tests/storage/mongo_integration.py"],
                                cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", timeout=180)
        (output / "integration.log").write_text(result.stdout, encoding="utf-8")
        print(result.stdout, flush=True)
        report["integrationExitCode"] = result.returncode
        report["integrationChecks"] = [s.removeprefix("PASS: ") for s in result.stdout.splitlines()
                                       if s.startswith("PASS: ")]
        if result.returncode:
            raise RuntimeError("Mongo integration failed")

        # Use a unique DB, and a second process with a separate driver session.
        dbname = "agraph_restart_" + uuid4().hex
        with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
            a = MongoStorageAdapter(client[dbname])
            a.create_graph("restart", layout="B", operations=[
                vertex("p"), vertex("q"), edge("retired-edge", "p", "q")])
            a.commit("restart", [{"op": "remove_entity", "key": "p"}], expected_revision="1")
            baseline = json.loads(a.load_checkpoint("restart").to_json())
            crash_check(a.get_revision("restart") == "2", "committed baseline before crash")
            marker = output / "writes-issued.txt"
            with (output / "worker.log").open("wb") as stream:
                worker = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()),
                                           "--worker", uri, dbname, str(marker)],
                                          stdout=stream, stderr=subprocess.STDOUT)

            def issued():
                if worker.poll() is not None:
                    raise RuntimeError("Pausing transaction worker exited")
                return marker.is_file()

            wait_for(issued, 30, "Worker did not issue transaction writes")
            crash_check(json.loads(a.load_checkpoint("restart").to_json()) == baseline,
                        "uncommitted update invisible to a separate live session")
            # Kill only our own test server while its real Mongo transaction is open.
            process.kill()
            process.wait(timeout=20)
            report["forcedProcessExitCode"] = process.returncode
            worker.kill()
            worker.wait(timeout=20)
            process = worker = None

        # Reopen exactly the same DB path; do not reinitialize the replica set.
        start("restart", initialize=False)
        with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
            a = MongoStorageAdapter(client[dbname])
            crash_check(json.loads(a.load_checkpoint("restart").to_json()) == baseline,
                        "checkpoint and retired ledger survive actual server crash/restart")
            crash_check(code("ENTITY_ID_REUSED", lambda: a.commit("restart", [
                vertex("retired-edge")], expected_revision="2")), "retired ID not reusable after crash")
            crash_check(a.load_entity("restart", "uncommitted")["value"]["status"] == "absent",
                        "uncommitted entity absent after crash recovery")
            retry = a.commit("restart", [vertex("uncommitted"),
                            edge("uncommitted-edge", "uncommitted", "q")], expected_revision="2")
            crash_check(retry.revision == "3" and len(a.load_graph("restart").entities) == 3,
                        "retry of never-committed IDs succeeds after restart")
            client.drop_database(dbname)
        report["status"] = "PASS"
    finally:
        if worker is not None and worker.poll() is None:
            worker.kill()
            worker.wait(timeout=20)
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=20)
        report["finalProcessExitCode"] = None if process is None else process.returncode
        sources = ["python/agraph.py", "python/storage.py", "python/mongo_backend.py",
                   "tests/storage/mongo_integration.py", "tests/storage/run_local_replica_set.py"]
        report["sourceSha256"] = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in sources}
        (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                            encoding="utf-8")
        print("Real MongoDB gate:", report["status"], flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--worker":
        pause_before_commit(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--mongod", required=True, type=Path)
        parser.add_argument("--output", required=True, type=Path, help="New directory for disposable data and logs")
        args = parser.parse_args()
        run(args.mongod.resolve(strict=True), args.output)
