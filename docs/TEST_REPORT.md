# AGraph 테스트 보고서

최신 항목을 위에 추가한다. 날짜, 브랜치 또는 커밋, 변경 범위, 재현 명령, 관찰 결과, 미검증 범위와 후속 문제를 기록한다.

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
