"""Independent fixture assertions, full trace parity, and two-way scoped wire tests."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
def read(path):return json.loads(path.read_text(encoding="utf8"))
def subset(e,a,where):
    if type(e) is dict:
        assert type(a) is dict,(where,e,a)
        for k,v in e.items():
            assert k in a,(where,k,a)
            subset(v,a[k],where+"."+k)
    elif type(e) is list:
        assert type(a) is list and len(e)==len(a),(where,e,a)
        for i,(x,y) in enumerate(zip(e,a)):subset(x,y,f"{where}[{i}]")
    else:assert type(e) is type(a) and e==a,(where,e,a)
def exact(e,a,where):subset(e,a,where);subset(a,e,where)
def verify_wire(c,row,source):
    w=row["wire"];assert row["readonly"] and row["kind"]==w["payloadKind"]
    assert row["entityIds"]==[r["id"] for r in w["entities"]]
    assert w["graphId"]==source["graphId"] and w["revision"]==source["revision"]
    assert w["domainSchema"]==source["domainSchema"] and w["structuralProfile"]==source["structuralProfile"]
    assert row["context"]["scope"]==w["scope"]
    assert row["context"]["completeness"]==("complete" if w["payloadKind"]=="fullGraph" else "incomplete")
    assert not any(k in w for k in ("allocationLedger","revisionIssuer","capabilities"))
    if c["op"]=="extract_subgraph":
        expected={r["id"]:r for r in source["entities"]}
        assert all(r==expected[r["id"]] for r in w["entities"]),(c["id"],"record changed")
        assert w["scope"]=={"kind":"scoped","scopeId":c["kw"]["scopeId"],"scopeVersion":c["kw"]["scopeVersion"],"coverage":"complete"}
    if w["payloadKind"]=="partialGraph":
        ids=set(row["entityIds"])
        assert all(r["src"] in ids and r["dst"] in ids for r in w["entities"] if r["kind"]=="edge")
    if c["op"]=="decode":
        # Normalization may reorder keys/records and compile embedded schema.
        a={k:v for k,v in w.items() if k!="schemaDefinition"}
        b={k:v for k,v in source.items() if k!="schemaDefinition"}
        b["entities"]=sorted(b["entities"],key=lambda r:r["id"])
        exact(b,a,c["id"]+" decode")
def main():
    assert __debug__
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    fixture=read(HERE/"fixtures.json");cases=fixture["cases"];graphs=fixture["graphs"]
    inputs=dict(graphs=graphs,cases=[{k:v for k,v in c.items() if k!="expect"} for c in cases])
    files=[*ROOT.glob("python/*.py"),*ROOT.glob("javascript/*.mjs"),*HERE.glob("*.py"),*HERE.glob("*.mjs"),HERE/"fixtures.json",
           ROOT/"tests/schema/GETRANKPOINT_DEMO2_GRAPH.json",ROOT/"tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json"]
    def hashes():return {str(f.relative_to(ROOT)):sha(f) for f in sorted(set(files))}
    before=hashes()
    commands={"python":[sys.executable,"-B",str(HERE/"python_target.py")],"javascript":["node",str(HERE/"js_target.mjs")]}
    def run(n,payload):
        r=subprocess.run(commands[n],input=json.dumps(payload,ensure_ascii=False).encode(),capture_output=True)
        if r.returncode:raise RuntimeError(f"{n}: {r.stderr.decode()}")
        return json.loads(r.stdout)
    traces={}
    demo=read(ROOT/"tests/schema/GETRANKPOINT_DEMO2_GRAPH.json")
    demo_by_id={r["id"]:r for r in demo["entities"]}
    native_ids={"singles":["E010","E011","E012","L001","M001","P001","P002"],
                "doubles":["E018","E019","E020","E021","E022","E023","M002","P001","P002","P003","P004","T001","T002"],
                "view":["E010","P001"],"full":sorted(demo_by_id),"untyped":["A"]}
    for n in commands:
        data=run(n,inputs);traces[n]=data
        write(a.output/f"{n}.json",data)
        for c,row in zip(cases,data["cases"],strict=True):
            exp=c["expect"];assert row.get("error")==exp.get("error"),(n,c["id"],exp,row)
            subset({k:v for k,v in exp.items() if k!="bounds"},row,c["id"])
            assert all(b in row.get("bounds",[]) for b in exp.get("bounds",[])),(c["id"],exp,row)
            if "wire" in row:verify_wire(c,row,graphs[c["source"]])
        assert set(data["native"])==set(native_ids)
        for k,row in data["native"].items():
            exact(native_ids[k],row["entityIds"],f"native {k}")
            assert row["readonly"]
            if k in ("singles","doubles","full"):
                exact([demo_by_id[i] for i in native_ids[k]],row["wire"]["entities"],f"native {k} records")
            if k=="view":
                exact([{"id":"E010","kind":"edge","attrsCompleteness":"partial","src":"P001","attrs":{"scores":[6,4,6]}},
                       {"id":"P001","kind":"vertex","attrsCompleteness":"partial","attrs":{"names":{"ko":"김민수","en":"Minsu Kim"}}}],
                      row["wire"]["entities"],"native view records")
            if k!="untyped":assert row["wire"]["revision"]=="2" and row["wire"]["domainSchema"]==demo["domainSchema"]
        print(f"{n}: {len(cases)}/{len(cases)} shared cases; 5 native exports + native guards PASS",flush=True)
    exact(traces["python"],traces["javascript"],"full trace parity")
    routes={};evidence={}
    for n,other in (("python","javascript"),("javascript","python")):
        expected=[r for r in traces[n]["cases"] if "wire" in r]+list(traces[n]["native"].values())
        hop=run(other,{"roundTrips":[r["wire"] for r in expected]})["roundTrips"]
        back=run(n,{"roundTrips":[r["wire"] for r in hop]})["roundTrips"]
        for i,(e,h,b) in enumerate(zip(expected,hop,back,strict=True)):
            for r in (h,b):
                for k in ("wire","context","entityIds","kind","readonly"):exact(e[k],r[k],f"route {n} {i} {k}")
        routes[f"{n}->{other}->{n}"]=len(expected);evidence[n]={"firstHop":hop,"returnHop":back}
        print(f"{n}->{other}->{n}: {len(expected)} round trips PASS",flush=True)
    write(a.output/"roundtrips.json",evidence)
    assert before==hashes(),"source changed during run"
    report={"sharedCasesPerRuntime":len(cases),"validCases":sum("error" not in c["expect"] for c in cases),
            "errorCases":sum("error" in c["expect"] for c in cases),"nativeExportsPerRuntime":5,"nativeGuards":"PASS",
            "roundTrips":routes,"crossLanguageGate":True,"sourceSha256":before,
            "artifactSha256":{f.name:sha(f) for f in a.output.glob("*.json") if f.name!="report.json"}}
    write(a.output/"report.json",report);print("query crossLanguageGate=true")
if __name__=="__main__":main()
