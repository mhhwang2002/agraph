"""Supplemental P1 tests for the real Python binding."""
import math
import random
import sys
import unittest
from datetime import datetime, timezone, tzinfo
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from agraph import AGraph, GraphError, EntityRef, date_time


def state(g):
    return g.info().context, g.select_entities(order="id-asc").value, g._ledger.copy()


class CoreTests(unittest.TestCase):
    def rejects(self, g, code, call):
        before = state(g)
        with self.assertRaisesRegex(GraphError, f"^{code}$"):
            call()
        self.assertEqual(before, state(g))

    def test_revision_priority_and_no_allocator_on_stale(self):
        calls = []
        g = AGraph.create(entity_id_generator=lambda: calls.append(1) or "generated")
        self.assertEqual(g.info().context["revision"], "0")
        a = g.add_vertex(id="a", expected_revision="0")
        self.assertEqual((a.baseRevision, a.revision), ("0", "1"))
        self.rejects(g, "INVALID_ID", lambda: g.add_vertex(id="", expected_revision="0"))
        self.rejects(g, "REVISION_CONFLICT", lambda: g.add_vertex(expected_revision="0"))
        self.rejects(g, "REVISION_CONFLICT", lambda: g.add_edge("a", "unknown", id="a", expected_revision="0"))
        self.rejects(g, "INVALID_ARGUMENT", lambda: g.add_vertex(expected_revision=1))
        self.assertEqual(calls, [])
        self.assertEqual(g.add_vertex(expected_revision="1").value["id"], "generated")
        self.assertEqual(calls, [1])
        self.rejects(g, "INVALID_ARGUMENT", lambda: g.get_entity())
        self.rejects(g, "INVALID_ARGUMENT", lambda: g.set_attribute("a","x"))

    def test_qualified_refs_all_operations(self):
        g, h = AGraph.create(), AGraph.create()
        local, foreign = EntityRef(g.info().context["graphId"], "a"), EntityRef(h.info().context["graphId"], "a")
        g.add_vertex(id="a")
        h.add_vertex(id="a")
        g.add_edge(local, local, id="e")
        self.assertTrue(g.has_entity(local).value)
        self.assertEqual(g.neighbors(local, "both").value[0]["id"], "a")
        for call in (lambda: g.get_entity(foreign), lambda: g.has_entity(foreign),
                     lambda: g.set_attribute(foreign, "n", 2), lambda: g.remove_entity(foreign),
                     lambda: g.out_edges(foreign), lambda: g.in_edges(foreign),
                     lambda: g.neighbors(foreign, "both"), lambda: g.inspect_endpoints(foreign)):
            self.rejects(g, "CROSS_GRAPH_REFERENCE", call)
        self.assertEqual(g.remove_entity(local).value["deletedIds"], ["a", "e"])

    def test_boolean_numeric_and_float_exactness(self):
        g = AGraph.create()
        g.add_vertex(id="a")
        g.add_edge("a", "a", {"v": 0}, id="zero")
        self.rejects(g, "DUPLICATE_EDGE", lambda: g.add_edge("a", "a", {"v": -0.0}))
        g.add_edge("a", "a", {"v": False}, id="bool")
        g.add_edge("a", "a", {"v": float(2**53)}, id="large")
        self.rejects(g, "INVALID_ATTRIBUTE_VALUE", lambda: g.add_vertex({"n": 2**53}))
        self.assertEqual(g.select_entities({"attrsEq": {"v": 0.0}}).value[0]["id"], "zero")
        self.assertEqual(g.select_entities({"attrsEq": {"v": False}}).value[0]["id"], "bool")
        self.assertTrue(g.validate().value["status"] == "valid")
        self.assertTrue(math.isfinite(g.get_entity("large").value["attrs"]["v"]))

    def test_iso_construction_exactness(self):
        a = date_time("2024-02-29T12:00:00.123000-05:00")
        b = date_time("2024-02-29T17:00:00.123Z")
        self.assertEqual(a, b)
        for bad in ("2025-02-29T00:00:00Z", "2026-01-01T00:00:00.0011Z",
                    "2026-01-01T00:00:00", "2026-01-01T00:00:00+00:60",
                    "0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"):
            with self.assertRaisesRegex(GraphError, "^INVALID_ATTRIBUTE_VALUE$"):
                date_time(bad)

    def test_safe_value_construction_no_user_callbacks(self):
        g = AGraph.create()
        calls = []
        class BadMap(dict):
            def items(self):
                calls.append(1)
                return super().items()
        class BadZone(tzinfo):
            def utcoffset(self, dt):
                calls.append(2)
                return None
        self.rejects(g, "INVALID_ATTRIBUTE_VALUE", lambda: g.add_vertex({"v": BadMap(x=1)}))
        self.rejects(g, "INVALID_ATTRIBUTE_VALUE", lambda: g.add_vertex({"v":datetime(2026,1,1,tzinfo=BadZone())}))
        self.assertEqual(calls, [])

    def test_alias_shared_list_and_explicit_reference(self):
        g = AGraph.create()
        a = []
        g.add_vertex({"x":a,"y":a},id="a")
        a.append("external")
        result = g.get_entity("a").value
        result["attrs"]["x"].append("copied")
        self.assertEqual(result["attrs"]["y"], [])
        self.assertEqual(g.get_entity("a").value["attrs"], {"x": [], "y": []})
        ref = EntityRef(g.info().context["graphId"], "a")
        self.rejects(g, "LOGICAL_REFERENCE_NOT_ALLOWED", lambda: g.add_vertex({"nested":[ref]}))
        g.add_vertex({"data":{"graphId":ref.graphId,"id":ref.id}},id="b")
        loop = []
        loop.append(loop)
        self.rejects(g,"INVALID_ATTRIBUTE_VALUE",lambda:g.add_vertex({"loop":loop}))

    def test_special_keys_and_absence(self):
        g = AGraph.create()
        g.add_vertex({"__proto__": {"safe": 1}, "$fixture": "data", "": None}, id="__proto__")
        g.set_attribute("__proto__", "constructor", 4)
        self.assertEqual(g.get_entity("__proto__").value["attrs"]["$fixture"], "data")
        self.assertEqual(g.select_entities({"attrsEq":{"":None}}).value[0]["id"],"__proto__")
        g.remove_attribute("__proto__", "")
        self.assertFalse(g.select_entities({"attrsEq":{"":None}}).value)
        g.remove_entity("__proto__")
        self.rejects(g,"ENTITY_ID_REUSED",lambda:g.add_vertex(id="__proto__"))

    def test_noop_and_patch_are_atomic(self):
        g = AGraph.create()
        g.add_vertex({"n": 1, "m": {"x": [1]}}, id="v")
        before = state(g)
        same = g.update_attributes("v", {"set":{"n":1.0,"m":{"x":[1.0]}}}, expected_revision="1")
        self.assertFalse(same.changed)
        self.assertEqual(same.revision, "1")
        self.assertEqual(before, state(g))
        self.rejects(g, "ATTRIBUTE_NOT_FOUND", lambda: g.update_attributes("v", {"set":{"n":2},"remove":["absent"]}))
        self.rejects(g, "INVALID_ATTRIBUTE_VALUE", lambda: g.update_attributes("v", {"set":{"n":2,"bad":float("nan")}}))
        self.rejects(g, "INVALID_ARGUMENT", lambda: g.update_attributes("v", {"set":{"n":2},"remove":["n"]},expected_revision="0"))

    def test_query_filters_and_order(self):
        g = AGraph.create()
        g.add_vertex(id="\ue000")
        g.add_vertex(id="😀")
        g.add_edge("😀","\ue000",{"tag":1},id="z")
        g.add_edge("😀","\ue000",{"tag":2},id="a")
        before = state(g)
        self.assertEqual([r["id"] for r in g.out_edges("😀",order="id-asc").value],["a","z"])
        self.assertEqual([r["id"] for r in g.neighbors("😀","out",{"attrsEq":{"tag":2.0}}).value],["\ue000"])
        self.assertEqual([r["id"] for r in g.select_entities({"kind":"vertex"},order="id-asc").value],["\ue000","😀"])
        self.rejects(g,"INVALID_ARGUMENT",lambda:g.select_entities({"predicate":lambda r:True}))
        self.rejects(g,"INVALID_ARGUMENT",lambda:g.select_entities(order="wrong"))
        self.assertEqual(before,state(g))

    def test_graph_content_equality_ignores_history(self):
        g,h=AGraph.create(),AGraph.create(profile="vertex-only")
        g.add_vertex({"x":1},id="a")
        g.add_vertex(id="old");g.remove_entity("old")
        h.add_vertex({"x":1.0},id="a")
        self.rejects(g,"INCOMPARABLE_ID_SPACE",lambda:g.content_equals(h))
        self.assertTrue(g.content_equals(h,compare_local_ids=True))
        h.set_attribute("a","x",True)
        self.assertFalse(g.content_equals(h,compare_local_ids=True))

    def test_random_cascade_against_fixed_point_oracle(self):
        rng=random.Random(831)
        for _ in range(12):
            g=AGraph.create()
            for i in range(6): g.add_vertex(id=f"v{i}")
            ids=[f"v{i}" for i in range(6)]
            for i in range(24):
                eid=f"e{i}"
                src,dst=rng.choice(ids),rng.choice(ids)
                g.add_edge(src,dst,{"i":i},id=eid)
                ids.append(eid)
            before=g.select_entities().value
            root=rng.choice(ids)
            closure={root}
            while True:
                next_ids=closure|{r["id"] for r in before if r["kind"]=="edge" and (r["src"] in closure or r["dst"] in closure)}
                if next_ids==closure: break
                closure=next_ids
            ledger=g._ledger.copy()
            self.assertEqual(set(g.remove_entity(root).value["deletedIds"]),closure)
            self.assertEqual({r["id"] for r in g.select_entities().value},set(ids)-closure)
            self.assertEqual(g._ledger,ledger)
            self.assertEqual(g.validate().value["status"],"valid")

    def test_validation_reports_corrupt_state_without_repair(self):
        # Deliberate fault injection into a disposable graph, not an adapter technique.
        g = AGraph.create()
        g.add_vertex(id="a")
        g.add_edge("a","a",id="e")
        g._records["e"]["src"]="e"  # A forbidden Edge dependency cycle.
        g._records["a"]["attrs"]["bad"] = float("inf")
        result=g.validate().value
        self.assertEqual(result["status"],"invalid")
        self.assertIn("dependency-dag",result["violations"])
        self.assertIn("values",result["violations"])
        self.assertEqual(g._records["e"]["src"],"e")
        self.assertEqual(g.info().context["revision"],"2")


if __name__ == "__main__":
    unittest.main()
