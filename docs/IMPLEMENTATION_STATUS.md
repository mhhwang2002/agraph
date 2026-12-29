# AGraph 최신 상태

2026-12-29 · Phase 2 · P1-01~05 GitHub 반영 완료 · P2 초기 Portable Interchange 구현 및 검증 완료 (Cloud 작업 사본, Push 전)

**P1 원격 승인 반영:** [f18549f](https://github.com/mhhwang2002/agraph/commit/f18549fd794da420650d680fa7870e76151f4c84), branch `phase-1`. 원격 Commit 및 18개 변경 파일을 반영 후 확인했다.

P2 초기 필수 범위는 [RUN-004](TEST_REPORT.md#run-004)에서 양쪽 84/84 fixture 및 양방향 각각 24/24 round-trip을 통과했다. Full Graph와 Checkpoint의 decode는 읽기 전용이다. 권위 재개는 저장소의 최신성과 배타 권위를 검증해야 하므로 P5에 남긴다. 다음 작업: P2 사용자 Review/반영 승인, P3 SOCS baseline 및 P4 Domain Schema 추진.


## Phase별 진행 상태

| Phase | 범위 | 상태 |
|---|---|---|
| P0 | 기준선과 계약 | 계약·공통 fixture 확보; SOCS 실제 회귀 기준선은 P3 전 확보 필요 |
| P1 | Common Entity & Value Core | **P1-01~05 공통 suite 완료: 양쪽 56/56 시나리오, 441/441 단계, crossLanguageGate=true** |
| P2 | Portable Interchange | **초기 필수 범위 및 읽기 전용 Checkpoint Codec 구현/검증 완료; P2 Push 전**. 권위 restore P5, Schema/partial/delta P4~P6 |
| P3 | SOCS 통합 | 대기; 별도 통합 경로 가능 |
| P4 | Schema, Transaction, Partial Query | 명세 초안 있음, 구현 대기 |
| P5 | MongoDB Storage Adapter | 대기; B/C 모델의 의미 일치 및 트랜잭션 검증 필요 |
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
- 단일 로컬, 동기, Full Graph 권위이다. 멀티스레드/분산 원자성, 명시 트랜잭션, 순환 Edge dependency, Schema/partial, Storage 및 인가/복구는 미구현 또는 미검증이다. Codec 초기 범위는 P2에서 구현했다. Node.js 환경에서 JS proxy 거부를 검증했으나 Browser에서 임의의 Proxy를 부작용 없이 일반적으로 판별하는 기능은 없으므로 신뢰된/파싱한 순수 데이터 입력만 대상으로 하고 브라우저 검증은 별도 작업이다.
- Python은 실제 built-in dict/list, 표준 timezone/ZoneInfo의 datetime 등 데이터 값을 사용한다. 사용자 정의 Mapping/tzinfo 등 임의 실행 객체는 거부한다. JS는 plain data object, dense Array, string-keyed Map 등 지원. 아주 깊은 재귀 값 및 대규모 Graph 성능·자원 한계 검증은 별도이다.
- P1 구현은 정합성 우선으로 adjacency를 scan하고 Edge 중복을 정확한 비교로 판정한다. Validate는 해당 상태의 정합성을 확인하나 과거 모든 전이의 무결성을 증명하지 않는다. 원격/DB/인가 보안 검사는 후속 단계에서 수행한다. Ledger 관찰은 trusted test에서만 사용한다.
- Windows Local과 브라우저에서 전체 suite를 재실행해야 한다. P3에 실제 SOCS domain regression을 수행하고 P6에는 기존 GetRankPoint 랭킹 및 SQL migration 결과를 검증한다.

## P2 검증 및 한계

- Python `python/interchange.py`, JS `javascript/interchange.mjs`: strict UTF-8/JSON lexical checks, portable values, Full Graph 및 Checkpoint의 읽기 전용 decode, out-of-order ID/endpoint validation, Duplicate Edge 및 Edge DAG, 정확한 issuer/ledger 검증.
- P2 [공통 fixture/runner](../tests/interchange/README.md): 22 정상, 62 잘못된 입력; 각 runtime의 실제 AGraph export 2개를 독립 기대값과 대조하고 각 방향 24개 round-trip. P1 전체 gate 재통과.
- 로컬 `phase-2`는 실제 원격 `f18549f`와 같은 변경을 포함하는 Cloud mirror에서 분기했다. 현재 P2는 GitHub에 미반영; 원격 master는 변경하지 않았다.
- Checkpoint의 retired ledger 및 issuer state는 보존하지만 최신성 및 배타 쓰기 권위를 증명하지 못하는 입력은 복원하지 않는다. Writable Restore, Fork, Schema, partial/delta, 실제 Browser/Windows, 운영 보안/대형 그래프 검증은 별도 작업이다.

## 새 스레드에서 이어가기

[작업 규칙](../AGENTS.md) → 본 문서 → [결정 및 명세 변경](DESIGN_DECISIONS.md) → [작업 이력](DEVELOPMENT_LOG.md) → [테스트 보고서](TEST_REPORT.md) 순으로 확인한다. 저장소 접근이 없는 대화에는 해당 명세·코드·fixture를 함께 제공한다.

[이론 모델](FORMAL_MODEL.md), [설계 원칙](DESIGN_PRINCIPLES.md), [API 계약](API_CONTRACT.md), [구현 계획](AGRAPH_IMPLEMENTATION_PLAN_kr.md)은 기준 자료이다.
