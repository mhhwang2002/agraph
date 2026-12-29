"""Compare real target results against fixtures and execute both cross-runtime routes."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixtures.json"
SOURCES = (
    "python/agraph.py", "python/interchange.py", "javascript/agraph.mjs",
    "javascript/interchange.mjs", "tests/interchange/python_target.py",
    "tests/interchange/js_target.mjs", "tests/interchange/run_interchange.py",
    "tests/interchange/fixtures.json",
)


def source_hashes():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}


def equal(a,b):
    # Unlike Python's ordinary ==, Boolean must never equal a number.
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if type(a) is list:
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b


def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization; assertions are part of the gate")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node",default="node")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    before=source_hashes()
    fixture=json.loads(FIXTURE.read_text(encoding="utf-8"))
    commands={"python":[sys.executable,"-B",str(HERE/"python_target.py")],
              "javascript":[args.node,str(HERE/"js_target.mjs")]}

    def run(target, cases, native=False):
        request={"cases":[{k:c[k] for k in ("id","subject","wire","encoding") if k in c}
                          for c in cases],"native":native}
        result=subprocess.run(commands[target],input=json.dumps(request,ensure_ascii=True),
                              capture_output=True,text=True,encoding="utf-8",cwd=ROOT)
        if result.returncode:
            raise RuntimeError(f"{target}: {result.stderr}")
        data=json.loads(result.stdout)
        assert data["target"]==target
        assert [c["id"] for c in data["cases"]]==[c["id"] for c in cases]
        return data

    def check(c, result):
        if "error" in c:
            assert result.get("error")==c["error"],(c["id"],c["error"],result)
        else:
            assert "wire" in result,(c["id"],result)
            assert equal(json.loads(result["wire"]),c["expected"]),(c["id"],c["expected"],result)

    cases=fixture["cases"]
    assert len({c["id"] for c in cases})==len(cases)
    actual={}
    for target in commands:
        result=run(target,cases,native=True)
        for c,r in zip(cases,result["cases"]): check(c,r)
        for k,expected in fixture["nativeExpected"].items():
            assert equal(json.loads(result["native"][k]),expected),(target,k,result["native"][k])
        assert result["native"]["localGuards"]=="PASS"
        actual[target]=result
        print(f"{target}: {len(cases)}/{len(cases)} shared cases, 2 native exports and local guards PASS")

    # Start with independent real target exports (also include every successful
    # decoded fixture), then execute both directions, checking each hop.
    routes={}
    route_evidence={}
    for origin,other in (("python","javascript"),("javascript","python")):
        accepted=[dict(id=c["id"],subject=c["subject"],wire=r["wire"],expected=c["expected"])
                  for c,r in zip(cases,actual[origin]["cases"]) if "error" not in c]
        accepted.extend(dict(id=f"native-{k}",subject="graph",wire=actual[origin]["native"][k],expected=v)
                        for k,v in fixture["nativeExpected"].items())
        to_other=run(other,accepted)["cases"]
        for c,r in zip(accepted,to_other): check(c,r)
        return_input=[dict(c,wire=r["wire"]) for c,r in zip(accepted,to_other)]
        back=run(origin,return_input)["cases"]
        for c,r in zip(accepted,back): check(c,r)
        route=f"{origin}->{other}->{origin}"
        routes[route]=len(accepted)
        route_evidence[route]={"firstHop":to_other,"returnHop":back}
        print(f"{route}: {len(accepted)}/{len(accepted)} round trips PASS")

    assert before==source_hashes(), "Source changed during execution"
    report={"sharedCasesPerRuntime":len(cases),"validCases":sum("error" not in c for c in cases),
            "invalidCases":sum("error" in c for c in cases),"nativeExportsPerRuntime":2,
            "localGuards":"PASS","roundTrips":routes,"crossLanguageGate":True,
            "fixtureSha256":hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
            "python":sys.version.split()[0],"node":subprocess.check_output([args.node,"--version"],text=True).strip(),
            "platform":sys.platform,
            "sourceSha256":before}
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        for target,data in actual.items():
            (args.output/f"{target}-actual.json").write_text(json.dumps(data,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
        (args.output/"roundtrips.json").write_text(json.dumps(route_evidence,ensure_ascii=True,indent=2)+"\n",encoding="utf-8")
        report["artifactSha256"]={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.output/"python-actual.json",args.output/"javascript-actual.json",args.output/"roundtrips.json")}
        (args.output/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
