import assert from "node:assert/strict";
import {AGraph} from "../javascript/agraph.mjs";

const graph = AGraph.create();
graph.addVertex({}, {id: "a"});
graph.addVertex({}, {id: "b"});
graph.addEdge("a", "b", {}, {id: "ab"});
graph.addEdge("ab", "b", {}, {id: "child"});
graph.addEdge("child", "ab", {}, {id: "nested"});
const snapshot = graph.getEntity("ab").value;
snapshot.attrs.x = true;
assert.deepEqual(graph.getEntity("ab").value.attrs, {});
assert.deepEqual(graph.removeEntity("a").value.deletedIds, ["a", "ab", "child", "nested"]);
assert.equal(graph.hasEntity("b").value, true);
assert.equal(graph.validate().value.status, "valid");
assert.equal(AGraph.describeCapabilities().operations.length, 11);

