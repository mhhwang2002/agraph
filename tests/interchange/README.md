# P2 Portable Interchange tests

Run from the repository root with Python 3.12+ and Node.js 24.

```sh
python -B tests/interchange/run_interchange.py
python -B tests/interchange/run_interchange.py --output /path/to/evidence
python -B tests/conformance/run_conformance.py
```

- `fixtures.json`: 84 shared wire inputs (22 acceptable; 62 expected rejects).
  Inputs are raw JSON strings or hex-encoded UTF-8 bytes, so duplicate keys,
  escapes, numeric spelling, malformed UTF-8, etc. are not normalized by the
  test transport. Expectations are separate from input; the targets do not
  read expectations when decoding.
- `python_target.py`, `js_target.mjs`: execute the actual codecs, build a
  live native graph independently, and check native types, detached snapshots,
  retired/never allocated IDs, no writable restore and hostile values.
- `run_interchange.py`: independent comparison against expected values
  (including bool/number distinction); forwards actual accepted outputs to
  the opposite runtime and back. 24 round trips per direction. Exit nonzero
  on mismatch; optional evidence directory contains raw target and hop outputs.
  Source and evidence SHA-256 are recorded in the report.
- `P2_RUN_004_REPORT.json`: executed P2 verification snapshot.
  `P1_REGRESSION_MANIFEST.json`: P1 regression execution after codec changes.

## Scope

IF-T01–17: applicable untyped full/checkpoint codecs, strict grammar and
values; IF-T18: checkpoint ledger round-trip, not writable restore;
IF-T19: read-only import; IF-T26–27: issuer and capability rejection, not
durable authority freshness; IF-T28–29: mixed values, native rejection and
resource limit. IF-T20–25 and IF-T30 require later partial/delta capabilities.
Browser, Windows, MongoDB, authenticated restore and production operation
are not certified. No expected byte-for-byte canonical string comparison.
