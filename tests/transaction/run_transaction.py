"""Independent shared expectation and complete cross-language trace gate."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def subset(expected, actual, where):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), (where, expected, actual)
        for k,v in expected.items():
            assert k in actual, (where, k, actual)
            subset(v,actual[k],where+"."+k)
    elif isinstance(expected,list):
        assert isinstance(actual,list) and len(expected)==len(actual), (where,expected,actual)
        for index,(a,b) in enumerate(zip(expected,actual)):
            subset(a,b,where+f"[{index}]")
    else:
        assert type(expected) is type(actual) and expected == actual, (where,expected,actual)

def check(cases, traces):
    count=0
    for case,trace in zip(cases,traces,strict=True):
        before={"revision":"0","schema":None,"records":[],"ledger":[]}
        for i,(step,got) in enumerate(zip(case["steps"],trace,strict=True)):
            where=f'{case["id"]}:{i+1}:{step["op"]}'
            e=step["expect"]
            if "error" in e:
                assert got.get("error")==e["error"], (where,e,got)
            else:
                assert "error" not in got, (where,got)
            state=got["authority"]
            entries={x["id"]:x["kind"] for x in state["ledger"]}
            live={x["id"]:x["kind"] for x in state["records"]}
            old={x["id"]:x["kind"] for x in before["ledger"]}
            assert all(entries.get(k)==v for k,v in list(old.items())+list(live.items())), (where,"ledger")
            assert len(entries)==len(state["ledger"]) and len(live)==len(state["records"]), (where,"unique IDs")
            assert not any(k in live for k in old.keys()-{x["id"] for x in before["records"]}), (where,"retired reuse")
            if "revision" in e: subset(e["revision"],state["revision"],where)
            if "live" in e: assert e["live"]==len(live),(where,e,len(live))
            if "allocated" in e: assert e["allocated"]==len(entries),(where,e,len(entries))
            if "ids" in e: assert e["ids"]==sorted(live),(where,e,live)
            if "result" in e: subset(e["result"],got["result"],where)
            if "handles" in e: subset(e["handles"],got["handles"],where)
            if "issue" in e:
                assert any(all(item.get(k)==v for k,v in e["issue"].items()) for item in got.get("issues",[])),(where,e,got.get("issues"))
            res=got.get("result",{})
            if "error" in got or res.get("status") in ("staged","rolledBack") or step["op"] in ("begin","load_demo","get_entity","has_entity","select_entities","out_edges","in_edges","neighbors","inspect_endpoints","validate","encode"):
                assert before==state,(where,"non-publishing operation changed authority")
            if res.get("status")=="staged":
                assert "revision" not in res and "revision" not in res.get("context",{}),(where,"staged revision leaked")
            if "changed" in res and res.get("status")!="staged":
                assert res["baseRevision"]==before["revision"] and res["revision"]==state["revision"],(where,"revision wrapper")
                changed=any(before[key]!=state[key] for key in ("schema","records","ledger"))
                assert res["changed"]==changed and int(state["revision"])==int(before["revision"])+int(changed),(where,"no-op")
            if "error" not in got and step["op"]=="commit" and case["id"]=="demo_full":
                demo=json.loads((HERE.parent/"schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf-8"))
                assert state["records"]==sorted(demo["entities"],key=lambda x:x["id"]),(where,"demo records")
            before=state
            count+=1
    return count

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    cases=json.loads((HERE/"fixtures.json").read_text(encoding="utf-8"))
    inputs=[{**c,"steps":[{k:v for k,v in s.items() if k!="expect"} for s in c["steps"]]} for c in cases]
    payload=json.dumps(inputs,ensure_ascii=False).encode()
    traces={}
    for name,cmd in (("python",[sys.executable,"-B",str(HERE/"python_target.py")]),("javascript",["node",str(HERE/"js_target.mjs")])):
        run=subprocess.run(cmd,input=payload,capture_output=True,check=True)
        traces[name]=json.loads(run.stdout)
        (args.output/f"{name}.json").write_text(json.dumps(traces[name],ensure_ascii=False,indent=2),encoding="utf-8")
        count=check(cases,traces[name]); print(f"{name}: {len(cases)} scenarios, {count} steps PASS",flush=True)
    assert traces["python"]==traces["javascript"],"complete normalized traces differ"
    subprocess.run([sys.executable,"-B",str(HERE/"native_guards.py")],check=True)
    subprocess.run(["node",str(HERE/"native_guards.mjs")],check=True)
    sources=["python/agraph.py","python/schema.py","python/transaction.py","javascript/agraph.mjs","javascript/schema.mjs","javascript/transaction.mjs",
             "tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json","tests/schema/GETRANKPOINT_DEMO2_GRAPH.json"]
    sources += ["tests/transaction/"+p.name for p in HERE.glob("*") if p.is_file() and p.suffix in (".py",".mjs",".json") and "REPORT" not in p.name]
    report={"scenarios":len(cases),"stepsPerRuntime":count,"crossLanguageGate":True,"nativeGuards":{"python":"PASS","javascript":"PASS"},
            "sourceSha256":{x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in sorted(sources)},
            "traceSha256":{n:hashlib.sha256((args.output/f"{n}.json").read_bytes()).hexdigest() for n in traces}}
    (args.output/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("crossLanguageGate=true")
if __name__=="__main__":
    main()
