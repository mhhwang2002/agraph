"""Opt-in real MongoDB integration tests, with disposable unique database only."""
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.agraph import GraphError, date_time
from python.mongo_backend import MongoStorageAdapter
from python.storage import GraphStorageAdapter
from test_storage import vertex, edge, demo


def require(condition, description):
    if not condition:
        raise AssertionError(description)
    print("PASS:", description, flush=True)


def code(expected, call):
    try:
        call()
    except GraphError as exc:
        if exc.code == expected:
            return True
        raise
    return False


def run(uri):
    from pymongo import MongoClient
    from pymongo.errors import DuplicateKeyError
    from bson.int64 import Int64
    dbname = "agraph_test_" + uuid4().hex
    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        # Never use the database named in the URI, even if a production URI was
        # mistakenly supplied. The caller must have disposable DB privileges.
        client.admin.command("ping")
        db = client[dbname]
        try:
            a = MongoStorageAdapter(db)
            for layout in ("B", "C"):
                g = "graph-" + layout
                reg, ref, commands = demo()
                a.create_graph(g, layout=layout, registry=reg, schema_ref=ref, operations=commands)
                require(len(a.load_graph(g).entities) == 38, layout + " typed demo / full load")
                require(a.load_entity(g, "P001")["value"]["entity"]["attrs"]["names"]["ko"] == "김민수",
                        layout + " Unicode")
                old = json.loads(a.load_checkpoint(g).to_json())
                a.change_layout(g, "C" if layout == "B" else "B", expected_revision="1")
                require(json.loads(a.load_checkpoint(g).to_json()) == old, layout + " logical layout conversion")
            # Verify actual BSON storage, including Int64 decoded by PyMongo,
            # portable tagged values, and field-name escaping.
            attrs = {"names": {"ko": "김민수", "en": "Minsu Kim"},
                     ".": {"": [True, None, 10.0, 2**48, 1.25, date_time("2026-12-29T00:00:00Z")]},
                     "taggedLiteral": {"$agraph": {"~key": "literal"}}, "nul\x00key": "ok"}
            for layout in ("B", "C"):
                g = "bson-" + layout
                a.create_graph(g, layout=layout, operations=[
                    vertex("v", **attrs), vertex("w"), edge("e", "v", "w", score=10)])
                collection = db["agraph_vertices" if layout == "B" else "agraph_entities"]
                physical = collection.find_one({"graphId": g, "id": "v"})
                require(physical["attrs"]["names"]["ko"] == "김민수" and
                        isinstance(physical["attrs"]["~Lg"]["~"][3], Int64),
                        layout + " actual BSON nested fields / Int64")
                require(a.load_entity(g, "v")["value"]["entity"]["attrs"] == attrs,
                        layout + " exact portable value restoration")
                require(db.agraph_entities.count_documents({"graphId": g}) == (3 if layout == "C" else 0)
                        and db.agraph_vertices.count_documents({"graphId": g}) == (2 if layout == "B" else 0)
                        and db.agraph_edges.count_documents({"graphId": g}) == (1 if layout == "B" else 0)
                        and db.agraph_allocated_ids.count_documents({"graphId": g}) == 3,
                        layout + " physical partition and shared ledger")
                # A distinct _id ensures the compound unique index is tested,
                # rather than only the built-in _id uniqueness.
                try:
                    collection.insert_one(dict(physical, _id="deliberate-duplicate-" + g))
                except DuplicateKeyError:
                    require(True, layout + " actual compound unique index")
                else:
                    raise AssertionError("duplicate graphId,id accepted")
                old = json.loads(a.load_checkpoint(g).to_json())
                require(code("DUPLICATE_EDGE", lambda: a.commit(g, [vertex("new"),
                            edge("duplicate", "v", "w", score=10.0)], expected_revision="1")),
                        layout + " duplicate edge / numeric equality rejection")
                require(json.loads(a.load_checkpoint(g).to_json()) == old,
                        layout + " rejected batch leaves graph and ledger unchanged")
                result = a.commit(g, [{"op": "set_attribute", "key": "e", "name": "score",
                                       "value": 10.0}], expected_revision="1")
                require(not result.changed and result.revision == "1", layout + " no-op revision preserved")
                a.change_layout(g, "C" if layout == "B" else "B", expected_revision="1")
                require(json.loads(a.load_checkpoint(g).to_json()) == old, layout + " value-preserving conversion")
                a.change_layout(g, layout, expected_revision="1")
                require(json.loads(a.load_checkpoint(g).to_json()) == old, layout + " reverse layout conversion")
            require(code("CROSS_GRAPH_REFERENCE", lambda: a.commit("bson-B", [
                edge("bad", {"graphId": "bson-C", "id": "v"}, "w")], expected_revision="1")),
                "actual stored graph-local identity scope")
            before = json.loads(a.load_checkpoint("graph-B").to_json())
            require(code("SCHEMA_VIOLATION", lambda: a.commit("graph-B", [
                {"op": "remove_attribute", "key": "P001", "name": "names"}], expected_revision="1")),
                "typed schema rejection")
            require(json.loads(a.load_checkpoint("graph-B").to_json()) == before,
                    "schema rejection is atomic")
            a.create_graph("partial", operations=[vertex("p"), vertex("q"), edge("e", "p", "q"),
                                                 edge("f", "e", "q"), vertex("unrelated")])
            partial = a.load_partial_graph("partial", ["f"], scope_id="client", scope_version="1")
            require({r["id"] for r in partial.entities} == {"p", "q", "e", "f"}
                    and partial.lookup("unrelated")["value"]["status"] == "unknown",
                    "actual DB partial recursive closure")
            script = """import {decodeQuery} from './javascript/query.mjs';
            let data=''; for await(const chunk of process.stdin) data+=chunk;
            const p=decodeQuery(data); process.stdout.write(p.toJSONText());"""
            decoded = subprocess.check_output(["node", "--input-type=module", "-e", script],
                                              input=partial.to_json(), text=True, cwd=ROOT)
            require(json.loads(decoded) == json.loads(partial.to_json()),
                    "actual DB to Python to JavaScript roundtrip")
            a.create_graph("cascade", operations=[vertex("p"), vertex("q"), edge("e", "p", "q"),
                                                  edge("dependent", "e", "q")])
            a.commit("cascade", [{"op":"remove_entity", "key":"p"}], expected_revision="1")
            # New client/session, no in-memory graph restored or shared.
            with MongoClient(uri, serverSelectionTimeoutMS=5000) as second_client:
                b = MongoStorageAdapter(second_client[dbname])
                require([r["id"] for r in b.load_graph("cascade").entities] == ["q"], "cascade / new client restore")
                require(code("ENTITY_ID_REUSED", lambda: b.commit("cascade", [vertex("e")], expected_revision="2")),
                        "retired ledger survives reopening")
                before = b.load_checkpoint("cascade").to_json()

                # Inject failure after writes have actually been issued INSIDE
                # the live transaction; no data may become externally visible.
                class FailingUnit:
                    def __init__(self, unit):
                        self.unit = unit
                    def __getattr__(self, name):
                        return getattr(self.unit, name)
                    def insert_one(self, name, doc):
                        self.unit.insert_one(name, doc)
                        if name == "entities":
                            raise RuntimeError("forced abort after insert")

                class FailingBackend:
                    def transact(self, work, *, write=False):
                        return b._backend.transact(lambda unit: work(FailingUnit(unit)), write=write)

                failed = GraphStorageAdapter(FailingBackend())
                try:
                    failed.commit("cascade", [vertex("rejected")], expected_revision="2")
                except RuntimeError as err:
                    if str(err) != "forced abort after insert":
                        raise
                else:
                    raise AssertionError("injection did not fire")
                require(b.load_checkpoint("cascade").to_json() == before, "actual Mongo transaction rollback")
                b.commit("cascade", [vertex("rejected")], expected_revision="2")
                require(b.get_revision("cascade") == "3", "retry after known rollback")

                def contend(i):
                    try:
                        return a.commit("cascade", [vertex("writer-" + str(i))], expected_revision="3").revision
                    except GraphError as err:
                        return err.code
                with ThreadPoolExecutor(max_workers=6) as pool:
                    outcomes = list(pool.map(contend, range(6)))
                require(outcomes.count("4") == 1 and outcomes.count("REVISION_CONFLICT") == 5,
                        "concurrent real Mongo CAS")
                require(b.get_revision("cascade") == "4", "committed latest revision")
            require("allocationLedger" not in a.load_graph("cascade").to_json(), "no ledger in observation")
            # Corruption probe only in this disposable test database.
            db.agraph_allocated_ids.delete_one({"graphId": "cascade", "id": "e"})
            require(code("STORAGE_CORRUPT", lambda: a.load_checkpoint("cascade")),
                    "deleted retired ledger detected as storage corruption")
        finally:
            client.drop_database(dbname)


if __name__ == "__main__":
    uri = os.environ.get("AGRAPH_MONGO_URI")
    if not uri:
        print("NOT RUN: set AGRAPH_MONGO_URI to an authorized disposable-test replica set.")
        raise SystemExit(2)
    run(uri)
