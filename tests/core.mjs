import assert from "node:assert/strict";
import test from "node:test";
import {AGraph, GraphError, EntityRef, dateTime, float64, observeAllocation} from "../javascript/agraph.mjs";

const state = g => [g.info().context, g.selectEntities({}, {order:"id-asc"}).value, observeAllocation(g)];
function rejects(g, code, call) {
  const before=state(g);
  assert.throws(call,e=>e instanceof GraphError && e.code===code);
  assert.deepEqual(state(g),before);
}
test("revision priority, monotone tokens, no allocator on stale",()=>{
  let calls=0;
  const g=AGraph.create({entityIdGenerator:()=>{calls++;return "generated";}});
  assert.equal(g.info().context.revision,"0");
  const a=g.addVertex({}, {id:"a",expectedRevision:"0"});
  assert.deepEqual([a.baseRevision,a.revision],["0","1"]);
  rejects(g,"INVALID_ID",()=>g.addVertex({}, {id:"",expectedRevision:"0"}));
  rejects(g,"REVISION_CONFLICT",()=>g.addVertex({}, {expectedRevision:"0"}));
  rejects(g,"REVISION_CONFLICT",()=>g.addEdge("a","unknown",{}, {id:"a",expectedRevision:"0"}));
  rejects(g,"INVALID_ARGUMENT",()=>g.addVertex({}, {expectedRevision:1}));
  assert.equal(calls,0);
  assert.equal(g.addVertex({}, {expectedRevision:"1"}).value.id,"generated");
  assert.equal(calls,1);
});
test("qualified references across every operation",()=>{
  const g=AGraph.create(),h=AGraph.create();
  const local=new EntityRef(g.info().context.graphId,"a"), foreign=new EntityRef(h.info().context.graphId,"a");
  g.addVertex({}, {id:"a"}); h.addVertex({}, {id:"a"});
  g.addEdge(local,local,{}, {id:"e"});
  assert.equal(g.hasEntity(local).value,true);
  assert.equal(g.neighbors(local,"both").value[0].id,"a");
  for(const call of [()=>g.getEntity(foreign),()=>g.hasEntity(foreign),()=>g.setAttribute(foreign,"n",2),
    ()=>g.removeEntity(foreign),()=>g.outEdges(foreign),()=>g.inEdges(foreign),()=>g.neighbors(foreign,"both"),
    ()=>g.inspectEndpoints(foreign)]) rejects(g,"CROSS_GRAPH_REFERENCE",call);
  assert.deepEqual(g.removeEntity(local).value.deletedIds,["a","e"]);
});
test("Boolean, number, Float64 wrapper and safe integer admission",()=>{
  const g=AGraph.create();
  g.addVertex({}, {id:"a"});
  g.addEdge("a","a",{v:0},{id:"zero"});
  rejects(g,"DUPLICATE_EDGE",()=>g.addEdge("a","a",{v:-0}));
  g.addEdge("a","a",{v:false},{id:"bool"});
  g.addEdge("a","a",{v:float64(2**53)},{id:"large"});
  rejects(g,"INVALID_ATTRIBUTE_VALUE",()=>g.addVertex({n:2**53}));
  rejects(g,"DUPLICATE_EDGE",()=>g.addEdge("a","a",{v:float64(0)}));
  assert.equal(g.selectEntities({attrsEq:{v:0}}).value[0].id,"zero");
  assert.equal(g.selectEntities({attrsEq:{v:false}}).value[0].id,"bool");
  assert.equal(g.getEntity("large").value.attrs.v.value,2**53);
  assert.equal(g.validate().value.status,"valid");
});
test("ISO construction exactness",()=>{
  assert.equal(dateTime("2024-02-29T12:00:00.123000-05:00").getTime(),dateTime("2024-02-29T17:00:00.123Z").getTime());
  for(const bad of ["2025-02-29T00:00:00Z","2026-01-01T00:00:00.0011Z","2026-01-01T00:00:00",
    "2026-01-01T00:00:00+00:60","0001-01-01T00:00:00+01:00","9999-12-31T23:59:59-01:00"])
    assert.throws(()=>dateTime(bad),e=>e instanceof GraphError && e.code==="INVALID_ATTRIBUTE_VALUE");
});
test("accessor, Proxy, sparse array, symbol, BigInt, and non-data maps rejected",()=>{
  const g=AGraph.create();let calls=0;
  const accessor={get x(){calls++;return 1;}};
  const proxy=new Proxy({x:1},{getPrototypeOf(){calls++;return Object.prototype;},ownKeys(){calls++;return ["x"];}});
  for(const bad of [accessor,proxy,[,1],{[Symbol("key")]:1},1n,new Map([[1,2]]),new class {x=1;}()])
    rejects(g,"INVALID_ATTRIBUTE_VALUE",()=>g.addVertex({v:bad}));
  assert.equal(calls,0);
});
test("shared input and Date copy isolation, typed refs and cycles",()=>{
  const g=AGraph.create(), list=[], date=dateTime("2026-01-01T00:00:00Z");
  g.addVertex({x:list,y:list,d:date},{id:"a"});
  list.push("external");date.setUTCFullYear(2027);
  const result=g.getEntity("a").value;
  result.attrs.x.push("copied");result.attrs.d.setUTCFullYear(2028);
  assert.deepEqual(result.attrs.y,[]);
  assert.deepEqual(g.getEntity("a").value.attrs.x,[]);
  assert.equal(g.getEntity("a").value.attrs.d.getUTCFullYear(),2026);
  const ref=new EntityRef(g.info().context.graphId,"a");
  rejects(g,"LOGICAL_REFERENCE_NOT_ALLOWED",()=>g.addVertex({nested:[ref]}));
  g.addVertex({data:{graphId:ref.graphId,id:ref.id}},{id:"b"});
  const loop=[];loop.push(loop);
  rejects(g,"INVALID_ATTRIBUTE_VALUE",()=>g.addVertex({loop}));
});
test("special keys and map admission without prototype mutation",()=>{
  const g=AGraph.create();
  g.addVertex(new Map([["__proto__",{safe:1}],["$fixture","data"],["",null]]),{id:"__proto__"});
  g.setAttribute("__proto__","constructor",4);
  assert.equal(g.getEntity("__proto__").value.attrs.$fixture,"data");
  assert.equal(g.getEntity("__proto__").value.attrs.__proto__.safe,1);
  assert.equal(Object.getPrototypeOf(g.getEntity("__proto__").value.attrs),Object.prototype);
  assert.equal(g.selectEntities({attrsEq:{"":null}}).value[0].id,"__proto__");
  g.removeAttribute("__proto__","");
  assert.equal(g.selectEntities({attrsEq:{"":null}}).value.length,0);
  g.removeEntity("__proto__");
  rejects(g,"ENTITY_ID_REUSED",()=>g.addVertex({}, {id:"__proto__"}));
});
test("no-op and patch atomicity",()=>{
  const g=AGraph.create();
  g.addVertex({n:1,m:{x:[1]}},{id:"v"});
  const before=state(g);
  const same=g.updateAttributes("v",{set:{n:float64(1),m:{x:[1]}}},{expectedRevision:"1"});
  assert.equal(same.changed,false);assert.equal(same.revision,"1");assert.deepEqual(state(g),before);
  rejects(g,"ATTRIBUTE_NOT_FOUND",()=>g.updateAttributes("v",{set:{n:2},remove:["absent"]}));
  rejects(g,"INVALID_ATTRIBUTE_VALUE",()=>g.updateAttributes("v",{set:{n:2,bad:NaN}}));
  rejects(g,"INVALID_ARGUMENT",()=>g.updateAttributes("v",{set:{n:2},remove:["n"]},{expectedRevision:"0"}));
});
test("queries and scalar ordering",()=>{
  const g=AGraph.create();
  g.addVertex({}, {id:"\ue000"});g.addVertex({}, {id:"😀"});
  g.addEdge("😀","\ue000",{tag:1},{id:"z"});g.addEdge("😀","\ue000",{tag:2},{id:"a"});
  const before=state(g);
  assert.deepEqual(g.outEdges("😀",{}, {order:"id-asc"}).value.map(r=>r.id),["a","z"]);
  assert.deepEqual(g.neighbors("😀","out",{attrsEq:{tag:2}}).value.map(r=>r.id),["\ue000"]);
  assert.deepEqual(g.selectEntities({kind:"vertex"},{order:"id-asc"}).value.map(r=>r.id),["\ue000","😀"]);
  rejects(g,"INVALID_ARGUMENT",()=>g.selectEntities({predicate:()=>true}));
  rejects(g,"INVALID_ARGUMENT",()=>g.selectEntities({}, {order:"bad"}));
  assert.deepEqual(state(g),before);
});
test("content equality ignores retired ledger and profile",()=>{
  const g=AGraph.create(),h=AGraph.create({profile:"vertex-only"});
  g.addVertex({x:1},{id:"a"}); g.addVertex({}, {id:"old"});g.removeEntity("old");
  h.addVertex({x:1},{id:"a"});
  rejects(g,"INCOMPARABLE_ID_SPACE",()=>g.contentEquals(h));
  assert.equal(g.contentEquals(h,{compareLocalIds:true}),true);
  h.setAttribute("a","x",true);
  assert.equal(g.contentEquals(h,{compareLocalIds:true}),false);
});
test("random dependency cascade against fixed-point oracle",()=>{
  let seed=831;
  const pick=xs=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return xs[seed%xs.length];};
  for(let j=0;j<12;j++){
    const g=AGraph.create(),ids=[];
    for(let i=0;i<6;i++){ids.push("v"+i);g.addVertex({}, {id:"v"+i});}
    for(let i=0;i<24;i++){const id="e"+i;g.addEdge(pick(ids),pick(ids),{i},{id});ids.push(id);}
    const before=g.selectEntities().value, root=pick(ids), closure=new Set([root]);
    for(;;){const size=closure.size;for(const r of before)if(r.kind==="edge"&&(closure.has(r.src)||closure.has(r.dst)))closure.add(r.id);if(size===closure.size)break;}
    const ledger=observeAllocation(g);
    assert.deepEqual(new Set(g.removeEntity(root).value.deletedIds),closure);
    assert.deepEqual(new Set(g.selectEntities().value.map(r=>r.id)),new Set(ids.filter(i=>!closure.has(i))));
    assert.deepEqual(observeAllocation(g),ledger);assert.equal(g.validate().value.status,"valid");
  }
});
test("unsupported operations and binding shape do not mutate graph",()=>{
  const g=AGraph.create();
  g.addVertex({}, {id:"a"});
  rejects(g,"UNSUPPORTED_FEATURE",()=>g.reconnectEdge("a","a","a"));
  rejects(g,"UNSUPPORTED_FEATURE",()=>g.beginTransaction());
  rejects(g,"INVALID_ARGUMENT",()=>g.addVertex({}, {unknown:1}));
  rejects(g,"INVALID_ARGUMENT",()=>g.updateAttributes("a",{id:"new"}));
  rejects(g,"INVALID_ARGUMENT",()=>g.getEntity());
  rejects(g,"INVALID_ARGUMENT",()=>g.setAttribute("a","x"));
});
