"""Scoped-read parity and integrity-boundary tests using the Test Double."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from python.agraph import EntityRef, GraphError, date_time
from python.storage import GraphStorageAdapter
from memory_backend import MemoryBackend, Unit
from test_storage import vertex, edge, demo


class CountingBackend(MemoryBackend):
    def __init__(self):
        super().__init__()
        self.trace = []

    def transact(self, work, *, write=False):
        trace = self.trace
        class CountingUnit(Unit):
            def find(self, name, query):
                rows = super().find(name, query)
                trace.append((name, deepcopy(query), len(rows)))
                return rows
        with self.lock:
            candidate = deepcopy(self.tables)
            result = work(CountingUnit(candidate, self.fail_after))
            if write:
                self.tables = candidate
            return result


def ops():
    return [
        vertex("p", type="Player", names={"ko": "김민수"}, **{"$agraph": "literal", ".": [True, None]}),
        vertex("q", type="Player", score=10.0),
        vertex("m", type="Match", date=date_time("2026-12-29T00:00:00Z")),
        vertex("array", type=["Player"], score=True),
        vertex("extra", type="Other"),
        edge("e", "p", "m", type="PlayedIn", score=10),
        edge("f", "e", "q", type="Remark"),
        edge("loop", "p", "p", type="Knows"),
        edge("in", "q", "p", type="Knows"),
        vertex("retired"),
    ]


class PushdownTests(unittest.TestCase):
    def stores(self, layout, typed=False):
        b = CountingBackend()
        a = GraphStorageAdapter(b)
        if typed:
            reg, ref, commands = demo()
            a.create_graph("g", layout=layout, registry=reg, schema_ref=ref, operations=commands)
        else:
            a.create_graph("g", layout=layout, operations=ops())
            a.commit("g", [{"op":"remove_entity", "key":"retired"}], expected_revision="1")
        a.create_graph("other", layout=layout, operations=[vertex("p", other=True)])
        return b, a, GraphStorageAdapter(b, query_mode="indexed")

    def err(self, expected, f):
        with self.assertRaises(GraphError) as caught:
            f()
        self.assertEqual(caught.exception.code, expected)

    def test_lookup_parity_and_absence(self):
        for layout in ("B", "C"):
            _, a, b = self.stores(layout)
            for key in ("p","e","f","retired","never",EntityRef("g","p"),{"graphId":"g","id":"q"}):
                self.assertEqual(a.load_entity("g",key),b.load_entity("g",key))
            self.err("CROSS_GRAPH_REFERENCE", lambda:b.load_entity("g",EntityRef("other","p")))
            self.err("GRAPH_NOT_FOUND", lambda:b.load_entity("missing","p"))
            self.err("INVALID_ID", lambda:b.load_entity("g",{"$ne":"p"}))

    def test_partial_recursive_closure_and_empty(self):
        for layout in ("B","C"):
            _, a, b = self.stores(layout)
            for keys in ([],["p"],["loop"],["f"],["q","f","f"],["in","e"]):
                call=lambda s:s.load_partial_graph("g",keys,scope_id="scope",scope_version="1")
                self.assertEqual(call(a).to_json(),call(b).to_json())
                self.assertNotIn("allocationLedger",call(b).to_json())
                self.assertEqual(call(b).lookup("extra")["value"]["status"],"unknown")
            self.err("ENTITY_NOT_FOUND",lambda:b.load_partial_graph("g",["retired",None],scope_id="x",scope_version="1"))
            self.err("INVALID_ARGUMENT",lambda:b.load_partial_graph("g",["p"],scope_id="",scope_version="1"))
            self.err("CROSS_GRAPH_REFERENCE",lambda:b.load_partial_graph("g",[EntityRef("other","p")],scope_id="x",scope_version="1"))

    def test_adjacency_filters_and_edge_endpoints(self):
        for layout in ("B","C"):
            _, a,b=self.stores(layout)
            for key in ("p","e","m","extra"):
                for direction in ("in","out","both"):
                    for ef,vf in (({},{}),({"attrsEq":{"type":"Knows"}},{"kind":"vertex"}),
                                  ({"attrsEq":{"score":10.0}},{"hasAttrs":["date"]})):
                        expected=a.load_graph("g").adjacency(key,direction,edge_filter=ef,entity_filter=vf)
                        self.assertEqual(expected,b.load_adjacency("g",key,direction,edge_filter=ef,entity_filter=vf))
            self.err("ENTITY_NOT_FOUND",lambda:b.load_adjacency("g","retired","out"))
            self.err("INVALID_ARGUMENT",lambda:b.load_adjacency("g","p","bad"))

    def test_selection_exact_residual_and_tagged_map(self):
        for layout in ("B","C"):
            _,a,b=self.stores(layout)
            filters=[{},{"kind":"edge"},{"kind":"vertex"},{"attrsEq":{"type":"Player"}},
                     {"kind":"vertex","attrsEq":{"type":"Player","score":10.0}},
                     {"kind":"vertex","hasAttrs":["$agraph"]},{"attrsEq":{"type":["Player"]}},
                     {"attrsEq":{"type":"Player"},"missingAttrs":["score"]},
                     {"attrsEq":{"type":"$ne"}}]
            for f in filters:
                self.assertEqual(a.load_graph("g").select(f),b.select_entities("g",f))
            self.err("INVALID_ARGUMENT",lambda:b.select_entities("g",{"$where":"x"}))

    def test_typed_schema_and_layout_switch(self):
        for layout in ("B","C"):
            _,a,b=self.stores(layout,True)
            for current in (layout,"C" if layout=="B" else "B"):
                a.change_layout("g",current,expected_revision="1")
                ids=[r["id"] for r in a.load_graph("g").entities]
                e=next(r["id"] for r in a.load_graph("g").entities if r["kind"]=="edge")
                self.assertEqual(a.load_entity("g","P001"),b.load_entity("g","P001"))
                self.assertEqual(a.load_entity("g",e),b.load_entity("g",e))
                call=lambda s:s.load_partial_graph("g",[e],scope_id="client",scope_version="1")
                self.assertEqual(call(a).to_json(),call(b).to_json())
                self.assertEqual(call(b).validate_schema()["status"],"unknown")
                self.assertEqual(a.load_graph("g").select({"attrsEq":{"type":"Player"}}),
                                 b.select_entities("g",{"attrsEq":{"type":"Player"}}))
                self.assertEqual(a.load_graph("g").adjacency("P001","both"),b.load_adjacency("g","P001","both"))

    def test_point_reads_only_requested_records_and_ledger(self):
        for layout in ("B","C"):
            backend,a,b=self.stores(layout)
            backend.trace.clear()
            b.load_entity("g","p")
            selected=[t for t in backend.trace if t[0] in ("entities","vertices","edges","allocated_ids")]
            self.assertTrue(selected)
            self.assertTrue(all(t[1]=={"graphId":"g","id":{"$in":["p"]}} for t in selected))
            self.assertEqual(sum(t[2] for t in selected),2)
            backend.trace.clear()
            b.load_partial_graph("g",["f"],scope_id="s",scope_version="1")
            self.assertEqual(sum(t[2] for t in backend.trace if t[0]!="graphs"), 10)

    def test_touched_corruption_and_strict_boundary(self):
        for layout in ("B","C"):
            backend,a,b=self.stores(layout)
            old=deepcopy(backend.tables)
            cn="vertices" if layout=="B" else "entities"
            en="edges" if layout=="B" else "entities"
            for kind in ("ledger","wrong_layout","missing_endpoint","bad_shape","header","unseen"):
                backend.tables=deepcopy(old)
                t=backend.tables
                row=next(r for r in t[cn] if r["graphId"]=="g" and r["id"]=="p")
                if kind=="ledger":
                    t["allocated_ids"]=[r for r in t["allocated_ids"] if not(r["graphId"]=="g" and r["id"]=="p")]
                elif kind=="wrong_layout":
                    t.setdefault("entities" if layout=="B" else "vertices",[]).append(deepcopy(row))
                elif kind=="bad_shape":
                    row["unknown"]=True
                elif kind=="missing_endpoint":
                    t[cn].remove(row)
                elif kind=="header":
                    next(r for r in t["graphs"] if r["graphId"]=="g")["digest"]="invalid"
                else:
                    next(r for r in t[cn] if r["graphId"]=="g" and r["id"]=="extra")["attrs"]["x"]=True
                self.err("STORAGE_CORRUPT",lambda:a.load_entity("g","e"))
                if kind=="unseen":
                    # Indexed mode is explicitly not a global corruption audit.
                    self.assertEqual(b.load_entity("g","e")["value"]["status"],"present")
                    self.err("STORAGE_CORRUPT",lambda:b.load_checkpoint("g"))
                    self.err("STORAGE_CORRUPT",lambda:b.commit("g",[],expected_revision="2"))
                else:
                    self.err("STORAGE_CORRUPT",lambda:b.load_entity("g","e"))

    def test_schema_corruption_and_mode_validation(self):
        backend,a,b=self.stores("C",True)
        backend.tables["schemas"][0]["definition"]="{}"
        self.err("STORAGE_CORRUPT",lambda:b.load_entity("g","P001"))
        self.err("INVALID_ARGUMENT",lambda:GraphStorageAdapter(backend,query_mode="raw"))

    def test_batch_over_256(self):
        backend=CountingBackend()
        a=GraphStorageAdapter(backend)
        a.create_graph("g",operations=[vertex(f"v{i}") for i in range(300)])
        b=GraphStorageAdapter(backend,query_mode="indexed")
        keys=[f"v{i}" for i in range(300)]
        f=lambda s:s.load_partial_graph("g",keys,scope_id="s",scope_version="1")
        self.assertEqual(f(a).to_json(),f(b).to_json())


if __name__=="__main__":
    unittest.main()
