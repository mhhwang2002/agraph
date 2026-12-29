"""Unit tests for trusted candidate generators and committed ID allocation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from agraph import AGraph, GraphError


class Candidates:
    def __init__(self, *values):
        self.values = iter(values)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return next(self.values)


def snapshot(graph):
    return (graph.info().context, graph.select_entities().value, graph._ledger.copy())


class IDAllocationTests(unittest.TestCase):
    def reject_unchanged(self, graph, code, operation):
        original = snapshot(graph)
        with self.assertRaisesRegex(GraphError, f"^{code}$"):
            operation()
        self.assertEqual(snapshot(graph), original)

    def test_live_retired_and_edge_ids_share_allocation_space(self):
        source = Candidates("a", "old-edge", "fresh-edge")
        graph = AGraph.create(entity_id_generator=source)
        graph.add_vertex(id="a")
        graph.add_vertex(id="b")
        graph.add_edge("a", "b", id="old-edge")
        graph.remove_entity("old-edge")
        self.assertEqual(source.calls, 0)
        result = graph.add_edge("a", "b")
        self.assertEqual(result.value["id"], "fresh-edge")
        self.assertEqual(source.calls, 3)
        self.assertEqual(graph._ledger["old-edge"], "edge")
        self.assertFalse(graph.has_entity("old-edge").value)
        self.reject_unchanged(graph, "DUPLICATE_ENTITY_ID", lambda: graph.add_vertex(id="fresh-edge"))
        self.reject_unchanged(graph, "ENTITY_ID_REUSED", lambda: graph.add_vertex(id="old-edge"))
        self.assertEqual(source.calls, 3)

    def test_sixteenth_candidate_can_succeed(self):
        source = Candidates(*(["a"] * 15), "b")
        graph = AGraph.create(entity_id_generator=source)
        graph.add_vertex(id="a")
        self.assertEqual(graph.add_vertex().value["id"], "b")
        self.assertEqual(source.calls, 16)

    def test_failed_candidates_do_not_consume_seventeenth(self):
        source = Candidates(*(["a"] * 16), "b")
        graph = AGraph.create(entity_id_generator=source)
        graph.add_vertex(id="a")
        self.reject_unchanged(graph, "ID_ALLOCATION_FAILED", graph.add_vertex)
        self.assertEqual(source.calls, 16)
        self.assertEqual(graph.add_vertex().value["id"], "b")
        self.assertEqual(source.calls, 17)

    def test_rejected_add_does_not_commit_provisional_id(self):
        source = Candidates("edge", "edge", "dup", "dup")
        graph = AGraph.create(entity_id_generator=source)
        graph.add_vertex(id="a")
        self.reject_unchanged(graph, "INVALID_ENDPOINT", lambda: graph.add_edge("a", "b"))
        graph.add_vertex(id="b")
        self.assertEqual(graph.add_edge("a", "b").value["id"], "edge")
        self.reject_unchanged(graph, "DUPLICATE_EDGE", lambda: graph.add_edge("a", "b"))
        self.assertEqual(graph.add_edge("b", "a").value["id"], "dup")
        self.assertEqual(source.calls, 4)

    def test_invalid_and_exhausted_generators_fail_without_commit(self):
        source = Candidates(None, "\ud800", "ok")
        graph = AGraph.create(entity_id_generator=source)
        self.reject_unchanged(graph, "ID_ALLOCATION_FAILED", graph.add_vertex)
        self.reject_unchanged(graph, "ID_ALLOCATION_FAILED", graph.add_vertex)
        self.assertEqual(graph.add_vertex().value["id"], "ok")
        self.reject_unchanged(graph, "ID_ALLOCATION_FAILED", graph.add_vertex)
        self.assertEqual(source.calls, 4)
        self.reject_unchanged(graph, "INVALID_ID", lambda: graph.add_vertex(id=None))
        self.assertEqual(source.calls, 4)
        with self.assertRaisesRegex(GraphError, "^INVALID_ARGUMENT$"):
            AGraph.create(entity_id_generator=None)

    def test_graph_id_collision_retry_and_exhaustion(self):
        AGraph.create(graph_id="unit-graph-existing")
        source = Candidates(*(["unit-graph-existing"] * 16), "unit-graph-fresh")
        with self.assertRaisesRegex(GraphError, "^ID_ALLOCATION_FAILED$"):
            AGraph.create(graph_id_generator=source)
        self.assertEqual(source.calls, 16)
        graph = AGraph.create(graph_id_generator=source)
        self.assertEqual(graph.info().context["graphId"], "unit-graph-fresh")
        self.assertEqual(source.calls, 17)
        with self.assertRaisesRegex(GraphError, "^DUPLICATE_GRAPH_ID$"):
            AGraph.create(graph_id="unit-graph-fresh", graph_id_generator=source)
        self.assertEqual(source.calls, 17)

    def test_graph_id_and_entity_id_scopes_are_separate(self):
        source = Candidates("unit-scope-g1")
        graph = AGraph.create(graph_id="unit-scope-g1", entity_id_generator=source)
        other = AGraph.create(graph_id="unit-scope-g2", entity_id_generator=Candidates("unit-scope-g1"))
        self.assertEqual(graph.add_vertex().value["id"], "unit-scope-g1")
        self.assertEqual(other.add_vertex().value["id"], "unit-scope-g1")

    def test_candidate_callback_cannot_mutate_same_graph(self):
        def mutate():
            graph.remove_entity("a")
            return "b"

        graph = AGraph.create(entity_id_generator=mutate)
        graph.add_vertex(id="a")
        self.reject_unchanged(graph, "ID_ALLOCATION_FAILED", graph.add_vertex)
        # The reentrancy guard is reset after rejection.
        self.assertEqual(graph.add_vertex(id="b").value["id"], "b")


if __name__ == "__main__":
    unittest.main()
