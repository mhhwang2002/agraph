# AGraph 최신 상태

2026-12-30 · P1/P2/P4/P5 GitHub 반영 완료 · P3 보류 · phase-5 P5-04 실제 통합·crash/restart PASS 및 P5-05 초기 B/C benchmark 및 Query Pushdown 완료

**P1 원격 승인 반영:** [f18549f](https://github.com/mhhwang2002/agraph/commit/f18549fd794da420650d680fa7870e76151f4c84), branch `phase-1`. 원격 Commit 및 18개 변경 파일을 반영 후 확인했다.

P2 초기 필수 범위는 [RUN-004](TEST_REPORT.md#run-004)에서 양쪽 84/84 fixture 및 양방향 각각 24/24 round-trip을 통과했다. Full Graph와 Checkpoint의 decode는 읽기 전용이다. 권위 재개는 저장소의 최신성과 배타 권위를 검증해야 하므로 P5에 남긴다. P2 승인 반영 완료: [eb6ba1b](https://github.com/mhhwang2002/agraph/commit/eb6ba1bcbfe87f839d81477f6b9377889596c150), GitHub `phase-2`. P4는 이 기준의 Cloud mirror에서 직접 분기했다. P4 승인 반영: [1208506](https://github.com/mhhwang2002/agraph/commit/1208506e62df68537589fe871a9dea3733383aa1), GitHub phase-4 및 phase-5 기준선 확인. 원격 P4의 P2 대비 변경 59파일을 확인했다. P5 승인 반영: [4e38087](https://github.com/mhhwang2002/agraph/commit/4e38087d7b1034101e47aae6a7578c111bd3bcbb), GitHub phase-5. 원격 P4 대비 25개 파일 및 Blob SHA를 확인했다. phase-6를 동일 원격 commit을 기준으로 생성했다.


## Phase 5 초기 구현

[구현 검토](P5_STORAGE_IMPLEMENTATION_kr.md) 및 [RUN-010](TEST_REPORT.md#run-010). B/C mapping, ledger, schema pin, private P4 candidate, revision CAS, full/partial load, layout 전환 및 PyMongo transaction backend. [RUN-011](TEST_REPORT.md#run-011): MongoDB 7.0.50 / PyMongo 4.20.3 실제 단일 member replica set에서 37 integration + 6 crash/restart checks PASS. Multi-member failover와 commit 응답 유실은 별도. [RUN-012](TEST_REPORT.md#run-012) 3 sizes, 36 trials, 실제 B/C benchmark 완료; [RUN-013](TEST_REPORT.md#run-013) 명시 indexed point/closure/adjacency/type 후보 pushdown, 실측·58 semantic checks 및 회귀 PASS. 운영 인증은 별도.

## Phase별 진행 상태

| Phase | 범위 | 상태 |
|---|---|---|
| P0 | 기준선과 계약 | 계약·공통 fixture 확보; SOCS 실제 회귀 기준선은 P3 전 확보 필요 |
| P1 | Common Entity & Value Core | **P1-01~05 공통 suite 완료: 양쪽 56/56 시나리오, 441/441 단계, crossLanguageGate=true** |
| P2 | Portable Interchange | **초기 필수 범위 및 읽기 전용 Checkpoint Codec 구현/검증 및 GitHub Push 완료**. 권위 restore P5, Schema/partial/delta P4~P6 |
| P3 | SOCS 통합 | **사용자 결정 보류.** phase-3 후보 commit `5736dd3` 및 patch 보존; SOCS 변경/Push 없음; P4에 포함하지 않음 |
| P4 | Schema, Transaction, Partial Query | **P4-01~07 초기 reference 범위 완료:** RUN-009 전체 6 gate PASS (Schema 127, Tx 33/223, Migration 28/178 + wire 24, Query 113 + 양방향 21씩). P4-07 synthetic demo-2 및 P1/P2 회귀 포함 |
| P5 | MongoDB Storage Adapter | **P5-01~04 초기 구현 및 실제 단일 member gate PASS** (43 checks, 12 Test Double tests). P5-05 초기 성능 비교 완료 (36 trials). Query Pushdown 초기 범위 및 RUN-013 PASS. Multi-member failover, 운영 성능/추가 기능 남음 |
| P6 | GetRankPoint 시범 적용 및 동기화 | 대기; P4부터 Domain 설계, P5부터 DB 기반 pilot 가능 |
| P7 | 인가, 이력, 복구 | 대기; 실제 사용자 데이터 및 외부 공개 전에 운영 보안 gate 필수 |

## P1 완료 증거

| 작업 | 구현 및 결과 |
|---|---|
| P1-01 | 자동 UUID v4 및 충돌 재시도, ID Ledger, 미확정 후보 보호. 기존 CT-007~009 및 ID 단위 테스트 유지 |
| P1-02 | AC-02/06/08/11: qualified EntityRef, foreign Graph Reject, opaque Revision(초기 "0"), expectedRevision, 오류 우선순위, 변경/Reject/no-op 결과 |
| P1-03 | AC-07/10, DP-23/24: portable values, explicit Float64/DateTime, Unicode, immutable typed reference, alias isolation, atomic patch, Edge 중복 판정 |
| P1-04 | AC-09 및 OP-12~18: filter/정렬, adjacency, distinct neighbors, endpoint inspection, content equality, 현재 적용 불변식 검사, 삭제 closure |
| P1-05 | OP-01~18 capability 선언, 실제 양 언어 adapter/trace runner. 원본 fixture 56개/441단계씩 PASS 및 독립 checker PASS. 미지원 Reconnect/Transaction 명시 Reject |

[RUN-003](TEST_REPORT.md#run-003) 및 [실행 명령](../README.md#run-all-p1-tests)을 참고한다. 초기 `VALIDATION_REPORT.json`과 `CONFORMANCE_TRACEABILITY.json`은 과거 자료로 보존한다. 이번 결과는 56개 P1 시나리오 적합성 증거이지 372개 전체 이론/응용 source register의 일괄 검증은 아니다.

## 구현 기준선 및 미검증 경계

- 작업 브랜치 `phase-1`, Windows 사용 경로 `D:\Dev\agraph`. 이번 작업의 실제 GitHub 기준 Commit은 `ce395d4498bf4cbec7e1c5dc4a2fb748e5046c24`이다. Cloud 검증 사본의 관련 원본 17개 파일을 원격 Blob SHA로 대조했다. 기존 GitHub master 및 기존 SOCS 소스는 변경하지 않는다.
- 단일 로컬, 동기, Full Graph 권위이다. 명시적인 로컬 Transaction/Schema/partial은 P4에서 지원한다. P1/P4 자체의 멀티스레드/분산 원자성, 순환 Edge dependency, 운영 인가/복구는 미구현 또는 미검증이다. P5 storage는 별도 실제 단일 member gate를 통과했다. Codec 초기 범위는 P2에서 구현했으며 typed full/checkpoint와 scoped view codec은 P4에서 별도 제공한다. Node.js 환경에서 JS proxy 거부를 검증했으나 Browser에서 임의의 Proxy를 부작용 없이 일반적으로 판별하는 기능은 없으므로 신뢰된/파싱한 순수 데이터 입력만 대상으로 하고 브라우저 검증은 별도 작업이다.
- Python은 실제 built-in dict/list, 표준 timezone/ZoneInfo의 datetime 등 데이터 값을 사용한다. 사용자 정의 Mapping/tzinfo 등 임의 실행 객체는 거부한다. JS는 plain data object, dense Array, string-keyed Map 등 지원. 아주 깊은 재귀 값 및 대규모 Graph 성능·자원 한계 검증은 별도이다.
- P1 구현은 정합성 우선으로 adjacency를 scan하고 Edge 중복을 정확한 비교로 판정한다. Validate는 해당 상태의 정합성을 확인하나 과거 모든 전이의 무결성을 증명하지 않는다. 원격/DB/인가 보안 검사는 후속 단계에서 수행한다. Ledger 관찰은 trusted test에서만 사용한다.
- Windows Local과 브라우저에서 전체 suite를 재실행해야 한다. P3에 실제 SOCS domain regression을 수행하고 P6에는 기존 GetRankPoint 랭킹 및 SQL migration 결과를 검증한다.

## P2 검증 및 한계

- Python `python/interchange.py`, JS `javascript/interchange.mjs`: strict UTF-8/JSON lexical checks, portable values, Full Graph 및 Checkpoint의 읽기 전용 decode, out-of-order ID/endpoint validation, Duplicate Edge 및 Edge DAG, 정확한 issuer/ledger 검증.
- P2 [공통 fixture/runner](../tests/interchange/README.md): 22 정상, 62 잘못된 입력; 각 runtime의 실제 AGraph export 2개를 독립 기대값과 대조하고 각 방향 24개 round-trip. P1 전체 gate 재통과.
- 로컬 `phase-2`는 실제 원격 `f18549f`와 같은 변경을 포함하는 Cloud mirror에서 분기했다. P2는 승인 후 GitHub `phase-2`로 반영 완료했다. 원격 master는 변경하지 않았다.
- Checkpoint의 retired ledger 및 issuer state는 보존하지만 최신성 및 배타 쓰기 권위를 증명하지 못하는 입력은 복원하지 않는다. Writable Restore, Fork, delta, 실제 Browser/Windows, 운영 보안/대형 그래프 검증은 별도 작업이다. Schema와 scoped read-only codec은 P4에서 구현했다.

## P4 단계별 상태

| 작업 | 구현 상태 |
|---|---|
| P4-01 | JSON DSL, immutable compiler, local registry/resolve. Active Schema는 다음 단계 |
| P4-02 | Portable ValueSpec, bounds/enum/nested map/list, creation default helper, 다국어 names. TransactionalGraph 활성 schema에서 생성 default 자동 적용 (P4-04) |
| P4-03 | endpoint pair, Edge-to-Edge, directional cardinality (edges/distinct), pair multiplicity의 read-only full validator |
| P4-04 | **P4-04a~f 완료** — [TransactionalGraph, Active Schema, Atomicity](P4_TRANSACTION_IMPLEMENTATION_kr.md); RUN-007 양쪽 33/33 scenarios, 223/223 steps |
| P4-05 | **완료** — [ChangeType, schema migration, typed full/checkpoint](P4_MIGRATION_IMPLEMENTATION_kr.md), RUN-008 28/178 + wire 24씩 |
| P4-06 | **완료** — [QuerySnapshot, Partial Graph/View, Walk/Trail/Simple Path](P4_QUERY_IMPLEMENTATION_kr.md), 113 공통 사례, 5 native export 및 두 방향 각각 21 Round Trip |
| P4-07 | **초기 범위 완료** — [RUN-009](TEST_REPORT.md#run-009), P1/P2/P4 모든 local reference gate PASS, synthetic demo-2 actual native commit·조회 경로 검증 |

[RUN-007](TEST_REPORT.md#run-007), [Transaction fixture](../tests/transaction/README.md) 및 [RUN-006](TEST_REPORT.md#run-006). 기존 P1/P2 fixture 및 기대값 보존. P1 standalone Core는 untyped; TransactionalGraph가 active schema enforcement를 지원한다. [RUN-008](TEST_REPORT.md#run-008)에서 P4-05 ChangeType/migration/typed interchange 지원을 검증했다. [RUN-009](TEST_REPORT.md#run-009)에서 scoped query 및 전 단계 통합 검증을 수행했다. 실제 GetRankPoint ranking, 점수 업무 규칙, MongoDB multi-member failover, Delta/분산, 권한, scope별 incidence completeness proof 및 운영 보안은 미검증이다.

## 새 스레드에서 이어가기

[작업 규칙](../AGENTS.md) → 본 문서 → [결정 및 명세 변경](DESIGN_DECISIONS.md) → [작업 이력](DEVELOPMENT_LOG.md) → [테스트 보고서](TEST_REPORT.md) 순으로 확인한다. 저장소 접근이 없는 대화에는 해당 명세·코드·fixture를 함께 제공한다.

[이론 모델](FORMAL_MODEL.md), [설계 원칙](DESIGN_PRINCIPLES.md), [API 계약](API_CONTRACT.md), [구현 계획](AGRAPH_IMPLEMENTATION_PLAN_kr.md)은 기준 자료이다.
