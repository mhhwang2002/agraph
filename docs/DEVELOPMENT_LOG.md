# AGraph 작업 이력

## 2026-12-30 · P5 GitHub 승인 반영 및 P6 분기

- 사용자 승인 후 원격 phase-4/phase-5 기준 1208506e62df68537589fe871a9dea3733383aa1에서 Cloud phase-5 4d247ac의 차이 25파일을 반영했다. 기존 변경 대상 Blob SHA 7개 기준선 일치, 새/변경 Blob SHA 25개 일치, compare 25파일 및 fast-forward 검증.
- GitHub phase-5 승인 commit 4e38087d7b1034101e47aae6a7578c111bd3bcbb 확인. 동일 commit에서 phase-6 생성 및 head 검증. master, P3, SOCS, 별도 GetRankPoint repo 변경 없음.
- 과거 2026-12-29 기록의 Push 대기는 당시 상태였으며 이 승인 반영으로 해소되었다. 운영 인증 및 P7 보안 gate는 여전히 별도.

## 2026-12-29 · P5-05 Query Pushdown

- 기준 1c6e1c1. `query_mode="indexed"` 명시 선택에서 point/closure/adjacency 및 kind/string type 후보 pushdown; default verified, full checkpoint/write 검증 유지. C graph_kind index 추가. [I-013](DESIGN_DECISIONS.md#i-013).
- 실제 MongoDB 7.0.50 [RUN-013](TEST_REPORT.md#run-013) 58 semantic checks + 240 timed API calls/120 paired result equality PASS. 기존 12 및 새 9 Test Double tests, 6 P1/P2/P4 regression gates PASS. Core/JS 변경 없음.
- 코드: python/storage.py, python/mongo_backend.py, tests/storage/memory_backend.py, test_pushdown.py, benchmark_pushdown.py 및 P5_RUN_013_REPORT.json. 관리 문서 및 [구현 보고](P5_QUERY_PUSHDOWN_kr.md), 한국어 그림 포함 PDF 별도 전달. GitHub Push는 별도 승인 대기.
- 정확한 commit은 Git log 참조. P5 초기 Query Pushdown 완료; P6 GetRankPoint pilot, 보안/운영 인증, 증분 쓰기 성능 및 multi-hop 최적화는 별도.

## 2026-12-29 · P5-05 실제 Layout B/C 성능 비교

- 기준 5aa105e. 새 localhost MongoDB 7.0.50 단일 member, PyMongo 4.20.3. benchmark_layouts.py 구현. 140/700/2100 Entity, 6 paired trials/size, 총 36 trial 및 2,340 measured call, logical equality 및 모든 query/count checks PASS. 실제 서버 종료.
- 코드: tests/storage/benchmark_layouts.py, README, P5_RUN_012_REPORT.json. 문서: P5_LAYOUT_BC_BENCHMARK_kr.md 및 관리/구현 문서 갱신; 그림 포함 _kr.pdf 별도 제공. Core/adapter/fixtures 변경 없음. 기존 Storage Test Double 12/12 PASS 재확인.
- 결론: B/C 모두 유지, B initial candidate. 최대 규모의 C/B paired median 저장 1.44, 전체 조회 0.85, Raw Vertex 1.00. [RUN-012](TEST_REPORT.md#run-012).
- P5-05 성능 비교 완료, query pushdown/증분 검증 및 production scale은 남음. 로컬 commit으로 기록, GitHub P5 Push는 별도 승인 대기.

## 2026-12-29 · P5-04 실제 MongoDB 검증

- 기준 commit 76baf3d. PyMongo 4.20.3을 workspace 전용으로 설치했다. 공식 MongoDB Community 8.0.40 및 7.0.50 Debian 12 x64 tarball을 다운로드해 vendor SHA-256과 비교했다. 8.0.40은 Cloud에 /sys/devices/system/cpu/possible이 없어 allocator 초기화 시 abort했다. 7.0.50은 실행 성공.
- localhost 전용 single-member Replica Set 및 새 test DB 구성. 기존 integration 13 checks PASS, 확대 runner로 37 checks 및 강제 종료/재시작 6 checks PASS. 실제 서버, driver, BSON, unique index, transaction rollback, 6 writer OCC, committed durability와 미확정 변경 복구 검증. [RUN-011](TEST_REPORT.md#run-011).
- 변경: tests/storage/mongo_integration.py, run_local_replica_set.py, README와 RUN-011 JSON 증거 및 관련 다섯 관리/구현 문서. Core/adapter 코드 변경 없음. P1/P2/P4 여섯 gate 및 12 memory tests PASS. 새 launcher는 자체 PID 확인 후에만 제어하고 test 전용 경로를 사용하며 종료 시 서버를 정리한다.
- P5-04 single-member 초기 범위 PASS. Multi-member failover/replication, commit acknowledgement 유실, 대규모 성능 및 운영 보안 미검증. 다음 P5-05. Local Commit으로 보존; GitHub P5 Push 없음.

## 2026-12-29 · P4 원격 반영, P5 초기 구현

- 원격 phase-4의 승인 반영: 1208506e62df68537589fe871a9dea3733383aa1. Remote P2 기준 eb6ba1b 대비 59개 변경 파일을 검증했다. 로컬 P4 mirror 5512c77과 달리 원격에는 기존 legacy 파일도 보존한다. 원격 phase-5를 같은 commit에서 생성했다. master/P3는 변경하지 않았다.
- 로컬 phase-5: Python storage adapter, PyMongo backend 및 optional requirements, transactional Test Double + 12 semantic tests, 실제 Mongo integration runner, P5 구현 검토 및 관리 문서 추가/갱신. JS는 기존 P4 QuerySnapshot 재사용.
- 확인: Test Double semantics와 P1/P2/P4 회귀 [RUN-010](TEST_REPORT.md#run-010). MongoDB/PyMongo/Docker 및 authorized URI 부재로 live integration NOT RUN. P5 변경은 별도 승인 전 Push하지 않는다.
- 다음: 실제 Replica Set에서 P5-04 통합 시험, 장애/동시성 및 BSON/Index 확인. 이후 P5-05 성능 및 query pushdown/추가 durable API 검토.


## 2026-12-29 · P4-06 Partial Graph/Query/Traversal 및 P4-07 통합 Conformance

- phase-4 `5254da0` 기준 구현. 신규 `python/query.py`, `javascript/query.mjs`; 양쪽 agraph filter 및 schema validation의 관측 모드, JS exact ref resolver/authority brand helper 재사용. 불변식/원래 fixture 유지.
- Full/Partial Graph/View의 읽기 전용 representation, recursive closure와 explicit view projection, present/absent/unknown, 3값 query filter, bidirectional adjacency, hop별 traversal/path policy, scoped cardinality/partial schema report를 구현했다.
- 신규 `tests/query/` 113 공통 사례·native guards·5 native exports·21 round trips each route, `tests/phase4/` P1/P2/P4 전체 실행 gate. [RUN-009](TEST_REPORT.md#run-009): 모든 6 gate PASS; 실제 native demo-2 commit 후 38/7/13 Entity의 full/singles/doubles 관측 결과 및 names/scores 검증.
- [설계 선택 I-009](DESIGN_DECISIONS.md#i-009), [그림 포함 구현 검토](P4_QUERY_IMPLEMENTATION_kr.md), API/Schema/Interchange/Conformance/Implementation Plan, README 및 네 관리 문서 갱신. 기존 normative DP 변경 없음.
- Git: phase-4 local Commit에 기록 (정확한 hash는 Git log). GitHub Push는 별도 승인 대기. P3/SOCS 변경 없음. 다음 P5 MongoDB Storage Adapter (B/C 표현, exact identity/schema/ledger/revision, DB transaction 및 durable restore).

## 2026-12-29 · P4-05 ChangeType, Schema Migration 및 Typed Interchange

- phase-4 `7ccfc81` 기준 구현. P3/SOCS 및 phase-2에 변경 없음. GitHub Push는 별도 승인 대기.
- 양쪽 agraph/transaction에 explicit atomic classification change와 source-pinned activation/migration, target validation/ledger/OCC, local immutable contract history guard 추가. typed_interchange 신규 모듈은 strict P2 codec 및 P4 schema를 재사용, exact registry/embedded ref의 typed read-only full/Checkpoint 제공.
- 신규 tests/migration fixtures, targets, native guards, runner, report. [RUN-008](TEST_REPORT.md#run-008): 28/178 + wire 24, 2 native exports 및 6 round-trip each route, 전 단계 회귀 PASS. 기존 fixture 및 checker 변경 없음.
- README, API/Schema/Interchange 구현 주석, 관리문서, 그림 포함 [P4_MIGRATION_IMPLEMENTATION_kr.md](P4_MIGRATION_IMPLEMENTATION_kr.md) 갱신. [I-008](DESIGN_DECISIONS.md#i-008) 참조.
- Git: 작업 종료 local Commit에 기록, 정확한 해시는 git log로 확인한다. 다음 P4-06 partial Graph/query/traversal semantics.

## 2026-12-29 · P4-04a~f Transaction 및 Active Schema

- phase-4의 P4-01~03 기준 `fec82ce`에서 구현. P3/SOCS, master, phase-2 변경 및 원격 Push 없음.
- 변경: python/agraph.py, javascript/agraph.mjs (private fork integration hooks), 양 언어 transaction module, javascript/schema.mjs (trusted validation/registry brand helper), tests/transaction의 공통 fixture·targets·native guards·runner·report, README, API/Schema 구현 주석, 관리 문서 및 새 그림 포함 P4_TRANSACTION_IMPLEMENTATION_kr.md.
- [I-007](DESIGN_DECISIONS.md#i-007), [RUN-007](TEST_REPORT.md#run-007): 33/33·223/223 각각, P1 56/441, P2 84와 양 방향 24, P4 Schema 127 각각 통과. 원본 fixture/checker와 SOCS 변경 없음.
- Git: 작업 종료 시 phase-4 local commit에 기록; 실제 해시는 Git log로 확인한다(자기 commit hash를 파일에 넣지 않는다). Push는 사용자 승인 대기. 다음 작업 P4-05 ChangeType/Schema version migration/typed interchange.

## 2026-12-29 · P3 보류 및 P4-01~03 시작

- 사용자 요청대로 P3 SOCS 후보를 별도 로컬 `phase-3` commit `5736dd3`에 보존. 실제 SOCS 원격 변경 없음. P3 Review 보류. 이전 RUN-005 증거는 그 브랜치와 후보 Patch에 남겨 P4 코드에 포함하지 않았다.
- GitHub phase-2 head [eb6ba1bcbfe87f839d81477f6b9377889596c150](https://github.com/mhhwang2002/agraph/commit/eb6ba1bcbfe87f839d81477f6b9377889596c150) 재확인, 관련 소스/명세/fixture 9개 Blob SHA 대조. Cloud mirror `phase-2` commit `51e6687`에서 `phase-4` 분기, P3 변경 미포함. P2 승인 Push는 이전 작업에 완료됨.
- `python/schema.py`, `javascript/schema.mjs`: Compiler, local registry, default preparation, full reference validation. JS P2 codec에서 기존 strict parser/GraphSnapshot brand 공개 helper만 추가. 기존 Core 자체 변경 없음. SS-02~07/10/14, API/Implementation plan 및 README의 구현 경계 문서화. [I-006](DESIGN_DECISIONS.md#i-006).
- 신규 `tests/schema/`: 원문 demo-2 Schema와 Graph JSON, 공통 fixture, 양쪽 actual target 및 독립 runner/report. [RUN-006](TEST_REPORT.md#run-006): 127/127씩, native guards PASS; P1 56/56 scenario·441/441 step씩, P2 84/84와 각 방향 24/24 round-trip PASS. 기존 fixture와 checker 변경 없음.
- 작업 사본 phase-4에만 commit하고 GitHub Push 별도 승인 대기. 다음 P4-04: Graph에 Schema를 활성화하고 private transaction candidate에서 final validation 및 ledger/revision atomic publish를 연결한다. 기존 운영 GetRankPoint DB migration은 아직 시작하지 않는다.


## 2026-12-29 · P1 GitHub 반영 및 P2 Portable Interchange

- 승인된 P1-02~05를 GitHub `phase-1`에 단일 Commit [f18549fd794da420650d680fa7870e76151f4c84](https://github.com/mhhwang2002/agraph/commit/f18549fd794da420650d680fa7870e76151f4c84)으로 반영. 기존 원격 head `ce395d4`를 확인하고 RUN-003 소스/보고서 해시와 실제 56개/441단계씩 재검증. 18개 staged Blob SHA 모두 일치; 기존 head를 parent로 하여 fast-forward 반영 후 원격 head 및 파일 18개 확인. master 변경 없음.
- P2는 별도 Cloud mirror 브랜치 `phase-2`에서 Python/JS strict codec, read-only snapshot, checkpoint의 ledger/issuer 보존 및 검증을 구현했다. 명세의 initial minimum에 맞추고 실제 writable restore는 P5로 보류한다. [I-004](DESIGN_DECISIONS.md#i-004).
- [RUN-004](TEST_REPORT.md#run-004): 84/84 공통 fixture씩, 실제 Core의 Full/Checkpoint 2 export씩, 각 방향 24/24 round trip. P1 회귀 전체 56/56 scenario 및 441/441 단계씩 PASS.
- 변경 파일: `python/interchange.py`, `javascript/interchange.mjs`, `javascript/agraph.mjs`(codec 내부 도움 함수), `tests/interchange/`(fixture, 두 target, runner, report 및 regression manifest, README), README 및 네 관리 문서, INTERCHANGE_FORMAT.md의 구현 주석. 기존 P1 fixture 및 checker 변경 없음.
- P2는 현재 Push 전; 검토 및 다음 승인 후 GitHub 반영. 다음 작업: P3의 SOCS 실제 baseline/호출부 분석과 P4 Domain Schema.

## 2026-12-29 · P1-02~05 구현 및 공통 적합성 gate

- 원격 phase-1 기준 Commit `ce395d4498bf4cbec7e1c5dc4a2fb748e5046c24`의 Cloud mirror에서 작업; 관련 원본 17개 파일의 Blob SHA를 원격과 비교하여 모두 일치 확인.
- P1-02: 두 Core의 local/qualified key, expectedRevision 처리와 그룹 오류 우선순위, initial "0" 및 변경/Reject/no-op 전이 구현. 기존 JS expectedRevision 무시 결함 수정.
- P1-03: portable-v1 타입, alias isolation, value equality, 원자적 attribute patch/단건 set/remove, 전체 attrs 기반 duplicate Edge Reject 구현.
- P1-04: filter, incidence, neighbors, content equality, Validate 및 삽입 순서에 독립적인 Cascade closure. Reconnect 및 explicit transaction은 계획에 따라 명시 Reject. [I-003](DESIGN_DECISIONS.md#i-003)에 binding/안전성 경계를 기록.
- P1-05: 실제 Python/Node adapter full trace, 독립 checker 실행 경로와 단일 재현 runner, 기존 구조/ID tests 및 추가 단위 테스트. 원본 fixture/checker 및 규범 명세는 수정하지 않았다. [RUN-003](TEST_REPORT.md#run-003): 기존 84단계씩, 전체 56/56 시나리오·441/441단계씩, 기존 ID tests 각 8개, 추가 Core 각 12개, checker 합성 10개 PASS. crossLanguageGate=true.
- 변경 대상: python/agraph.py, javascript/agraph.mjs, tests/core.py 및 .mjs, tests/structural.py 및 .mjs, tests/conformance/{python_adapter.py,js_adapter.mjs,structural_smoke.py,run_conformance.py,README.md}, README.md, DESIGN_DECISIONS.md, DEVELOPMENT_LOG.md, IMPLEMENTATION_STATUS.md, TEST_REPORT.md 및 현재 실행 결과·manifest JSON.
- 반영 전 실제 체크아웃 검증 Commit 또는 remote commit은 사용자 승인/반영 시 Git 기록에서 확인한다. 공개 전에 새 변경물의 민감정보/비공개 업무 데이터 여부를 검사한다.
- 다음 작업: P2 Portable Interchange의 encode/decode 및 Checkpoint/Graph identity·Ledger 보존. P3 SOCS baseline/회귀 경로는 별도 병행 가능; GetRankPoint Domain 구현은 P4, MongoDB pilot P5, 실제 migration/동기화 P6, 공개 전 P7 보안/복구.

## 2026-12-29 · P1-01 자동 ID 할당 및 충돌 처리

- GitHub `phase-1`의 기준 Commit `379138157505bfcf994f7cfe31a3a7553b155cdd`에 있는 작업 대상 파일을 Blob SHA로 대조한 Cloud 사본에서 구현했다. 기준 Commit의 `master` 이력은 보존한다. 검증은 미커밋 작업 사본에서 수행했으며 사용자의 명시적 승인에 따라 이 구현 Commit을 GitHub phase-1에 반영한다.
- `python/agraph.py`, `javascript/agraph.mjs`에 Graph/Entity ID의 자동 후보 할당, 16회 검사 상한, 명시 ID의 오류 보존, generation failure 후 상태 불변을 구현했다. [I-002](DESIGN_DECISIONS.md#i-002) 참조.
- 두 어댑터와 `structural_smoke.py`를 갱신해 CT-007~009의 실제 호출 횟수 및 UUID v4 속성 검증을 추가했다. `tests/id_allocation.py`, `tests/id_allocation.mjs`의 각 8개 단위 테스트 추가. 공통 fixture, 기대값, checker와 기술 명세는 변경하지 않았다.
- README 및 네 관리 문서 갱신. [RUN-002](TEST_REPORT.md#run-002): 기존 구조 테스트 양쪽 통과, 새 ID 단위 테스트 각 8개 통과, 기존 71 + 신규 13 = 각 84단계 통과. Checker 합성 테스트 10개 통과, 전체 441단계/정식 cross-language gate 미실행.
- 다음 작업은 P1-02 qualified EntityRef 및 expectedRevision, 오류 우선순위. 특히 기존 JS가 stale expectedRevision을 무시하는 문제를 해결한다. 필터 무시 및 Validate의 부분 검사 결과 표기도 후속 추적한다.

## 2026-12-28 · 문서 관리 규칙 개정

- AGENTS.md에 전 Phase 기록·명세 갱신·종료 보고·공개 규칙을 반영하고 README.md의 안내를 수정했다.
- docs/ 아래 STATUS.md와 DECISIONS.md를 각각 IMPLEMENTATION_STATUS.md와 DESIGN_DECISIONS.md로 옮겼다. DEVLOG.md의 작업 이력은 DEVELOPMENT_LOG.md에, 검증 기록은 TEST_REPORT.md에 보존했다. [D-002](DESIGN_DECISIONS.md#d-002) 참조.
- phase-1 · 미커밋 · Push 없음. [문서 검증](TEST_REPORT.md#doc-001)을 수행했다. Core 변경은 없다.
- 다음 작업은 P1-01 자동 ID 할당 및 CT-007~009 검증이다.

## 2026-12-28 · Phase 1 구조 구현

인수 패키지 해시를 검증하고 docs와 tests를 배치했다. 기존 로컬 소스 및 회귀 테스트는 없었다. python/agraph.py와 javascript/agraph.mjs에 구조 Core를 구현하고 tests에 양쪽 어댑터 및 구조 테스트를 추가했다. phase-1에서 미커밋 상태로 [RUN-001](TEST_REPORT.md#run-001)을 실행했다. 각 언어의 71단계가 통과했으며 [P1-01~05](IMPLEMENTATION_STATUS.md)가 남았다.
