# AGraph 테스트 보고서

최신 항목을 위에 추가한다. 날짜, 브랜치 또는 커밋, 변경 범위, 재현 명령, 관찰 결과, 미검증 범위와 후속 문제를 기록한다.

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
