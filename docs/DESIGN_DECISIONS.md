# AGraph 설계 결정 및 명세 변경 이력

새 항목은 위에 추가한다. 결정 번호와 날짜, 상태, 근거, 결정 내용, 영향받는 명세 절과 버전, 구현·테스트 반영 여부를 남긴다. 기존 결정을 바꾸면 이전 번호를 연결한다.

## D-002

2026-12-28 · 합의 · D-001의 문서 구성 개정

사용자가 작업 이력과 실제 검증 근거를 구분해 다른 스레드에서도 추적할 수 있도록 네 문서를 지정했다. 파일별 역할과 명세 동시 갱신, 종료 보고, Push 승인 및 공개 범위는 [작업 규칙](../AGENTS.md)에 반영했다. Core 계약 변경은 없다.

## D-001 · 2026-12-28 · 합의 · 작업 기록 관리

사용자가 다른 Codex 및 ChatGPT 스레드에서 설계와 개발을 이어갈 수 있도록 Markdown 기록을 요청했다. [최신 상태](IMPLEMENTATION_STATUS.md)는 현재 상황을 요약하고 이 문서와 [개발 기록](DEVELOPMENT_LOG.md)은 변경 근거를 보존한다. [작업 규칙](../AGENTS.md)에 반영했다. Core 명세 변경은 없다.

## I-001 · 2026-12-28 · 임시 구현 선택 · 구조 우선 검증

초기 구현에서는 삽입 순서상 endpoint가 참조 Edge보다 앞선다는 성질을 이용해 연쇄 삭제를 한 번의 순회로 처리한다. 두 구현 모두 적용했다. 향후 재연결이나 순서가 보장되지 않는 import를 추가할 때 이 전제를 재검토한다. API 계약 OP-11의 삭제 의미는 유지한다. 검증 근거는 [RUN-001](TEST_REPORT.md#run-001)이다.

## 2026-12-28 인수 기준선

- [Formal Model v1.0.1](FORMAL_MODEL.md), [DP-01~38](DESIGN_PRINCIPLES.md), [API Contract v0.1.0](API_CONTRACT.md)을 인수했다. P1 필수 범위는 OP-01~18이다. DP-16에 따라 기존 API 호환은 강제하지 않으며 도메인 정확성 회귀 검증은 유지한다.
- [Interchange](INTERCHANGE_FORMAT.md), [Schema](SCHEMA_SPECIFICATION.md), [Application Generator](APPLICATION_GENERATOR_SPECIFICATION.md), [Conformance](CONFORMANCE_TEST_SPECIFICATION.md)는 검토 초안이다. 세부 합의는 각 원문과 [최초 인수인계](../AGRAPH_LOCAL_HANDOFF/HANDOFF.md)를 확인한다.
- 인수 후 규범 명세 및 공통 기대값 변경은 없다. 부분 구현의 제한은 [미해결 문제](IMPLEMENTATION_STATUS.md)에서 추적한다.
