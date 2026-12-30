// Strict agraph-json 1.0 codec. Decoding never creates a writable authority.
import {GraphError, isFloat64, float64, dateTime, copyPortableValue,
  captureCheckpointLedger, isLocalGraph} from "./agraph.mjs";

export const MAX_BYTES = 4 * 1024 * 1024, MAX_DEPTH = 64;
const COMMON = ["format","formatVersion","valueProfile","structuralProfile","graphId",
  "revision","payloadKind","domainSchema","scope","entities"];
const CHECKPOINT = ["allocationLedger","revisionIssuer","capabilities"];
const fail = (code = "INVALID_PAYLOAD") => { throw new GraphError(code); };
const scalar = s => typeof s === "string" && s.isWellFormed();
const own = (o, k) => Object.hasOwn(o,k);
const obj = v => v !== null && typeof v === "object" && !Array.isArray(v);
const object = pairs => Object.fromEntries(pairs);
const compare = (a,b) => {
  const x=[...a], y=[...b];
  for (let i=0;i<Math.min(x.length,y.length);i++) {
    const d=x[i].codePointAt(0)-y[i].codePointAt(0); if (d) return d;
  }
  return x.length-y.length;
};
function exact(v, fields) {
  if (!obj(v) || Object.keys(v).length !== fields.length || !fields.every(k=>own(v,k))) fail();
}
function wireId(v) {
  if (typeof v !== "string") fail();
  if (!scalar(v) || !v) fail("INVALID_ID");
  return v;
}
function nonempty(v) { if (!scalar(v) || !v) fail(); }

// JSON.parse alone discards duplicate keys and original number tokens.
// Parse the restricted grammar first, using JSON.parse only for a single string.
function parse(source) {
  if (source instanceof Uint8Array) {
    if (source.byteLength > MAX_BYTES) fail();
    try { source = new TextDecoder("utf-8", {fatal:true, ignoreBOM:true}).decode(source); }
    catch { fail(); }
  }
  if (!scalar(source) || source.startsWith("\ufeff") || source.length > MAX_BYTES ||
      new TextEncoder().encode(source).byteLength > MAX_BYTES) fail();
  let p=0;
  const ws = () => { while (p<source.length && " \n\r\t".includes(source[p])) p++; };
  function string() {
    const start=p++;
    while(p<source.length) {
      const c=source[p++];
      if(c==="\\") { p++; continue; }
      if(c==='"') {
        let s;
        try { s=JSON.parse(source.slice(start,p)); } catch { fail(); }
        if(!scalar(s)) fail();
        return s;
      }
    }
    fail();
  }
  function value(depth) {
    ws();
    const c=source[p];
    if(c==='"') return string();
    if(c==="{" || c==="[") {
      if(depth>=MAX_DEPTH) fail();
      p++; ws();
      if(c==="{") {
        const pairs=[], keys=new Set();
        if(source[p]==="}") {p++; return object(pairs);}
        for (;;) {
          ws(); if(source[p]!=='"') fail();
          const k=string(); if(keys.has(k)) fail(); keys.add(k);
          ws(); if(source[p++]!==":") fail();
          pairs.push([k,value(depth+1)]); ws();
          const end=source[p++]; if(end==="}") return object(pairs);
          if(end!==",") fail();
        }
      }
      const list=[];
      if(source[p]==="]") {p++; return list;}
      for (;;) {
        list.push(value(depth+1)); ws();
        const end=source[p++]; if(end==="]") return list;
        if(end!==",") fail();
      }
    }
    for (const [token,v] of [["null",null],["true",true],["false",false]])
      if (source.startsWith(token,p)) { p+=token.length; return v; }
    // Match at the current position; a trailing ., e, digit after 0, etc. is
    // rejected by the surrounding grammar, never silently rounded.
    const regex=/-?(?:0|[1-9][0-9]*)/y;
    regex.lastIndex=p;
    const m=regex.exec(source);
    if (!m) fail();
    const magnitude=m[0].replace("-","");
    if (magnitude.length>16 || (magnitude.length===16 && magnitude>"9007199254740991")) fail();
    const n=Number(m[0]);
    if (!Number.isSafeInteger(n)) fail();
    p=regex.lastIndex; return n===0?0:n;
  }
  const result=value(0); ws(); if(p!==source.length) fail(); return result;
}

// Schema DSL parsing uses the same lexical gate, without decoding DSL maps as values.
export function parseStrictJson(source) { return parse(source); }

function encodeNative(v) {
  if(v instanceof Date) return {"$agraph":"datetime",value:v.toISOString()};
  if(typeof v === "number" || isFloat64(v)) {
    const n=isFloat64(v)?v.value:v;
    if(Number.isSafeInteger(n)) return n===0?0:n;
    const bytes=new DataView(new ArrayBuffer(8));
    bytes.setFloat64(0,n,false);
    let bits=""; for(let i=0;i<8;i++) bits+=bytes.getUint8(i).toString(16).padStart(2,"0");
    return {"$agraph":"float64",bits};
  }
  if(Array.isArray(v)) return v.map(encodeNative);
  if(obj(v)) {
    const pairs=Object.keys(v).sort(compare).map(k=>[k,encodeNative(v[k])]);
    return own(v,"$agraph")?{"$agraph":"map",entries:pairs}:object(pairs);
  }
  return v;
}
function decodeNative(v) {
  if(Array.isArray(v)) return v.map(decodeNative);
  if(!obj(v)) return v;
  if(!own(v,"$agraph")) return object(Object.entries(v).map(([k,x])=>[k,decodeNative(x)]));
  switch(v.$agraph) {
    case "map": {
      exact(v,["$agraph","entries"]);
      if(!Array.isArray(v.entries)) fail();
      const pairs=[], keys=new Set();
      for(const pair of v.entries) {
        if(!Array.isArray(pair)||pair.length!==2||!scalar(pair[0])||keys.has(pair[0])) fail();
        keys.add(pair[0]); pairs.push([pair[0],decodeNative(pair[1])]);
      }
      return object(pairs);
    }
    case "float64": {
      exact(v,["$agraph","bits"]);
      if(typeof v.bits!=="string"||v.bits.length!==16||!/^[0-9a-f]{16}$/.test(v.bits)) fail();
      const bytes=new DataView(new ArrayBuffer(8));
      for(let i=0;i<8;i++) bytes.setUint8(i,parseInt(v.bits.slice(2*i,2*i+2),16));
      const n=bytes.getFloat64(0,false);
      if(!Number.isFinite(n)) fail("INVALID_ATTRIBUTE_VALUE");
      return Number.isSafeInteger(n)?(n===0?0:n):Number.isInteger(n)?float64(n):n;
    }
    case "datetime": {
      exact(v,["$agraph","value"]);
      if(typeof v.value!=="string"||v.value.length!==24||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(v.value)) fail();
      return dateTime(v.value);
    }
    default: fail();
  }
}
export function encodeValue(value) {
  try { const text=JSON.stringify(encodeNative(copyPortableValue(value))); parse(text); return text; }
  catch(error) { if(error instanceof RangeError) fail(); throw error; }
}
export function decodeValue(source) { return decodeNative(parse(source)); }

function validateRecords(records, profile) {
  const edges=[...records.values()].filter(r=>r.kind==="edge");
  const edgeIds=new Set(edges.map(e=>e.id)), deps=new Map(), reverse=new Map(), signatures=new Set();
  for(const e of edges) {
    if(!records.has(e.src)||!records.has(e.dst)) fail("INVALID_ENDPOINT");
    if(profile==="vertex-only" && (edgeIds.has(e.src)||edgeIds.has(e.dst))) fail("INVALID_ENDPOINT");
    const sig=JSON.stringify([e.src,e.dst,encodeNative(e.attrs)]);
    if(signatures.has(sig)) fail("DUPLICATE_EDGE");
    signatures.add(sig);
    const d=new Set([e.src,e.dst].filter(i=>edgeIds.has(i))); deps.set(e.id,d);
    for(const target of d) {
      if(!reverse.has(target)) reverse.set(target,[]);
      reverse.get(target).push(e.id);
    }
  }
  const ready=[...deps].filter(([,d])=>!d.size).map(([i])=>i);
  let count=0;
  while(ready.length) {
    const i=ready.pop(); count++;
    for(const d of reverse.get(i)??[]) {
      deps.get(d).delete(i);
      if(!deps.get(d).size) ready.push(d);
    }
  }
  if(count!==edges.length) fail("UNSUPPORTED_FEATURE");
}

const decimal = s => typeof s==="string" && /^(0|[1-9][0-9]*)$/.exec(s)?.[0]===s;
function validateCheckpoint(payload, records) {
  const ledger=payload.allocationLedger;
  exact(ledger,["strategy","entries"]);
  nonempty(ledger.strategy);
  if(ledger.strategy!=="explicit-v1") fail("UNSUPPORTED_FEATURE");
  if(!Array.isArray(ledger.entries)) fail();
  const allocated=new Map();
  for(const entry of ledger.entries) {
    exact(entry,["id","kind"]);
    const id=wireId(entry.id);
    if(allocated.has(id)||!["vertex","edge"].includes(entry.kind)) fail();
    allocated.set(id,entry.kind);
  }
  for(const [id,r] of records) if(allocated.get(id)!==r.kind) fail();
  const issuer=payload.revisionIssuer;
  exact(issuer,["strategy","next"]);
  nonempty(issuer.strategy);
  if(issuer.strategy!=="local-counter-v1") fail("UNSUPPORTED_FEATURE");
  const rev=payload.revision,nxt=issuer.next;
  if(!decimal(rev)||!decimal(nxt)||nxt.length<rev.length||
      (nxt.length===rev.length && nxt<=rev)) fail();
  const caps=payload.capabilities;
  if(!Array.isArray(caps)||caps.some(c=>!scalar(c)||!c)||new Set(caps).size!==caps.length) fail();
  if(caps.length) fail("UNSUPPORTED_FEATURE");
  return [...allocated.keys()].sort(compare).map(id=>({id,kind:allocated.get(id)}));
}
function normalize(payload) {
  if(!obj(payload)||!COMMON.filter(k=>k!=="entities").every(k=>own(payload,k))) fail();
  if(payload.format!=="agraph-json") fail();
  for(const k of ["formatVersion","valueProfile","structuralProfile","payloadKind"]) nonempty(payload[k]);
  if(payload.formatVersion!=="1.0"||payload.valueProfile!=="portable-v1"||
      !["initial-general","vertex-only"].includes(payload.structuralProfile)) fail("UNSUPPORTED_FEATURE");
  const kind=payload.payloadKind;
  if(["partialGraph","partialView","delta"].includes(kind)) fail("UNSUPPORTED_FEATURE");
  if(!["fullGraph","checkpoint"].includes(kind)) fail();
  if(payload.domainSchema!==null) {
    exact(payload.domainSchema,["id","version"]);
    nonempty(payload.domainSchema.id); nonempty(payload.domainSchema.version);
    fail("UNSUPPORTED_FEATURE");
  }
  exact(payload,[...COMMON,...(kind==="checkpoint"?CHECKPOINT:[])]);
  wireId(payload.graphId); nonempty(payload.revision);
  exact(payload.scope,["kind"]);
  if(payload.scope.kind!=="full"||!Array.isArray(payload.entities)) fail();
  const records=new Map();
  for(const r of payload.entities) {
    if(!obj(r)||!["vertex","edge"].includes(r.kind)) fail();
    exact(r,["id","kind","attrs",...(r.kind==="edge"?["src","dst"]:[])]);
    const id=wireId(r.id); if(records.has(id)) fail();
    const attrs=decodeNative(r.attrs);
    // Only decoded Map values count as attrs; tagged Date/Float64 are not maps.
    if(!obj(attrs)||attrs instanceof Date||isFloat64(attrs)) fail();
    const record={id,kind:r.kind,attrs};
    if(r.kind==="edge") Object.assign(record,{src:wireId(r.src),dst:wireId(r.dst)});
    records.set(id,record);
  }
  validateRecords(records,payload.structuralProfile);
  if(kind==="checkpoint") payload.allocationLedger={strategy:"explicit-v1",entries:validateCheckpoint(payload,records)};
  payload.entities=[...records.keys()].sort(compare).map(id=>{
    const r=records.get(id); return {...r,attrs:encodeNative(r.attrs)};
  });
  return payload;
}

const snapshots=new WeakSet();
export class GraphSnapshot {
  #wire;
  constructor(source) {
    this.#wire=JSON.stringify(normalize(parse(source)));
    parse(this.#wire);
    snapshots.add(this); Object.freeze(this);
  }
  toJSONText() { return this.#wire; }
  get graphId() { return parse(this.#wire).graphId; }
  get revision() { return parse(this.#wire).revision; }
  get payloadKind() { return parse(this.#wire).payloadKind; }
  get entities() { return parse(this.#wire).entities.map(r=>({...r,attrs:decodeNative(r.attrs)})); }
  getEntity(id) {
    if(!scalar(id)||!id) fail("INVALID_ID");
    return this.entities.find(r=>r.id===id)??null;
  }
}
export const isGraphSnapshot = graph => snapshots.has(graph);
export function decode(source) { return new GraphSnapshot(source); }
export function encode(graph, {checkpoint=false}={}) {
  if(typeof checkpoint!=="boolean") fail("INVALID_ARGUMENT");
  let payload;
  if(snapshots.has(graph)) {
    payload=normalize(parse(graph.toJSONText()));
    if(checkpoint&&payload.payloadKind!=="checkpoint") fail("UNSUPPORTED_FEATURE");
    if(!checkpoint) {
      payload.payloadKind="fullGraph";
      for(const k of CHECKPOINT) delete payload[k];
    }
  } else if(isLocalGraph(graph)) {
    if(graph.validate().value.status!=="valid") fail();
    const info=graph.info();
    payload={format:"agraph-json",formatVersion:"1.0",valueProfile:"portable-v1",
      structuralProfile:info.value.profile,graphId:info.context.graphId,revision:info.context.revision,
      payloadKind:checkpoint?"checkpoint":"fullGraph",domainSchema:null,scope:{kind:"full"},
      entities:graph.selectEntities({}, {order:"id-asc"}).value.map(r=>({...r,attrs:encodeNative(r.attrs)}))};
    if(checkpoint) {
      payload.allocationLedger={strategy:"explicit-v1",entries:captureCheckpointLedger(graph)};
      payload.revisionIssuer={strategy:"local-counter-v1",next:String(BigInt(payload.revision)+1n)};
      payload.capabilities=[];
    }
  } else fail("INVALID_ARGUMENT");
  return decode(JSON.stringify(payload)).toJSONText();
}
