// P1 in-memory core. One synchronous local authority.
const graphIds = new Set();
const MAX_ID_CANDIDATES = 16;
const uuidCandidate = () => crypto.randomUUID();
const PROFILES = ["initial-general", "vertex-only"];
const OPERATIONS = ["CreateGraph", "DescribeCapabilities", "GetGraphInfo", "AddVertex",
  "AddEdge", "GetEntity", "ContainsEntity", "UpdateAttributes", "SetAttribute",
  "RemoveAttribute", "RemoveEntity", "SelectEntities", "OutEdges", "InEdges",
  "Neighbors", "InspectEndpoints", "ContentEquals", "Validate"];
// Node can reject proxies before reflection. Browser callers must supply trusted
// data (e.g. JSON.parse results); arbitrary script objects are not a secure input boundary.
const isProxy = typeof process !== "undefined" && process.versions?.node
  ? (await import("node:util")).types.isProxy : () => false;
export class GraphError extends Error {
  get code() { return this.message; }
}
const fail = code => { throw new GraphError(code); };
function arity(n, min, max = min) { if (n < min || n > max) fail("INVALID_ARGUMENT"); }
const scalar = value => typeof value === "string" && value.isWellFormed();
function identifier(value) {
  if (!scalar(value) || !value) fail("INVALID_ID");
  return value;
}
export const AGraphError = GraphError;
const refValues = new WeakMap(), floatValues = new WeakMap(), graphValues = new WeakSet();
const transactionAuthorities = new WeakSet(), candidateToken = Symbol("private candidate");
export class EntityRef {
  constructor(graphId, id) {
    refValues.set(this, {graphId: identifier(graphId), id: identifier(id)});
    Object.freeze(this);
  }
  get graphId() { return refValues.get(this).graphId; }
  get id() { return refValues.get(this).id; }
}
class Float64 {
  constructor(value) { floatValues.set(this, value); Object.freeze(this); }
  get value() { return floatValues.get(this); }
}
export const isFloat64 = value => floatValues.has(value);
export function float64(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) fail("INVALID_ATTRIBUTE_VALUE");
  return new Float64(value);
}
export function dateTime(iso) {
  // Validate the source fields before Date parsing to prevent normalization or truncation.
  const pattern = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$/;
  const match = typeof iso === "string" && pattern.exec(iso);
  if (!match || match[0] !== iso) fail("INVALID_ATTRIBUTE_VALUE");
  const [, y, m, d, h, min, s, fraction = "", offset] = match;
  if (/[^0]/.test(fraction.slice(3))) fail("INVALID_ATTRIBUTE_VALUE");
  const year = +y, month = +m, day = +d;
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  if (year < 1 || month < 1 || month > 12 || day < 1 ||
      day > [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month-1] ||
      +h > 23 || +min > 59 || +s > 59 ||
      (offset !== "Z" && (+offset.slice(1, 3) > 23 || +offset.slice(4) > 59)))
    fail("INVALID_ATTRIBUTE_VALUE");
  return copyDate(new Date(iso.slice(0, 19) + (fraction ? "." + fraction.slice(0,3).padEnd(3,"0") : "") + offset));
}
function copyDate(value) {
  const ms = Date.prototype.getTime.call(value);
  const result = new Date(ms);
  const year = result.getUTCFullYear();
  if (!Number.isFinite(ms) || year < 1 || year > 9999) fail("INVALID_ATTRIBUTE_VALUE");
  return result;
}
const object = entries => Object.fromEntries(entries);
const own = (o, k) => Object.hasOwn(o, k);
function plain(value) {
  return value !== null && typeof value === "object" && !isProxy(value) &&
    [Object.prototype, null].includes(Object.getPrototypeOf(value));
}
// Inspect data descriptors instead of invoking getters. Never assign __proto__.
function entries(value, code) {
  if (!plain(value)) fail(code);
  const descriptors = Object.getOwnPropertyDescriptors(value);
  return Reflect.ownKeys(descriptors).map(key => {
    const d = descriptors[key];
    if (!scalar(key) || !own(d, "value") || !d.enumerable) fail(code);
    return [key, d.value];
  });
}
function shape(value, allowed, code = "INVALID_ARGUMENT") {
  const pairs = entries(value, code);
  if (pairs.some(([k]) => !allowed.includes(k))) fail(code);
  return object(pairs);
}
function dense(value, code) {
  if (!value || isProxy(value) || !Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Array.prototype) fail(code);
  const descriptors = Object.getOwnPropertyDescriptors(value);
  const n = descriptors.length.value;
  if (Reflect.ownKeys(descriptors).length !== n + 1) fail(code);
  const result = [];
  for (let i = 0; i < n; i++) {
    const d = descriptors[i];
    if (!d || !own(d, "value") || !d.enumerable) fail(code);
    result.push(d.value);
  }
  return result;
}
function keys(value) {
  const list = dense(value, "INVALID_ARGUMENT");
  if (!list.every(scalar)) fail("INVALID_ARGUMENT");
  return list;
}
function admit(value, active = new Set()) {
  if (value === null || typeof value === "boolean" || scalar(value)) return value;
  if (typeof value === "number" && Number.isFinite(value) &&
      (!Number.isInteger(value) || Number.isSafeInteger(value))) return value;
  if (refValues.has(value) || graphValues.has(value) || transactionAuthorities.has(value)) fail("LOGICAL_REFERENCE_NOT_ALLOWED");
  if (floatValues.has(value)) return value; // Immutable branded value.
  if (!value || typeof value !== "object" || isProxy(value)) fail("INVALID_ATTRIBUTE_VALUE");
  if (Object.getPrototypeOf(value) === Date.prototype) {
    if (Reflect.ownKeys(value).length) fail("INVALID_ATTRIBUTE_VALUE");
    try { return copyDate(value); } catch { fail("INVALID_ATTRIBUTE_VALUE"); }
  }
  if (active.has(value)) fail("INVALID_ATTRIBUTE_VALUE");
  active.add(value);
  try {
    if (Array.isArray(value)) return dense(value, "INVALID_ATTRIBUTE_VALUE").map(v => admit(v, active));
    let pairs;
    if (Object.getPrototypeOf(value) === Map.prototype) {
      if (Reflect.ownKeys(value).length) fail("INVALID_ATTRIBUTE_VALUE");
      pairs = [...Map.prototype.entries.call(value)];
      if (pairs.some(([k]) => !scalar(k))) fail("INVALID_ATTRIBUTE_VALUE");
    } else pairs = entries(value, "INVALID_ATTRIBUTE_VALUE");
    return object(pairs.map(([k, v]) => [k, admit(v, active)]));
  } catch (error) {
    if (error instanceof GraphError) throw error;
    if (error instanceof RangeError || error instanceof TypeError) fail("INVALID_ATTRIBUTE_VALUE");
    throw error;
  } finally { active.delete(value); }
}
function attrs(value) {
  if (!plain(value) && (!value || isProxy(value) || Object.getPrototypeOf(value) !== Map.prototype))
    fail("INVALID_ATTRIBUTE_VALUE");
  return admit(value);
}
// All internal records contain only admitted values, not caller objects.
function clone(value) {
  if (value === null || typeof value !== "object" || floatValues.has(value)) return value;
  if (value instanceof Date) return new Date(value.getTime());
  if (Array.isArray(value)) return value.map(clone);
  return object(Object.entries(value).map(([k, v]) => [k, clone(v)]));
}
function equal(a, b) {
  const numeric = x => typeof x === "number" || floatValues.has(x);
  if (numeric(a) && numeric(b)) return (floatValues.has(a) ? floatValues.get(a) : a) ===
    (floatValues.has(b) ? floatValues.get(b) : b);
  if (a === b) return true;
  if (!a || !b || typeof a !== "object" || typeof b !== "object") return false;
  if (a instanceof Date || b instanceof Date) return a instanceof Date && b instanceof Date && a.getTime() === b.getTime();
  if (floatValues.has(a) || floatValues.has(b)) return false;
  if (Array.isArray(a) || Array.isArray(b)) return Array.isArray(a) && Array.isArray(b) &&
    a.length === b.length && a.every((x, i) => equal(x, b[i]));
  const ak = Object.keys(a), bk = Object.keys(b);
  return ak.length === bk.length && ak.every(k => own(b, k) && equal(a[k], b[k]));
}
function automaticId(generator, isAllocated) {
  for (let attempt = 0; attempt < MAX_ID_CANDIDATES; attempt++) {
    let candidate;
    try { candidate = identifier(generator()); }
    catch (cause) { throw new GraphError("ID_ALLOCATION_FAILED", {cause}); }
    if (!isAllocated(candidate)) return candidate;
  }
  fail("ID_ALLOCATION_FAILED");
}
function predicate(filter = {}, observation = false) {
  const f = shape(filter, ["kind", "attrsEq", "hasAttrs", "missingAttrs"]);
  if (own(f, "kind") && !["vertex", "edge"].includes(f.kind)) fail("INVALID_ARGUMENT");
  let eq;
  try { eq = attrs(own(f, "attrsEq") ? f.attrsEq : {}); }
  catch (error) { if (error instanceof GraphError) fail("INVALID_ARGUMENT"); throw error; }
  const has = keys(own(f, "hasAttrs") ? f.hasAttrs : []);
  const missing = keys(own(f, "missingAttrs") ? f.missingAttrs : []);
  return r => {
    const partial=observation&&r.attrsCompleteness==="partial", a=r.attrs;
    const tests=[!own(f,"kind")||r.kind===f.kind,
      ...Object.entries(eq).map(([k,v])=>own(a,k)?equal(a[k],v):partial?null:false),
      ...has.map(k=>own(a,k)?true:partial?null:false),
      ...missing.map(k=>own(a,k)?false:partial?null:true)];
    return tests.includes(false)?false:tests.includes(null)?null:true;
  };
}
export const observationPredicate = filter => predicate(filter,true);
export const compareEntityIds = compareIds;
export const checkedList = (value) => dense(value,"INVALID_ARGUMENT");
export function queryEntityKey(key,graphId) {
  let id, owner;
  if(refValues.has(key)) ({graphId:owner,id}=refValues.get(key));
  else if(typeof key==="string") return identifier(key);
  else {
    const pair=shape(key,["graphId","id"],"INVALID_ID");
    if(!own(pair,"graphId")||!own(pair,"id")) fail("INVALID_ID");
    owner=identifier(pair.graphId);id=identifier(pair.id);
  }
  if(owner!==graphId) fail("CROSS_GRAPH_REFERENCE");
  return id;
}

function mutationOptions(options, add = false) {
  const opts = shape(options, add ? ["id", "expectedRevision"] : ["expectedRevision"]);
  if (opts.expectedRevision !== undefined && typeof opts.expectedRevision !== "string") fail("INVALID_ARGUMENT");
  return opts;
}
function queryOrder(order = "unspecified") {
  if (!["unspecified", "id-asc"].includes(order)) fail("INVALID_ARGUMENT");
  return order;
}
function queryArgs(filter, options) {
  // Also preserve the earlier one-object {filter, order} binding.
  if (options === undefined && plain(filter) && (own(filter, "filter") || own(filter, "order"))) {
    const combined = shape(filter, ["filter", "order"]);
    return [predicate(combined.filter), queryOrder(combined.order)];
  }
  const opts = shape(options ?? (options === null ? null : {}), ["order"]);
  return [predicate(filter), queryOrder(opts.order)];
}
function compareIds(a, b) {
  const left = [...a], right = [...b];
  for (let i = 0; i < Math.min(left.length, right.length); i++) {
    const delta = left[i].codePointAt(0) - right[i].codePointAt(0);
    if (delta) return delta;
  }
  return left.length - right.length;
}

export let observeAllocation; // Detached trusted test evidence, not an API operation.
// Codec helpers, not network endpoints or new authority operations.
export const copyPortableValue = value => admit(value);
export let captureCheckpointLedger;
// Internal binding for the opt-in transaction authority; no raw core is exposed by its public API.
export let createTransactionBackend;
export const checkedOptions = (value, allowed) => shape(value, allowed);
export const checkArity = arity;
export const isLocalGraph = graph => graphValues.has(graph);

export class AGraph {
  #id;
  #profile;
  #revision = "0";
  #records = new Map();
  #ledger = new Map();
  #entityIdGenerator;
  #allocating = false;
  #creationDefaults = null;
  #schemaBound = false;
  static describeCapabilities() {
    arity(arguments.length, 0);
    return {apiVersion: "0.1.0", implementationVersion: "0.1.0-dev",
      profiles: [...PROFILES], valueProfiles: ["portable-v1"], features: [], operations: [...OPERATIONS]};
  }
  static create(options) { arity(arguments.length, 0, 1); return new AGraph(options); }
  constructor(options = {}, token) {
    if (token === candidateToken) {
      const source = options;
      this.#id = source.#id;
      this.#profile = source.#profile;
      this.#revision = source.#revision;
      this.#entityIdGenerator = source.#entityIdGenerator;
      this.#records = new Map(source.#records);
      this.#ledger = new Map(source.#ledger);
      return;
    }
    arity(arguments.length, 0, 1);
    const {graphId, profile = "initial-general", valueProfile = "portable-v1",
      graphIdGenerator = uuidCandidate, entityIdGenerator = uuidCandidate} =
      shape(options, ["graphId", "profile", "valueProfile", "graphIdGenerator", "entityIdGenerator"]);
    if (!PROFILES.includes(profile) || valueProfile !== "portable-v1") fail("UNSUPPORTED_FEATURE");
    if (typeof graphIdGenerator !== "function" || typeof entityIdGenerator !== "function") fail("INVALID_ARGUMENT");
    if (graphId === undefined) this.#id = automaticId(graphIdGenerator, id => graphIds.has(id));
    else {
      this.#id = identifier(graphId);
      if (graphIds.has(this.#id)) fail("DUPLICATE_GRAPH_ID");
    }
    this.#profile = profile;
    this.#entityIdGenerator = entityIdGenerator;
    graphIds.add(this.#id);
    graphValues.add(this);
  }
  #key(key) {
    if (typeof key === "string") return identifier(key);
    const ref = refValues.get(key) ?? shape(key, ["graphId", "id"], "INVALID_ID");
    const graphId = identifier(ref.graphId), id = identifier(ref.id);
    if (graphId !== this.#id) fail("CROSS_GRAPH_REFERENCE");
    return id;
  }
  #target(key, kind) {
    const record = this.#records.get(key);
    if (!record) fail("ENTITY_NOT_FOUND");
    if (kind && record.kind !== kind) fail("INVALID_ENTITY_KIND");
    return record;
  }
  #read(value) {
    return {value: clone(value), context: {graphId: this.#id, revision: this.#revision,
      scope: {kind: "full"}, completeness: "complete"}};
  }
  info() {
    arity(arguments.length, 0);
    const edgeCount = [...this.#records.values()].filter(r => r.kind === "edge").length;
    const entityCount = this.#records.size;
    return this.#read({profile: this.#profile, valueProfile: "portable-v1", schema: null,
      capabilities: AGraph.describeCapabilities(), entityCount, vertexCount: entityCount - edgeCount, edgeCount});
  }
  static {
    createTransactionBackend = (owner, options) => {
      const core = AGraph.create(options), candidates = new WeakSet();
      transactionAuthorities.add(owner);
      const sameMap = (a, b) => a.size === b.size &&
        [...a].every(([id, value]) => b.has(id) && equal(value, b.get(id)));
      return {
        core,
        fork(schema) {
          const candidate = new AGraph(core, candidateToken);
          candidate.#schemaBound = schema !== null;
          candidate.#creationDefaults = schema === null ? null :
            (kind, attrs) => schema.materializeDefaults(kind, attrs);
          candidates.add(candidate);
          return candidate;
        },
        changeType(candidate, key, target, patch, options, authorize) {
          if (!candidates.has(candidate)) fail("INVALID_ARGUMENT");
          return candidate.#patchAttributes(key, patch, options, target, authorize);
        },
        publish(candidate, baseRevision, value, schemaChanged = false) {
          if (!candidates.has(candidate)) fail("INVALID_ARGUMENT");
          core.#mutation(baseRevision);
          const changed = schemaChanged || !sameMap(core.#records, candidate.#records) ||
            !sameMap(core.#ledger, candidate.#ledger);
          const result = core.#commit(changed ? candidate.#records : core.#records,
            changed ? candidate.#ledger : core.#ledger, value, changed);
          candidates.delete(candidate);
          return result;
        },
      };
    };
    observeAllocation = graph => Object.fromEntries(graph.#ledger);
    captureCheckpointLedger = graph => {
      if (!graphValues.has(graph)) fail("INVALID_ARGUMENT");
      return [...graph.#ledger].map(([id, kind]) => ({id, kind}));
    };
  }
  #mutation(expectedRevision) {
    if (this.#allocating) fail("INVALID_ARGUMENT");
    if (expectedRevision !== undefined && expectedRevision !== this.#revision) fail("REVISION_CONFLICT");
  }
  #commit(records, ledger, value, changed = true) {
    let detached;
    try { detached = clone(value); }
    catch (error) { if (error instanceof RangeError) fail("INVALID_ATTRIBUTE_VALUE"); throw error; }
    const result = {graphId: this.#id, baseRevision: this.#revision,
      revision: changed ? String(BigInt(this.#revision) + 1n) : this.#revision, changed, value: detached};
    this.#records = records; this.#ledger = ledger; this.#revision = result.revision;
    return result;
  }
  #duplicate(record, exclude) {
    if (record.kind === "edge") for (const r of this.#records.values())
      if (r.id !== exclude && r.kind === "edge" && r.src === record.src && r.dst === record.dst &&
          equal(r.attrs, record.attrs)) fail("DUPLICATE_EDGE");
  }
  addVertex(attributes = {}, options = {}) {
    arity(arguments.length, 0, 2);
    return this.#add(attributes, mutationOptions(options, true), {});
  }
  addEdge(src, dst, attributes = {}, options = {}) {
    arity(arguments.length, 2, 4);
    const opts = mutationOptions(options, true);
    return this.#add(attributes, opts, {src: this.#key(src), dst: this.#key(dst)});
  }
  #add(attributes, {id, expectedRevision}, endpoints) {
    if (id !== undefined) identifier(id);
    this.#mutation(expectedRevision);
    if (id === undefined) {
      this.#allocating = true;
      try { id = automaticId(this.#entityIdGenerator, key => this.#ledger.has(key)); }
      finally { this.#allocating = false; }
    } else if (this.#records.has(id)) fail("DUPLICATE_ENTITY_ID");
    else if (this.#ledger.has(id)) fail("ENTITY_ID_REUSED");
    if (id === endpoints.src || id === endpoints.dst) fail("UNSUPPORTED_FEATURE");
    for (const key of Object.values(endpoints)) {
      const record = this.#records.get(key);
      if (!record || (this.#profile === "vertex-only" && record.kind !== "vertex")) fail("INVALID_ENDPOINT");
    }
    const kind = own(endpoints, "src") ? "edge" : "vertex";
    const admitted = attrs(attributes);
    const record = {id, kind, attrs: this.#creationDefaults ? this.#creationDefaults(kind, admitted) : admitted, ...endpoints};
    this.#duplicate(record);
    return this.#commit(new Map(this.#records).set(id, record), new Map(this.#ledger).set(id, kind), record);
  }
  getEntity(key) { arity(arguments.length, 1); return this.#read(this.#records.get(this.#key(key)) ?? null); }
  hasEntity(key) { arity(arguments.length, 1); return this.#read(this.#records.has(this.#key(key))); }
  updateAttributes(key, patch, options = {}) {
    arity(arguments.length, 2, 3);
    return this.#patchAttributes(key, patch, options);
  }
  #patchAttributes(key, patch, options, targetType, authorize) {
    const {expectedRevision} = mutationOptions(options);
    const p = shape(patch, ["set", "remove"]);
    const remove = keys(own(p, "remove") ? p.remove : []);
    const setMap = own(p, "set") ? p.set : {};
    // Check patch shape without invoking user accessors.
    let setKeys;
    if (plain(setMap)) setKeys = Reflect.ownKeys(setMap);
    else if (setMap && !isProxy(setMap) && Object.getPrototypeOf(setMap) === Map.prototype) {
      try { setKeys = [...Map.prototype.keys.call(setMap)]; }
      catch { fail("INVALID_ARGUMENT"); }
    }
    else fail("INVALID_ARGUMENT");
    if (new Set(remove).size !== remove.length || remove.some(k => setKeys.includes(k))) fail("INVALID_ARGUMENT");
    key = this.#key(key);
    this.#mutation(expectedRevision);
    const old = this.#target(key), updates = attrs(setMap);
    if (remove.some(k => !own(old.attrs, k))) fail("ATTRIBUTE_NOT_FOUND");
    if ((this.#schemaBound || authorize) && (own(updates, "type") || remove.includes("type"))) fail("SCHEMA_VIOLATION");
    const candidate = {...object(Object.entries(old.attrs).filter(([k]) => !remove.includes(k))), ...updates};
    if (authorize) { authorize(old, targetType); candidate.type = targetType; }
    if (equal(old.attrs, candidate)) return this.#commit(this.#records, this.#ledger, old, false);
    const record = {...old, attrs: candidate};
    this.#duplicate(record, key);
    return this.#commit(new Map(this.#records).set(key, record), this.#ledger, record);
  }
  setAttribute(key, name, value, options = {}) {
    arity(arguments.length, 3, 4);
    if (!scalar(name)) fail("INVALID_ARGUMENT");
    return this.updateAttributes(key, {set: {[name]: value}}, options);
  }
  removeAttribute(key, name, options = {}) {
    arity(arguments.length, 2, 3);
    return this.updateAttributes(key, {remove: [name]}, options);
  }
  removeEntity(key, options = {}) {
    arity(arguments.length, 1, 2);
    const {expectedRevision} = mutationOptions(options);
    key = this.#key(key);
    this.#mutation(expectedRevision);
    this.#target(key);
    const dependents = new Map();
    for (const r of this.#records.values()) if (r.kind === "edge") {
      for (const endpoint of [r.src, r.dst]) {
        if (!dependents.has(endpoint)) dependents.set(endpoint, new Set());
        dependents.get(endpoint).add(r.id);
      }
    }
    const remaining = new Map(this.#records), deleted = new Set([key]), work = [key];
    while (work.length) {
      const i = work.pop();
      remaining.delete(i);
      for (const d of dependents.get(i) ?? []) if (!deleted.has(d)) { deleted.add(d); work.push(d); }
    }
    return this.#commit(remaining, this.#ledger, {deletedIds: [...deleted].sort(compareIds)});
  }
  #query(records, pred, order) {
    const result = [...records].filter(pred);
    if (order === "id-asc") result.sort((a,b) => compareIds(a.id, b.id));
    return this.#read(result);
  }
  selectEntities(filter, options) {
    arity(arguments.length, 0, 2);
    const [pred, order] = queryArgs(filter, options);
    return this.#query(this.#records.values(), pred, order);
  }
  #incidence(key, direction, filter, options, neighbors = false) {
    const [pred, order] = queryArgs(filter, options);
    if (!["out", "in", "both"].includes(direction)) fail("INVALID_ARGUMENT");
    key = this.#key(key);
    this.#target(key);
    const selected = new Map();
    for (const r of this.#records.values()) {
      if (r.kind !== "edge" || !pred(r)) continue;
      if (["out", "both"].includes(direction) && r.src === key) {
        const item = neighbors ? this.#records.get(r.dst) : r;
        selected.set(item.id, item);
      }
      if (["in", "both"].includes(direction) && r.dst === key) {
        const item = neighbors ? this.#records.get(r.src) : r;
        selected.set(item.id, item);
      }
    }
    return this.#query(selected.values(), () => true, order);
  }
  outEdges(key, filter, options) { arity(arguments.length, 1, 3); return this.#incidence(key, "out", filter, options); }
  inEdges(key, filter, options) { arity(arguments.length, 1, 3); return this.#incidence(key, "in", filter, options); }
  neighbors(key, direction, filter, options) { arity(arguments.length, 2, 4); return this.#incidence(key, direction, filter, options, true); }
  inspectEndpoints(key) {
    arity(arguments.length, 1, 1);
    const edge = this.#target(this.#key(key), "edge");
    return this.#read({source: this.#records.get(edge.src), destination: this.#records.get(edge.dst)});
  }
  contentEquals(other, options = {}) {
    arity(arguments.length, 1, 2);
    const {compareLocalIds = false} = shape(options, ["compareLocalIds"]);
    if (!graphValues.has(other) || typeof compareLocalIds !== "boolean") fail("INVALID_ARGUMENT");
    if (this.#id !== other.#id && !compareLocalIds) fail("INCOMPARABLE_ID_SPACE");
    return this.#records.size === other.#records.size && [...this.#records].every(([id,r]) =>
      other.#records.has(id) && equal(r, other.#records.get(id)));
  }
  reconnectEdge() { fail("UNSUPPORTED_FEATURE"); }
  beginTransaction() { fail("UNSUPPORTED_FEATURE"); }
  validate() {
    arity(arguments.length, 0, 0);
    const checked = ["metadata", "identity", "incidence", "profile", "values",
      "duplicate-edge", "ledger", "dependency-dag", "adjacency-derived"];
    const violations = new Set(), edges = [];
    if (!scalar(this.#id) || !this.#id || !graphIds.has(this.#id) ||
        !PROFILES.includes(this.#profile) || !/^(0|[1-9][0-9]*)$/.test(this.#revision)) violations.add("metadata");
    for (const [id, kind] of this.#ledger)
      if (!scalar(id) || !id || !["vertex", "edge"].includes(kind)) violations.add("ledger");
    for (const [id, r] of this.#records) {
      if (!scalar(id) || !id || r.id !== id || !["vertex","edge"].includes(r.kind) ||
          !equal(Object.keys(r).sort(), (r.kind === "edge" ? ["attrs","dst","id","kind","src"] : ["attrs","id","kind"])))
        violations.add("identity");
      if (this.#ledger.get(id) !== r.kind) violations.add("ledger");
      try { attrs(r.attrs); } catch (error) { if (!(error instanceof GraphError)) throw error; violations.add("values"); }
      if (r.kind === "edge") {
        if (!this.#records.has(r.src) || !this.#records.has(r.dst)) violations.add("incidence");
        else if (this.#profile === "vertex-only" && [r.src, r.dst].some(k => this.#records.get(k).kind !== "vertex")) violations.add("profile");
        if (edges.some(e => e.src === r.src && e.dst === r.dst && equal(e.attrs, r.attrs))) violations.add("duplicate-edge");
        edges.push(r);
      }
    }
    const unknownChecks = [];
    if (!violations.has("identity") && !violations.has("incidence")) {
      const edgeIds = new Set(edges.map(e => e.id)), reverse = new Map(), deps = new Map();
      for (const e of edges) {
        const d = new Set([e.src, e.dst].filter(i => edgeIds.has(i)));
        deps.set(e.id, d);
        for (const t of d) {
          if (!reverse.has(t)) reverse.set(t, []);
          reverse.get(t).push(e.id);
        }
      }
      const ready = [...deps].filter(([,d]) => !d.size).map(([i]) => i);
      let count = 0;
      while (ready.length) {
        const i = ready.pop(); count++;
        for (const d of reverse.get(i) ?? []) { deps.get(d).delete(i); if (!deps.get(d).size) ready.push(d); }
      }
      if (count !== edges.length) violations.add("dependency-dag");
    }
    else {
      checked.splice(checked.indexOf("dependency-dag"), 1);
      unknownChecks.push("dependency-dag");
    }
    return this.#read({status: violations.size ? "invalid" : "valid",
      checked, violations: [...violations].sort(compareIds), unknownChecks});
  }
}
