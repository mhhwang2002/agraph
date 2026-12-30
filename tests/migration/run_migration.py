"""Independent operation and wire expectations plus real bidirectional codec tests."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(name):return json.loads((HERE/name).read_text(encoding="utf8"))
def subset(e,a,at):
    if type(e) is dict:
        assert type(a) is dict,(at,e,a)
        for k,v in e.items():
            assert k in a,(at,k,a)
            subset(v,a[k],at+"."+k)
    elif type(e) is list:
        assert type(a) is list and len(e)==len(a),(at,e,a)
        for i,(x,y) in enumerate(zip(e,a)):subset(x,y,f"{at}[{i}]")
    else:assert type(e) is type(a) and e==a,(at,e,a)
def semantic(e,a,at):
    subset(e,a,at);subset(a,e,at)
def check(cases,traces):
    steps=0
    for c,trace in zip(cases,traces,strict=True):
        before={"revision":"0","schema":None,"records":[],"ledger":[]}
        for step,got in zip(c["steps"],trace,strict=True):
            steps+=1;at=f'{c["id"]}:{step["op"]}:{steps}';exp=step["expect"];state=got["authority"];result=got.get("result",{})
            assert got.get("error")==exp.get("error"),(at,exp,got.get("error"))
            if "result" in exp:subset(exp["result"],result,at)
            if "rev" in exp:assert state["revision"]==exp["rev"],(at,exp,state)
            if "schema" in exp:semantic(exp["schema"],state["schema"],at)
            if "state" in exp:subset(exp["state"],got["handles"],at)
            if "record" in exp:
                record=next(x for x in state["records"] if x["id"]==exp["record"]["id"])
                subset(exp["record"],record,at)
            if "allocated" in exp:assert len(state["ledger"])==exp["allocated"],at
            if "live" in exp:assert len(state["records"])==exp["live"],at
            if "error" in got or result.get("status") in ("staged","rolledBack") or step["op"] in ("begin","migration","read","encode"):
                assert before==state,(at,"authority changed after stage/reject/read")
            if "changed" in result and result.get("status")!="staged":
                changed=any(before[k]!=state[k] for k in ("records","ledger","schema"))
                assert result["changed"]==changed and int(state["revision"])==int(before["revision"])+int(changed),at
            ledger={x["id"]:x["kind"] for x in state["ledger"]}
            oldledger={x["id"]:x["kind"] for x in before["ledger"]}
            assert all(ledger.get(k)==v for k,v in oldledger.items()),at
            records={r["id"]:r for r in state["records"]}
            assert all(ledger.get(k)==r["kind"] for k,r in records.items()),at
            retained={r["id"]:r for r in before["records"] if r["id"] in records}
            assert all(all(r.get(k)==records[i].get(k) for k in ("id","kind","src","dst")) for i,r in retained.items()),at
            assert not any(k in records for k in oldledger.keys()-{r["id"] for r in before["records"]}),at
            before=state
    return steps
def main():
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    cases=read("fixtures.json");wires=read("wire_fixtures.json")
    inputs=[{**c,"steps":[{k:v for k,v in x.items() if k!="expect"} for x in c["steps"]]} for c in cases]
    wi=[{k:v for k,v in c.items() if k not in ("expected","error")} for c in wires]
    commands={"python":[sys.executable,"-B",str(HERE/"python_target.py")],"javascript":["node",str(HERE/"js_target.mjs")]}
    def run(n,payload):
        r=subprocess.run(commands[n],input=json.dumps(payload,ensure_ascii=False).encode(),capture_output=True)
        if r.returncode:raise RuntimeError(f"{n}: {r.stderr.decode()}")
        return json.loads(r.stdout)
    traces={}
    for n in commands:
        data=run(n,{"scenarios":inputs,"wires":wi,"native":True});traces[n]=data
        count=check(cases,data["traces"])
        for c,r in zip(wires,data["wires"],strict=True):
            if "error" in c:assert r.get("error")==c["error"],(n,c["id"],c["error"],r)
            else:
                assert r["readonly"],(n,c["id"])
                actual=json.loads(r["wire"]);expected=dict(c["expected"]);embedded=expected.pop("schemaDefinitionPresent",False)
                assert ("schemaDefinition" in actual)==embedded,(n,c["id"])
                if embedded:
                    assert actual["schemaDefinition"]["definition"]["version"]==expected["domainSchema"]["version"]
                    actual.pop("schemaDefinition")
                semantic(expected,actual,c["id"])
        demo=json.loads((HERE.parent/"schema/GETRANKPOINT_DEMO2_GRAPH.json").read_text(encoding="utf8"))
        for k,raw in data["native"].items():
            obj=json.loads(raw);assert obj["domainSchema"]==demo["domainSchema"] and obj["revision"]=="2"
            semantic(sorted(demo["entities"],key=lambda r:r["id"]),obj["entities"],f"native-{k}")
            if k=="checkpoint":assert len(obj["allocationLedger"]["entries"])==39 and {"id":"retired-demo","kind":"vertex"} in obj["allocationLedger"]["entries"]
            else:assert "allocationLedger" not in obj
        print(f"{n}: {len(cases)} scenarios / {count} steps; {len(wires)} wire cases; 2 native exports PASS",flush=True)
        (a.output/f"{n}.json").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    # Compare complete authority traces, and compare parsed wire values across languages.
    semantic(traces["python"]["traces"],traces["javascript"]["traces"],"traces")
    for x,y in zip(traces["python"]["wires"],traces["javascript"]["wires"],strict=True):
        if "wire" in x:semantic(json.loads(x["wire"]),json.loads(y["wire"]),"wire")
        else:semantic(x,y,"wire error")
    for k in ("full","checkpoint"):semantic(json.loads(traces["python"]["native"][k]),json.loads(traces["javascript"]["native"][k]),k)
    routes={}
    for start,other in (("python","javascript"),("javascript","python")):
        # Native exports plus all accepted reference/embedded wire fixtures.
        originals=list(traces[start]["native"].values())+[x["wire"] for x in traces[start]["wires"] if "wire" in x]
        hop=run(other,{"routes":originals})["roundTrips"];back=run(start,{"routes":hop})["roundTrips"]
        for original,h,b in zip(originals,hop,back,strict=True):
            semantic(json.loads(original),json.loads(h),"first hop")
            semantic(json.loads(original),json.loads(b),"return hop")
        routes[f"{start}->{other}->{start}"]=len(originals)
    subprocess.run([sys.executable,"-B",str(HERE/"native_guards.py")],check=True)
    subprocess.run(["node",str(HERE/"native_guards.mjs")],check=True)
    report={"nativeGuards":"PASS","scenarios":len(cases),"stepsPerRuntime":count,"wireCasesPerRuntime":len(wires),"nativeExportsPerRuntime":2,
            "roundTrips":routes,"crossLanguageGate":True}
    paths=[*ROOT.glob("python/*.py"),*ROOT.glob("javascript/*.mjs"),*HERE.glob("*.py"),*HERE.glob("*.mjs"),*HERE.glob("*.json"),*HERE.parent.joinpath("schema").glob("GETRANKPOINT_DEMO2*.json")]
    report["sourceSha256"]={str(x.relative_to(ROOT)):hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(paths) if "REPORT" not in x.name}
    report["traceSha256"]={n:hashlib.sha256((a.output/f"{n}.json").read_bytes()).hexdigest() for n in traces}
    (a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print("crossLanguageGate=true",routes)
if __name__=="__main__":main()
