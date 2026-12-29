// Execute fixture inputs against the real JavaScript P1 core.
import {readFileSync} from "node:fs";
import {spawnSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {AGraph, GraphError, observeAllocation, EntityRef, float64, isFloat64, dateTime} from "../../javascript/agraph.mjs";

const graphs = new Map(), generators = new Map(), tokens = new Map(), saved = new Map(), inputs = new Map();
const CHECKS = ["metadata", "identity", "incidence", "profile", "values",
  "duplicate-edge", "ledger", "dependency-dag", "adjacency-derived"];
const object = Object.fromEntries;
function native(recipe) {
  switch (recipe.kind) {
    case "unsafeInteger": return Number(recipe.decimal);
    case "nan": return NaN;
    case "positiveInfinity": return Infinity;
    case "negativeInfinity": return -Infinity;
    case "unsupportedBinary": return new Uint8Array([1]);
    case "function": return () => {};
    case "cyclicList": { const a = []; a.push(a); return a; }
    case "undefinedLike": return undefined;
    case "nonStringMapKey": return new Map([[1, "value"]]);
    case "naiveDateTime": return dateTime("2026-01-01T00:00:00");
    case "fractionalMillisecondDateTime": return dateTime("2026-01-01T00:00:00.0001Z");
    case "outOfRangeDateTime": return new Date("0000-12-31T23:00:00Z");
    case "invalidDateTime": return new Date(NaN);
    default: throw new Error("Unknown native recipe");
  }
}
function decode(value) {
  if (Array.isArray(value)) return value.map(decode);
  if (value && typeof value === "object") {
    switch (value.$fixture) {
      case "float64": return float64(Buffer.from(value.bits, "hex").readDoubleBE());
      case "datetime": return dateTime(value.iso);
      case "entityRef": return new EntityRef(value.graphId, value.id);
      case "native": return native(value);
      case "literal": return object(Object.entries(value.value).map(([k,v]) => [k, decode(v)]));
      default: return object(Object.entries(value).map(([k,v]) => [k, decode(v)]));
    }
  }
  return value;
}
function normalize(value) {
  if (isFloat64(value)) value = value.value;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new Error("Nonfinite committed value");
    if (Number.isSafeInteger(value)) return value === 0 ? 0 : value;
    const buf = Buffer.alloc(8); buf.writeDoubleBE(value);
    return {$fixture: "float64", bits: buf.toString("hex")};
  }
  if (value instanceof Date) return {$fixture: "datetime", iso: value.toISOString()};
  if (Array.isArray(value)) return value.map(normalize);
  if (value && typeof value === "object") {
    const data = object(Object.entries(value).map(([k,v]) => [k, normalize(v)]));
    return Object.hasOwn(data, "$fixture") ? {$fixture: "literal", value: data} : data;
  }
  return value;
}
const record = r => r === null ? null : {...r, attrs: normalize(r.attrs)};
function resultData(op, raw) {
  const data = {...raw};
  if (["AddVertex", "AddEdge", "GetEntity", "UpdateAttributes", "SetAttribute", "RemoveAttribute"].includes(op)) data.value = record(raw.value);
  else if (["SelectEntities", "OutEdges", "InEdges", "Neighbors"].includes(op)) data.value = raw.value.map(record);
  else if (op === "InspectEndpoints") data.value = object(Object.entries(raw.value).map(([k,v]) => [k,record(v)]));
  else if (op === "GetGraphInfo") {
    if (JSON.stringify(raw.value.capabilities) !== JSON.stringify(AGraph.describeCapabilities())) throw new Error("Capability mismatch");
    const {capabilities, ...info} = raw.value;
    data.value = info;
  } else if (op === "Validate") {
    if (!CHECKS.every(k => raw.value.checked.includes(k))) throw new Error("Missing actual validation check");
    const {checked, ...report} = raw.value; data.value = report;
  }
  return data;
}
function candidateSequence(candidates) {
  let calls = 0; const iterator = candidates[Symbol.iterator]();
  return {get calls() { return calls; }, next() {
    calls++; const candidate = iterator.next();
    if (candidate.done) throw new Error("Candidate sequence exhausted");
    return candidate.value;
  }};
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
  return {graphId, revision, profile, valueProfile, schema, records: records.value.map(record),
    allocated: observeAllocation(graph)};
}
function mutatePath(obj, path, replacement) {
  for (const p of path.slice(0,-1)) obj = obj[p];
  obj[path.at(-1)] = replacement;
}
function invoke(step, args) {
  const {op, graph: handle} = step;
  const graph = graphs.get(handle);
  const opts = (names) => object(names.filter(k => Object.hasOwn(args,k)).map(k => [k,args[k]]));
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
    case "DescribeCapabilities": {
      const c = AGraph.describeCapabilities();
      return {value: {apiVersion: c.apiVersion, requiredOperations: c.operations,
        requiredProfiles: c.profiles, requiredValueProfile: c.valueProfiles[0]}};
    }
    case "ProbeAllocatorCalls": return {value: generators.get(handle).calls};
    case "ProbeDefaultUuid": return {value: probeDefaultUuid(args.count)};
    case "ProbeSavedResult": {
      const {op, raw, snapshot} = saved.get(args.name);
      return {value: {stable: JSON.stringify(resultData(op, raw)) === snapshot}};
    }
    case "ProbeInputAlias": case "ProbeReturnedAlias": {
      const before = JSON.stringify(observe(graph));
      const target = op === "ProbeInputAlias" ? inputs.get(args.name) : saved.get(args.name).raw;
      try { mutatePath(target, args.path, args.replacement); }
      catch (error) { if (!(error instanceof TypeError)) throw error; }
      return {value: {graphUnchanged: JSON.stringify(observe(graph)) === before}};
    }
    case "InspectEndpoints": return graph.inspectEndpoints(args.key);
    case "GetGraphInfo": return graph.info();
    case "AddVertex": return graph.addVertex(args.attrs, opts(["id","expectedRevision"]));
    case "AddEdge": return graph.addEdge(args.src, args.dst, args.attrs, opts(["id","expectedRevision"]));
    case "RemoveEntity": return graph.removeEntity(args.key, opts(["expectedRevision"]));
    case "GetEntity": return graph.getEntity(args.key);
    case "ContainsEntity": return graph.hasEntity(args.key);
    case "UpdateAttributes": return graph.updateAttributes(args.key, args.patch, opts(["expectedRevision"]));
    case "SetAttribute": return graph.setAttribute(args.key, args.name, args.value, opts(["expectedRevision"]));
    case "RemoveAttribute": return graph.removeAttribute(args.key, args.name, opts(["expectedRevision"]));
    case "SelectEntities": return graph.selectEntities(args.filter, opts(["order"]));
    case "InEdges": return graph.inEdges(args.key, args.filter, opts(["order"]));
    case "OutEdges": return graph.outEdges(args.key, args.filter, opts(["order"]));
    case "Neighbors": return graph.neighbors(args.key, args.direction, args.filter, opts(["order"]));
    case "ContentEquals": return {value: graph.contentEquals(graphs.get(args.otherGraph), opts(["compareLocalIds"]))};
    case "Validate": return graph.validate();
    case "ReconnectEdge": return graph.reconnectEdge(args.key, args.src, args.dst);
    case "BeginTransaction": return graph.beginTransaction();
    default: throw new Error(op);
  }
}
function run(steps) {
  return steps.map(step => {
    let result;
    try {
      const args = {...step.args};
      if (args.expectedRevision?.startsWith("@")) args.expectedRevision = tokens.get(step.graph).get(args.expectedRevision.slice(1));
      if (Object.hasOwn(args,"attrs")) args.attrs = decode(args.attrs);
      if (args.patch && Object.hasOwn(args.patch,"set")) args.patch = {...args.patch, set: decode(args.patch.set)};
      if (step.op === "SetAttribute") args.value = decode(args.value);
      if (args.filter && Object.hasOwn(args.filter,"attrsEq")) args.filter = {...args.filter, attrsEq: decode(args.filter.attrsEq)};
      if (step.saveInputAs) inputs.set(step.saveInputAs, Object.hasOwn(args,"attrs") ? args.attrs : args.patch.set);
      const raw = invoke(step, args);
      const data = resultData(step.op, raw);
      if (step.saveResultAs) saved.set(step.saveResultAs, {op:step.op, raw, snapshot:JSON.stringify(data)});
      result = {outcome: "accepted", ...data};
    } catch (error) {
      if (!(error instanceof GraphError)) throw error;
      result = {outcome: "rejected", code: error.code};
    }
    const states = object([...graphs].map(([h,g]) => [h, observe(g)]));
    for (const [h,state] of Object.entries(states)) {
      if (!tokens.has(h)) tokens.set(h,new Map());
      const known = tokens.get(h);
      if (![...known.values()].includes(state.revision)) known.set("r"+known.size,state.revision);
    }
    return {id: step.id, result, states};
  });
}
function trace(path) {
  const suite = JSON.parse(readFileSync(path,"utf8"));
  const scenarios = suite.scenarios.map(c => {
    const inputs = c.steps.map(({expect,...s}) => s);
    const proc = spawnSync(process.execPath,[fileURLToPath(import.meta.url)], {input: JSON.stringify(inputs), encoding:"utf8",maxBuffer:32*1024*1024});
    if (proc.status !== 0) throw new Error(c.id+": "+proc.stderr);
    return {id:c.id,status:"executed",steps:JSON.parse(proc.stdout)};
  });
  return {traceFormat:"agraph-conformance-trace",fixtureVersion:suite.fixtureVersion,
    implementation:"javascript-agraph-p1",capabilities:AGraph.describeCapabilities(),scenarios};
}
console.log(JSON.stringify(process.argv[2] ? trace(process.argv[2]) : run(JSON.parse(readFileSync(0,"utf8")))));
