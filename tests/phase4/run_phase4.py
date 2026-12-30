"""P4-07 actual integrated Python/Node regression and conformance gate."""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUITES = {
    "P1": "tests/conformance/run_conformance.py",
    "P2": "tests/interchange/run_interchange.py",
    "P4-01-03": "tests/schema/run_schema.py",
    "P4-04": "tests/transaction/run_transaction.py",
    "P4-05": "tests/migration/run_migration.py",
    "P4-06": "tests/query/run_query.py",
}
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def sources():
    directories = {ROOT/"python",ROOT/"javascript",ROOT/"tests",ROOT/"tests/phase4"}
    directories.update((ROOT/f).parent for f in SUITES.values())
    return {str(p.relative_to(ROOT)):sha(p) for d in sorted(directories) for p in sorted(d.iterdir())
            if p.is_file() and p.suffix in (".py",".mjs",".json")
            and "REPORT" not in p.name and "MANIFEST" not in p.name}

def load(path):
    return json.loads(path.read_text(encoding="utf8"))

def counts(name,report):
    if name=="P1":
        assert report["validation"]["scenarios"]==56 and report["validation"]["steps"]==441
        assert len(report["targets"])==2 and all(t["counts"]=={"PASS":56} for t in report["targets"])
        return {"scenariosPerRuntime":56,"stepsPerRuntime":441}
    if name=="P2":
        assert report["sharedCasesPerRuntime"]==84 and report["nativeExportsPerRuntime"]==2
        assert sorted(report["roundTrips"].values())==[24,24]
        return {k:report[k] for k in ("sharedCasesPerRuntime","nativeExportsPerRuntime","roundTrips")}
    if name=="P4-01-03":
        assert report["sharedCasesPerRuntime"]==127 and report["demoEntities"]==38
        return {"sharedCasesPerRuntime":127,"demoEntities":38}
    if name=="P4-04":
        assert report["scenarios"]==33 and report["stepsPerRuntime"]==223
        return {"scenariosPerRuntime":33,"stepsPerRuntime":223}
    if name=="P4-05":
        assert report["scenarios"]==28 and report["stepsPerRuntime"]==178 and report["wireCasesPerRuntime"]==24
        assert sorted(report["roundTrips"].values())==[6,6]
        return {k:report[k] for k in ("scenarios","stepsPerRuntime","wireCasesPerRuntime","roundTrips")}
    if name=="P4-06":
        assert report["sharedCasesPerRuntime"]==len(load(ROOT/"tests/query/fixtures.json")["cases"])
        assert report["nativeGuards"]=="PASS" and report["nativeExportsPerRuntime"]==5
        assert sorted(report["roundTrips"].values())==[21,21]
        return {k:report[k] for k in ("sharedCasesPerRuntime","validCases","errorCases","nativeExportsPerRuntime","roundTrips")}
    raise AssertionError(name)

def main():
    if not __debug__:
        raise RuntimeError("Do not run conformance with -O")
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    before=sources()
    result={"python":sys.version.split()[0],"node":subprocess.check_output(["node","--version"],text=True).strip(),
            "platform":platform.system(),"sourceSha256":before,"gates":{},"crossLanguageGate":False}
    for name,script in SUITES.items():
        print(f"Running {name} ...",flush=True)
        directory=out/name
        directory.mkdir(exist_ok=True)
        report=directory/"report.json"
        # A stale report from a previous run must not turn failure into success.
        report.unlink(missing_ok=True)
        command=[sys.executable,"-B",script,"--output",str(directory)]
        proc=subprocess.run(command,cwd=ROOT,capture_output=True)
        log=directory/"command.log"
        log.write_bytes(proc.stdout+b"\n"+proc.stderr)
        entry={"command":["python","-B",script,"--output",name],"exitCode":proc.returncode,"logSha256":sha(log)}
        if proc.returncode==0 and report.is_file():
            data=load(report)
            entry["reportSha256"]=sha(report)
            try:
                assert data["crossLanguageGate"] is True
                entry.update(status="PASS",counts=counts(name,data))
            except (AssertionError,KeyError,TypeError) as exc:
                entry.update(status="FAIL",reason=f"gate/result mismatch: {exc}")
        else:
            entry["status"]="FAIL"
        result["gates"][name]=entry
        print(f"{name}: {entry['status']} {entry.get('counts','')}",flush=True)
        if entry["status"]!="PASS":
            print(log.read_text(encoding="utf8",errors="replace")[-6000:],file=sys.stderr)
    result["sourceUnchanged"]=before==sources()
    result["crossLanguageGate"]=result["sourceUnchanged"] and all(g["status"]=="PASS" for g in result["gates"].values())
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("P4 integrated crossLanguageGate="+str(result["crossLanguageGate"]).lower(),flush=True)
    return 0 if result["crossLanguageGate"] else 1
if __name__=="__main__":
    raise SystemExit(main())
