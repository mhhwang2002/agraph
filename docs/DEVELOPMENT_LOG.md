# AGraph 작업 이력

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
