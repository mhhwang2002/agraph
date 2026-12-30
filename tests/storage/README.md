# P5 Storage Adapter tests

From the repository root:

```powershell
python -B tests/storage/test_storage.py -v
python -B tests/phase4/run_phase4.py --output phase5-regression
```

The first suite exercises the real storage orchestration and existing P4 validation with an independent transactional **test double**. It does not use MongoDB, PyMongo, or BSON. Actual Node.js decoding is executed for a partial observation.

For a **disposable, authorized development MongoDB replica set**, install the optional driver and set the URI:

```powershell
python -m pip install -r requirements-mongo.txt
$env:AGRAPH_MONGO_URI = "mongodb://localhost:27017/?replicaSet=rs0"
python -B tests/storage/mongo_integration.py
```

The runner creates and drops only a fresh random test database. The account needs permission to provision collections/indexes and drop that disposable database. It does not use the DB name from the URI. Do not use production infrastructure. Never commit credentials. Unset URI yields exit 2 (NOT RUN), not success. A standalone MongoDB is rejected by the adapter.

See [P5 review](../../docs/P5_STORAGE_IMPLEMENTATION_kr.md) and [RUN-010](../../docs/TEST_REPORT.md#run-010).

## Isolated actual server and crash/restart (Linux)

With an official MongoDB Community binary that runs in the environment:

```bash
python -m pip install -r requirements-mongo.txt
python -B tests/storage/run_local_replica_set.py --mongod /path/to/mongod --output ./new-run-dir
```

The output directory must not exist. The launcher creates a fresh local data directory, starts a single-member replica set bound only to 127.0.0.1, checks the server PID against its child process, executes the integration suite, and deliberately kills **only its own test server** while a separate worker holds a real uncommitted transaction. It restarts the same data path, validates committed state and discarded tentative writes, and terminates its child processes. The output contains disposable data and logs; do not commit it. Node.js is needed for client decoding.

Real gate RUN-011 passed on MongoDB 7.0.50 and PyMongo 4.20.3 (37 integration + 6 crash checks). MongoDB 8.0.40 failed to start in the Cloud environment due to missing sysfs. Multi-member failover and production deployment are outside this test.

## P5-05 physical layout performance (Linux)

```bash
python -B tests/storage/benchmark_layouts.py --mongod /path/to/mongod \
  --output ./new-bench-dir --players 20 100 300 --repeats 6 --reads 3 --raw-reads 24
```

The benchmark starts and shuts down its own real single-member replica set,
validates its process ID, and uses only random disposable databases on this
server. A deterministic untyped sports graph has n players, 2n matches and
4n PlayedIn edges (7n total entities). B and C receive the same logical IDs,
attributes and commands. A batch initial create and one attribute update are
measured separately from full, entity and partial AGraph observations. Direct
MongoDB point, outgoing-edge, vertex scan and all-record transfer timings are
diagnostics, not public AGraph API calls. The runner verifies each returned
result and the equality of initial/updated checkpoint hashes across each
layout and repetition. Each trial retains per-call timings, explain statistics
and per-collection collStats after fsync. Provisioning, result validation,
warm-ups and statistics are outside timed sections. The JSON summary reports
median of trial medians, observed trial ranges, and median paired C/B ratios.
Use a new output directory outside Git.

## RUN-013: Query Pushdown

```bash
python -B tests/storage/test_pushdown.py -v
python -B tests/storage/benchmark_pushdown.py --mongod /path/to/mongod --output ./new-benchmark-dir --players 20 100 300 --repeats 5
```

Default verified is unchanged. Explicit indexed mode trusts committed DB state and validates only touched scope. See [report](../../docs/P5_QUERY_PUSHDOWN_kr.md) and [raw measurements](P5_RUN_013_REPORT.json).
