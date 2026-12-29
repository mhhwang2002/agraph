# AGraph 작업 이력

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
