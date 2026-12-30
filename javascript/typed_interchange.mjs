// P4 opt-in schema-aware full Graph/checkpoint codec; never restores authority.
import {GraphError, checkedOptions, checkArity} from "./agraph.mjs";
import {decode, parseStrictJson, encodeValue} from "./interchange.mjs";
import {SchemaRegistry, isSchemaRegistry, compileSchema, validateGraph} from "./schema.mjs";
import {captureActiveSchema, captureTransactionLedger, DomainError} from "./transaction.mjs";
const fail=(code="INVALID_PAYLOAD")=>{throw new GraphError(code);};
const own=(o,k)=>Object.hasOwn(o,k);
const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
const scalar=s=>typeof s==="string"&&s.isWellFormed()&&s.length>0;
const sameRef=(a,b)=>a.id===b.id&&a.version===b.version;
const snapshots=new WeakSet(), token=Symbol("typed snapshot");
function checkRef(payload) {
  if(!obj(payload)||!own(payload,"domainSchema")) fail();
  const ref=payload.domainSchema;
  if(ref===null) {
    if(own(payload,"schemaDefinition")) fail();
    fail("UNSUPPORTED_FEATURE");
  }
  if(!obj(ref)||Object.keys(ref).length!==2||!own(ref,"id")||!own(ref,"version")||!scalar(ref.id)||!scalar(ref.version)) fail();
  return ref;
}
export function resolveTypedSchema(payload,registry,trustedEmbedded) {
  const ref=checkRef(payload);
  let embedded=null;
  if(own(payload,"schemaDefinition")) {
    try { embedded=compileSchema(JSON.stringify(payload.schemaDefinition)); }
    catch(e) { if(!(e instanceof GraphError)) throw e; fail(e.code==="UNSUPPORTED_FEATURE"?"UNSUPPORTED_FEATURE":"INVALID_PAYLOAD"); }
    if(!sameRef(ref,embedded.ref)) fail("SCHEMA_VERSION_CONFLICT");
  }
  if(registry!==null) {
    const resolved=SchemaRegistry.prototype.resolve.call(registry,ref);
    if(embedded!==null&&resolved.toJSONText()!==embedded.toJSONText()) fail("SCHEMA_VERSION_CONFLICT");
    return resolved;
  }
  if(!trustedEmbedded||embedded===null) fail("UNSUPPORTED_FEATURE");
  return embedded;
}
export class TypedGraphSnapshot {
  #core; #schema; #wire;
  constructor(core,schema,wire,secret) {
    if(secret!==token) fail("INVALID_ARGUMENT");
    this.#core=core;this.#schema=schema;this.#wire=wire;
    snapshots.add(this);Object.freeze(this);
  }
  get graphId(){return this.#core.graphId;}
  get revision(){return this.#core.revision;}
  get payloadKind(){return this.#core.payloadKind;}
  get domainSchema(){return this.#schema.ref;}
  get schemaDefinition(){return parseStrictJson(this.#schema.toJSONText());}
  get entities(){return this.#core.entities;}
  getEntity(id){return this.#core.getEntity(id);}
  validateSchema(schema){return validateGraph(this.#core,schema);}
  toJSONText(){return this.#wire;}
}
export function decodeTyped(source,options={}) {
  checkArity(arguments.length,1,2);
  const {registry=null,trustedEmbedded=false}=checkedOptions(options,["registry","trustedEmbedded"]);
  if(typeof trustedEmbedded!=="boolean"||(registry!==null&&(!isSchemaRegistry(registry)||Object.getPrototypeOf(registry)!==SchemaRegistry.prototype)))
    fail("INVALID_ARGUMENT");
  const payload=parseStrictJson(source);checkRef(payload);
  // The untyped projection is private and used exclusively for structural validation.
  const projection={...payload,domainSchema:null};delete projection.schemaDefinition;
  const core=decode(JSON.stringify(projection)),schema=resolveTypedSchema(payload,registry,trustedEmbedded);
  const {issues}=validateGraph(core,schema);
  if(issues.length) throw new DomainError(schema,issues,"decode");
  const normalized=parseStrictJson(core.toJSONText());
  normalized.domainSchema=schema.ref;
  if(own(payload,"schemaDefinition")) normalized.schemaDefinition=parseStrictJson(schema.toJSONText());
  const wire=JSON.stringify(normalized);parseStrictJson(wire);
  return new TypedGraphSnapshot(core,schema,wire,token);
}
export function encodeTyped(graph,options={}) {
  checkArity(arguments.length,1,2);
  const {checkpoint=false,embedSchema=false}=checkedOptions(options,["checkpoint","embedSchema"]);
  if(typeof checkpoint!=="boolean"||typeof embedSchema!=="boolean") fail("INVALID_ARGUMENT");
  let schema,payload;
  if(snapshots.has(graph)) {
    schema=compileSchema(JSON.stringify(graph.schemaDefinition));
    payload=parseStrictJson(graph.toJSONText());
    if(checkpoint&&payload.payloadKind!=="checkpoint") fail("UNSUPPORTED_FEATURE");
    if(!checkpoint) {
      payload.payloadKind="fullGraph";
      for(const k of ["allocationLedger","revisionIssuer","capabilities"]) delete payload[k];
    }
  } else {
    schema=captureActiveSchema(graph);
    if(schema===null) fail("UNSUPPORTED_FEATURE");
    if(graph.validate().value.status!=="valid") fail();
    const info=graph.info();
    payload={format:"agraph-json",formatVersion:"1.0",valueProfile:"portable-v1",structuralProfile:info.value.profile,
      graphId:info.context.graphId,revision:info.context.revision,payloadKind:checkpoint?"checkpoint":"fullGraph",
      domainSchema:schema.ref,scope:{kind:"full"},
      entities:graph.selectEntities({}, {order:"id-asc"}).value.map(r=>({...r,attrs:JSON.parse(encodeValue(r.attrs))}))};
    if(checkpoint) {
      payload.allocationLedger={strategy:"explicit-v1",entries:captureTransactionLedger(graph)};
      payload.revisionIssuer={strategy:"local-counter-v1",next:String(BigInt(payload.revision)+1n)};
      payload.capabilities=[];
    }
  }
  delete payload.schemaDefinition;
  if(embedSchema)payload.schemaDefinition=parseStrictJson(schema.toJSONText());
  const registry=new SchemaRegistry();registry.publish(schema.toJSONText());
  return decodeTyped(JSON.stringify(payload),{registry}).toJSONText();
}
