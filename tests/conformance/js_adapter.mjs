import {readFileSync} from "node:fs";
import {AGraph, GraphError, observeAllocation} from "../../javascript/agraph.mjs";

const graphs = new Map();
const generators = new Map();

// Count actual generator calls, never expected fixture values.
function candidateSequence(candidates) {
  let calls = 0;
  const iterator = candidates[Symbol.iterator]();
  return {
    get calls() { return calls; },
    next() {
      calls++;
      const candidate = iterator.next();
      if (candidate.done) throw new Error("Candidate sequence exhausted");
      return candidate.value;
    }
  };
}

function probeDefaultUuid(count) {
  const graph = AGraph.create(), other = AGraph.create();
  const graphIds = [graph, other].map(g => g.info().context.graphId);
  const records = Array.from({length: count}, () => graph.addVertex().value);
  const ids = records.map(record => record.id);
  const v4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  return {validV4: [...ids, ...graphIds].every(id => v4.test(id)),
    unique: new Set(ids).size === count,
    lookupMatches: records.every(r => JSON.stringify(graph.getEntity(r.id).value) === JSON.stringify(r)),
    graphIdsUnique: new Set(graphIds).size === graphIds.length};
}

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
      const {entityCandidates, ...options} = args;
      let generator;
      if (entityCandidates !== undefined) {
        generator = candidateSequence(entityCandidates);
        options.entityIdGenerator = () => generator.next();
      }
      const created = AGraph.create(options);
      graphs.set(handle, created);
      if (generator) generators.set(handle, generator);
      return {value: {graphId: created.info().context.graphId}};
    }
    case "ProbeAllocatorCalls": return {value: generators.get(handle).calls};
    case "ProbeDefaultUuid": return {value: probeDefaultUuid(args.count)};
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

