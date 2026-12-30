// Execute only fixture inputs against the real JavaScript Core/Schema implementation.
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {AGraph,GraphError} from "../../javascript/agraph.mjs";
import {encode,decode,encodeValue,decodeValue} from "../../javascript/interchange.mjs";
import {compileSchema,SchemaRegistry,SchemaError,validateGraph} from "../../javascript/schema.mjs";

const native = v => decodeValue(JSON.stringify(v));
function addRecord(graph,record) {
  const attrs=native(record.attrs);
  if(record.kind==="vertex") graph.addVertex(attrs,{id:record.id});
  else graph.addEdge(record.src,record.dst,attrs,{id:record.id});
}
function execute(c,schemas,demo) {
  const op=c.op, source=c.document??JSON.stringify(schemas[c.schema??"empty"]), schema=compileSchema(source);
  if(op==="compile") {
    const wire=schema.toJSONText();
    assert.equal(compileSchema(wire).toJSONText(),wire);
    schema.definition.types={}; schema.ref.id="wrong";
    assert.equal(schema.toJSONText(),wire);
    return {ref:schema.ref,normalized:JSON.parse(wire)};
  }
  if(op==="registry") {
    const registry=new SchemaRegistry();
    const s1=registry.publish(source), s2=registry.publish(JSON.stringify(c.equivalent));
    let conflict=null,unresolved=null;
    try { registry.publish(JSON.stringify(c.conflict)); } catch(err) { if(!(err instanceof SchemaError)) throw err; conflict=err.code; }
    try { registry.resolve({id:s1.ref.id,version:"missing"}); } catch(err) { if(!(err instanceof SchemaError)) throw err; unresolved=err.code; }
    const s3=registry.publish(JSON.stringify(c.version2));
    return {same:s1===s2&&registry.resolve(s1.ref)===s1,conflict,unresolved,version2:s3.ref};
  }
  if(op==="defaults") {
    const attrs=native(c.attrs), before=encodeValue(attrs);
    const first=schema.materializeDefaults(c.kind,attrs), wire=encodeValue(first);
    for(const v of Object.values(first)) {
      if(Array.isArray(v)) v.push("mutation-probe");
      else if(v instanceof Date) v.setUTCFullYear(2020);
      else if(v!==null&&typeof v==="object"&&Object.isExtensible(v)) v["mutation-probe"]=true;
    }
    assert.equal(encodeValue(attrs),before);
    assert.equal(encodeValue(schema.materializeDefaults(c.kind,attrs)),wire);
    return {attrs:JSON.parse(wire)};
  }
  assert.equal(op,"validate");
  let records;
  if(c.base==="demo") {
    assert.deepEqual(demo.domainSchema,schema.ref); records=demo.entities;
  } else records=c.records;
  let graph,result;
  if(c.source==="snapshot") {
    assert(!c.ops?.length);
    graph=decode(JSON.stringify({...demo,domainSchema:null}));
    const before=graph.toJSONText();
    result=validateGraph(graph,schema);
    assert.equal(graph.toJSONText(),before);
    assert.equal(result.context.revision,demo.revision);
  } else {
    graph=AGraph.create({graphId:"p4:"+c.id,profile:c.profile??"initial-general"});
    for(const record of records) addRecord(graph,record);
    for(const change of c.ops??[]) {
      if(change.op==="add") addRecord(graph,change.record);
      else if(change.op==="remove") graph.removeEntity(change.id);
      else if(change.op==="update") {
        const patch={};
        if(Object.hasOwn(change,"set")) patch.set=native(change.set);
        if(Object.hasOwn(change,"remove")) patch.remove=change.remove;
        graph.updateAttributes(change.id,patch);
      } else throw Error("Unknown operation");
    }
    const before=encode(graph,{checkpoint:true});
    result=validateGraph(graph,schema);
    assert.equal(encode(graph,{checkpoint:true}),before);
    assert.equal(graph.info().value.schema,null);
    assert.deepEqual(result.context,graph.info().context);
  }
  return result;
}
const request=JSON.parse(readFileSync(0,"utf8"));
const cases=request.cases.map(c=>{
  try { return {id:c.id,...execute(c,request.schemas,request.demo)}; }
  catch(err) {
    if(!(err instanceof GraphError)) throw err;
    return {id:c.id,error:err.code,...(err instanceof SchemaError?{rule:err.rule,path:err.path,stage:err.stage}:{})};
  }
});
const graph=AGraph.create();
const schema=compileSchema(JSON.stringify(request.schemas.values));
graph.addVertex({type:"Value",requiredDefault:true,n:10.0},{id:"probe"});
assert.equal(validateGraph(graph,schema).status,"valid");
graph.updateAttributes("probe",{set:{type:{ordinary:"map"}}});
assert.equal(graph.validate().value.status,"valid");
assert.equal(validateGraph(graph,schema).status,"invalid");
assert.equal(compileSchema(new TextEncoder().encode(JSON.stringify(request.schemas.empty))).ref.id,"Empty");
assert.throws(()=>decode(JSON.stringify(request.demo)),e=>e.code==="UNSUPPORTED_FEATURE");
const t=compileSchema(JSON.stringify(request.schemas.edgeRules)), g=AGraph.create();
g.addVertex({type:"V"},{id:"A"});
g.addVertex({type:"V"},{id:"B"});
g.addEdge("A","B",{type:"Link"},{id:"L"});
g.addEdge("L","L",t.materializeDefaults("edge",{type:"Note"}),{id:"N"});
assert.throws(()=>g.addEdge("L","L",t.materializeDefaults("edge",{type:"Note",label:"x"}),{id:"N2"}),e=>e.code==="DUPLICATE_EDGE");
console.log(JSON.stringify({target:"javascript",cases,nativeGuards:"PASS"}));
