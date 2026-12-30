// Opt-in P4 single synchronous local transactional authority.
import {AGraph, GraphError, createTransactionBackend, checkedOptions, checkArity,
  captureCheckpointLedger, copyPortableValue} from "./agraph.mjs";
import {SchemaRegistry, isSchemaRegistry, validateGraph, validateCandidateRecords} from "./schema.mjs";

const fail = code => { throw new GraphError(code); };
const token = Symbol("private transaction");
const authorities = new WeakMap(), activeSchemas = new WeakMap();
const own = (o,k) => Object.hasOwn(o,k);
const scalar = v => typeof v === "string" && v.isWellFormed() && v.length > 0;
const sameRef = (a,b) => a===null || b===null ? a===b : a.id===b.id && a.version===b.version;
function schemaFrom(registry,ref) {
  if (!isSchemaRegistry(registry) || Object.getPrototypeOf(registry)!==SchemaRegistry.prototype) fail("INVALID_ARGUMENT");
  return SchemaRegistry.prototype.resolve.call(registry,ref);
}
function checkSource(schema,ref) {
  if (ref===undefined) return;
  if (ref!==null) {
    ref=checkedOptions(ref,["id","version"]);
    if (!scalar(ref.id)||!scalar(ref.version)) fail("INVALID_ARGUMENT");
  }
  if (!sameRef(schema?.ref??null,ref)) fail("SCHEMA_VERSION_CONFLICT");
}
function assertNewContract(source,target) {
  if (source!==null && sameRef(source.ref,target.ref) && source.toJSONText()!==target.toJSONText()) fail("SCHEMA_VERSION_CONFLICT");
}
function typeTarget(record,target,definition) {
  if (!scalar(target)||!own(definition.types,target)||definition.types[target].kind!==record.kind) fail("SCHEMA_VIOLATION");
}
function authorizeChange(schema,record,target) {
  if (schema===null) fail("UNSUPPORTED_FEATURE");
  const d=schema.definition;
  typeTarget(record,target,d);
  const old=own(record.attrs,"type")?record.attrs.type:null;
  if (old===target) return;
  if (d.typeChanges!=="allow") fail("SCHEMA_VIOLATION");
  if (old===null) {
    if (own(record.attrs,"type")||d.typePolicy!=="optional") fail("SCHEMA_VIOLATION");
  } else if (!scalar(old)||!own(d.types,old)||d.types[old].kind!==record.kind) fail("SCHEMA_VIOLATION");
  if (own(d,"typeTransitions")&&!d.typeTransitions.some(p=>p.from===old&&p.to===target)) fail("SCHEMA_VIOLATION");
}
function mapping(source,target,items) {
  let values;
  try { values=copyPortableValue(items); } catch { fail("INVALID_ARGUMENT"); }
  if (!Array.isArray(values)) fail("INVALID_ARGUMENT");
  const a=source.definition,b=target.definition, allowed=new Set();
  for (const pair of values) {
    const p=checkedOptions(pair,["from","to"]);
    if (!own(p,"from")||!own(p,"to")||(p.from!==null&&!scalar(p.from))||!scalar(p.to)) fail("INVALID_ARGUMENT");
    if (p.from===p.to||!own(b.types,p.to)||(p.from===null&&a.typePolicy!=="optional")) fail("SCHEMA_VIOLATION");
    if (p.from!==null&&(!own(a.types,p.from)||a.types[p.from].kind!==b.types[p.to].kind)) fail("SCHEMA_VIOLATION");
    const key=JSON.stringify([p.from,p.to]);
    if (allowed.has(key)) fail("INVALID_ARGUMENT");
    allowed.add(key);
  }
  return allowed;
}

export class DomainError extends GraphError {
  constructor(schema, issues, stage) {
    super(issues.some(i => i.code === "SCHEMA_VIOLATION") ? "SCHEMA_VIOLATION" : "CARDINALITY_VIOLATION");
    this.schema = schema.ref;
    this.issues = issues.map(i => ({...i, stage}));
  }
}
function validateCandidate(candidate, schema, stage) {
  if (candidate.validate().value.status !== "valid") fail("INTERNAL_ERROR");
  if (schema !== null) {
    const issues = validateCandidateRecords(candidate.selectEntities({}, {order:"id-asc"}).value, schema);
    if (issues.length) throw new DomainError(schema, issues, stage);
  }
}
function revision(core) { return core.info().context.revision; }
function checkRevision(core, expected) {
  if (expected !== undefined && typeof expected !== "string") fail("INVALID_ARGUMENT");
  if (expected !== undefined && expected !== revision(core)) fail("REVISION_CONFLICT");
}
const reads = ["getEntity", "hasEntity", "selectEntities", "outEdges", "inEdges",
  "neighbors", "inspectEndpoints"];
const writes = {addVertex:[0,2,1], addEdge:[2,4,3], updateAttributes:[2,3,2],
  setAttribute:[3,4,3], removeAttribute:[2,3,2], removeEntity:[1,2,1]};

export class TransactionalGraph {
  #backend;
  #schema = null;
  #contracts = new Map();
  #busy = false;
  constructor(options = {}) {
    checkArity(arguments.length,0,1);
    this.#backend = createTransactionBackend(this,options);
    authorities.set(this,this.#backend);
    activeSchemas.set(this,null);
  }
  static create(options) { checkArity(arguments.length,0,1); return new TransactionalGraph(options); }
  static describeCapabilities() {
    checkArity(arguments.length,0);
    const result = AGraph.describeCapabilities();
    result.features = ["typed-schema","transactions"];
    result.operations.push("BeginTransaction","Commit","Rollback","ActivateSchema","ChangeType","BeginMigration","MapType");
    return result;
  }
  info() {
    checkArity(arguments.length,0);
    const read = this.#backend.core.info();
    read.value.schema = this.#schema?.ref ?? null;
    read.value.capabilities = TransactionalGraph.describeCapabilities();
    return read;
  }
  validate() {
    checkArity(arguments.length,0);
    const read = this.#backend.core.validate();
    if (this.#schema && read.value.status === "valid") {
      const report = validateGraph(this.#backend.core,this.#schema);
      read.value.schemaIssues = report.issues;
      read.value.checked.push("active-schema");
      if (report.issues.length) read.value.status = "invalid";
    }
    return read;
  }
  validateSchema(schema) { checkArity(arguments.length,1); return validateGraph(this.#backend.core,schema); }
  #exclusive(work) {
    if (this.#busy) fail("INVALID_ARGUMENT");
    this.#busy = true;
    try { return work(); } finally { this.#busy = false; }
  }
  beginTransaction(options = {}) {
    return this.#exclusive(() => {
      checkArity(arguments.length,0,1);
      const {baseRevision} = checkedOptions(options,["baseRevision"]);
      checkRevision(this.#backend.core,baseRevision);
      return new Transaction(this.#backend,this.#schema,work => this.#exclusive(work),token);
    });
  }
  #checkContract(schema) {
    const key=JSON.stringify([schema.ref.id,schema.ref.version]);
    if(this.#contracts.has(key)&&this.#contracts.get(key)!==schema.toJSONText()) fail("SCHEMA_VERSION_CONFLICT");
  }
  #rememberContract(schema) {
    this.#contracts.set(JSON.stringify([schema.ref.id,schema.ref.version]),schema.toJSONText());
  }
  activateSchema(registry,ref,options = {}) {
    return this.#exclusive(() => {
      checkArity(arguments.length,2,3);
      const {expectedRevision,sourceRef} = checkedOptions(options,["expectedRevision","sourceRef"]);
      checkRevision(this.#backend.core,expectedRevision);
      checkSource(this.#schema,sourceRef);
      const schema = schemaFrom(registry,ref);
      assertNewContract(this.#schema,schema);
      this.#checkContract(schema);
      if (this.#schema!==null&&!sameRef(this.#schema.ref,schema.ref)&&sourceRef===undefined) fail("UNSUPPORTED_FEATURE");
      const candidate = this.#backend.fork(null);
      validateCandidate(candidate,schema,"activate");
      const result = this.#backend.publish(candidate,revision(this.#backend.core),{schema:schema.ref},this.#schema===null||!sameRef(this.#schema.ref,schema.ref));
      this.#schema = schema; activeSchemas.set(this,schema); this.#rememberContract(schema);
      return result;
    });
  }
  changeType(key,target,patch={},options={}) {
    return this.#exclusive(()=>{
      checkArity(arguments.length,2,4);
      if (this.#schema===null) fail("UNSUPPORTED_FEATURE");
      const base=revision(this.#backend.core), candidate=this.#backend.fork(this.#schema);
      const staged=this.#backend.changeType(candidate,key,target,patch,options,(r,t)=>authorizeChange(this.#schema,r,t));
      validateCandidate(candidate,this.#schema,"commit");
      return this.#backend.publish(candidate,base,staged.value);
    });
  }
  beginMigration(registry,ref,options) {
    return this.#exclusive(()=>{
      checkArity(arguments.length,3);
      const p=checkedOptions(options,["sourceRef","baseRevision","typeMapping"]);
      if (!own(p,"sourceRef")||p.sourceRef===undefined) fail("INVALID_ARGUMENT");
      checkRevision(this.#backend.core,p.baseRevision);
      checkSource(this.#schema,p.sourceRef);
      if (this.#schema===null) fail("UNSUPPORTED_FEATURE");
      const target=schemaFrom(registry,ref);
      assertNewContract(this.#schema,target);
      this.#checkContract(target);
      if (sameRef(this.#schema.ref,target.ref)) fail("INVALID_ARGUMENT");
      const allowed=mapping(this.#schema,target,own(p,"typeMapping")?p.typeMapping:[]);
      const publish=(schema,candidate,base)=>{
        this.#checkContract(schema);
        const result=this.#backend.publish(candidate,base,{schema:schema.ref},true);
        this.#schema=schema;activeSchemas.set(this,schema);this.#rememberContract(schema);
        return result;
      };
      return new Transaction(this.#backend,target,work=>this.#exclusive(work),token,{allowed,publish});
    });
  }
  #read(name,args) { return this.#backend.core[name](...args); }
  #direct(name,args) {
    return this.#exclusive(() => {
      const candidate = this.#backend.fork(this.#schema), base = revision(this.#backend.core);
      const staged = candidate[name](...args);
      validateCandidate(candidate,this.#schema,"commit");
      return this.#backend.publish(candidate,base,staged.value);
    });
  }
  contentEquals(other,options = {}) {
    checkArity(arguments.length,1,2);
    if (!authorities.has(other)) fail("INVALID_ARGUMENT");
    return this.#backend.core.contentEquals(authorities.get(other).core,options);
  }
  reconnectEdge() { fail("UNSUPPORTED_FEATURE"); }
  static {
    for (const name of reads) Object.defineProperty(this.prototype,name,{
      value:function(...args){return this.#read(name,args);},writable:true,configurable:true});
    for (const name of Object.keys(writes)) Object.defineProperty(this.prototype,name,{
      value:function(...args){return this.#direct(name,args);},writable:true,configurable:true});
  }
}

export class Transaction {
  #backend; #candidate; #schema; #base; #id; #exclusive; #state = "open";
  #migration; #original; #mapped = new Set();
  constructor(backend,schema,exclusive,secret,migration=null) {
    if (secret !== token) fail("INVALID_ARGUMENT");
    this.#backend = backend; this.#schema = schema; this.#exclusive = exclusive;
    const info = backend.core.info();
    this.#base = info.context.revision; this.#id = info.context.graphId;
    this.#candidate = backend.fork(schema);
    this.#migration = migration;
    this.#original = migration===null?null:new Map(backend.core.selectEntities({}, {order:"id-asc"}).value.map(r=>[r.id,r]));
  }
  get state() { return this.#state; }
  #requireOpen() {
    if (this.#state !== "open") fail(this.#state === "aborted" ? "TRANSACTION_ABORTED" : "TRANSACTION_CLOSED");
  }
  #finish(state) {
    this.#state = state; this.#candidate = null; this.#schema = null; this.#backend = null;
    this.#migration=null;this.#original=null;this.#mapped.clear();
  }
  #run(work) {
    this.#requireOpen();
    return this.#exclusive(() => {
      try { return work(); }
      catch (error) { this.#finish("aborted"); throw error; }
    });
  }
  #operation(name,args,read) {
    return this.#run(() => {
      if (!read) {
        const [min,max,index] = writes[name];
        checkArity(args.length,min,max);
        if (args[index] !== undefined) {
          // Only Add operations accept an ID; no staged expectedRevision is authoritative.
          args[index] = checkedOptions(args[index],name === "addVertex" || name === "addEdge" ? ["id"] : []);
        }
      }
      const result = this.#candidate[name](...args);
      if (read) {
        const {revision:ignored,...context} = result.context;
        return {status:"staged",value:result.value,context:{...context,baseRevision:this.#base,staged:true}};
      }
      return {status:"staged",graphId:this.#id,baseRevision:this.#base,changed:result.changed,value:result.value};
    });
  }
  #change(key,target,patch,migration) {
    if ((this.#migration!==null)!==migration||this.#schema===null) fail("UNSUPPORTED_FEATURE");
    const result=this.#backend.changeType(this.#candidate,key,target,patch,{},(record,t)=>{
      if (!migration) { authorizeChange(this.#schema,record,t); return; }
      const original=this.#original.get(record.id);
      typeTarget(record,t,this.#schema.definition);
      if (!original||this.#mapped.has(record.id)) fail("SCHEMA_VIOLATION");
      const old=own(original.attrs,"type")?original.attrs.type:null;
      if (old!==(own(record.attrs,"type")?record.attrs.type:null)||!this.#migration.allowed.has(JSON.stringify([old,t]))) fail("SCHEMA_VIOLATION");
    });
    if (migration) this.#mapped.add(result.value.id);
    return {status:"staged",graphId:this.#id,baseRevision:this.#base,changed:result.changed,value:result.value};
  }
  changeType(key,target,patch={}) {
    return this.#run(()=>{checkArity(arguments.length,2,3);return this.#change(key,target,patch,false);});
  }
  mapType(key,target,patch={}) {
    return this.#run(()=>{checkArity(arguments.length,2,3);return this.#change(key,target,patch,true);});
  }
  commit() {
    return this.#run(() => {
      checkArity(arguments.length,0);
      checkRevision(this.#backend.core,this.#base);
      validateCandidate(this.#candidate,this.#schema,"commit");
      const result = this.#migration===null?this.#backend.publish(this.#candidate,this.#base,{schema:this.#schema?.ref ?? null}):
        this.#migration.publish(this.#schema,this.#candidate,this.#base);
      this.#finish("closed");
      return result;
    });
  }
  rollback() {
    return this.#run(() => {
      checkArity(arguments.length,0);
      this.#finish("closed");
      return {status:"rolledBack",graphId:this.#id,baseRevision:this.#base};
    });
  }
  static {
    for (const name of reads) Object.defineProperty(this.prototype,name,{
      value:function(...args){return this.#operation(name,args,true);},writable:true,configurable:true});
    for (const name of Object.keys(writes)) Object.defineProperty(this.prototype,name,{
      value:function(...args){return this.#operation(name,args,false);},writable:true,configurable:true});
  }
}
export function captureTransactionLedger(graph) {
  if (!authorities.has(graph)) fail("INVALID_ARGUMENT");
  return captureCheckpointLedger(authorities.get(graph).core);
}

export function captureActiveSchema(graph) {
  if (!authorities.has(graph)) fail("INVALID_ARGUMENT");
  return activeSchemas.get(graph);
}

export const isTransactionalGraph = graph => authorities.has(graph);
