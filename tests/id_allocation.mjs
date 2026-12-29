import assert from "node:assert/strict";
import test from "node:test";
import {AGraph, GraphError, observeAllocation} from "../javascript/agraph.mjs";

function candidates(...values) {
  let calls = 0;
  return {
    get calls() { return calls; },
    generate() {
      if (calls >= values.length) { calls++; throw new Error("Candidate sequence exhausted"); }
      return values[calls++];
    }
  };
}

function snapshot(graph) {
  return [graph.info().context, graph.selectEntities().value, observeAllocation(graph)];
}

function rejectUnchanged(graph, code, operation) {
  const original = snapshot(graph);
  assert.throws(operation, error => error instanceof GraphError && error.message === code);
  assert.deepEqual(snapshot(graph), original);
}

function graphWith(source) {
  return AGraph.create({entityIdGenerator: () => source.generate()});
}

test("live and retired vertex/edge IDs share allocation space", () => {
  const source = candidates("a", "old-edge", "fresh-edge");
  const graph = graphWith(source);
  graph.addVertex({}, {id: "a"});
  graph.addVertex({}, {id: "b"});
  graph.addEdge("a", "b", {}, {id: "old-edge"});
  graph.removeEntity("old-edge");
  assert.equal(source.calls, 0);
  assert.equal(graph.addEdge("a", "b").value.id, "fresh-edge");
  assert.equal(source.calls, 3);
  assert.equal(observeAllocation(graph)["old-edge"], "edge");
  assert.equal(graph.hasEntity("old-edge").value, false);
  rejectUnchanged(graph, "DUPLICATE_ENTITY_ID", () => graph.addVertex({}, {id: "fresh-edge"}));
  rejectUnchanged(graph, "ENTITY_ID_REUSED", () => graph.addVertex({}, {id: "old-edge"}));
  assert.equal(source.calls, 3);
});

test("sixteenth candidate can succeed", () => {
  const source = candidates(...Array(15).fill("a"), "b");
  const graph = graphWith(source);
  graph.addVertex({}, {id: "a"});
  assert.equal(graph.addVertex().value.id, "b");
  assert.equal(source.calls, 16);
});

test("failed allocation does not consume the seventeenth candidate", () => {
  const source = candidates(...Array(16).fill("a"), "b");
  const graph = graphWith(source);
  graph.addVertex({}, {id: "a"});
  rejectUnchanged(graph, "ID_ALLOCATION_FAILED", () => graph.addVertex());
  assert.equal(source.calls, 16);
  assert.equal(graph.addVertex().value.id, "b");
  assert.equal(source.calls, 17);
});

test("rejected add does not commit provisional ID", () => {
  const source = candidates("edge", "edge", "dup", "dup");
  const graph = graphWith(source);
  graph.addVertex({}, {id: "a"});
  rejectUnchanged(graph, "INVALID_ENDPOINT", () => graph.addEdge("a", "b"));
  graph.addVertex({}, {id: "b"});
  assert.equal(graph.addEdge("a", "b").value.id, "edge");
  rejectUnchanged(graph, "DUPLICATE_EDGE", () => graph.addEdge("a", "b"));
  assert.equal(graph.addEdge("b", "a").value.id, "dup");
  assert.equal(source.calls, 4);
});

test("invalid and exhausted generators fail without commit", () => {
  const source = candidates(null, "\ud800", "ok");
  const graph = graphWith(source);
  rejectUnchanged(graph, "ID_ALLOCATION_FAILED", () => graph.addVertex());
  rejectUnchanged(graph, "ID_ALLOCATION_FAILED", () => graph.addVertex());
  assert.equal(graph.addVertex().value.id, "ok");
  rejectUnchanged(graph, "ID_ALLOCATION_FAILED", () => graph.addVertex());
  assert.equal(source.calls, 4);
  rejectUnchanged(graph, "INVALID_ID", () => graph.addVertex({}, {id: null}));
  assert.equal(source.calls, 4);
  assert.throws(() => AGraph.create({entityIdGenerator: null}), e => e instanceof GraphError && e.message === "INVALID_ARGUMENT");
});

test("graph ID collision retry and exhaustion", () => {
  AGraph.create({graphId: "unit-graph-existing"});
  const source = candidates(...Array(16).fill("unit-graph-existing"), "unit-graph-fresh");
  assert.throws(() => AGraph.create({graphIdGenerator: () => source.generate()}),
    e => e instanceof GraphError && e.message === "ID_ALLOCATION_FAILED");
  assert.equal(source.calls, 16);
  const graph = AGraph.create({graphIdGenerator: () => source.generate()});
  assert.equal(graph.info().context.graphId, "unit-graph-fresh");
  assert.equal(source.calls, 17);
  assert.throws(() => AGraph.create({graphId: "unit-graph-fresh", graphIdGenerator: () => source.generate()}),
    e => e instanceof GraphError && e.message === "DUPLICATE_GRAPH_ID");
  assert.equal(source.calls, 17);
});

test("graph and entity ID scopes are separate", () => {
  const graph = AGraph.create({graphId: "unit-scope-g1", entityIdGenerator: () => "unit-scope-g1"});
  const other = AGraph.create({graphId: "unit-scope-g2", entityIdGenerator: () => "unit-scope-g1"});
  assert.equal(graph.addVertex().value.id, "unit-scope-g1");
  assert.equal(other.addVertex().value.id, "unit-scope-g1");
});

test("candidate callback cannot mutate same graph", () => {
  const graph = AGraph.create({entityIdGenerator: () => {
    graph.removeEntity("a");
    return "b";
  }});
  graph.addVertex({}, {id: "a"});
  rejectUnchanged(graph, "ID_ALLOCATION_FAILED", () => graph.addVertex());
  assert.equal(graph.addVertex({}, {id: "b"}).value.id, "b");
});
