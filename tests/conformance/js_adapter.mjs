import {readFileSync} from "node:fs";
import {AGraph, GraphError, observeAllocation} from "../../javascript/agraph.mjs";

const graphs = new Map();

function observe(graph) {
  const {context: {graphId, revision}, value: {profile, valueProfile, schema}} = graph.info();
  const records = graph.selectEntities();
  if (records.context.revision !== revision || graph.info().context.revision !== revision)
    throw new Error("Observation changed revision");
  return {graphId, revision, profile, valueProfile, schema,
    records: records.value, allocated: observeAllocation(graph)};
}

function invoke({op, graph: handle, args}) {
  const graph = graphs.get(handle);
  switch (op) {
    case "CreateGraph": {
      const created = AGraph.create(args);
      graphs.set(handle, created);
      return {value: {graphId: created.info().context.graphId}};
    }
    case "InspectEndpoints": return graph.inspectEndpoints(args.key);
    case "GetGraphInfo": return graph.info();
    case "AddVertex": return graph.addVertex(args.attrs, args);
    case "AddEdge": return graph.addEdge(args.src, args.dst, args.attrs, args);
    case "RemoveEntity": return graph.removeEntity(args.key);
    case "GetEntity": return graph.getEntity(args.key);
    case "ContainsEntity": return graph.hasEntity(args.key);
    case "SelectEntities": return graph.selectEntities(args);
    case "Validate": {
      const result = graph.validate();
      for (const name of ["identity", "incidence", "profile"])
        if (!result.value.checked.includes(name)) throw new Error("Missing check");
      delete result.value.checked;
      return result;
    }
    default: throw new Error(op);
  }
}

const observations = JSON.parse(readFileSync(0, "utf8")).map(step => {
  let result;
  try {
    result = {outcome: "accepted", ...invoke(step)};
  } catch (error) {
    if (!(error instanceof GraphError)) throw error;
    result = {outcome: "rejected", code: error.message};
  }
  return {id: step.id, result,
    states: Object.fromEntries([...graphs].map(([h, g]) => [h, observe(g)]))};
});
console.log(JSON.stringify(observations));

