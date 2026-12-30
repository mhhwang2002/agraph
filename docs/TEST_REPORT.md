# AGraph 테스트 보고서

최신 항목을 위에 추가한다. 날짜, 브랜치 또는 커밋, 변경 범위, 재현 명령, 관찰 결과, 미검증 범위와 후속 문제를 기록한다.

## RUN-013

2026-12-29 · phase-5 기준 1c6e1c1 · 실제 MongoDB 7.0.50 / PyMongo 4.20.3, single member localhost. 58 실제 semantic checks (snapshot during commit/layout switch, typed/Node, closure, filters, touched ledger), 6 fresh DB × 4 read operations × 5 paired samples × 2 modes = 240 timed API calls, 120 paired parity PASS, no mutation/checkpoint equality, clean server exit. 12 기존 + 9 신규 Test Double PASS, P1/P2/P4 6 gates 및 crossLanguageGate PASS.

[측정 결과 및 재현 명령](P5_QUERY_PUSHDOWN_kr.md), [raw data](../tests/storage/P5_RUN_013_REPORT.json). 이전 RUN-012 대비 default full 검증 동작 유지, indexed 명시적 trust boundary. 초기 일부 Cloud 측정 중 회귀 동시 실행; production scale/cold/concurrency 및 write overhead NOT RUN.

## RUN-012

2026-12-29 · Cloud phase-5 기준 5aa105e · 7.0.50 real localhost replica set · PyMongo 4.20.3 · Python 3.12.16. RUN-011의 검증된 공식 binary 재사용. 새 실제 test replica set 구동/종료. 3 sizes, 6 paired trials per size, 36 trials, 2,340 measured calls. 모든 초기 및 갱신 logical checkpoint digest 일치, API/Raw 결과 및 physical collection count 검증 PASS, server exit 0.

| Entity | Create B/C | Update B/C | Full B/C | Entity B/C | Partial B/C |
|---:|---:|---:|---:|---:|---:|
| 140 | 441.93 / 507.56 | 181.68 / 195.10 | 142.64 / 114.54 | 148.70 / 125.28 | 158.63 / 152.89 |
| 700 | 2,337.76 / 2,106.57 | 776.96 / 815.58 | 495.48 / 569.93 | 600.81 / 676.96 | 580.67 / 575.68 |
| 2100 | 5,478.64 / 7,128.68 | 2,766.40 / 3,022.18 | 1,819.64 / 1,395.31 | 2,208.44 / 1,860.09 | 2,194.30 / 2,078.06 |

단위 ms. 상세 raw 쿼리, storage, paired ratios, explain 및 범위는 [P5 성능 비교](P5_LAYOUT_BC_BENCHMARK_kr.md). [RUN-012 data 및 source SHA](../tests/storage/P5_RUN_012_REPORT.json). 실측 성능 비교 완료, absolute performance gate를 정하지 않았다. Query pushdown, 운영 성능, 대형/typed workload, 분산 및 보안 gate 미검증. 기존 Test Double 단위 테스트 12/12 PASS (python -B tests/storage/test_storage.py -v); Core 변경 없음.

## RUN-011

2026-12-29 · Cloud phase-5 기준 76baf3d · Debian 13 Linux / Python 3.12.16 / Node 24.24.0 / PyMongo 4.20.3 · MongoDB Community 7.0.50(Debian 12 x64 공식 tarball, vendor SHA-256 검증). MongoDB 8.0.40은 /sys 부재로 tcmalloc 초기화 시 exit 134; 실제 8.0 검증은 NOT RUN. 다른 DB/서비스 연결 없음.

```bash
python -m pip install -r requirements-mongo.txt
python -B tests/storage/run_local_replica_set.py --mongod /path/to/mongod --output ./new-run-dir
python -B tests/storage/test_storage.py -v
python -B tests/phase4/run_phase4.py --output phase5-regression
```

| 검사 | 실제 결과 |
|---|---|
| Replica Set 초기화 / PRIMARY | 단일 member / PASS |
| B/C typed demo 및 저장/복원, BSON 및 physical index/ledger | PASS; 실제 MongoDB |
| Duplicate Edge, numeric equality, schema, graph-local scope 및 no-op | PASS; 실제 MongoDB |
| Partial closure 및 JS decode | PASS; 실제 MongoDB → Python → Node |
| 실제 transaction 강제 abort와 재시도 | PASS |
| 실제 여섯 동시 writer / revision CAS | 1 commit, 5 REVISION_CONFLICT |
| Retired ID 손실 감지 / ledger 미노출 | PASS |
| Commit 이전 mongod SIGKILL / 같은 dbpath 재시작 | 6 checks PASS; committed checkpoint 보존, 미확정 데이터 미노출/제거, never-committed IDs 재할당 가능 |
| 합계 | **37 integration checks + 6 crash/restart checks = 43/43 PASS**, 종료 코드 0 |
| Memory tests / P1~P4 regression | 12/12 및 여섯 gate PASS |

[RUN-011 JSON 결과](../tests/storage/P5_RUN_011_REPORT.json). 이 결과는 single-member actual development gate이다. 장애 재시작은 실제 server process 강제 종료(-9)이며 마지막 server 정상 종료 0. Production HA(여러 member/서로 다른 host), network partition, commit acknowledgement 유실/unknown outcome, sharded topology, MongoDB 8.0, 대규모 성능 및 운영 보안은 이번에 검증하지 않았다. 테스트 전용 서버는 종료했다.

## RUN-010

2026-12-29 · Cloud phase-5 (P4 mirror 5512c77 기준) · Linux / Python 3.12.16 / Node.js 24.24.0.

```powershell
python -B tests/storage/test_storage.py -v
python -B tests/phase4/run_phase4.py --output phase5-regression
python -B tests/storage/mongo_integration.py
```

| 검사 | 결과 |
|---|---|
| Storage Adapter semantic tests | 12/12 PASS; transactional memory Test Double + 실제 Node partial decode |
| P1 structural | 56 scenarios / 441 steps per runtime PASS |
| P2 interchange | 84 cases / 24 round trips per direction PASS |
| P4 Schema | 127 cases per runtime PASS |
| P4 Tx | 33 scenarios / 223 steps per runtime PASS |
| P4 Migration | 28 scenarios / 178 steps / 24 wire cases per runtime PASS |
| P4 Query | 113 cases per runtime / 21 round trips per direction PASS |
| 실제 MongoDB integration | NOT RUN; URI 없음 (exit 2); PyMongo/mongod/Docker 없음 |

기존 integrated gate crossLanguageGate=true, sourceUnchanged=true. [RUN-010 결과 및 SHA](../tests/storage/P5_RUN_010_REPORT.json). Test Double은 copy-on-write 및 lock을 사용하므로 실제 PyMongo session, BSON, unique index, write concern, rollback, driver retry, primary failover 및 DB 경쟁을 직접 검증한 것이 아니다. 8개 경쟁 요청에 하나의 성공/일곱 conflict는 Test Double 결과이다. P5 MongoDB deployment gate는 false. 실제 DB 필요.


## RUN-009

2026-12-29 · Cloud phase-4 · 기준 P4-05 `5254da0` · Linux / Python 3.12.16 / Node.js 24.24.0.

```powershell
python -B tests/phase4/run_phase4.py --output phase4-evidence
```

| Gate | Python | JavaScript |
|---|---:|---:|
| P1 scenarios / steps | 56/56 · 441/441 | 56/56 · 441/441 |
| P2 fixtures / native exports / round trips per route | 84/84 · 2/2 · 24/24 | 84/84 · 2/2 · 24/24 |
| P4-01~03 Schema | 127/127 | 127/127 |
| P4-04 Tx scenarios / steps | 33/33 · 223/223 | 33/33 · 223/223 |
| P4-05 migration scenarios / steps / typed wire | 28/28 · 178/178 · 24/24 | 28/28 · 178/178 · 24/24 |
| P4-05 native exports / round trips per route | 2/2 · 6/6 | 2/2 · 6/6 |
| P4-06 query (70 success / 43 expected errors) | 113/113 | 113/113 |
| P4-06 native exports / round trips per route | 5/5 · 21/21 | 5/5 · 21/21 |

모든 suite exit code 0 / crossLanguageGate=true, P4-07 integrated crossLanguageGate=true, sourceUnchanged=true. 숫자는 다른 suite의 서로 다른 단위이며 전체 372 source register 수와 동일하지 않다. [P4-07 report/source SHA](../tests/phase4/P4_RUN_009_REPORT.json) 및 [P4-06 report/trace SHA](../tests/query/P4_RUN_009_QUERY_REPORT.json). 기존 P1/P2/P4-01~05 fixture 및 checker 보존. 113 공통 입력의 expected 결과와 full normalized trace, 각 방향 21 성공적인 wire round trip, 실제 권위 Graph의 단일 Revision read isolation 및 native guard 검증. Synthetic GetRankPoint demo-2 full 38, singles 7, doubles 13 record exact match. 실제 Match 결과/Ranking 계산은 검증하지 않았다.

**미검증:** Windows/Browser 실제 실행, SOCS, MongoDB B/C 및 DB 트랜잭션/restore, 분산 delta/sync, production authorization, history/recovery, 대규모 경로/Query 성능, 실제 업무 규칙 및 ranking. Initial reference gate이며 운영 릴리스 인증이 아니다. 다음 P5.

## RUN-008

2026-12-29 · Cloud mirror phase-4 · Linux / Python 3.12.16 / Node.js 24.24.0 · P4-05a~e.

```sh
python -B tests/migration/run_migration.py --output migration-evidence
python -B tests/transaction/run_transaction.py --output transaction-regression
python -B tests/schema/run_schema.py --output schema-regression
python -B tests/interchange/run_interchange.py --output interchange-regression
python -B tests/conformance/run_conformance.py --output core-regression
```

| 범위 | Python | JavaScript |
|---|---:|---:|
| P4-05 common scenarios / steps | 28/28 · 178/178 | 28/28 · 178/178 |
| P4-05 typed wire cases | 24/24 | 24/24 |
| Native typed exports / round-trips each route | 2/2 · 6/6 | 2/2 · 6/6 |
| Native guards | PASS | PASS |
| P4-04 Tx scenarios / steps | 33/33 · 223/223 | 33/33 · 223/223 |
| P4-01~03 Schema | 127/127 | 127/127 |
| P1 scenarios / steps | 56/56 · 441/441 | 56/56 · 441/441 |
| P2 fixtures / native exports / round-trips each route | 84/84 · 2/2 · 24/24 | 84/84 · 2/2 · 24/24 |

모든 명령 종료 code 0; 모든 crossLanguageGate=true. [RUN-008 source/trace SHA](../tests/migration/P4_RUN_008_REPORT.json). 기존 fixture/checker 변경 없음. ChangeType 정책/Kind/whitelist/no-default, endpoint / Edge-to-Edge / duplicate / cardinality / pair constraints, old/new mapping 및 rollback, metadata-only commit, stale tx, local contract pin, immutable schema decoder와 read-only snapshot 검증. Native GetRankPoint demo-2 38 records exact equality; retired ID 1개 추가한 checkpoint 포함. Registry reference 및 embedded payload 양방향 round-trip. Coverage는 [tests/migration/README.md](../tests/migration/README.md).

**미검증:** Partial/delta, DB/분산 원자성, durable writable restore 및 registry identity trust across processes, actual Windows/Browser, domain scoring/ranking, auth, audit/recovery, bulk migration 성능. P3 SOCS 변경 없음.

## RUN-007

2026-12-29 · Cloud mirror phase-4 · Linux / Python 3.12.16 / Node.js 24.24.0 · P4-04a~f.

```sh
python -B tests/transaction/run_transaction.py --output transaction-evidence
python -B tests/conformance/run_conformance.py --output p1-regression
python -B tests/interchange/run_interchange.py --output p2-regression
python -B tests/schema/run_schema.py --output schema-regression
```

| 범위 | Python | JavaScript |
|---|---:|---:|
| P4-04 공통 Transaction 사례 | 33/33 | 33/33 |
| P4-04 단계 | 223/223 | 223/223 |
| Native isolation/reentry guards | PASS | PASS |
| P4-01~03 Schema | 127/127 | 127/127 |
| P1 scenarios / steps | 56/56 · 441/441 | 56/56 · 441/441 |
| P2 fixtures / native exports | 84/84 · 2/2 | 84/84 · 2/2 |
| P2 양방향 roundtrip | 24/24 | 24/24 |

모든 Gate true, 명령 종료 code 0. [P4-04 report 및 source/trace SHA](../tests/transaction/P4_RUN_007_REPORT.json). 후보 read isolation과 fail-fast·OCC·no-op·retired/provisional ledger, defaults/Type/activation, 직접 mutation의 atomic rejection, Singles/Doubles의 실제 최종 후보 및 demo-2 38 records를 검증했다. 새 fixture의 E008 기존 rankingPoint가 1200임을 첫 실행에서 확인하여 default-induced duplicate 입력을 E015 (0점)로 수정했고 39-3=36 생존 수의 수기 산술 오류를 정정했다. 구현 오류 코드 및 기존 fixture는 변경하지 않았다. 이후 전체 재실행 PASS. 두 native guards 및 완전 normalized trace 비교 PASS.

**미검증:** explicit ChangeType/schema migration/typed interchange, Partial Query, real Windows/Browser, MongoDB, 다중 스레드 및 분산 동시성, 점수 업무 규칙/Ranking, 인가/이력/복구. [범위](../tests/transaction/README.md).

## RUN-006

2026-12-29 · Cloud mirror `phase-4` · 승인 P2 GitHub [eb6ba1b](https://github.com/mhhwang2002/agraph/commit/eb6ba1bcbfe87f839d81477f6b9377889596c150) · Linux, Python 3.12.16, Node.js 24.24.0.

```sh
python -B tests/schema/run_schema.py --output schema-evidence
python -B tests/conformance/run_conformance.py --output p1-regression
python -B tests/interchange/run_interchange.py --output p2-regression
```

| 범위 | Python | JavaScript |
|---|---:|---:|
| Compile (정상 및 Reject) | 53/53 | 53/53 |
| Full validation / Core Reject | 63/63 | 63/63 |
| Default materialization (격리 포함) | 10/10 | 10/10 |
| Registry publication/resolve multi-step | 1/1 | 1/1 |
| **P4 공통 사례** | **127/127** | **127/127** |
| Direct native guards | PASS | PASS |
| P1 전체 scenario / step | 56/56 · 441/441 | 56/56 · 441/441 |
| P2 공통 사례 및 native exports | 84/84 · 2/2 | 84/84 · 2/2 |

P4 `crossLanguageGate=true`: 원문 demo-2 Schema 14 types, 8 cardinality, 4 pair rule, 38 entities. 두 실제 target은 기대값 없이 case inputs만 받아 실행. 전체 normalized 결과와 독립 기대값을 사후 대조한다. 검증 전후 checkpoint 비교로 read-only (records, revision, ledger) 확인. 실제 Core를 사용한 독립 후보에서 Singles/Doubles, Edge-to-Edge, type/required/value/endpoint/cardinality/pair, 삭제 후 생존 constraint, default 유도 Core duplicate, UTF-8, prototype key, Unicode, nested value, exact integer/Float64/DateTime, registry conflict/resolve를 검사한다. P2 양방향 24/24 회귀 통과. P1/P2의 원본 fixture/checker는 변경하지 않았다. [결과 및 소스/증거 SHA](../tests/schema/P4_RUN_006_REPORT.json), [test scope](../tests/schema/README.md).

**미검증 및 한계:** 실제 active schema, domain constraint commit 거부, atomic transaction/rollback/OCC, ChangeType/migration, typed graph interchange, partial/unknown, 도메인 점수 완전성/유효성 및 Ranking, MongoDB, Windows/Browser, 자원 성능 및 운영 보안. Invalid candidate는 별도 untyped Graph에서 검사했으므로 실제 권위 commit 거부를 입증하지 않는다. P3 후보 검증은 이전 RUN-005이며 이번 브랜치와 무관하다.


## RUN-004

2026-12-29 · Cloud mirror `phase-2` · 실제 GitHub P1 기준 [f18549f](https://github.com/mhhwang2002/agraph/commit/f18549fd794da420650d680fa7870e76151f4c84) · Linux, Python 3.12.16, Node.js 24.24.0 · P2 변경 Push 전.

```sh
python -B tests/interchange/run_interchange.py --output /path/to/p2-evidence
python -B tests/conformance/run_conformance.py --output /path/to/p1-regression
```

| 검증 | Python | JavaScript |
|---|---:|---:|
| P2 공통 정상 입력 | 22/22 | 22/22 |
| P2 잘못된 입력 및 명시 비지원 Reject | 62/62 | 62/62 |
| P2 합계 | **84/84** | **84/84** |
| 실제 Native AGraph Full Graph/Checkpoint export | 2/2 | 2/2 |
| Native 값, alias, ID 미재사용, Graph registry 및 rollback-only ID guard | PASS | PASS |
| P1 전체 scenario 회귀 | 56/56 | 56/56 |
| P1 전체 step 회귀 | 441/441 | 441/441 |

Python→JS→Python 24/24, JS→Python→JS 24/24: 양 방향 경로는 실제 runtime의 encoder output을 다음 runtime 입력으로 전달한다. 22개 정상 fixture와 Native Core export 2개를 각각 독립 기대값과 비교했다. 단순 byte equality가 아니라 타입과 값 및 배열 순서를 구별하는 JSON semantic comparison이다. 두 runtime의 공통 P2 gate와 P1 전체 gate 모두 true. Native Checkpoint에는 old vertex와 old-edge의 retired Ledger가 남고 실패한 never ID는 없다. Snapshot에서 Authority mutation은 불가능하고 동일 Graph의 live authority는 변경되지 않는다. JS Node의 Proxy/accessor 거부 및 두 언어의 크기 제한도 검사했다.

증거: [RUN-004 결과 및 SHA-256](../tests/interchange/P2_RUN_004_REPORT.json), [P1 회귀 manifest](../tests/interchange/P1_REGRESSION_MANIFEST.json), [fixture/runner 설명](../tests/interchange/README.md). Runner는 --output에서 두 actual 결과와 양방향 raw hops를 보존한다. Fixture 또는 P1 checker 기대값을 통과 목적으로 수정하지 않았다. P2 fixture는 이번 단계의 신규 자료다.

미검증: 권위 writable restore 자체, 전체 이론 register, Schema/partial/delta, MongoDB, SOCS, Windows/Browser, 대규모 성능 및 운영 보안. IF-T18은 retired Ledger 보존까지, IF-T26은 issuer 문법/순서까지, IF-T27은 지원되지 않는 capability 거부까지 검증했다. 역사적 권위 연속성은 구조 검사로 증명하지 않는다.

## RUN-003

2026-12-29 · phase-1 · 원격 기준 Commit `ce395d4498bf4cbec7e1c5dc4a2fb748e5046c24`의 Blob SHA 대조 Cloud 사본 · Linux, Python 3.12.16, Node.js 24.24.0.

대상: P1-02~05 및 P1-01 회귀. 실제 execution evidence는 [독립 checker 보고서](../tests/conformance/P1_RUN_003_REPORT.json)와 [소스 및 trace SHA-256 manifest](../tests/conformance/P1_RUN_003_MANIFEST.json)에 보존한다. 원본 fixture 및 checker SHA-256은 RUN-002와 동일하며 fixture 기대값, checker logic, 이론/규범 명세는 변경하지 않았다.

Repository root에서 재현:

```sh
python -B tests/conformance/run_conformance.py
# Optional: --node /path/to/node --output /path/to/evidence
```

위 실행은 각 언어의 structural.py/.mjs, id_allocation.py/.mjs, core.py/.mjs, structural_smoke.py, 두 full trace 및 원본 독립 checker의 --self-test/--trace를 실제로 호출한다. 각 scenario는 독립 프로세스로 분리하며 어댑터에는 기대값 없이 step inputs만 전달한다. 반환값과 ledger/records/revision은 실제 관찰을 기록한다; fixture의 symbolic revision을 입력용 이전 관찰 token으로 resolve하는 것 외에는 실제 revision을 변경하지 않는다. raw trace와 report의 SHA-256을 manifest에 기록했다. 두 실제 target을 명시적으로 실행하는 runner가 provenance 경계를 제공한다.

| 검증 | Python | JavaScript |
|---|---:|---:|
| 기존 구조 회귀 | PASS (exit 0) | PASS (exit 0) |
| ID Allocation 단위 테스트 | 8/8 | 8/8 |
| [Core 추가 단위 테스트](../tests/core.py) / [JS](../tests/core.mjs) | 12/12 | 12/12 |
| 구조 부분 smoke (전체 suite의 subset, 중복 합산하지 않음) | 84/84 | 84/84 |
| 공통 fixture 전체 scenario | 56/56 PASS | 56/56 PASS |
| 공통 fixture 실제 step | 441/441 | 441/441 |
| FAIL / NOT RUN / N/A | 0 / 0 / 0 | 0 / 0 / 0 |
| 각 target releaseGate | true | true |

독립 checker self-test(합성 trace, 실제 target step 수에 더하지 않음): **10/10 PASS**. 원래 공통 18 operation capability 모두 선언하여 검증. ReconnectEdge, BeginTransaction, general profile absence tests는 실제 UNSUPPORTED_FEATURE 반환을 검사했다. **crossLanguageGate=true** (882 actual target steps, 112 scenario executions), 소스 변경 중 실행 여부 manifest 확인.

추가 검증: qualified scope 전 연산, Revision 우선순위·stale allocator 미호출, 안전 정수/Float64/Boolean의 구분, 잘못된 날짜/offset/sub-ms 및 exact instant, typed ref/순환 값 거부, 별칭 및 Date 복사, 특수 key 안전성, patch/no-op, scalar 정렬·filter, 내용 동등성, 각 언어 seeded random DAG 12개에서 삭제 closure를 독립 fixed-point oracle과 비교. Python은 disposable state fault injection에서 Core violation 및 read-only Validate, JS Node에서는 accessor/Proxy trap 미실행, Map, sparse array, BigInt, symbol 및 미지원/잘못된 호출 형식의 오류를 추가 검증.

미검증/제약: 이 gate는 원본 56개 P1 suite에 한정하며 372 source-register 전체, Windows, 브라우저(native Proxy 탐지 제한 포함), 다중 스레드/분산, 성능/자원 한계, Codec/DB/Schema/SOCS/GetRankPoint 및 실제 보안 release gate는 포함하지 않는다. 동적 browser script 객체를 서버 권위에 그대로 전달하는 것을 금지하는 data-only 입력과 Authorization은 이후 설계에 반영해야 한다. 원본 `VALIDATION_REPORT.json`은 역사적 fixture validation 증거로 유지한다.

## RUN-002

2026-12-29 · phase-1 · 기준 원격 Commit `379138157505bfcf994f7cfe31a3a7553b155cdd` · SHA를 대조한 Cloud 작업 사본의 미반영 변경 · Linux · Python 3.12.16 · Node.js 24.24.0.

대상: P1-01 ID 할당과 충돌 처리. 이전 fixture의 SHA-256 `a1156abd61374146ffb7dfcf96b7a34f6903f635aa51ff065d169cc2be5a237d` 및 checker는 동일하다. 아래 명령은 Repository root에서 실행한다.

```sh
python -B tests/structural.py
node tests/structural.mjs
python -B tests/id_allocation.py -v
node --test tests/id_allocation.mjs
python -B tests/conformance/structural_smoke.py
(cd tests/conformance && python -B check_conformance.py --self-test)
```

| 검증 | Python | JavaScript |
|---|---|---|
| 기존 추가 구조 테스트 | PASS (exit 0) | PASS (exit 0) |
| [ID 단위 테스트](../tests/id_allocation.py) / [JS](../tests/id_allocation.mjs) | 8 PASS, 0 FAIL | 8 PASS, 0 FAIL |
| CT-007 | 6/6 PASS | 6/6 PASS |
| CT-008 | 6/6 PASS | 6/6 PASS |
| CT-009 | 1/1 PASS | 1/1 PASS |
| 기존 구조 부분 검사 (CT-001 일부, CT-002~006 및 CT-010~013) | 71/71 PASS | 71/71 PASS |
| 구조 부분 검사 합계 (위 CT 합계) | 84/84 PASS | 84/84 PASS |

추가 단위 검증: Graph ID generator 충돌/16회 제한, 16번째 후보 성공 및 17번째 보존, Graph-local scope, live/retired Edge ID의 공통 공간, 명시 ID 시 generator 미호출, 실패한 Edge 생성 후보 재사용, generator 예외/잘못된 값, 동일 Graph mutation 재진입 차단. 각각 actual state 및 revision 비교를 수행한다(해당 Graph 생성 probe 제외).

Checker 자체 테스트 10개 PASS (합성 traces, 실제 전체 conformance 아님). 441단계 중 84단계를 실제 부분 검사기로 확인했으며 나머지 범위, 완전한 capability, full trace 평가 및 cross-language release gate는 NOT RUN / `crossLanguageGate=false`. Windows Local 재실행 및 다중 스레드/분산, P2~P7, SOCS regression은 미검증이다. `VALIDATION_REPORT.json`은 최초 fixture 검증 증거이고 수정하지 않는다. 이 테스트의 구현 상태는 [최신 현황](IMPLEMENTATION_STATUS.md)을 참조한다.

## DOC-001

2026-12-28 · phase-1 · PowerShell 문서 검사. AGENTS.md, README.md와 관리 문서 4개의 상대 링크 대상 및 앵커, P0~P7 표 행을 확인했다. 결과는 통과다. 문서만 변경하여 Core 테스트는 재실행하지 않았다.

## RUN-001

2026-12-28 · phase-1 · 첫 커밋 전 · Windows PowerShell · Python 3.14.10 · Node.js 24.24.0

인수 패키지 해시를 검증하고 docs와 tests를 배치했다. 기존 로컬 소스 및 회귀 테스트는 없었다. 두 언어의 구조 Core, 시나리오별 입력 어댑터와 부분 검사기를 작성했다. [I-001](DESIGN_DECISIONS.md)의 연쇄 삭제와 반환값 격리도 검사했다. 문서화 시 아래 테스트를 재실행했다.

```powershell
# From the repository root. Use the bundled runtime when Node is outside PATH.
$node = Join-Path (Get-AppxPackage *CodexPrimaryRuntime*).InstallLocation 'dependencies/node/bin/node.exe'
python -B tests/structural.py
& $node tests/structural.mjs
python -B tests/conformance/structural_smoke.py $node
Push-Location tests/conformance
python check_conformance.py --self-test
Pop-Location
```

| 검사 | 결과 |
|---|---|
| Python 및 JS 추가 구조 테스트 | 각각 종료 코드 0 |
| [부분 검사기](../tests/conformance/structural_smoke.py) | Python 71단계, JavaScript 71단계 통과 |
| 독립 checker 자체 테스트 | 합성 테스트 10개 통과. 실제 대상은 NOT RUN |

부분 검사기는 CT-001의 DescribeCapabilities를 제외한 단계와 CT-002~006, CT-010~013을 실행했다. 같은 71단계를 두 번 검증한 결과다. 원본 checker의 전체 trace 심사는 미실행이다. [P1-01~05](IMPLEMENTATION_STATUS.md)가 남아 있다.
