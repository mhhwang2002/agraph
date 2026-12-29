# AGraph 최신 상태

2026-12-29 · Phase 1 · 자동 ID 할당 구현 및 부분 검증 · 전체 적합성 미검증

**다음 작업은 P1-02: qualified EntityRef, expectedRevision 및 오류 우선순위 검증이다.** [API 계약](API_CONTRACT.md)의 AC-02/06/11에 따라 다른 Graph의 qualified ref와 stale revision을 명시적으로 Reject하고 실패 전후 ledger, records, revision이 일치하는지 검증한다. CT-014 이후 관련 사례를 확인하고 기존 84단계 및 ID 단위 테스트도 재실행한다.

## Phase별 진행 상태

| Phase | 범위 | 상태 |
|---|---|---|
| P0 | 기준선과 계약 | 계약·테스트 키트 인수, 기존 소스 대조 미완 |
| P1 | 공통 Entity 및 Value Core | 구조 및 자동 ID 할당 일부 구현, 전체 검증 전 |
| P2 | Portable Interchange | 초안 있음, 구현 대기 |
| P3 | SOCS 통합 | 대기 |
| P4 | Schema, Transaction, Partial Query | 초안 있음, 구현 대기 |
| P5 | MongoDB Adapter | 대기 |
| P6 | GetRankPoint 시범 적용 및 동기화 | 대기 |
| P7 | 인가, 이력, 복구 | 대기 |

## 새 스레드에서 이어가기

[작업 규칙](../AGENTS.md) → [결정 및 명세 변경](DESIGN_DECISIONS.md) → [최근 구현과 테스트](DEVELOPMENT_LOG.md) 순으로 확인한다. 저장소 접근이 없는 대화에는 이 문서들과 해당 작업의 명세·코드·fixture를 첨부한다.

- 로컬 경로는 `D:\Dev\agraph`이고 작업 브랜치는 `phase-1`이다. 최초 확인 시 커밋과 remote가 없었으나 GitHub의 기존 master 이력을 보존해 연결했다. 실제 GitHub 기준 Commit은 `379138157505bfcf994f7cfe31a3a7553b155cdd`이다. 이 개정의 변경 및 테스트는 해당 Commit의 파일을 해시로 대조한 Cloud 검증 사본에서 수행했다. P1-01의 검증된 변경은 이 구현 Commit에 포함한다. 반영은 사용자 명시 승인에 따르며 원격/로컬 Git 상태는 다시 확인한다.
- [Python](../python/agraph.py)과 [JavaScript](../javascript/agraph.mjs)는 Graph 생성·정보·지원 범위 조회, Vertex와 Edge 생성, 단건 조회·존재 확인, 삭제, 목록 조회, endpoint 조회, 기본 검증까지 11개 연산 진입점을 제공한다. 각 계약의 구현은 부분적이다.
- 공통 ID 공간, retired ID 재사용 방지, 두 구조 프로파일, 중첩 Edge 연쇄 삭제와 반환값 격리를 구현했다. 자동 UUID v4, Graph/Entity 후보 생성기 주입, 최대 16회 후보 검사 및 확정 Ledger 보존을 구현했다. 현재 속성은 빈 맵, 키는 로컬 문자열만 지원한다.
- [최근 검증](TEST_REPORT.md#run-002)에서 언어별 기존/신규 구조 검사 84단계(기존 71 + CT-007~009 13단계) 및 별도의 ID 단위 테스트 각 8개가 통과했다. 전체 56개 시나리오 441단계의 실제 trace는 미실행이다. **crossLanguageGate=false**.

## 미해결 문제와 완료 조건

| 번호 | 현재 제약 | 완료 확인 |
|---|---|---|
| P1-01 | 자동 ID 충돌 재시도 및 테스트 생성기 구현 완료 (부분 적합성 검증) | CT-007~009 양쪽 PASS; Graph ID 충돌 및 실패 원자성 단위 테스트 각 8개 PASS |
| P1-02 | qualified reference, 예상 revision, 오류 우선순위 검증 미완. 기존 JS가 expectedRevision 옵션을 무시하는 결함 확인 | 다른 Graph 참조 및 stale revision 거부 시 상태 불변 확인 |
| P1-03 | info의 portable-v1 표기와 실제 값 지원 범위가 다름 | Portable Value, 동등성, 복사 격리, 원자적 속성 변경 및 중복 Edge 거부 검증 |
| P1-04 | 필터, 인접 조회, 이웃 조회, 내용 동등성, 전체 불변식 검증 미완. 기존 JS의 filter 무시 및 부분 Validate의 valid 표기 보완 필요 | OP-12~18 계약별 양쪽 테스트 |
| P1-05 | 부분 어댑터만 존재하며 CT-001의 지원 범위 검사도 제외됨 | 실제 양쪽 trace와 독립 checker 보고서에서 전체 게이트 확인 |

## 기준 자료

[이론 모델](FORMAL_MODEL.md)과 [설계 원칙](DESIGN_PRINCIPLES.md)이 의미의 기준이다. [구현 계획](AGRAPH_IMPLEMENTATION_PLAN_kr.md)과 [적합성 명세 §11~12](CONFORMANCE_TEST_SPECIFICATION.md)를 참조한다. P1은 메모리 전용이다. 서버 인가, DB, SOCS 및 GetRankPoint 회귀 검증은 후속 단계다. 테스트용 ledger 관찰 정보를 클라이언트에 노출하지 않는다.
