"""Incremental checks only. Never use this script as a P1 release gate."""
import json
import subprocess
import sys
from pathlib import Path

import check_conformance as checker

ROOT = Path(__file__).resolve().parent
suite = checker.load(ROOT / "AGRAPH_CORE_TEST_FIXTURES.json")
checker.validate_suite(suite)
targets = {"python": [sys.executable, "-B", "python_adapter.py"],
           "javascript": [sys.argv[1] if len(sys.argv) > 1 else "node", "js_adapter.mjs"]}
for language, command in targets.items():
    count = 0
    selected = {f"CT-{i:03d}" for i in range(1, 14)}
    cases = [case for case in suite["scenarios"] if case["id"] in selected]
    assert {case["id"] for case in cases} == selected
    for case in cases:
        # Capability reporting is deferred until the full operation set exists.
        steps = [s for s in case["steps"] if s["op"] != "DescribeCapabilities"]
        inputs = [{k: s[k] for k in ("id", "op", "graph", "args")} for s in steps]
        raw = subprocess.check_output(command, cwd=ROOT, input=json.dumps(inputs).encode())
        tokens = {}
        for step, actual in zip(steps, json.loads(raw), strict=True):
            expected = dict(step["expect"])
            for handle, state in actual["states"].items():
                label = expected["states"][handle]["revision"]
                mapping = tokens.setdefault(handle, {})
                token = state["revision"]
                if not token or mapping.setdefault(token, label) != label or len(set(mapping.values())) != len(mapping):
                    raise AssertionError("Revision mismatch")
                state["revision"] = label
                state["records"] = checker.norm_records(state["records"])
            result = actual["result"]
            if "context" in result:
                ctx = result["context"]
                ctx["revision"] = tokens[step["graph"]][ctx["revision"]]
            for key in ("baseRevision", "revision"):
                if key in result:
                    result[key] = tokens[step["graph"]][result[key]]
            if isinstance(expected["result"].get("code"), list):
                if result.get("code") in expected["result"]["code"]:
                    expected["result"] = dict(expected["result"], code=result["code"])
            if actual.pop("id") != step["id"] or not checker.same(actual, expected):
                raise AssertionError((language, case["id"], step["id"], actual, expected))
            count += 1
    print(language, count, "structural steps passed")

