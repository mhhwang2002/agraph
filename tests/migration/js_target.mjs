// Actual P4-05 target. Shared expected outcomes are never sent to it.
import {readFileSync} from "node:fs";
import {GraphError} from "../../javascript/agraph.mjs";
import {SchemaRegistry} from "../../javascript/schema.mjs";
import {TransactionalGraph,captureTransactionLedger} from "../../javascript/transaction.mjs";
import {encodeTyped,decodeTyped} from "../../javascript/typed_interchange.mjs";
import assert from "node:assert/strict";
const read=name=>JSON.parse(readFileSync(new URL(name,import.meta.url),"utf8"));
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const REG=new Map(Object.entries(read("./schemas.json")).map(([k,d])=>{const r=new SchemaRegistry(),s=r.publish(JSON.stringify(d));return [k,[r,s.ref]];}));
const camel=s=>s.replace(/_([a-z])/g,(_,c)=>c.toUpperCase());
const opts=v=>Object.fromEntries(Object.entries(v??{}).map(([k,x])=>[camel(k),x]));
function scenario(c) {
  const g=TransactionalGraph.create({graphId:"p405-"+c.id}),handles=new Map();
  return c.steps.map(step=>{
    const op=step.op,args=structuredClone(step.args??[]),kw=opts(step.kw);
    const target=step.tx===undefined?g:handles.get(step.tx),got={};
    try {
      let res;
      if(op==="activate") {const [r,ref]=REG.get(step.reg);res=g.activateSchema(r,ref,kw);}
      else if(op==="migration") {const [r,ref]=REG.get(step.reg),h=g.beginMigration(r,ref,kw);handles.set(step.handle,h);res={state:h.state};}
      else if(op==="begin"){const h=g.beginTransaction(kw);handles.set(step.handle,h);res={state:h.state};}
      else if(op==="add_vertex")res=target.addVertex(args[1],{id:args[0],...kw});
      else if(op==="add_edge")res=target.addEdge(args[1],args[2],args[3],{id:args[0],...kw});
      else if(op==="read")res=target.getEntity(...args);
      else if(op==="encode")res=JSON.parse(encodeTyped(g,kw));
      else if(op==="change_type"&&step.kw)res=target.changeType(args[0],args[1],args[2],kw);
      else res=target[camel(op)](...args);
      got.result=res;
    } catch(e){if(!(e instanceof GraphError))throw e;got.error=e.code;}
    const info=g.info();
    got.authority={revision:info.context.revision,schema:info.value.schema,records:g.selectEntities({},{order:"id-asc"}).value,
      ledger:captureTransactionLedger(g).sort((a,b)=>cmp(a.id,b.id))};
    got.handles=Object.fromEntries([...handles].map(([k,h])=>[k,h.state]));
    return got;
  });
}
function wire(c) {
  try {
    const s=decodeTyped(c.source,{registry:c.registry?REG.get(c.registry)[0]:null,trustedEmbedded:c.trusted_embedded??false});
    return {wire:s.toJSONText(),readonly:typeof s.addVertex==="undefined"};
  } catch(e){if(!(e instanceof GraphError))throw e;return {error:e.code};}
}
function native() {
  const r=new SchemaRegistry(),schema=r.publish(readFileSync(new URL("../schema/GETRANKPOINT_DEMO2_SCHEMA.json",import.meta.url),"utf8"));
  const demo=read("../schema/GETRANKPOINT_DEMO2_GRAPH.json"),g=TransactionalGraph.create({graphId:demo.graphId});
  g.activateSchema(r,schema.ref);const t=g.beginTransaction();
  for(const rec of demo.entities) {
    if(rec.kind==="vertex")t.addVertex(rec.attrs,{id:rec.id});
    else t.addEdge(rec.src,rec.dst,rec.attrs,{id:rec.id});
  }
  t.addVertex({type:"Player",names:{en:"Temporary"}},{id:"retired-demo"});
  t.removeEntity("retired-demo");t.commit();
  const full=encodeTyped(g,{embedSchema:true}),checkpoint=encodeTyped(g,{checkpoint:true,embedSchema:true});
  const snap=decodeTyped(checkpoint,{registry:r});
  assert.equal(typeof snap.addVertex,"undefined");
  snap.entities[0].attrs.tampered=true;assert(!Object.hasOwn(snap.entities[0].attrs,"tampered"));
  assert.deepEqual(JSON.parse(encodeTyped(snap,{embedSchema:true})),JSON.parse(full));
  assert.deepEqual(JSON.parse(encodeTyped(snap,{checkpoint:true,embedSchema:true})),JSON.parse(checkpoint));
  return {full,checkpoint};
}
function route(source) {
  const embedded=Object.hasOwn(JSON.parse(source),"schemaDefinition");
  const s=decodeTyped(source,{registry:embedded?null:REG.get("v1")[0],trustedEmbedded:embedded});
  return encodeTyped(s,{checkpoint:s.payloadKind==="checkpoint",embedSchema:embedded});
}
const input=JSON.parse(readFileSync(0,"utf8"));
console.log(JSON.stringify({traces:(input.scenarios??[]).map(scenario),wires:(input.wires??[]).map(wire),
  native:input.native?native():{},roundTrips:(input.routes??[]).map(route)}));
