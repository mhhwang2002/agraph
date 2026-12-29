const graphIds = new Set();
const MAX_ID_CANDIDATES = 16;
const uuidCandidate = () => crypto.randomUUID();
export class GraphError extends Error {}

function identifier(value) {
  if (typeof value !== "string" || !value || !value.isWellFormed())
    throw new GraphError("INVALID_ID");
  return value;
}

// Select an unallocated candidate without changing committed state.
function automaticId(generator, isAllocated) {
  for (let attempt = 0; attempt < MAX_ID_CANDIDATES; attempt++) {
    let candidate;
    try {
      candidate = identifier(generator());
    } catch (cause) {
      throw new GraphError("ID_ALLOCATION_FAILED", {cause});
    }
    if (!isAllocated(candidate)) return candidate;
  }
  throw new GraphError("ID_ALLOCATION_FAILED");
}

// Trusted test bridge returns a detached snapshot.
export let observeAllocation;

export class AGraph {
  #id;
  #profile;
  #revision = crypto.randomUUID();
  #records = new Map();
  #ledger = new Map();
  #entityIdGenerator;
  #allocating = false;

  static describeCapabilities() {
    return {apiVersion: "0.1.0", implementationVersion: "0.1.0-dev",
      profiles: ["initial-general", "vertex-only"], valueProfiles: [],
      features: [], operations: ['CreateGraph', 'DescribeCapabilities', 'GetGraphInfo', 'AddVertex', 'AddEdge', 'GetEntity', 'ContainsEntity', 'RemoveEntity', 'SelectEntities', 'InspectEndpoints', 'Validate']};
  }

  inspectEndpoints(key) {
    const edge = this.#records.get(identifier(key));
    if (!edge) throw new GraphError("ENTITY_NOT_FOUND");
    if (edge.kind !== "edge") throw new GraphError("INVALID_ENTITY_KIND");
    return this.#read({source: this.#records.get(edge.src),
      destination: this.#records.get(edge.dst)});
  }

  static create(options) { return new AGraph(options); }

  // Generator callbacks are trusted synchronous local configuration.
  constructor({graphId, profile = "initial-general",
    graphIdGenerator = uuidCandidate, entityIdGenerator = uuidCandidate} = {}) {
    if (!["initial-general", "vertex-only"].includes(profile))
      throw new GraphError("UNSUPPORTED_FEATURE");
    if (typeof graphIdGenerator !== "function" || typeof entityIdGenerator !== "function")
      throw new GraphError("INVALID_ARGUMENT");
    if (graphId === undefined) {
      this.#id = automaticId(graphIdGenerator, id => graphIds.has(id));
    } else {
      this.#id = identifier(graphId);
      if (graphIds.has(this.#id)) throw new GraphError("DUPLICATE_GRAPH_ID");
    }
    this.#profile = profile;
    this.#entityIdGenerator = entityIdGenerator;
    graphIds.add(this.#id);
  }

  #read(value) {
    return {value: structuredClone(value), context: {
      graphId: this.#id, revision: this.#revision,
      scope: {kind: "full"}, completeness: "complete"
    }};
  }

  info() {
    const edgeCount = [...this.#records.values()].filter(r => r.kind === "edge").length;
    const entityCount = this.#records.size;
    return this.#read({profile: this.#profile, valueProfile: "portable-v1",
      schema: null, entityCount, vertexCount: entityCount - edgeCount, edgeCount});
  }

  selectEntities({order} = {}) {
    const records = [...this.#records.values()];
    if (order === 'id-asc') records.sort((a, b) => compareIds(a.id, b.id));
    else if (order !== undefined) throw new GraphError('INVALID_ARGUMENT');
    return this.#read(records);
  }
  getEntity(key) { return this.#read(this.#records.get(identifier(key)) ?? null); }
  hasEntity(key) { return this.#read(this.#records.has(identifier(key))); }

  static {
    observeAllocation = graph => Object.fromEntries(graph.#ledger);
  }

  #commit(records, ledger, value) {
    const result = {graphId: this.#id, baseRevision: this.#revision,
      revision: crypto.randomUUID(), changed: true, value: structuredClone(value)};
    this.#records = records;
    this.#ledger = ledger;
    this.#revision = result.revision;
    return result;
  }

  addVertex(attrs = {}, options = {}) {
    return this.#add(attrs, options, {});
  }

  addEdge(src, dst, attrs = {}, options = {}) {
    return this.#add(attrs, options, {src: identifier(src), dst: identifier(dst)});
  }

  #add(attrs, {id}, endpoints) {
    if (this.#allocating) throw new GraphError("INVALID_ARGUMENT");
    if (id === undefined) {
      this.#allocating = true;
      try {
        id = automaticId(this.#entityIdGenerator, key => this.#ledger.has(key));
      } finally {
        this.#allocating = false;
      }
    } else {
      identifier(id);
      if (this.#records.has(id)) throw new GraphError("DUPLICATE_ENTITY_ID");
      if (this.#ledger.has(id)) throw new GraphError("ENTITY_ID_REUSED");
    }
    if (id === endpoints.src || id === endpoints.dst) throw new GraphError("UNSUPPORTED_FEATURE");
    for (const key of Object.values(endpoints)) {
      const record = this.#records.get(key);
      if (!record || (this.#profile === "vertex-only" && record.kind !== "vertex"))
        throw new GraphError("INVALID_ENDPOINT");
    }
    if (!attrs || Object.getPrototypeOf(attrs) !== Object.prototype)
      throw new GraphError("INVALID_ATTRIBUTE_VALUE");
    if (Reflect.ownKeys(attrs).length) throw new GraphError("UNSUPPORTED_FEATURE");
    const kind = endpoints.src ? "edge" : "vertex";
    if (kind === "edge") {
      for (const r of this.#records.values())
        if (r.src === endpoints.src && r.dst === endpoints.dst)
          throw new GraphError("DUPLICATE_EDGE");
    }
    const record = {id, kind, attrs: {}, ...endpoints};
    return this.#commit(new Map(this.#records).set(id, record),
      new Map(this.#ledger).set(id, kind), record);
  }

  removeEntity(key) {
    if (this.#allocating) throw new GraphError("INVALID_ARGUMENT");
    if (!this.#records.has(identifier(key))) throw new GraphError("ENTITY_NOT_FOUND");
    const remaining = new Map(this.#records);
    remaining.delete(key);
    const deleted = new Set([key]);
    // Insertion order is topological for endpoint dependencies.
    for (const [id, r] of this.#records) {
      if (deleted.has(r.src) || deleted.has(r.dst)) {
        remaining.delete(id);
        deleted.add(id);
      }
    }
    return this.#commit(remaining, this.#ledger, {deletedIds: [...deleted].sort()});
  }

  validate() {
    const seen = new Set(), pairs = new Set(), violations = [];
    for (const [id, r] of this.#records) {
      if (r.id !== id || this.#ledger.get(id) !== r.kind) violations.push("identity");
      if (r.kind === "edge") {
        const pair = JSON.stringify([r.src, r.dst]);
        if (pairs.has(pair) || !seen.has(r.src) || !seen.has(r.dst)) violations.push("incidence");
        if (this.#profile === "vertex-only" &&
            [r.src, r.dst].some(k => this.#ledger.get(k) !== "vertex")) violations.push("profile");
        pairs.add(pair);
      }
      seen.add(id);
    }
    return this.#read({status: violations.length ? "invalid" : "valid",
      checked: ["identity", "incidence", "profile"], violations, unknownChecks: []});
  }
}


function compareIds(a, b) {
  const left = [...a], right = [...b];
  for (let i = 0; i < Math.min(left.length, right.length); i++) {
    const delta = left[i].codePointAt(0) - right[i].codePointAt(0);
    if (delta) return delta;
  }
  return left.length - right.length;
}
