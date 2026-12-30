"""Storage semantic tests with a transactional test double (no MongoDB claims)."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import unittest
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.agraph import GraphError, date_time
from python.interchange import _decode_value
from python.schema import SchemaRegistry
from python.storage import GraphStorageAdapter
from memory_backend import MemoryBackend


def vertex(i, **attrs):
    return {"op": "add_vertex", "id": i, "attrs": attrs}


def edge(i, src, dst, **attrs):
    return {"op": "add_edge", "id": i, "src": src, "dst": dst, "attrs": attrs}


def demo():
    registry = SchemaRegistry()
    schema = registry.publish((ROOT / "tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json").read_text(encoding="utf-8"))
    rows = json.loads((ROOT / "tests/schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf-8"))["entities"]
    commands = [dict(op="add_" + r["kind"], **{k: v for k, v in r.items() if k != "kind"},
                     ) for r in rows]
    for command in commands:
        command["attrs"] = _decode_value(command["attrs"])
    return registry, schema.ref, commands


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.backend = MemoryBackend()
        self.a = GraphStorageAdapter(self.backend)

    def code(self, expected, call, *args, **kwargs):
        with self.assertRaises(GraphError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.code, expected)

    def checkpoint(self, graph="g"):
        return json.loads(self.a.load_checkpoint(graph).to_json())

    def test_empty_and_isolated_graphs(self):
        for graph in ("g", "g2"):
            self.assertEqual(self.a.create_graph(graph).revision, "0")
            self.a.commit(graph, [vertex("shared")], expected_revision="0")
        self.code("DUPLICATE_GRAPH_ID", self.a.create_graph, "g")
        self.code("GRAPH_NOT_FOUND", self.a.load_graph, "absent")
        self.code("CROSS_GRAPH_REFERENCE", self.a.commit, "g",
                  [edge("e", {"graphId": "g2", "id": "shared"}, "shared")], expected_revision="1")
        self.assertEqual(self.a.get_revision("g"), "1")

    def test_b_c_and_value_roundtrip(self):
        attrs = {"names": {"ko": "김민수", "en": "Minsu Kim"},
                 ".": {"": [True, None, 10.0, 2**48, 1.25, date_time("2026-12-29T00:00:00Z")]},
                 "$agraph": {"~key": "literal"}, "nul\x00key": "ok"}
        for layout in ("B", "C"):
            b = MemoryBackend()
            a = GraphStorageAdapter(b)
            a.create_graph("g", layout=layout, operations=[vertex("v", **attrs), vertex("w"), edge("e", "v", "w")])
            self.assertEqual(a.load_graph("g").lookup("v")["value"]["entity"]["attrs"], attrs)
            self.assertEqual(len(b.tables.get("entities", [])), 3 if layout == "C" else 0)
            self.assertEqual(len(b.tables.get("vertices", [])), 2 if layout == "B" else 0)
            self.assertEqual(len(b.tables["allocated_ids"]), 3)
            old = json.loads(a.load_checkpoint("g").to_json())
            a.change_layout("g", "C" if layout == "B" else "B", expected_revision="1")
            self.assertEqual(json.loads(a.load_checkpoint("g").to_json()), old)
            a.change_layout("g", layout, expected_revision="1")
            self.assertEqual(json.loads(a.load_checkpoint("g").to_json()), old)

    def test_cascade_ledger_restart_and_uuid(self):
        self.a.create_graph("g", operations=[vertex("p"), vertex("m"), edge("e", "p", "m"), edge("f", "e", "p")])
        self.a.commit("g", [{"op": "remove_entity", "key": "p"}], expected_revision="1")
        reopened = GraphStorageAdapter(self.backend)
        self.assertEqual([r["id"] for r in reopened.load_graph("g").entities], ["m"])
        self.assertEqual(len(self.checkpoint()["allocationLedger"]["entries"]), 4)
        for i in ("p", "e", "f"):
            self.code("ENTITY_ID_REUSED", reopened.commit, "g", [vertex(i)], expected_revision="2")
        result = reopened.commit("g", [{"op": "add_vertex"}], expected_revision="2")
        self.assertEqual(result.revision, "3")
        self.assertEqual(reopened.load_entity("g", result.values[0]["id"])["value"]["status"], "present")
        self.assertEqual(len(self.checkpoint()["allocationLedger"]["entries"]), 5)

    def test_reject_noop_and_numeric_duplicate(self):
        self.a.create_graph("g", operations=[vertex("p"), vertex("m"), edge("e", "p", "m", score=10)])
        before = self.checkpoint()
        self.code("DUPLICATE_EDGE", self.a.commit, "g", [vertex("new"), edge("f", "p", "m", score=10.0)], expected_revision="1")
        self.assertEqual(self.checkpoint(), before)
        result = self.a.commit("g", [{"op": "set_attribute", "key": "e", "name": "score", "value": 10.0}],
                               expected_revision="1")
        self.assertFalse(result.changed)
        self.assertEqual(result.revision, "1")
        self.assertEqual(self.checkpoint(), before)
        self.a.commit("g", [vertex("new"), edge("f", "p", "m", score=9)], expected_revision="1")
        self.assertEqual(self.a.get_revision("g"), "2")

    def test_rollback_at_every_create_write(self):
        for n in range(5):
            with self.subTest(n=n):
                b = MemoryBackend()
                a = GraphStorageAdapter(b)
                b.fail_after = n
                with self.assertRaises(OSError):
                    a.create_graph("g", operations=[vertex("p"), vertex("q")])
                self.assertEqual(b.tables, {})

    def test_rollback_at_every_commit_write(self):
        self.a.create_graph("g", operations=[vertex("p"), vertex("q"), edge("e", "p", "q")])
        before = deepcopy(self.backend.tables)
        for n in range(5):
            with self.subTest(n=n):
                self.backend.fail_after = n
                with self.assertRaises(OSError):
                    self.a.commit("g", [{"op": "remove_entity", "key": "p"}, vertex("new")], expected_revision="1")
                self.assertEqual(self.backend.tables, before)
        self.backend.fail_after = None
        self.a.commit("g", [{"op": "remove_entity", "key": "p"}, vertex("new")], expected_revision="1")
        self.assertEqual(self.a.get_revision("g"), "2")

    def test_concurrent_compare_and_swap(self):
        self.a.create_graph("g")
        def work(i):
            try:
                return GraphStorageAdapter(self.backend).commit("g", [vertex(str(i))], expected_revision="0").revision
            except GraphError as err:
                return err.code
        with ThreadPoolExecutor(max_workers=8) as executor:
            outcomes = list(executor.map(work, range(8)))
        self.assertEqual(outcomes.count("1"), 1)
        self.assertEqual(outcomes.count("REVISION_CONFLICT"), 7)
        self.assertEqual(len(self.checkpoint()["allocationLedger"]["entries"]), 1)

    def test_partial_client_boundary(self):
        self.a.create_graph("g", operations=[vertex("p"), vertex("q"), edge("e", "p", "q"),
                                             edge("f", "e", "q"), vertex("unrelated")])
        p = self.a.load_partial_graph("g", ["f"], scope_id="client", scope_version="1")
        self.assertEqual({r["id"] for r in p.entities}, {"p", "q", "e", "f"})
        self.assertNotIn("allocationLedger", p.to_json())
        self.assertNotIn("allocationLedger", self.a.load_graph("g").to_json())
        self.assertEqual(p.lookup("unrelated")["value"]["status"], "unknown")
        script = """import {decodeQuery} from './javascript/query.mjs';
        let data=''; for await(const chunk of process.stdin) data+=chunk;
        const p=decodeQuery(data); process.stdout.write(p.toJSONText());"""
        output = subprocess.check_output(["node", "--input-type=module", "-e", script],
                                         input=p.to_json(), text=True, cwd=ROOT)
        self.assertEqual(json.loads(output), json.loads(p.to_json()))

    def test_typed_demo_schema_and_atomic_rejection(self):
        reg, ref, commands = demo()
        self.a.create_graph("g", registry=reg, schema_ref=ref, operations=commands)
        self.assertEqual(len(self.a.load_graph("g").entities), 38)
        self.assertEqual(self.a.load_graph("g").context["domainSchema"], ref)
        before = self.checkpoint()
        self.code("SCHEMA_VIOLATION", self.a.commit, "g",
                  [{"op": "remove_attribute", "key": "P001", "name": "names"}], expected_revision="1")
        self.assertEqual(before, self.checkpoint())
        self.a.change_layout("g", "B", expected_revision="1")
        self.assertEqual(before, self.checkpoint())
        self.a.commit("g", [vertex("PNEW", type="Player", names={"ko": "새 선수"})], expected_revision="1")
        self.assertTrue(self.a.load_entity("g", "PNEW")["value"]["entity"]["attrs"]["active"])

    def test_schema_version_conflict(self):
        reg, ref, commands = demo()
        self.a.create_graph("g", registry=reg, schema_ref=ref, operations=commands)
        bad = json.loads(reg.resolve(ref).to_json())
        bad["definition"]["types"]["Player"]["attributes"]["active"]["default"] = False
        other = SchemaRegistry()
        other.publish(json.dumps(bad))
        self.code("SCHEMA_VERSION_CONFLICT", self.a.create_graph, "g2",
                  registry=other, schema_ref=ref, operations=commands)

    def test_corruption_and_ledger_loss(self):
        self.a.create_graph("g", operations=[vertex("p"), vertex("q")])
        self.a.commit("g", [{"op":"remove_entity", "key":"q"}], expected_revision="1")
        original = deepcopy(self.backend.tables)
        for corruption in ("retired", "attrs", "layout", "digest"):
            with self.subTest(corruption=corruption):
                self.backend.tables = deepcopy(original)
                t = self.backend.tables
                if corruption == "retired":
                    t["allocated_ids"] = [r for r in t["allocated_ids"] if r["id"] != "q"]
                elif corruption == "attrs":
                    t["entities"][0]["attrs"]["added"] = True
                elif corruption == "layout":
                    t["vertices"] = [deepcopy(t["entities"][0])]
                else:
                    t["graphs"][0]["digest"] = "wrong"
                self.code("STORAGE_CORRUPT", self.a.load_graph, "g")
                self.code("STORAGE_CORRUPT", self.a.commit, "g", [], expected_revision="2")

    def test_invalid_commands_and_profiles(self):
        self.a.create_graph("g", profile="vertex-only")
        self.code("INVALID_ARGUMENT", self.a.commit, "g", [{"op":"restore"}], expected_revision="0")
        self.code("INVALID_ARGUMENT", self.a.commit, "g", [], expected_revision=0)
        self.code("REVISION_CONFLICT", self.a.commit, "g", [], expected_revision="1")
        self.code("INVALID_ENDPOINT", self.a.commit, "g",
                  [vertex("p"), vertex("q"), edge("e", "p", "q"), edge("f", "e", "p")], expected_revision="0")
        self.assertEqual(self.a.get_revision("g"), "0")


if __name__ == "__main__":
    unittest.main()
