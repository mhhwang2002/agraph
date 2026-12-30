// P4 reference schema compiler and full-graph validator (read-only).
import {GraphError, copyPortableValue, isFloat64, isLocalGraph} from "./agraph.mjs";
import {parseStrictJson, decodeValue, encodeValue, isGraphSnapshot} from "./interchange.mjs";

export class SchemaError extends GraphError {
  constructor(code, path=[], rule="grammar", stage="compile") {
    super(code);
    this.path=[...path]; this.rule=rule; this.stage=stage;
  }
}

const require = (condition,path,rule="grammar",code="INVALID_ARGUMENT") => {
  if(!condition) throw new SchemaError(code,path,rule);
};
const own = (o,k) => Object.hasOwn(o,k);
const obj = v => v !== null && typeof v === "object" && !Array.isArray(v);
const map = v => obj(v) && !(v instanceof Date) && !isFloat64(v);
const object = pairs => Object.fromEntries(pairs);
const scalar = s => typeof s === "string" && s.isWellFormed();
const compare = (a,b) => {
  const x=[...a],y=[...b];
  for(let i=0;i<Math.min(x.length,y.length);i++) {
    const d=x[i].codePointAt(0)-y[i].codePointAt(0); if(d) return d;
  }
  return x.length-y.length;
};
const sorted = values => [...values].sort(compare);
function shape(v,required,optional,path) {
  require(obj(v),path);
  for(const k of sorted(required)) require(own(v,k),[...path,k],"requiredField");
  for(const k of sorted(Object.keys(v))) require(required.includes(k)||optional.includes(k),[...path,k],"unknownField");
}
function array(v,path,nonempty=false) {
  require(Array.isArray(v)&&(!nonempty||v.length>0),path);
}
function symbol(v,path) {
  require(typeof v==="string" && /^[A-Za-z_][A-Za-z0-9_]*$/.exec(v)?.[0]===v,path,"symbol");
}
function nonempty(v,path) { require(scalar(v)&&v.length>0,path,"identifier"); }
function bool(v,path) { require(typeof v==="boolean",path,"boolean"); }
function count(v,path) { require(Number.isSafeInteger(v)&&v>=0,path,"count"); }

// Stable structural representation (not a wire hash or a new logical format).
// Explicit serialization avoids JavaScript's integer-key enumeration order.
function canonical(v) {
  if(Array.isArray(v)) return "["+v.map(canonical).join(",")+"]";
  if(obj(v)) return "{"+sorted(Object.keys(v)).map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
  return JSON.stringify(v);
}
const decode = v => decodeValue(canonical(v));
function encoded(v,path) {
  try { return parseStrictJson(encodeValue(decode(v))); }
  catch (err) {
    if(err instanceof GraphError) throw new SchemaError("INVALID_ARGUMENT",path,"encodedValue");
    throw err;
  }
}
const numeric = v => typeof v==="number" || isFloat64(v);
const number = v => isFloat64(v)?v.value:v;
const integer = v => numeric(v)&&Number.isSafeInteger(number(v));
const ordered = v => v instanceof Date?v.getTime():number(v);
function equal(a,b) {
  if(numeric(a)&&numeric(b)) return number(a)===number(b);
  if(a===b) return true;
  if(a instanceof Date||b instanceof Date)
    return a instanceof Date&&b instanceof Date&&a.getTime()===b.getTime();
  if(isFloat64(a)||isFloat64(b)) return false;
  if(Array.isArray(a)||Array.isArray(b))
    return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>equal(v,b[i]));
  if(!obj(a)||!obj(b)) return false;
  const ak=Object.keys(a),bk=Object.keys(b);
  return ak.length===bk.length&&ak.every(k=>own(b,k)&&equal(a[k],b[k]));
}

function valueIssue(spec,value,path) {
  const t=spec.type;
  if(value===null) {
    if(t!=="null"&&!spec.nullable) return [path,"nullable"];
  } else {
    const valid={any:true,null:false,boolean:typeof value==="boolean",string:typeof value==="string",
      integer:integer(value),number:numeric(value),datetime:value instanceof Date,
      list:Array.isArray(value),map:map(value)}[t];
    if(!valid) return [path,"type"];
    if(["integer","number","datetime"].includes(t)) {
      for(const op of ["min","max"]) {
        if(!own(spec,op)) continue;
        const bound=ordered(decode(spec[op])), v=ordered(value);
        if((op==="min"&&v<bound)||(op==="max"&&v>bound)) return [path,op];
      }
    }
    const sizeOptions={string:["minLength","maxLength"],list:["minItems","maxItems"],
      map:["minEntries","maxEntries"]};
    if(own(sizeOptions,t)) {
      const [lo,hi]=sizeOptions[t], n=t==="map"?Object.keys(value).length:t==="list"?value.length:[...value].length;
      if(own(spec,lo)&&n<spec[lo]) return [path,lo];
      if(own(spec,hi)&&n>spec[hi]) return [path,hi];
    }
    if(t==="list") {
      for(let i=0;i<value.length;i++) {
        const violation=valueIssue(spec.items,value[i],[...path,i]);
        if(violation) return violation;
      }
    } else if(t==="map") {
      if(own(spec,"values")) {
        for(const k of sorted(Object.keys(value))) {
          const violation=valueIssue(spec.values,value[k],[...path,k]);
          if(violation) return violation;
        }
      } else if(own(spec,"properties")) {
        const violation=propertyIssue(spec.properties,spec.additionalKeys,value,path);
        if(violation) return violation;
      }
    }
  }
  if(own(spec,"enum")&&!spec.enum.some(v=>equal(value,decode(v)))) return [path,"enum"];
  return null;
}

function propertyIssue(properties,additional,value,path,incomplete=false) {
  for(const k of sorted(Object.keys(properties))) {
    const decl=properties[k];
    if(!own(value,k)) {
      if(decl.required&&!incomplete) return [[...path,k],"required"];
    } else {
      const violation=valueIssue(decl.value,value[k],[...path,k]);
      if(violation) return violation;
    }
  }
  if(!additional) for(const k of sorted(Object.keys(value))) {
    if(!own(properties,k)) return [[...path,k],"additionalAttributes"];
  }
  return null;
}

const OPTIONS={any:[],null:[],boolean:[],string:["minLength","maxLength"],
  integer:["min","max"],number:["min","max"],datetime:["min","max"],
  list:["items","minItems","maxItems"],map:["values","properties","additionalKeys","minEntries","maxEntries"]};

function compileProperty(decl,path,nested=false) {
  shape(decl,["value","required"],nested?[]:["default"],path);
  bool(decl.required,[...path,"required"]);
  const out={required:decl.required,value:compileValue(decl.value,[...path,"value"])};
  if(own(decl,"default")) {
    out.default=encoded(decl.default,[...path,"default"]);
    require(!valueIssue(out.value,decode(out.default),[]),[...path,"default"],"default");
  }
  return out;
}
function compileProperties(value,path,nested=false) {
  require(obj(value),path);
  if(!nested) require(!own(value,"type"),[...path,"type"],"reservedType");
  return object(Object.entries(value).map(([k,d])=>[k,compileProperty(d,[...path,k],nested)]));
}
function compileValue(spec,path) {
  require(obj(spec)&&typeof spec.type==="string"&&own(OPTIONS,spec.type),[...path,"type"],"valueType");
  const t=spec.type;
  shape(spec,["type"],[...OPTIONS[t],"enum",...(t==="null"?[]:["nullable"])],path);
  const out={type:t};
  if(t!=="null") {
    out.nullable=own(spec,"nullable")?spec.nullable:false;
    bool(out.nullable,[...path,"nullable"]);
  }
  for(const [lo,hi] of [["minLength","maxLength"],["minItems","maxItems"],["minEntries","maxEntries"]]) {
    for(const name of [lo,hi]) if(own(spec,name)) {
      count(spec[name],[...path,name]); out[name]=spec[name];
    }
    if(own(out,lo)&&own(out,hi)) require(out[lo]<=out[hi],[...path,hi],"bounds");
  }
  if(["integer","number","datetime"].includes(t)) {
    for(const name of ["min","max"]) if(own(spec,name)) {
      out[name]=encoded(spec[name],[...path,name]);
      const v=decode(out[name]);
      require(t==="integer"?integer(v):t==="number"?numeric(v):v instanceof Date,[...path,name],"boundType");
    }
    if(own(out,"min")&&own(out,"max")) require(ordered(decode(out.min))<=ordered(decode(out.max)),[...path,"max"],"bounds");
  }
  if(t==="list") {
    require(own(spec,"items"),[...path,"items"],"requiredField");
    out.items=compileValue(spec.items,[...path,"items"]);
  } else if(t==="map") {
    require(!(own(spec,"values")&&own(spec,"properties")),path,"mapMode");
    require(own(spec,"properties")===own(spec,"additionalKeys"),path,"mapMode");
    if(own(spec,"values")) out.values=compileValue(spec.values,[...path,"values"]);
    else if(own(spec,"properties")) {
      bool(spec.additionalKeys,[...path,"additionalKeys"]);
      out.properties=compileProperties(spec.properties,[...path,"properties"],true);
      out.additionalKeys=spec.additionalKeys;
    }
  }
  if(own(spec,"enum")) {
    array(spec.enum,[...path,"enum"],true);
    const values=new Map();
    for(let i=0;i<spec.enum.length;i++) {
      const p=[...path,"enum",i], v=encoded(spec.enum[i],p);
      require(!valueIssue(out,decode(v),[]),p,"enumMember");
      const k=canonical(v);
      require(!values.has(k),p,"duplicateEnum");
      values.set(k,v);
    }
    out.enum=sorted(values.keys()).map(k=>values.get(k));
  }
  return out;
}

function selector(v,types,policy,path,concrete=false) {
  shape(v,concrete?["kind","type"]:["kind"],concrete?[]:["type"],path);
  require(["vertex","edge"].includes(v.kind),[...path,"kind"],"kind");
  if(own(v,"type")) {
    if(v.type===null) require(!concrete&&policy==="optional",[...path,"type"],"typeReference");
    else {
      symbol(v.type,[...path,"type"]);
      require(own(types,v.type)&&types[v.type].kind===v.kind,[...path,"type"],"typeReference");
    }
  }
  return v;
}
function setList(values,path,rule) {
  const result=new Map();
  for(let i=0;i<values.length;i++) {
    const k=canonical(values[i]);
    require(!result.has(k),[...path,i],rule); result.set(k,values[i]);
  }
  return sorted(result.keys()).map(k=>result.get(k));
}
function compile(document) {
  let raw;
  try { raw=parseStrictJson(document); }
  catch(err) {
    if(err instanceof GraphError) throw new SchemaError("INVALID_ARGUMENT",[],"strictJson");
    throw err;
  }
  shape(raw,["schemaFormat","schemaFormatVersion","definition"],[],[]);
  require(raw.schemaFormat==="agraph-schema",["schemaFormat"],"format");
  require(raw.schemaFormatVersion==="1.0",["schemaFormatVersion"],"version","UNSUPPORTED_FEATURE");
  const d=raw.definition,p=["definition"];
  shape(d,["id","version","valueProfile","typePolicy","typeChanges","types"],
    ["cardinality","pairMultiplicity","typeTransitions"],p);
  for(const k of ["id","version"]) nonempty(d[k],[...p,k]);
  require(d.valueProfile==="portable-v1",[...p,"valueProfile"],"profile","UNSUPPORTED_FEATURE");
  require(["optional","required"].includes(d.typePolicy),[...p,"typePolicy"],"typePolicy");
  require(["allow","forbid"].includes(d.typeChanges),[...p,"typeChanges"],"typeChanges");
  require(obj(d.types),[...p,"types"]);
  const types=Object.create(null);
  for(const [name,decl] of Object.entries(d.types)) {
    const q=[...p,"types",name];
    symbol(name,q); shape(decl,["kind","attributes","additionalAttributes"],["endpoints"],q);
    require(["vertex","edge"].includes(decl.kind),[...q,"kind"],"kind");
    bool(decl.additionalAttributes,[...q,"additionalAttributes"]);
    types[name]={kind:decl.kind,additionalAttributes:decl.additionalAttributes,
      attributes:compileProperties(decl.attributes,[...q,"attributes"])};
    require(decl.kind==="edge"||!own(decl,"endpoints"),[...q,"endpoints"],"edgeOnly");
  }
  for(const [name,decl] of Object.entries(d.types)) {
    if(!own(decl,"endpoints")) continue;
    const q=[...p,"types",name,"endpoints"];
    array(decl.endpoints,q,true);
    const pairs=decl.endpoints.map((pair,i)=>{
      const r=[...q,i]; shape(pair,["src","dst"],[],r);
      return object(["src","dst"].map(k=>[k,selector(pair[k],types,d.typePolicy,[...r,k])]));
    });
    types[name].endpoints=setList(pairs,q,"duplicateEndpointPair");
  }
  const out={id:d.id,version:d.version,valueProfile:d.valueProfile,typePolicy:d.typePolicy,
    typeChanges:d.typeChanges,types};
  const ids=new Set();
  for(const rules of ["cardinality","pairMultiplicity"]) {
    const card=rules==="cardinality", q=[...p,rules], values=own(d,rules)?d[rules]:[];
    array(values,q);
    const compiled=values.map((rule,i)=>{
      const r=[...q,i];
      shape(rule,card?["id","on","edgeType","direction","min","max"]:["id","edgeType","max"],card?["count"]:[],r);
      symbol(rule.id,[...r,"id"]); require(!ids.has(rule.id),[...r,"id"],"duplicateRule"); ids.add(rule.id);
      symbol(rule.edgeType,[...r,"edgeType"]);
      require(own(types,rule.edgeType)&&types[rule.edgeType].kind==="edge",[...r,"edgeType"],"typeReference");
      const v={...rule};
      if(card) {
        v.on=selector(rule.on,types,d.typePolicy,[...r,"on"],true);
        require(["incoming","outgoing"].includes(rule.direction),[...r,"direction"],"direction");
        v.count=own(rule,"count")?rule.count:"edges";
        require(["edges","distinctEntities"].includes(v.count),[...r,"count"],"countMode");
        count(rule.min,[...r,"min"]);
      }
      if(!card||rule.max!==null) {
        count(rule.max,[...r,"max"]);
        if(card) require(rule.min<=rule.max,[...r,"max"],"bounds");
      }
      return v;
    });
    out[rules]=compiled.sort((a,b)=>compare(a.id,b.id));
  }
  if(own(d,"typeTransitions")) {
    const q=[...p,"typeTransitions"];
    require(d.typeChanges==="allow",q,"typeChanges"); array(d.typeTransitions,q);
    d.typeTransitions.forEach((transition,i)=>{
      const r=[...q,i];
      shape(transition,["from","to"],[],r);
      const source=transition.from,target=transition.to;
      symbol(target,[...r,"to"]); require(own(types,target),[...r,"to"],"typeReference");
      if(source===null) require(d.typePolicy==="optional",[...r,"from"],"typeReference");
      else {
        symbol(source,[...r,"from"]);
        require(own(types,source)&&types[source].kind===types[target].kind,[...r,"from"],"typeReference");
      }
    });
    out.typeTransitions=setList(d.typeTransitions,q,"duplicateTransition");
  }
  return {schemaFormat:"agraph-schema",schemaFormatVersion:"1.0",definition:out};
}

const compiledSchemas=new WeakSet();
export class CompiledSchema {
  #wire;
  constructor(document) {
    this.#wire=canonical(compile(document));
    try { parseStrictJson(this.#wire); }
    catch(err) {
      if(err instanceof GraphError) throw new SchemaError("INVALID_ARGUMENT",[],"normalizedLimit");
      throw err;
    }
    compiledSchemas.add(this); Object.freeze(this);
  }
  toJSONText() { return this.#wire; }
  get definition() { return JSON.parse(this.#wire).definition; }
  get ref() { const {id,version}=this.definition; return {id,version}; }
  materializeDefaults(kind,attrs) {
    if(!["vertex","edge"].includes(kind)) throw new GraphError("INVALID_ARGUMENT");
    const result=copyPortableValue(attrs);
    if(!map(result)) throw new GraphError("INVALID_ATTRIBUTE_VALUE");
    const types=this.definition.types;
    const decl=own(result,"type")&&typeof result.type==="string"&&own(types,result.type)?types[result.type]:null;
    if(decl&&decl.kind===kind) for(const [k,prop] of Object.entries(decl.attributes)) {
      if(!own(result,k)&&own(prop,"default")) {
        Object.defineProperty(result,k,{value:decode(prop.default),enumerable:true,writable:true,configurable:true});
      }
    }
    return result;
  }
}
export const compileSchema = document => new CompiledSchema(document);

const schemaRegistries = new WeakSet();
export const isSchemaRegistry = value => schemaRegistries.has(value);
export class SchemaRegistry {
  #schemas=new Map();
  constructor() { schemaRegistries.add(this); }
  publish(document) {
    const schema=compileSchema(document), key=canonical([schema.ref.id,schema.ref.version]);
    const current=this.#schemas.get(key);
    if(current) {
      if(current.toJSONText()!==schema.toJSONText()) throw new SchemaError("INVALID_ARGUMENT",["definition"],"publishedConflict","publish");
      return current;
    }
    this.#schemas.set(key,schema); return schema;
  }
  resolve(ref) {
    let value;
    try { value=copyPortableValue(ref); }
    catch { throw new SchemaError("INVALID_ARGUMENT",[],"schemaRef","resolve"); }
    if(!map(value)||Object.keys(value).length!==2||!own(value,"id")||!own(value,"version")||
       ![value.id,value.version].every(v=>scalar(v)&&v.length>0))
      throw new SchemaError("INVALID_ARGUMENT",[],"schemaRef","resolve");
    const result=this.#schemas.get(canonical([value.id,value.version]));
    if(!result) throw new SchemaError("UNSUPPORTED_FEATURE",[],"unresolvedSchema","resolve");
    return result;
  }
}

function matches(selector,record) {
  return record.kind===selector.kind&&(!own(selector,"type")||
    (selector.type===null?!own(record.attrs,"type"):own(record.attrs,"type")&&record.attrs.type===selector.type));
}
function possible(selector,record) {
  if(!record) return true;
  if(record.kind!==selector.kind) return false;
  if(!own(record.attrs,"type")&&record.attrsCompleteness==="partial") return true;
  return matches(selector,record);
}
function validateRecords(records,definition,bounds=null) {
  const scoped=bounds!==null;
  const byId=new Map(records.map(r=>[r.id,r])), types=definition.types, issues=[];
  const issue=(code,r,rule,path)=>issues.push({code,entityId:r.id,rule,path,stage:"validate"});
  for(const r of records) {
    const attrs=r.attrs, incomplete=scoped&&r.attrsCompleteness==="partial";
    if(!own(attrs,"type")) {
      if(definition.typePolicy==="required"&&!incomplete) issue("SCHEMA_VIOLATION",r,"requiredType",["type"]);
      continue;
    }
    const typ=typeof attrs.type==="string"&&own(types,attrs.type)?types[attrs.type]:null;
    if(!typ||typ.kind!==r.kind) {
      issue("SCHEMA_VIOLATION",r,"entityType",["type"]); continue;
    }
    const violation=propertyIssue(typ.attributes,typ.additionalAttributes,object(Object.entries(attrs).filter(([k])=>k!=="type")),[],incomplete);
    if(violation) issue("SCHEMA_VIOLATION",r,violation[1],violation[0]);
    if(own(typ,"endpoints")&&!typ.endpoints.some(pair=>possible(pair.src,byId.get(r.src))&&possible(pair.dst,byId.get(r.dst))))
      issue("SCHEMA_VIOLATION",r,"endpoints",[]);
  }
  const edges=records.filter(r=>r.kind==="edge"&&own(r.attrs,"type")&&typeof r.attrs.type==="string");
  for(const rule of definition.cardinality) {
    const [side,other]=rule.direction==="outgoing"?["src","dst"]:["dst","src"], counts=new Map();
    for(const e of edges) if(e.attrs.type===rule.edgeType&&own(e,side)&&(rule.count==="edges"||own(e,other))) {
      if(!counts.has(e[side])) counts.set(e[side],[]);
      counts.get(e[side]).push(e[other]);
    }
    for(const r of records) if(matches(rule.on,r)) {
      if(scoped&&r.attrsCompleteness==="partial"&&!own(r.attrs,"type")&&own(rule.on,"type")) continue;
      const items=counts.get(r.id)??[], n=rule.count==="distinctEntities"?new Set(items).size:items.length;
      const over=rule.max!==null&&n>rule.max;
      if((!scoped&&n<rule.min)||over) issue("CARDINALITY_VIOLATION",r,rule.id,[]);
      if(scoped) bounds.push({entityId:r.id,rule:rule.id,observed:n,
        minStatus:n>=rule.min?"valid":"unknown",maxStatus:over?"invalid":rule.max===null?"valid":"unknown"});
    }
  }
  for(const rule of definition.pairMultiplicity) {
    const pairs=new Map();
    for(const e of edges) if(e.attrs.type===rule.edgeType&&own(e,"src")&&own(e,"dst")) {
      const k=canonical([e.src,e.dst]);
      if(!pairs.has(k)) pairs.set(k,[]);
      pairs.get(k).push(e);
    }
    for(const group of pairs.values()) if(group.length>rule.max)
      for(const e of group) issue("CARDINALITY_VIOLATION",e,rule.id,[]);
  }
  return issues;
}

export function validateGraph(graph,schema) {
  if(!compiledSchemas.has(schema)) throw new GraphError("INVALID_ARGUMENT");
  let records,context;
  if(isLocalGraph(graph)) {
    if(graph.validate().value.status!=="valid") throw new GraphError("INVALID_ARGUMENT");
    const read=graph.selectEntities({}, {order:"id-asc"});
    records=read.value; context=read.context;
  } else if(isGraphSnapshot(graph)) {
    records=graph.entities;
    context={graphId:graph.graphId,revision:graph.revision,scope:{kind:"full"},completeness:"complete"};
  } else throw new GraphError("INVALID_ARGUMENT");
  const issues=validateRecords(records,schema.definition);
  return {status:issues.length?"invalid":"valid",schema:schema.ref,context,issues};
}

// Internal full-candidate validator. The caller must first establish Core validity.
export function validateCandidateRecords(records, schema) {
  if (!compiledSchemas.has(schema)) throw new GraphError("INVALID_ARGUMENT");
  return validateRecords(records, schema.definition);
}

// Scoped records must already be validated as an observation, not a full authority.
export function validateObservedRecords(records,schema) {
  if(!compiledSchemas.has(schema)) throw new GraphError("INVALID_ARGUMENT");
  const cardinalityBounds=[];
  const issues=validateRecords(records,schema.definition,cardinalityBounds);
  return {issues,cardinalityBounds,status:issues.length?"invalid":"unknown"};
}
