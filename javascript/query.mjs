// P4 read-only committed observations, scoped interchange, and bounded traversal.
import {GraphError, checkedOptions, checkedList, checkArity, queryEntityKey,
  observationPredicate, compareEntityIds as compare, isLocalGraph, isFloat64} from "./agraph.mjs";
import {decode, parseStrictJson, encodeValue, decodeValue} from "./interchange.mjs";
import {SchemaRegistry, isSchemaRegistry, validateCandidateRecords, validateObservedRecords} from "./schema.mjs";
import {isTransactionalGraph, captureActiveSchema} from "./transaction.mjs";
import {decodeTyped, resolveTypedSchema} from "./typed_interchange.mjs";

export const MAX_HOPS=32, MAX_EXPANSIONS=100_000;
const token=Symbol("query snapshot"), own=(o,k)=>Object.hasOwn(o,k);
const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o);
const scalar=s=>typeof s==="string"&&s.isWellFormed();
const nonempty=s=>{if(!scalar(s)||!s) fail("INVALID_PAYLOAD");};
const fail=(code="INVALID_ARGUMENT")=>{throw new GraphError(code);};
const sorted=a=>[...a].sort(compare);
const wireId=s=>{if(typeof s!=="string") fail("INVALID_PAYLOAD");if(!scalar(s)||!s) fail("INVALID_ID");return s;};
const COMMON=["format","formatVersion","valueProfile","structuralProfile","graphId","revision","payloadKind","domainSchema","scope","entities"];
const encode=v=>JSON.parse(encodeValue(v));
const native=v=>decodeValue(JSON.stringify(v));
const exact=(v,fields)=>{
  if(!obj(v)||Object.keys(v).length!==fields.length||!fields.every(k=>own(v,k))) fail("INVALID_PAYLOAD");
};
function scope(s) {
  exact(s,["kind","scopeId","scopeVersion","coverage"]);
  if(s.kind!=="scoped"||!["complete","incomplete"].includes(s.coverage)) fail("INVALID_PAYLOAD");
  nonempty(s.scopeId);nonempty(s.scopeVersion);
}
function nativeRecords(o) {return o.entities.map(r=>({...r,attrs:native(r.attrs)}));}
function normalizeView(o) {
  const byId=new Map();
  for(const r of o.entities) {
    if(!obj(r)||!["vertex","edge"].includes(r.kind)) fail("INVALID_PAYLOAD");
    const required=["id","kind","attrs","attrsCompleteness"], optional=r.kind==="edge"?["src","dst"]:[];
    if(!required.every(k=>own(r,k))||Object.keys(r).some(k=>![...required,...optional].includes(k))) fail("INVALID_PAYLOAD");
    const i=wireId(r.id);
    if(byId.has(i)||!["complete","partial"].includes(r.attrsCompleteness)) fail("INVALID_PAYLOAD");
    const attrs=native(r.attrs);
    if(!obj(attrs)||attrs instanceof Date||isFloat64(attrs)) fail("INVALID_PAYLOAD");
    for(const k of optional) if(own(r,k)) wireId(r[k]);
    byId.set(i,{...r,attrs:encode(attrs)});
  }
  // Known contradictions cannot be repaired with fabricated endpoint records.
  const edges=new Map([...byId].filter(([,r])=>r.kind==="edge")), deps=new Map(), reverse=new Map(), signatures=new Set();
  for(const [i,r] of edges) {
    const ends=new Set(["src","dst"].filter(k=>own(r,k)).map(k=>r[k]));
    const known=[...ends].filter(x=>edges.has(x));
    if(o.structuralProfile==="vertex-only"&&known.length) fail("INVALID_ENDPOINT");
    deps.set(i,new Set(known));
    for(const x of known) {
      if(!reverse.has(x)) reverse.set(x,[]);
      reverse.get(x).push(i);
    }
    if(own(r,"src")&&own(r,"dst")&&r.attrsCompleteness==="complete") {
      const signature=JSON.stringify([r.src,r.dst,r.attrs]);
      if(signatures.has(signature)) fail("DUPLICATE_EDGE");
      signatures.add(signature);
    }
  }
  const ready=[...deps].filter(([,d])=>!d.size).map(([i])=>i);
  let count=0;
  while(ready.length) {
    const i=ready.pop();count++;
    for(const other of reverse.get(i)??[]) {deps.get(other).delete(i);if(!deps.get(other).size)ready.push(other);}
  }
  if(count!==edges.size) fail("UNSUPPORTED_FEATURE");
  return sorted(byId.keys()).map(i=>byId.get(i));
}
function normalize(o,registry,trustedEmbedded) {
  if(!obj(o)||!COMMON.every(k=>own(o,k))) fail("INVALID_PAYLOAD");
  const kind=o.payloadKind;
  if(kind==="fullGraph") {
    if(o.domainSchema===null) return [parseStrictJson(decode(JSON.stringify(o)).toJSONText()),null];
    const snap=decodeTyped(JSON.stringify(o),{registry,trustedEmbedded});
    return [parseStrictJson(snap.toJSONText()),resolveTypedSchema(o,registry,trustedEmbedded)];
  }
  if(!["partialGraph","partialView"].includes(kind)) fail(["checkpoint","delta"].includes(kind)?"UNSUPPORTED_FEATURE":"INVALID_PAYLOAD");
  exact(o,[...COMMON,...(own(o,"schemaDefinition")?["schemaDefinition"]:[])]);
  if(o.format!=="agraph-json") fail("INVALID_PAYLOAD");
  for(const k of ["formatVersion","valueProfile","structuralProfile","revision"])nonempty(o[k]);
  if(o.formatVersion!=="1.0"||o.valueProfile!=="portable-v1"||!["initial-general","vertex-only"].includes(o.structuralProfile))
    fail("UNSUPPORTED_FEATURE");
  wireId(o.graphId);scope(o.scope);
  if(!Array.isArray(o.entities)) fail("INVALID_PAYLOAD");
  if(kind==="partialGraph") {
    const projection={...o,domainSchema:null,payloadKind:"fullGraph",scope:{kind:"full"}};
    delete projection.schemaDefinition;
    o.entities=parseStrictJson(decode(JSON.stringify(projection)).toJSONText()).entities;
  } else o.entities=normalizeView(o);
  let schema=null;
  if(o.domainSchema!==null) {
    schema=resolveTypedSchema(o,registry,trustedEmbedded);
    if(own(o,"schemaDefinition")) o.schemaDefinition=parseStrictJson(schema.toJSONText());
  } else if(own(o,"schemaDefinition")) fail("INVALID_PAYLOAD");
  return [o,schema];
}
export function decodeQuery(source,options={}) {
  checkArity(arguments.length,1,2);
  const {registry=null,trustedEmbedded=false}=checkedOptions(options,["registry","trustedEmbedded"]);
  if(typeof trustedEmbedded!=="boolean"||(registry!==null&&(!isSchemaRegistry(registry)||Object.getPrototypeOf(registry)!==SchemaRegistry.prototype)))
    fail();
  const [o,schema]=normalize(parseStrictJson(source),registry,trustedEmbedded), wire=JSON.stringify(o);
  parseStrictJson(wire);
  return new QuerySnapshot(wire,schema,token);
}
function fromPinned(payload,schema) {
  const registry=schema===null?null:new SchemaRegistry();
  if(registry) registry.publish(schema.toJSONText());
  return decodeQuery(JSON.stringify(payload),{registry});
}
export function captureQuery(graph) {
  checkArity(arguments.length,1);
  if(!isLocalGraph(graph)&&!isTransactionalGraph(graph)) fail();
  if(graph.validate().value.status!=="valid") fail("INVALID_PAYLOAD");
  const info=graph.info(),schema=isTransactionalGraph(graph)?captureActiveSchema(graph):null;
  const o={format:"agraph-json",formatVersion:"1.0",valueProfile:"portable-v1",
    structuralProfile:info.value.profile,graphId:info.context.graphId,revision:info.context.revision,
    payloadKind:"fullGraph",domainSchema:schema?.ref??null,scope:{kind:"full"},
    entities:graph.selectEntities({}, {order:"id-asc"}).value.map(r=>({...r,attrs:encode(r.attrs)}))};
  return fromPinned(o,schema);
}
function hop(value) {
  const h=checkedOptions(value,["direction","edgeFilter","entityFilter"]);
  if(!["out","in","both"].includes(h.direction))fail();
  return [h.direction,observationPredicate(own(h,"edgeFilter")?h.edgeFilter:{}),
    observationPredicate(own(h,"entityFilter")?h.entityFilter:{})];
}
function index(records) {
  const maps={out:new Map(),in:new Map()};
  for(const e of records.values()) if(e.kind==="edge") {
    for(const [side,key,other] of [["out","src","dst"],["in","dst","src"]]) {
      if(!maps[side].has(e[key])) maps[side].set(e[key],[]);
      maps[side].get(e[key]).push([e.id,e[other],side]);
    }
  }
  return maps;
}
function* steps(i,h,maps,records) {
  const [direction,ep,vp]=h, hits=[];
  for(const side of direction==="both"?["out","in"]:[direction]) for(const h of maps[side].get(i)??[]) hits.push(h);
  hits.sort((a,b)=>compare(a[0],b[0])||compare(a[1],b[1])||compare(a[2],b[2]));
  // Both directions retain self-loop orientations as distinct traversals.
  for(const [e,v,d] of hits) if(ep(records.get(e))&&vp(records.get(v))) yield [e,v,d];
}
export class QuerySnapshot {
  #wire;#schema;
  constructor(wire,schema,secret) {
    if(secret!==token) fail();
    this.#wire=wire;this.#schema=schema;Object.freeze(this);
  }
  toJSONText(){return this.#wire;}
  get context() {
    const o=parseStrictJson(this.#wire);
    return {graphId:o.graphId,revision:o.revision,scope:o.scope,payloadKind:o.payloadKind,
      domainSchema:o.domainSchema,completeness:o.payloadKind==="fullGraph"?"complete":"incomplete"};
  }
  get entities(){return nativeRecords(parseStrictJson(this.#wire));}
  #result(value){return {value,context:this.context};}
  #closed(){if(this.context.payloadKind==="partialView") fail("UNSUPPORTED_FEATURE");}
  #full(){if(this.context.payloadKind!=="fullGraph") fail("SCOPE_INCOMPLETE");}
  #records(){return new Map(this.entities.map(r=>[r.id,r]));}
  #target(key,records) {
    const i=queryEntityKey(key,this.context.graphId);
    if(!records.has(i)) fail(this.context.payloadKind==="fullGraph"?"ENTITY_NOT_FOUND":"SCOPE_INCOMPLETE");
    return i;
  }
  lookup(key) {
    checkArity(arguments.length,1);
    const i=queryEntityKey(key,this.context.graphId), record=this.#records().get(i);
    return this.#result(record?{status:"present",entity:record}:{status:this.context.payloadKind==="fullGraph"?"absent":"unknown"});
  }
  attribute(key,name) {
    checkArity(arguments.length,2);if(!scalar(name))fail();
    const value=this.lookup(key).value;
    if(value.status!=="present") return this.#result({status:value.status});
    const r=value.entity;
    if(own(r.attrs,name))return this.#result({status:"present",value:r.attrs[name]});
    return this.#result({status:r.attrsCompleteness==="partial"?"unknown":"absent"});
  }
  select(filter={}) {
    checkArity(arguments.length,0,1);
    const pred=observationPredicate(filter), matches=[],unknownIds=[];
    for(const r of this.entities) {const answer=pred(r);if(answer===true) matches.push(r);else if(answer===null)unknownIds.push(r.id);}
    return this.#result({matches,unknownIds});
  }
  adjacency(key,direction,options={}) {
    checkArity(arguments.length,2,3);this.#closed();
    const opts=checkedOptions(options,["edgeFilter","entityFilter"]);
    const plan=hop({direction,...opts}), records=this.#records(),i=this.#target(key,records);
    const found=[...steps(i,plan,index(records),records)];
    return this.#result({edgeIds:sorted(new Set(found.map(x=>x[0]))),neighborIds:sorted(new Set(found.map(x=>x[1])))});
  }
  inspectEndpoints(key) {
    checkArity(arguments.length,1);this.#closed();
    const records=this.#records(),r=records.get(this.#target(key,records));
    if(r.kind!=="edge")fail("INVALID_ENTITY_KIND");
    return this.#result({source:records.get(r.src),destination:records.get(r.dst)});
  }
  traverse(start,hops,options={}) {
    checkArity(arguments.length,2,3);this.#closed();
    const {policy="walk",mode="exact"}=checkedOptions(options,["policy","mode"]), list=checkedList(hops);
    if(!["walk","trail","simplePath"].includes(policy)||!["exact","within"].includes(mode))fail();
    if(list.length>MAX_HOPS)fail("UNSUPPORTED_FEATURE");
    const plans=list.map(hop),records=this.#records(),i=this.#target(start,records),maps=index(records);
    let paths=[{entityIds:[i],edgeIds:[],directions:[]}], results=mode==="within"?[...paths]:[], work=0;
    for(const plan of plans) {
      const nxt=[], cached=new Map();
      for(const p of paths) {
        const current=p.entityIds.at(-1);
        if(!cached.has(current))cached.set(current,[...steps(current,plan,maps,records)]);
        for(const [e,v,d] of cached.get(current)) {
          if(++work>MAX_EXPANSIONS)fail("UNSUPPORTED_FEATURE");
          if(policy==="trail"&&p.edgeIds.includes(e))continue;
          if(policy==="simplePath"&&p.entityIds.includes(v))continue;
          nxt.push({entityIds:[...p.entityIds,v],edgeIds:[...p.edgeIds,e],directions:[...p.directions,d]});
        }
      }
      paths=nxt;
      if(mode==="within")for(const p of paths)results.push(p);
    }
    if(mode==="exact")results=paths;
    return this.#result({paths:results,reachedIds:sorted(new Set(results.map(p=>p.entityIds.at(-1)))),
      traversedEdgeIds:sorted(new Set(results.flatMap(p=>p.edgeIds)))});
  }
  extractSubgraph(keys,options) {
    checkArity(arguments.length,2);this.#full();
    const {scopeId,scopeVersion}=checkedOptions(options,["scopeId","scopeVersion"]);
    const records=this.#records(),chosen=new Set(checkedList(keys).map(k=>this.#target(k,records))),todo=[...chosen];
    while(todo.length) {
      const r=records.get(todo.pop());
      if(r.kind==="edge")for(const i of [r.src,r.dst]) if(!chosen.has(i)){chosen.add(i);todo.push(i);}
    }
    return this.#scoped("partialGraph",sorted(chosen).map(i=>records.get(i)),scopeId,scopeVersion);
  }
  projectView(fields,options) {
    checkArity(arguments.length,2);this.#full();
    const {scopeId,scopeVersion}=checkedOptions(options,["scopeId","scopeVersion"]),records=this.#records(), projected=new Map();
    for(const field of checkedList(fields)) {
      const f=checkedOptions(field,["key","attrs","endpoints"]);
      if(!own(f,"key")||!own(f,"attrs"))fail();
      const i=this.#target(f.key,records),names=checkedList(f.attrs),ends=checkedList(own(f,"endpoints")?f.endpoints:[]);
      if(projected.has(i)||!names.every(scalar)||!ends.every(k=>["src","dst"].includes(k))||(ends.length&&records.get(i).kind!=="edge"))fail();
      const r=records.get(i);
      projected.set(i,{id:i,kind:r.kind,attrsCompleteness:"partial",
        attrs:Object.fromEntries(names.filter(n=>own(r.attrs,n)).map(n=>[n,r.attrs[n]])),
        ...Object.fromEntries(ends.map(k=>[k,r[k]]))});
    }
    return this.#scoped("partialView",sorted(projected.keys()).map(i=>projected.get(i)),scopeId,scopeVersion);
  }
  #scoped(kind,records,scopeId,scopeVersion) {
    if(!scalar(scopeId)||!scopeId||!scalar(scopeVersion)||!scopeVersion)fail();
    const o=parseStrictJson(this.#wire);
    Object.assign(o,{payloadKind:kind,scope:{kind:"scoped",scopeId,scopeVersion,coverage:"complete"},
      entities:records.map(r=>({...r,attrs:encode(r.attrs)}))});
    return fromPinned(o,this.#schema);
  }
  validateSchema() {
    checkArity(arguments.length,0);
    if(!this.#schema)fail("UNSUPPORTED_FEATURE");
    let report;
    if(this.context.payloadKind==="fullGraph") {
      const issues=validateCandidateRecords(this.entities,this.#schema);
      report={status:issues.length?"invalid":"valid",issues,cardinalityBounds:[]};
    } else report=validateObservedRecords(this.entities,this.#schema);
    return {...report,schema:this.#schema.ref,context:this.context};
  }
}
