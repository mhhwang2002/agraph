#!/usr/bin/env python3
"""Validate shared fixtures and evaluate normalized target traces.

This is a fixture/trace checker, not an AGraph implementation or a binding adapter.
It never creates a PASS from missing target evidence.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
import pathlib
import re
import struct
import subprocess
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT = HERE / "AGRAPH_CORE_TEST_FIXTURES.json"
SAFE = 2**53 - 1
UUID4 = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89aAbB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$")
MUTATING = {"AddVertex", "AddEdge", "UpdateAttributes", "SetAttribute", "RemoveAttribute", "RemoveEntity", "ReconnectEdge"}
READING = {"GetGraphInfo", "GetEntity", "ContainsEntity", "SelectEntities", "OutEdges", "InEdges", "Neighbors", "InspectEndpoints", "Validate"}
SETS = {"SelectEntities", "OutEdges", "InEdges", "Neighbors"}
PROBE = {"ProbeSavedResult", "ProbeReturnedAlias", "ProbeInputAlias", "ProbeAllocatorCalls", "ProbeDefaultUuid"}
ERRORS = set("""INVALID_ARGUMENT INVALID_ID DUPLICATE_GRAPH_ID DUPLICATE_ENTITY_ID ENTITY_ID_REUSED ID_ALLOCATION_FAILED ENTITY_NOT_FOUND INVALID_ENTITY_KIND CROSS_GRAPH_REFERENCE INVALID_ENDPOINT UNSUPPORTED_FEATURE INVALID_ATTRIBUTE_VALUE ATTRIBUTE_NOT_FOUND LOGICAL_REFERENCE_NOT_ALLOWED IMMUTABLE_IDENTITY DUPLICATE_EDGE REVISION_CONFLICT INCOMPARABLE_ID_SPACE INTERNAL_ERROR""".split())

def require(condition, message):
    if not condition:
        raise ValueError(message)

def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"Duplicate key {key!r}")
        obj[key] = value
    return obj

def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=no_duplicates,
                      parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"Non-JSON constant {c}")))

def same(a, b):
    """Type-aware recursive equality; bool is not a number; normalized tags are exact."""
    if type(a) is not type(b):
        return type(a) in (int, float) and type(b) in (int, float) and a == b
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b

def scalar(s):
    return isinstance(s, str) and all(not 0xD800 <= ord(c) <= 0xDFFF for c in s)

def value_ok(x):
    if x is None or type(x) is bool: return True
    if type(x) is int: return abs(x) <= SAFE
    if type(x) is float: return False  # Output must use normalized safe int or exact Float64 tag.
    if type(x) is str: return scalar(x)
    if isinstance(x, list): return all(value_ok(v) for v in x)
    if isinstance(x, dict):
        if "$fixture" in x:
            t = x["$fixture"]
            if t == "float64" and set(x) == {"$fixture", "bits"}:
                if not re.fullmatch("[0-9a-f]{16}", x["bits"]): return False
                f = struct.unpack(">d", bytes.fromhex(x["bits"]))[0]
                return math.isfinite(f) and not (f.is_integer() and abs(f)<=SAFE)
            if t == "datetime" and set(x) == {"$fixture", "iso"}:
                return bool(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", x["iso"]))
            if t == "literal" and set(x) == {"$fixture", "value"} and isinstance(x["value"],dict):
                return all(scalar(k) and value_ok(v) for k,v in x["value"].items())
            return False
        return all(scalar(k) and value_ok(v) for k,v in x.items())
    return False

def verify_state(st):
    require(set(st)=={"graphId","profile","valueProfile","schema","revision","records","allocated"}, "Unexpected state shape")
    require(scalar(st["graphId"]) and st["graphId"], "Invalid graph ID")
    require(st["profile"] in ("initial-general","vertex-only") and st["valueProfile"]=="portable-v1" and st["schema"] is None, "Wrong P1 profile")
    r = st["records"]
    idx = {x["id"]:x for x in r}
    require(len(idx)==len(r), "Duplicate active ID")
    require(list(idx)==sorted(idx), "Records must be in scalar ID order in fixture")
    alloc=st["allocated"]
    require(all(scalar(k) and k and v in ("vertex","edge") for k,v in alloc.items()),"Invalid ledger entry")
    edges=[]
    for i,x in idx.items():
        require(scalar(i) and i and i in alloc and alloc[i]==x["kind"], "Missing or inconsistent allocation")
        require(isinstance(x["attrs"],dict) and value_ok(x["attrs"]), "Non-canonical attribute value")
        if x["kind"]=="vertex":
            require(set(x)=={"id","kind","attrs"}, "Unexpected vertex fields")
        else:
            require(set(x)=={"id","kind","attrs","src","dst"}, "Unexpected edge fields")
            require(x["src"] in idx and x["dst"] in idx, "Dangling endpoint")
            if st["profile"]=="vertex-only":
                require(idx[x["src"]]["kind"]==idx[x["dst"]]["kind"]=="vertex","Profile violation")
            require(not any(y["src"]==x["src"] and y["dst"]==x["dst"] and same(y["attrs"],x["attrs"]) for y in edges),"Duplicate edge")
            edges.append(x)
    pending={e["id"]:{k for k in (e["src"],e["dst"]) if idx[k]["kind"]=="edge"} for e in edges}
    while pending:
        frees={i for i,dep in pending.items() if not dep}
        require(frees,"Cyclic edge dependency")
        pending={i:dep-frees for i,dep in pending.items() if i not in frees}

def verify_transition(previous, step):
    now=step["expect"]["states"]; result=step["expect"]["result"]
    g=step["graph"];op=step["op"]; accepted=result["outcome"]=="accepted"
    for st in now.values():verify_state(st)
    require(set(previous)<=set(now),"Existing graph disappeared")
    if op=="CreateGraph" and accepted:
        require(g not in previous and set(now)==set(previous)|{g},"Invalid CreateGraph transition")
        new=now[g]
        require(not new["records"] and not new["allocated"] and new["revision"]=="r0","Non-empty new graph")
        require(result["value"]=={"graphId":new["graphId"]},"Incorrect CreateGraph result")
    else:require(set(now)==set(previous),"Unexpected graph creation")
    for h,old in previous.items():
        cur=now[h]
        if h!=g or not accepted or op not in MUTATING:
            require(same(old,cur),f"Unexpected state change in {h}")
            continue
        require(all(cur["allocated"].get(i)==k for i,k in old["allocated"].items()),"Ledger shrunk or changed Kind")
        require(all(same(old[k],cur[k]) for k in ["graphId","profile","schema","valueProfile"]),"Immutable metadata changed")
        old_content={k:v for k,v in old.items() if k!="revision"}
        new_content={k:v for k,v in cur.items() if k!="revision"}
        changed=not same(old_content,new_content)
        require(type(result["changed"]) is bool and result["changed"]==changed,"Incorrect changed flag")
        require(result["graphId"]==cur["graphId"] and result["baseRevision"]==old["revision"] and result["revision"]==cur["revision"],"Mutation context inconsistent")
        require((cur["revision"]!=old["revision"])==changed,"Revision/no-op disagreement")
        require(cur["revision"]==f"r{int(old['revision'][1:])+int(changed)}","Fixture revision symbol not sequential")
        before={r["id"]:r for r in old["records"]};after={r["id"]:r for r in cur["records"]}
        if op in ("AddVertex","AddEdge"):
            i=result["value"]["id"]
            require(i not in old["allocated"] and set(after)==set(before)|{i} and set(cur["allocated"])==set(old["allocated"])|{i},"Invalid add")
            require(same(after[i],result["value"]) and all(same(after[j],v) for j,v in before.items()),"Invalid add result")
        elif op=="RemoveEntity":
            key=step["args"]["key"]; key=key["id"] if isinstance(key,dict) else key
            deleted={key}
            while True:
                nxt=deleted|{i for i,r in before.items() if r["kind"]=="edge" and (r["src"] in deleted or r["dst"] in deleted)}
                if nxt==deleted:break
                deleted=nxt
            require(set(result["value"]["deletedIds"])==deleted and len(result["value"]["deletedIds"])==len(deleted),"Incorrect cascade set")
            require(same(cur["allocated"],old["allocated"]) and set(after)==set(before)-deleted and all(same(after[j],before[j]) for j in after),"Incorrect cascade state")
        else:
            i=result["value"]["id"]
            require(set(after)==set(before) and same(cur["allocated"],old["allocated"]) and same(after[i],result["value"]),"Invalid update")
            require(all(same(after[j],v) for j,v in before.items() if j!=i),"Other record changed")
            require(all(same(before[i][k],after[i][k]) for k in before[i] if k!="attrs"),"Structure changed in attribute update")
    if not accepted:
        require(result["outcome"]=="rejected","Unknown expected outcome in P1")
        codes=result["code"] if isinstance(result["code"],list) else [result["code"]]
        require(codes and set(codes)<=ERRORS,"Unknown error code")
    elif op in READING:
        st=now[g]
        require(result["context"]=={"graphId":st["graphId"],"revision":st["revision"],"scope":{"kind":"full"},"completeness":"complete"},"Invalid read context")
        v=result["value"]; idx={r["id"]:r for r in st["records"]};args=step["args"]
        key=args.get("key");key=key.get("id") if isinstance(key,dict) else key
        if op=="GetEntity":require(same(v,idx.get(key)),"Incorrect lookup")
        elif op=="ContainsEntity":require(v is (key in idx),"Incorrect contains")
        elif op=="InspectEndpoints":require(same(v,{"source":idx[idx[key]["src"]],"destination":idx[idx[key]["dst"]]}),"Incorrect endpoints")
        elif op=="GetGraphInfo":
            require(v=={"profile":st["profile"],"valueProfile":st["valueProfile"],"schema":None,"entityCount":len(idx),"vertexCount":sum(r["kind"]=="vertex" for r in idx.values()),"edgeCount":sum(r["kind"]=="edge" for r in idx.values())},"Incorrect info projection")
        elif op in SETS:
            fil=args.get("filter",{})
            def matches(r):
                a=r["attrs"]
                return (("kind" not in fil or fil["kind"]==r["kind"]) and all(k in a and same(a[k],x) for k,x in fil.get("attrsEq",{}).items()) and all(k in a for k in fil.get("hasAttrs",[])) and all(k not in a for k in fil.get("missingAttrs",[])))
            if op=="SelectEntities": want={i for i,r in idx.items() if matches(r)}
            else:
                out=[r for r in idx.values() if r["kind"]=="edge" and r["src"]==key and matches(r)]
                inc=[r for r in idx.values() if r["kind"]=="edge" and r["dst"]==key and matches(r)]
                if op=="OutEdges":want={r["id"] for r in out}
                elif op=="InEdges":want={r["id"] for r in inc}
                else:
                    d=args["direction"];want=({r["dst"] for r in out} if d in ["out","both"] else set())|({r["src"] for r in inc} if d in ["in","both"] else set())
            require(same(v,[idx[i] for i in sorted(want)]),"Incorrect selection/adjacency")
        elif op=="Validate":require(v=={"status":"valid","violations":[],"unknownChecks":[]},"Incorrect validation projection")

def validate_suite(suite):
    require(suite["fixtureFormat"]=="agraph-conformance" and suite["fixtureVersion"]=="1.0-draft.1","Unsupported fixture version")
    cases=suite["scenarios"];require(cases and len({s["id"] for s in cases})==len(cases),"Duplicate scenario ID")
    ops=set()
    for case in cases:
        previous={};seen=set()
        for step in case["steps"]:
            sid=step["id"]
            try:
                require(sid not in seen,"Duplicate step ID");seen.add(sid);ops.add(step["op"])
                verify_transition(previous,step)
                previous=step["expect"]["states"]
            except Exception as exc:raise ValueError(f"{case['id']}/{sid}: {exc}") from exc
    require(set(suite["requiredOperations"])<=ops,"Missing required operation fixture")
    return {"scenarios":len(cases),"steps":sum(len(c["steps"]) for c in cases),"requiredOperations":len(suite["requiredOperations"]),"status":"FIXTURE VALIDATION ONLY"}

def norm_records(records):
    require(isinstance(records,list),"Records not a list")
    return sorted(records,key=lambda x:x["id"])

def evaluate(suite,trace):
    require(trace["traceFormat"]=="agraph-conformance-trace" and trace["fixtureVersion"]==suite["fixtureVersion"],"Trace version mismatch")
    require(isinstance(trace["implementation"],str) and trace["implementation"],"Missing implementation identifier")
    caps=trace["capabilities"]
    require(caps["apiVersion"]==suite["baseline"]["apiContract"],"API version mismatch")
    require(set(suite["requiredOperations"])<=set(caps["operations"]),"Missing required operation capability")
    require(set(suite["requiredProfiles"])<=set(caps["profiles"]),"Missing required profile")
    require(suite["requiredValueProfile"] in caps["valueProfiles"],"Missing portable profile")
    require(isinstance(caps["features"],list),"Missing capability declarations")
    actual={c["id"]:c for c in trace["scenarios"]}
    require(len(actual)==len(trace["scenarios"]) and set(actual)<=set(c["id"] for c in suite["scenarios"]),"Invalid trace scenario IDs")
    report=[]
    for case in suite["scenarios"]:
        cid=case["id"];a=actual.get(cid)
        absent=case.get("requiresAbsentCapability")
        present=bool(absent and (absent.removeprefix("profile:") in caps["profiles"] if absent.startswith("profile:") else absent in caps["features"]))
        if a is None:
            report.append({"id":cid,"status":"NOT RUN","reason":"No target trace"});continue
        if a.get("status")=="N/A":
            report.append({"id":cid,"status":"N/A" if present and not a.get("steps") else "FAIL","reason":"Absence test not applicable" if present and not a.get("steps") else "Invalid skip"});continue
        if a.get("status")=="NOT RUN":
            report.append({"id":cid,"status":"NOT RUN","reason":a.get("reason","Adapter did not execute")});continue
        tokens={} # graph handle -> expected symbolic label -> actual opaque token
        try:
            require(not present,"Absence test applies only to undeclared capability")
            require(a.get("status")=="executed","Expected actual executed trace")
            require(len(a["steps"])==len(case["steps"]),"Wrong step count")
            for step,obs in zip(case["steps"],a["steps"]):
                sid=step["id"]
                require(obs["id"]==sid,f"{sid}: wrong step ID")
                ex=step["expect"];cur=copy.deepcopy(obs["states"])
                require(set(cur)==set(ex["states"]),f"{sid}: wrong Graph handles")
                for h,st in cur.items():
                    sym=ex["states"][h]["revision"]; raw=st["revision"]
                    require(isinstance(raw,str) and bool(raw),f"{sid}: invalid Revision token")
                    known=tokens.setdefault(h,{})
                    if sym in known:require(raw==known[sym],f"{sid}: Revision should be unchanged")
                    else:
                        require(raw not in known.values(),f"{sid}: reused Revision token")
                        known[sym]=raw
                    st["revision"]=sym;st["records"]=norm_records(st["records"])
                require(same(cur,ex["states"]),f"{sid}: committed state mismatch")
                out=copy.deepcopy(obs["result"]);want=ex["result"];g=step["graph"]
                if out.get("outcome")=="rejected":
                    code=want.get("code")
                    require(want["outcome"]=="rejected" and (out.get("code") in code if isinstance(code,list) else out.get("code")==code),f"{sid}: error mismatch")
                    # Only logical outcome/code are common machine contract. Diagnostics allowed.
                    continue
                if "context" in want:
                    raw=out["context"]["revision"]
                    sym=want["context"]["revision"]
                    require(tokens[g][sym]==raw,f"{sid}: ReadResult revision mismatch")
                    out["context"]["revision"]=sym
                if "baseRevision" in want:
                    for f in ("baseRevision","revision"):
                        sym=want[f];require(tokens[g][sym]==out[f],f"{sid}: MutationResult {f} mismatch");out[f]=sym
                if step["op"] in SETS and step["args"].get("order")!="id-asc":out["value"]=norm_records(out["value"])
                if step["op"]=="RemoveEntity" and out.get("outcome")=="accepted":out["value"]["deletedIds"]=sorted(out["value"]["deletedIds"])
                require(same(out,want),f"{sid}: result mismatch")
            report.append({"id":cid,"status":"PASS"})
        except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:report.append({"id":cid,"status":"FAIL","reason":str(exc)})
    counts=dict(Counter(x["status"] for x in report))
    return {"implementation":trace["implementation"],"counts":counts,"releaseGate":not counts.get("FAIL") and not counts.get("NOT RUN"),"scenarios":report}

def synthetic(suite):
    """Self-test only. Deliberately fabricated trace used to test checker, never a target result."""
    out={"traceFormat":"agraph-conformance-trace","fixtureVersion":suite["fixtureVersion"],"implementation":"SYNTHETIC CHECKER SELF-TEST ONLY","capabilities":{"apiVersion":suite["baseline"]["apiContract"],"operations":suite["requiredOperations"],"profiles":suite["requiredProfiles"],"valueProfiles":[suite["requiredValueProfile"]],"features":[]},"scenarios":[]}
    for case in suite["scenarios"]:
        a={"id":case["id"],"status":"executed","steps":[]};out["scenarios"].append(a)
        for step in case["steps"]:
            obs={"id":step["id"],**copy.deepcopy(step["expect"])}
            for h,st in obs["states"].items():st["revision"]=f"token-{h}-{st['revision']}"
            r=obs["result"];g=step["graph"]
            if "context" in r:r["context"]["revision"]=f"token-{g}-{r['context']['revision']}"
            for f in ("baseRevision","revision"):
                if f in r:r[f]=f"token-{g}-{r[f]}"
            if isinstance(r.get("code"),list):r["code"]=r["code"][0]
            a["steps"].append(obs)
    return out

def selftest(suite):
    test=synthetic(suite)
    require(evaluate(suite,test)["releaseGate"],"Synthetic matching trace failed")
    # Different state even though results and later/final state match.
    bad=copy.deepcopy(test);bad["scenarios"][16]["steps"][3]["states"]["g"]["records"][0]["attrs"]["corrupt"]=True
    require(not evaluate(suite,bad)["releaseGate"],"Intermediate corruption undetected")
    # Wrong error code
    bad=copy.deepcopy(test);step=next(t for c in bad["scenarios"] for t in c["steps"] if t["result"]["outcome"]=="rejected");step["result"]["code"]="INTERNAL_ERROR"
    require(not evaluate(suite,bad)["releaseGate"],"Wrong error undetected")
    # Missing case
    bad=copy.deepcopy(test);bad["scenarios"].pop()
    require(evaluate(suite,bad)["counts"].get("NOT RUN")==1,"Missing trace misclassified")
    # Illegally skip required case.
    bad=copy.deepcopy(test);bad["scenarios"][0]={"id":"CT-001","status":"N/A"}
    require(evaluate(suite,bad)["counts"].get("FAIL")==1,"Invalid N/A undetected")
    # Legitimately skip absence-only case.
    bad=copy.deepcopy(test);bad["capabilities"]["features"].append("reconnect-edge")
    bad["scenarios"][45]={"id":"CT-046","status":"N/A"}
    require(evaluate(suite,bad)["counts"].get("N/A")==1,"Legitimate N/A misclassified")
    # Reused token and unexpected ledger change.
    bad=copy.deepcopy(test);bad["scenarios"][5]["steps"][2]["states"]["g"]["revision"]="token-g-r1"
    require(not evaluate(suite,bad)["releaseGate"],"Reused revision undetected")
    bad=copy.deepcopy(test);bad["scenarios"][5]["steps"][4]["states"]["g"]["allocated"].pop("A")
    require(not evaluate(suite,bad)["releaseGate"],"Ledger loss undetected")
    # Wrong read revision; scalar type difference.
    bad=copy.deepcopy(test);step=next(t for c in bad["scenarios"] for t in c["steps"] if "context" in t["result"]);step["result"]["context"]["revision"]="wrong"
    require(not evaluate(suite,bad)["releaseGate"],"Read revision undetected")
    require(not same(True,1) and not same([1,2],[2,1]),"Value comparison broken")
    return {"checkerSelfTests":10,"status":"PASS (synthetic checker tests only; no AGraph target executed)"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixtures",default=str(DEFAULT))
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--trace",action="append",default=[],help="Actual target trace JSON; multiple traces may be supplied")
    p.add_argument("--run-adapter",nargs=argparse.REMAINDER,help="Command, arguments; runner appends fixture path; stdout must be trace JSON")
    p.add_argument("--report",help="Optional output JSON report path")
    args=p.parse_args()
    try:
        suite=load(args.fixtures);result={"validation":validate_suite(suite),"targets":[]}
        if args.self_test:result["selfTest"]=selftest(suite)
        for path in args.trace:result["targets"].append(evaluate(suite,load(path)))
        if args.run_adapter:
            proc=subprocess.run([*args.run_adapter,str(pathlib.Path(args.fixtures).resolve())],capture_output=True,text=True,timeout=300,check=True)
            result["targets"].append(evaluate(suite,json.loads(proc.stdout,object_pairs_hook=no_duplicates)))
        result["crossLanguageGate"]=False
        # One passing target alone is not cross-language conformance. Distinct target roles are
        # checked by the CI configuration; labels cannot prove real implementation identity.
        if len(result["targets"])<2:result["crossLanguageReason"]="Both Python and JavaScript real-target traces required"
        else:
            result["crossLanguageGate"]=all(t["releaseGate"] for t in result["targets"]) and len({t["implementation"] for t in result["targets"]})>=2
            result["crossLanguageReason"]="Trace comparison only; CI must establish distinct Python and JS target provenance"
        if not result["targets"]:result["targetStatus"]="NOT RUN"
        text=json.dumps(result,ensure_ascii=True,indent=2);print(text)
        if args.report:pathlib.Path(args.report).write_text(text+"\n",encoding="utf8")
        return 1 if any(not t["releaseGate"] for t in result["targets"]) else 0
    except (ValueError,KeyError,TypeError,subprocess.SubprocessError,OSError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr);return 2
if __name__=="__main__":
    raise SystemExit(main())
