// Run actual JavaScript codec operations for the shared test runner.
import fs from "node:fs";
import assert from "node:assert/strict";
import {AGraph, GraphError, EntityRef, dateTime, float64, isFloat64} from "../../javascript/agraph.mjs";
import {decode,encode,decodeValue,encodeValue,MAX_BYTES} from "../../javascript/interchange.mjs";
const rejects=(code,call)=>assert.throws(call,error=>error instanceof GraphError&&error.code===code);

function native() {
  const graph=AGraph.create({graphId:"NativeSports"});
  graph.addVertex(Object.fromEntries([["$agraph","ordinary"],["__proto__",{keep:true}],
    ["date",dateTime("2024-02-29T12:00:00.123-05:00")],["list",[10.0,true,null,1.5,float64(2**53)]],
    ["name","홍길동"]]),{id:"P"});
  graph.addVertex({}, {id:"S"});
  graph.addEdge("P","S",{score:10.0},{id:"e"});
  graph.addEdge("e","S",{},{id:"e2"});
  graph.addVertex({}, {id:"old"});
  graph.addEdge("old","P",{},{id:"old-edge"});
  graph.removeEntity("old");
  rejects("INVALID_ENDPOINT",()=>graph.addEdge("P","absent",{},{id:"never"}));
  rejects("ENTITY_ID_REUSED",()=>graph.addVertex({},{id:"old"}));
  const full=encode(graph), checkpoint=encode(graph,{checkpoint:true});
  const copy=decode(full), same=decode(checkpoint);
  assert.equal(copy.graphId,"NativeSports"); assert.equal(same.graphId,"NativeSports");
  assert.equal(copy.revision,"7"); assert.equal(same.revision,"7");
  assert.equal(copy.addVertex,undefined); assert.equal(same.addVertex,undefined);
  assert.equal(copy.allocationLedger,undefined); assert.equal(same.allocationLedger,undefined);
  rejects("UNSUPPORTED_FEATURE",()=>encode(copy,{checkpoint:true}));
  rejects("DUPLICATE_GRAPH_ID",()=>AGraph.create({graphId:copy.graphId}));
  const imported=copy.getEntity("P").attrs;
  assert.equal(imported.date.toISOString(),graph.getEntity("P").value.attrs.date.toISOString());
  assert.deepEqual(imported.list.slice(0,4),[10,true,null,1.5]);
  assert(isFloat64(imported.list[4])); assert.equal(imported.list[4].value,2**53);
  const malformed=JSON.parse(full); malformed.entities.push(malformed.entities[0]);
  rejects("INVALID_PAYLOAD",()=>decode(JSON.stringify(malformed)));
  copy.getEntity("P").attrs.list.push(123);
  assert.equal(copy.getEntity("P").attrs.list.length,5);
  assert.equal(encode(copy),full);
  assert.equal(encode(same,{checkpoint:true}),checkpoint);
  assert.equal(encode(same),full);
  assert.equal(encode(graph,{checkpoint:true}),checkpoint);
  assert(!JSON.parse(checkpoint).allocationLedger.entries.some(e=>e.id==="never"));
  assert(!Object.hasOwn(JSON.parse(full),"allocationLedger"));
  assert.equal(Object.prototype.keep,undefined);
  assert.equal(copy.getEntity("P").attrs.__proto__.keep,true);
  const cycle=[]; cycle.push(cycle);
  rejects("INVALID_ATTRIBUTE_VALUE",()=>encodeValue(cycle));
  rejects("INVALID_ATTRIBUTE_VALUE",()=>encodeValue(2**53));
  rejects("INVALID_ATTRIBUTE_VALUE",()=>encodeValue(Infinity));
  rejects("LOGICAL_REFERENCE_NOT_ALLOWED",()=>encodeValue(new EntityRef("NativeSports","P")));
  rejects("INVALID_PAYLOAD",()=>decodeValue(new Uint8Array(MAX_BYTES+1)));
  rejects("INVALID_ATTRIBUTE_VALUE",()=>encodeValue({get x(){throw new Error("Callback executed");}}));
  rejects("INVALID_ATTRIBUTE_VALUE",()=>encodeValue(new Proxy({}, {getPrototypeOf(){throw new Error("Proxy trap");}})));
  return {fullGraph:full,checkpoint,localGuards:"PASS"};
}
function evaluate(c) {
  const wire=c.encoding==="hex"?Buffer.from(c.wire,"hex"):c.wire;
  try {
    let encoded;
    if(c.subject==="value") encoded=encodeValue(decodeValue(wire));
    else {
      const snapshot=decode(wire);
      encoded=encode(snapshot,{checkpoint:snapshot.payloadKind==="checkpoint"});
    }
    return {id:c.id,wire:encoded};
  } catch(error) {
    if(!(error instanceof GraphError)) throw error;
    return {id:c.id,error:error.code};
  }
}
const request=JSON.parse(fs.readFileSync(0,"utf8"));
console.log(JSON.stringify({target:"javascript",cases:request.cases.map(evaluate),
  ...(request.native?{native:native()}:{})}));
