"""Cross-language schema gate with independent shared expectations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FILES=["python/schema.py","javascript/schema.mjs","python/agraph.py","javascript/agraph.mjs",
       "python/interchange.py","javascript/interchange.mjs",
       "tests/schema/fixtures.json","tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json",
       "tests/schema/GETRANKPOINT_DEMO2_GRAPH.json","tests/schema/python_target.py",
       "tests/schema/js_target.mjs","tests/schema/run_schema.py"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def same(a,b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if type(a) is list:
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b


def ordered_issues(issues):
    return sorted(issues,key=lambda x:json.dumps(x,ensure_ascii=True,sort_keys=True))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O; assertions are part of the gate")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--node",default="node")
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    fixture=read("fixtures.json")
    fixture["schemas"]["demo"]=read("GETRANKPOINT_DEMO2_SCHEMA.json")
    demo=read("GETRANKPOINT_DEMO2_GRAPH.json")
    original=before={f:sha(ROOT/f) for f in FILES}
    cases=fixture["cases"]
    assert len(cases)==len({c["id"] for c in cases})
    request={"schemas":fixture["schemas"],"demo":demo,
             "cases":[{k:v for k,v in c.items() if k!="expected"} for c in cases]}
    commands={"python":[sys.executable,"-B",str(HERE/"python_target.py")],
              "javascript":[args.node,str(HERE/"js_target.mjs")]}
    actual={}
    failures=[]
    for lang,cmd in commands.items():
        r=subprocess.run(cmd,input=json.dumps(request,ensure_ascii=True),text=True,
                         encoding="utf-8",capture_output=True,cwd=ROOT)
        if r.returncode:
            raise RuntimeError(f"{lang}: {r.stderr}")
        result=json.loads(r.stdout)
        assert result["target"]==lang and result["nativeGuards"]=="PASS"
        assert [row["id"] for row in result["cases"]]==[c["id"] for c in cases]
        actual[lang]=result
        for c,row in zip(cases,result["cases"]):
            row=row.copy()
            expect=c["expected"].copy()
            if "issues" in expect:
                expect["issues"]=ordered_issues(expect["issues"])
                if "issues" in row: row["issues"]=ordered_issues(row["issues"])
            if any(k not in row or not same(v,row[k]) for k,v in expect.items()) or (
                "error" not in expect and "error" in row
            ):
                failures.append({"target":lang,"id":c["id"],"expected":expect,"actual":row})
        n=sum(f["target"]==lang for f in failures)
        print(f"{lang}: {len(cases)-n}/{len(cases)} expected results; native guards PASS")
    for l,r in zip(actual["python"]["cases"],actual["javascript"]["cases"]):
        left,right=l.copy(),r.copy()
        if "issues" in left: left["issues"]=ordered_issues(left["issues"])
        if "issues" in right: right["issues"]=ordered_issues(right["issues"])
        if not same(left,right):
            failures.append({"target":"cross-language","id":left["id"],"python":left,"javascript":right})
    assert original=={f:sha(ROOT/f) for f in FILES}
    report={"sharedCasesPerRuntime":len(cases),"categories":{k:sum(c["op"]==k for c in cases) for k in ("compile","validate","defaults","registry")},
            "nativeGuards":"PASS","demoEntities":len(demo["entities"]),
            "crossLanguageGate":not failures,"failures":failures,
            "python":sys.version.split()[0],"node":subprocess.check_output([args.node,"--version"],text=True).strip(),
            "sourceSha256":before}
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        paths=[]
        for lang,data in actual.items():
            p=args.output/f"{lang}-actual.json"
            p.write_text(json.dumps(data,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
            paths.append(p)
        report["artifactSha256"]={p.name:sha(p) for p in paths}
        (args.output/"report.json").write_text(json.dumps(report,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
    if failures:
        print(json.dumps(failures,ensure_ascii=True,indent=2))
    print("Schema crossLanguageGate="+str(not failures).lower())
    return 1 if failures else 0


if __name__=="__main__":
    raise SystemExit(main())
