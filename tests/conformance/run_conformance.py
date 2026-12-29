"""Run both real P1 targets and the independent checker; retain raw evidence."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "tests" / "conformance"
FIXTURE = KIT / "AGRAPH_CORE_TEST_FIXTURES.json"
SOURCES = (
    "python/agraph.py", "javascript/agraph.mjs",
    "tests/structural.py", "tests/structural.mjs", "tests/id_allocation.py", "tests/id_allocation.mjs",
    "tests/core.py", "tests/core.mjs", "tests/conformance/python_adapter.py",
    "tests/conformance/js_adapter.mjs", "tests/conformance/structural_smoke.py",
    "tests/conformance/check_conformance.py", "tests/conformance/run_conformance.py",
    "tests/conformance/AGRAPH_CORE_TEST_FIXTURES.json",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, *, output=None):
    print("+", " ".join(map(str, argv)), flush=True)
    if output is None:
        subprocess.run(argv, cwd=ROOT, check=True)
    else:
        with output.open("wb") as file:
            subprocess.run(argv, cwd=ROOT, stdout=file, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="node", help="Node executable (absolute path if not on PATH)")
    parser.add_argument("--output", type=Path, help="Evidence directory; defaults to a new temporary directory")
    args = parser.parse_args()
    out = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix="agraph-p1-"))
    out.mkdir(parents=True, exist_ok=True)
    python = [sys.executable, "-B"]
    node = args.node
    before = {p: digest(ROOT / p) for p in SOURCES}
    commands = (
        ("python-structural", [*python, "tests/structural.py"]),
        ("javascript-structural", [node, "tests/structural.mjs"]),
        ("python-id-allocation", [*python, "tests/id_allocation.py", "-v"]),
        ("javascript-id-allocation", [node, "--test", "tests/id_allocation.mjs"]),
        ("python-core", [*python, "tests/core.py", "-v"]),
        ("javascript-core", [node, "--test", "tests/core.mjs"]),
        ("structural-smoke", [*python, "tests/conformance/structural_smoke.py", node]),
    )
    for name, argv in commands:
        print(f"Running {name}", flush=True)
        command(argv)
    py_trace, js_trace = out / "python-trace.json", out / "js-trace.json"
    report = out / "report.json"
    command([*python, str(KIT / "python_adapter.py"), str(FIXTURE)], output=py_trace)
    command([node, str(KIT / "js_adapter.mjs"), str(FIXTURE)], output=js_trace)
    command([*python, str(KIT / "check_conformance.py"), "--self-test", "--trace", str(py_trace),
             "--trace", str(js_trace), "--report", str(report)], output=out / "checker-stdout.json")
    result = json.loads(report.read_text(encoding="utf-8"))
    py, js = (json.loads(path.read_text(encoding="utf-8")) for path in (py_trace, js_trace))
    if (not result["crossLanguageGate"] or result["validation"]["scenarios"] != 56
            or result["validation"]["steps"] != 441
            or py["implementation"] != "python-agraph-p1" or js["implementation"] != "javascript-agraph-p1"
            or any(t["counts"] != {"PASS": 56} for t in result["targets"])):
        raise RuntimeError("P1 gate did not pass on both actual target traces")
    after = {p: digest(ROOT / p) for p in SOURCES}
    if before != after:
        raise RuntimeError("Source files changed during the run")
    manifest = {
        "python": sys.version.split()[0],
        "node": subprocess.check_output([node, "--version"], text=True).strip(),
        "platform": sys.platform,
        "targetCommands": {"python": "python -B tests/conformance/python_adapter.py",
                           "javascript": "node tests/conformance/js_adapter.mjs"},
        "sourceSha256": before,
        "artifactSha256": {path.name: digest(path) for path in (py_trace, js_trace, report)},
        "supplementalCommandsPassed": [name for name, _ in commands],
        "crossLanguageGate": result["crossLanguageGate"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"P1: 56 scenarios / 441 steps per language; crossLanguageGate=true. Evidence: {out}")


if __name__ == "__main__":
    main()
