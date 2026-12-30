// Run the same input-only scenarios on the real JavaScript authority.
import {readFileSync} from "node:fs";
import {GraphError} from "../../javascript/agraph.mjs";
import {SchemaRegistry} from "../../javascript/schema.mjs";
import {TransactionalGraph,captureTransactionLedger} from "../../javascript/transaction.mjs";
import {encode} from "../../javascript/interchange.mjs";
const DEMO=JSON.parse(readFileSync(new URL("../schema/GETRANKPOINT_DEMO2_GRAPH.json",import.meta.url),"utf8")).entities;
const SCHEMA=JSON.parse(readFileSync(new URL("../schema/GETRANKPOINT_DEMO2_SCHEMA.json",import.meta.url),"utf8"));
const camel=s=>s.replace(/_([a-z])/g,(_,c)=>c.toUpperCase());
const optionMap=kwargs=>Object.fromEntries(Object.entries(kwargs??{}).map(([k,v])=>[camel(k),v]));
const optIndex={add_vertex:1,add_edge:3,update_attributes:2,set_attribute:3,remove_attribute:2,remove_entity:1,
  select_entities:1,out_edges:2,in_edges:2,neighbors:3};
const cmp=(a,b)=>a<b?-1:a>b?1:0;
function run(c) {
  const options={graphId:"tx-"+c.id,profile:c.profile??"initial-general"};
  if(Object.hasOwn(c,"generated")) {
    const generated=[...c.generated];
    options.entityIdGenerator=()=>generated.shift();
  }
  const graph=TransactionalGraph.create(options), handles=new Map(), registries=new Map();
  for(const name of ["demo","same","conflict","v2"]) {
    const doc=structuredClone(SCHEMA);
    if(name==="conflict")doc.definition.types.Player.attributes.active.default=false;
    if(name==="v2")doc.definition.version="demo-3";
    const reg=new SchemaRegistry(),ref=reg.publish(JSON.stringify(doc)).ref;
    registries.set(name,[reg,ref]);
  }
  return c.steps.map(step=>{
    const op=step.op,args=structuredClone(step.args??[]),kwargs=optionMap(step.kwargs);
    const target=step.tx===undefined?graph:handles.get(step.tx), outcome={};
    try {
      let result;
      if(op==="begin") {
        const h=graph.beginTransaction(kwargs); handles.set(step.name,h); result={state:h.state};
      } else if(op==="activate") {
        const [reg,ref]=registries.get(step.registry??"demo");
        result=graph.activateSchema(reg,step.ref??ref,kwargs);
      } else if(op==="load_demo") {
        for(const r of DEMO) {
          if(r.kind==="vertex")target.addVertex(r.attrs,{id:r.id});
          else target.addEdge(r.src,r.dst,r.attrs,{id:r.id});
        }
        result={loaded:DEMO.length};
      } else if(op==="encode")result=encode(target);
      else {
        if(Object.keys(kwargs).length) {
          const index=optIndex[op];
          if(index===undefined)throw new Error("Fixture option mapping missing");
          while(args.length<index)args.push(undefined);
          args.push(kwargs);
        }
        result=target[camel(op)](...args);
      }
      outcome.result=result;
    } catch(err) {
      if(!(err instanceof GraphError))throw err;
      outcome.error=err.code;
      if(err.issues) {
        outcome.schema=err.schema;
        outcome.issues=err.issues.sort((a,b)=>cmp(a.entityId,b.entityId)||cmp(a.code,b.code)||cmp(a.rule,b.rule)||cmp(JSON.stringify(a.path),JSON.stringify(b.path)));
      }
    }
    const info=graph.info();
    outcome.authority={revision:info.context.revision,schema:info.value.schema,
      records:graph.selectEntities({},{order:"id-asc"}).value,ledger:captureTransactionLedger(graph).sort((a,b)=>cmp(a.id,b.id))};
    outcome.handles=Object.fromEntries([...handles].map(([k,v])=>[k,v.state]));
    return outcome;
  });
}
console.log(JSON.stringify(JSON.parse(readFileSync(0,"utf8")).map(run)));
