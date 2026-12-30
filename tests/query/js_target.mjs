// Actual JavaScript query target; no expected results are received.
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {AGraph, EntityRef, GraphError, dateTime} from "../../javascript/agraph.mjs";
import {encode, decode, encodeValue} from "../../javascript/interchange.mjs";
import {encodeTyped} from "../../javascript/typed_interchange.mjs";
import {TransactionalGraph,captureTransactionLedger} from "../../javascript/transaction.mjs";
import {SchemaRegistry} from "../../javascript/schema.mjs";
import {captureQuery,decodeQuery} from "../../javascript/query.mjs";
const schema=readFileSync(new URL("../schema/GETRANKPOINT_DEMO2_SCHEMA.json",import.meta.url),"utf8"),
  DEMO=JSON.parse(readFileSync(new URL("../schema/GETRANKPOINT_DEMO2_GRAPH.json",import.meta.url),"utf8"));
const REG=new SchemaRegistry(), COMPILED=REG.publish(schema);
const camel=s=>s.replace(/_([a-z])/g,(_,c)=>c.toUpperCase());
const encoded=x=>JSON.parse(encodeValue(x));
const reject=(code,fn)=>assert.throws(fn,e=>e instanceof GraphError&&e.code===code);
function snapResult(s) {
  const wire=JSON.parse(s.toJSONText());
  return {wire,entityIds:s.entities.map(r=>r.id),kind:s.context.payloadKind,context:s.context,readonly:typeof s.addVertex==="undefined"};
}
function runCase(c,graphs) {
  try {
    const source=c.raw??JSON.stringify(graphs[c.source]);
    const s=decodeQuery(source,{registry:c.registry===false?null:REG,trustedEmbedded:c.trustedEmbedded??false});
    const original=s.toJSONText(), op=c.op;
    if(op==="decode")return snapResult(s);
    const args=[...c.args];
    if(Object.keys(c.kw).length)args.push(c.kw);
    const result=s[camel(op)](...args);
    assert.equal(s.toJSONText(),original);
    if(["extract_subgraph","project_view"].includes(op)) {
      const out=snapResult(result);
      if(op==="project_view")out.viewRecords=out.wire.entities;
      return out;
    }
    const out={result:encoded(result)};
    if(op==="select")Object.assign(out,{matchIds:result.value.matches.map(r=>r.id),unknownIds:result.value.unknownIds});
    if(op==="validate_schema")Object.assign(out,{bounds:result.cardinalityBounds,issueRules:[...new Set(result.issues.map(i=>i.rule))].sort()});
    return out;
  } catch(e) {if(!(e instanceof GraphError))throw e;return {error:e.code};}
}
function native() {
  const g=TransactionalGraph.create({graphId:DEMO.graphId});g.activateSchema(REG,COMPILED.ref);
  const tx=g.beginTransaction();
  for(const r of DEMO.entities) {
    if(r.kind==="vertex")tx.addVertex(r.attrs,{id:r.id});
    else tx.addEdge(r.src,r.dst,r.attrs,{id:r.id});
  }
  tx.commit();
  const pre=encodeTyped(g,{checkpoint:true}),ledger=captureTransactionLedger(g);
  const s=captureQuery(g);assert.equal(s.context.revision,"2");
  assert.equal(s.lookup(new EntityRef(DEMO.graphId,"P001")).value.entity.attrs.names.ko,"김민수");
  const p=s.extractSubgraph(["E010","E011","E012"],{scopeId:"singles",scopeVersion:"1"});
  const d=s.extractSubgraph(["E018","E019","E020","E021","E022","E023"],{scopeId:"doubles",scopeVersion:"1"});
  const v=s.projectView([{key:"P001",attrs:["names"]},{key:"E010",attrs:["scores"],endpoints:["src"]}],{scopeId:"public",scopeVersion:"1"});
  assert.equal(encodeTyped(g,{checkpoint:true}),pre);assert.deepEqual(captureTransactionLedger(g),ledger);
  p.entities[0].attrs.scores=[99];p.context.scope.scopeId="tampered";
  assert.equal(p.context.scope.scopeId,"singles");assert.deepEqual(p.lookup("E010").value.entity.attrs.scores,[6,4,6]);
  reject("INVALID_ARGUMENT",()=>encode(p));reject("INVALID_ARGUMENT",()=>encodeTyped(p));
  reject("UNSUPPORTED_FEATURE",()=>decode(p.toJSONText()));
  const t=g.beginTransaction();t.setAttribute("P001","active",false);
  reject("INVALID_ARGUMENT",()=>captureQuery(t));
  assert.equal(captureQuery(g).attribute("P001","active").value.value,true);
  t.commit();assert.equal(captureQuery(g).context.revision,"3");assert.equal(s.context.revision,"2");
  assert.equal(s.attribute("P001","active").value.value,true);assert.equal(captureQuery(g).attribute("P001","active").value.value,false);
  assert.deepEqual(captureTransactionLedger(g),ledger);
  const u=AGraph.create({graphId:"query-native-untyped"});u.addVertex({t:dateTime("2026-12-29T00:00:00Z"),list:[1]},{id:"A"});
  const full=captureQuery(u);full.lookup("A").value.entity.attrs.list.push(2);full.entities[0].attrs.t.setUTCFullYear(1999);
  assert.deepEqual(full.lookup("A").value.entity.attrs.list,[1]);
  assert.equal(full.lookup("A").value.entity.attrs.t.toISOString(),"2026-12-29T00:00:00.000Z");
  const ut=TransactionalGraph.create({graphId:"query-native-untyped-tx"});ut.addVertex({}, {id:"a"});
  assert.equal(captureQuery(ut).lookup("a").value.status,"present");
  const poison=Object.defineProperty({},"attrs",{enumerable:true,get(){throw Error("getter executed");}});
  reject("INVALID_ARGUMENT",()=>s.projectView([poison],{scopeId:"V",scopeVersion:"1"}));
  reject("INVALID_ARGUMENT",()=>s.select(new Proxy({}, {ownKeys(){throw Error("proxy executed");}})));
  return {singles:snapResult(p),doubles:snapResult(d),view:snapResult(v),full:snapResult(s),untyped:snapResult(full)};
}
const payload=JSON.parse(readFileSync(0,"utf8"));
const out=payload.roundTrips?{roundTrips:payload.roundTrips.map(o=>snapResult(decodeQuery(JSON.stringify(o),{registry:REG})))}:
  {cases:payload.cases.map(c=>runCase(c,payload.graphs)),native:native()};
console.log(JSON.stringify(out));
