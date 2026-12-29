import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from agraph import AGraph

graph = AGraph.create()
graph.add_vertex(id="a")
graph.add_vertex(id="b")
graph.add_edge("a", "b", id="ab")
graph.add_edge("ab", "b", id="child")
graph.add_edge("child", "ab", id="nested")
snapshot = graph.get_entity("ab").value
snapshot["attrs"]["x"] = True
assert graph.get_entity("ab").value["attrs"] == {}
assert set(graph.remove_entity("a").value["deletedIds"]) == {"a", "ab", "child", "nested"}
assert graph.has_entity("b").value
assert graph.validate().value["status"] == "valid"
assert len(AGraph.describe_capabilities()["operations"]) == 11

