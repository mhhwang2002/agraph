# AGraph 작업 이력

## 2026-12-28 · 문서 관리 규칙 개정

- AGENTS.md에 전 Phase 기록·명세 갱신·종료 보고·공개 규칙을 반영하고 README.md의 안내를 수정했다.
- docs/ 아래 STATUS.md와 DECISIONS.md를 각각 IMPLEMENTATION_STATUS.md와 DESIGN_DECISIONS.md로 옮겼다. DEVLOG.md의 작업 이력은 DEVELOPMENT_LOG.md에, 검증 기록은 TEST_REPORT.md에 보존했다. [D-002](DESIGN_DECISIONS.md#d-002) 참조.
- phase-1 · 미커밋 · Push 없음. [문서 검증](TEST_REPORT.md#doc-001)을 수행했다. Core 변경은 없다.
- 다음 작업은 P1-01 자동 ID 할당 및 CT-007~009 검증이다.

## 2026-12-28 · Phase 1 구조 구현

인수 패키지 해시를 검증하고 docs와 tests를 배치했다. 기존 로컬 소스 및 회귀 테스트는 없었다. python/agraph.py와 javascript/agraph.mjs에 구조 Core를 구현하고 tests에 양쪽 어댑터 및 구조 테스트를 추가했다. phase-1에서 미커밋 상태로 [RUN-001](TEST_REPORT.md#run-001)을 실행했다. 각 언어의 71단계가 통과했으며 [P1-01~05](IMPLEMENTATION_STATUS.md)가 남았다.
