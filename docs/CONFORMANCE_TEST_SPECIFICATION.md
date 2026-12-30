# AGraph — Conformance Test Specification

**Document version:** 0.1.0-draft.1  
**Fixture format:** agraph-conformance / 1.0-draft.1  
**Status:** Phase 0 권장 테스트 규격. CT-01~12는 구현 착수용 제안이며 기존 DP/AC를 변경하지 않는다.  
**Date:** 2026-12-28  
**Implementation scope:** P1 Python/JavaScript Memory-only Core. P2~P7 및 선택 기능은 추적하고 추후 확장한다.

**핵심 목표.** 동일한 논리 Graph와 동일한 연산에 대해 Python, JavaScript 및 이후 DB Adapter가 동일한 의미의 결과를 반환하도록 검증한다. 매 연산의 결과, 상태, Revision, ID 생애주기와 오류를 확인한다. 함께 제공하는 JSON Fixture는 56개 시나리오, 441개 단계이며 P1의 OP-01~18을 모두 포함한다. 이 숫자는 실제 AGraph 구현의 통과 테스트 수가 아니다.

## 목차 (Contents)

1. [목적과 명세 계층](#ct-1)
2. [적합성 범위 및 상태 정의](#ct-2)
3. [공통 Fixture 문법](#ct-3)
4. [Value construction과 정규화](#ct-4)
5. [연산별 결과 및 상태 검증](#ct-5)
6. [Mutation, ID 및 Revision 사례](#ct-6)
7. [Query, Cascade, Snapshot 사례](#ct-7)
8. [Runner Architecture 및 실행 절차](#ct-8)
9. [Capability, 판정 및 CI](#ct-9)
10. [전체 Traceability와 단계별 확장](#ct-10)
11. [Security Boundary와 후속 테스트](#ct-11)
12. [Implementation plan 및 종료 기준](#ct-12)
13. [참고 문서](#ct-13)
14. [주제 색인](#ct-index)

<a id="ct-1"></a>
## 1. CT-01 — 목적과 명세 계층

**규범적 입력:** Formal Model v1.0.1, Design Principles DP-01~38, API Contract v0.1.0 (AC-01~15, OP-01~19). Interchange Format v0.1.0-draft.1 및 Schema Specification v0.1.0-draft.2는 검토 초안으로 pin한다. P1 테스트 문법은 별개이다. 명세 변경 시 관련 fixture 및 기대 결과를 검토하고 versioning한다.

```mermaid
flowchart TB
    D["Formal Model / Design Principles"] --> A["API Contract"]
    A --> F["Conformance Specification"]
    I["Interchange / Schema drafts"] --> F
    F --> T["Shared JSON test fixtures"]
    T --> P["Python binding adapter"]
    T --> J["JavaScript binding adapter"]
    P --> C["Common trace checker"]
    J --> C
    C --> R["Versioned conformance report"]
    style F fill:#ede9fe,stroke:#9675cc
    style T fill:#dbeafe,stroke:#648dc0
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 1. 이론, API, Fixtures, 실제 구현 및 결과 판정의 의존 구조. 테스트 문법으로 AGraph의 물리 구현을 강제하지 않는다.*

두 구현 모두 같은 잘못된 결과를 낼 수 있으므로 구현끼리의 단순 비교는 충분하지 않다. 먼저 명세에서 도출한 독립적인 기대 결과와 비교하고 그와 동등한 범위에서 구현 간 결과 일치를 확인한다. 기존 Python 또는 JS 구현 어느 한쪽을 자동 정답으로 삼지 않는다.

| 구분 | 검증 대상 |
|---|---|
| Unit | 각 언어 내부 알고리즘 및 자료구조 |
| Conformance | 언어 독립 연산 계약, 값 및 확정 상태 |
| Integration | Python, JS, Codec, DB 간 정보 보존 |
| Regression | SOCS 및 업무 코드의 계산 정확성 |
| Security | 신뢰 경계, 권한 및 정보 비누설 |

<a id="ct-2"></a>
## 2. CT-02 — 적합성 범위 및 상태 정의

P1은 schema 없는 Memory-only Full Graph, portable-v1, initial-general(기본), vertex-only를 필수 지원한다. AC-01과 같이 일반 Vertex loop/cycle은 허용하며 Edge dependency의 DAG 조건을 별도로 검사한다. general의 cyclic dependency, OP-19 Reconnect, transactions, codec, DB, authorization은 실제 지원 선언에 따라 후속 검증한다.

| 관계 | vertex-only | initial-general |
|---|---|---|
| Vertex → Vertex | 허용 | 허용 |
| Vertex → Edge | 거부 | 허용 |
| Edge → Vertex | 거부 | 허용 |
| Edge → Edge | 거부 | 허용 |
| Vertex self-loop / ordinary cycle | 허용 | 허용 |
| Edge 자신의 ID를 endpoint로 사용 | 거부 | 거부 |
| Edge dependency cycle | 거부 | 거부 |

하나의 확정 관찰 상태를 다음과 같이 둔다.

$$
S=(g,p,v,\sigma,r,X,A).
$$

$g$는 Graph ID, $p$는 structural profile, $v$는 value profile, $\sigma$는 활성 Schema(초기 null), $r$은 Revision, $X$는 활성 Entity Record Map, $A$는 누적 할당 ID와 최초 Kind의 Map이다. 

$$
\operatorname{dom}(X)\subseteq\operatorname{dom}(A),\qquad
A(i)=\operatorname{kind}(X(i))\quad(i\in\operatorname{dom}(X)).
$$

파생 FE/BE, 중복 인덱스, DB collection 이름은 논리 상태 자체가 아닌 정합성을 보존하는 구현 수단이다. 독립 Graph에서 같은 Local ID를 사용해도 동일 Entity라고 추론하지 않는다. Fixture의 g, h는 Runner 내부 handle이며 실제 Graph ID와 구별한다.

```mermaid
flowchart TB
    G["Committed state S"] --> X["Live entity records X"]
    G --> A["Allocation evidence A"]
    G --> R["Graph ID / profile / revision"]
    X --> I["Public read: select / info / adjacency"]
    A --> L["Read-only inspection / allocation probes"]
    I --> T["Observed state"]
    L --> T
    R --> T
    style T fill:#dcfce7,stroke:#65a77b
```

*그림 2. 활성 Record뿐 아니라 생애주기 할당 증거와 Revision을 검증한다. Ledger의 물리 저장 구조나 public mutable API는 강제하지 않는다.*

<a id="ct-3"></a>
## 3. CT-03 — 공통 Fixture 문법

### 3.1. Suite와 Scenario

JSON 최상위 필드는 fixtureFormat, fixtureVersion, baseline, requiredOperations, requiredProfiles, requiredValueProfile, scenarios이다. 별도 JSON Schema는 fixture envelope를 검증한다. AGraph wire format이나 Domain Schema DSL과 혼동하지 않는다. JSON은 UTF-8이며 중복 object key를 거부한다. Negative fixture의 unpaired surrogate는 JSON escape로 저장하여 실제 native string admission에서의 거부를 시험한다.

| Field | 의미 |
|---|---|
| id / title | CT-001 형식의 안정적 scenario ID와 이름 |
| references | 관련 C / AC-T / IF-T / SS-T / AGT ID |
| requiresAbsentCapability | 선택 기능의 미지원 호출 시험에만 지정 |
| steps | 실행 순서가 의미 있는 배열 |
| step.id / op / graph | 단계 ID, 논리 연산명, Graph handle |
| args | 정확한 입력과 options; 부재와 null 구별 |
| expect.result | 기대 Accepted 또는 Rejected 결과 |
| expect.states | 각 단계 종료 시 모든 Graph의 확정 관찰 상태 |
| saveInputAs / saveResultAs | 실제 객체를 보존하는 Runner probe 이름 |

각 Scenario는 격리된 새 발급 권위 또는 별도 프로세스 context에서 시작한다. 동일 ID 재생성 시험은 같은 Scenario 안에서 수행하며 실패한 CreateGraph는 handle을 만들지 않는다. 임의의 내부 state를 강제로 주입하지 않고 실제 CreateGraph 및 Add로 초기 상태를 구축한다.

### 3.2. 실제 JSON 예제

CT-017의 중복 Edge Reject 단계 발췌이며, 나머지 모든 단계는 별도 JSON 파일에 들어 있다. r3는 symbolic Revision으로 실제 token 문자열을 뜻하지 않는다. 기대 상태 역시 전체 스냅샷으로 명시한다.

```json
{
  "id": "s05",
  "op": "AddEdge",
  "graph": "g",
  "args": {
    "id": "e2",
    "src": "A",
    "dst": "B",
    "attrs": {
      "cost": 10.0
    }
  },
  "expect": {
    "result": {
      "outcome": "rejected",
      "code": "DUPLICATE_EDGE"
    },
    "states": {
      "g": {
        "graphId": "CT-017-g",
        "profile": "initial-general",
        "valueProfile": "portable-v1",
        "schema": null,
        "revision": "r3",
        "records": [
          {
            "id": "A",
            "kind": "vertex",
            "attrs": {}
          },
          {
            "id": "B",
            "kind": "vertex",
            "attrs": {}
          },
          {
            "id": "e1",
            "kind": "edge",
            "src": "A",
            "dst": "B",
            "attrs": {
              "cost": 10
            }
          }
        ],
        "allocated": {
          "A": "vertex",
          "B": "vertex",
          "e1": "edge"
        }
      }
    }
  }
}
```

입력 expectedRevision의 "@r1"은 동일 Graph에서 이전에 관찰한 실제 token을 가리킨다. 그 외 String은 원래 token으로 전달한다. CreateGraph의 테스트 전용 entityCandidates는 주입된 Generator 후보 배열이다. Production GraphOptions의 새 public 필드가 아니다. 옵션을 생략할 때 null로 채우지 않는다. Python은 snake_case, JavaScript는 camelCase 등 원 API binding을 호출한다.

<a id="ct-4"></a>
## 4. CT-04 — Value construction과 정규화

### 4.1. 값, 입력 표현 및 출력 표현

JSON 자체로 native NaN, DateTime, explicit Float64, cyclic List 등을 직접 표현하기 어렵다. 이를 위해 fixture 전용 construction recipe를 둔다. Production IF의 `$agraph` tag와 별개이며 AC-10의 값 영역을 변경하지 않는다.

| Recipe | 의미 |
|---|---|
| Plain JSON | Null, Boolean, safe numeric, String, List/Map |
| `$fixture`: float64 | bits: IEEE-754 binary64 big-endian 16 hex; explicit Float64 |
| `$fixture`: datetime | iso: offset 또는 Z; native DateTime |
| `$fixture`: entityRef | 명시 EntityRef; Attribute의 논리 관계참조는 거부 |
| `$fixture`: native | 각 binding에서 재현할 invalid input |
| `$fixture`: literal | value Map의 예약 key를 일반 데이터로 보존 |

```json
{"$fixture":"float64","bits":"4340000000000000"}
```

위 값은 $2^{53}$의 정확한 finite Float64 표현이다. Python은 명시 float, JS는 명시 Float64 construction을 이용한다. raw unsafe integer는 별개의 invalid 입력이다. 출력에서 safe integer인 수는 정수로, 다른 finite Float64는 비트 표현으로, DateTime은 UTC의 정확한 3자리 millisecond 시점으로 정규화한다.

```mermaid
flowchart TB
    I["Fixture JSON value"] --> D["Decode construction recipe"]
    D --> P["Native Python input"]
    D --> J["Native JavaScript input"]
    P --> A["Actual AGraph admission / operation"]
    J --> A
    A -->|Accepted| N["Normalize observed value"]
    A -->|Rejected| E["Actual common error code"]
    N --> C["Compare expected semantics"]
    E --> C
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 3. 입력 적격 여부와 값 동등성을 분리한다. Runner는 손실된 입력을 조용히 변환하거나 실제 오류를 가짜로 만들면 안 된다.*

### 4.2. Native negative input recipe

| Kind | 실제 binding 입력 / 검사 |
|---|---|
| unsafeInteger | Python int 범위 초과 / JS bare unsafe integral Number |
| nan, positiveInfinity, negativeInfinity | 비유한 numeric |
| unsupportedBinary, function | bytes/typed array, callable |
| cyclicList | 자신을 포함하는 container |
| undefinedLike | JS undefined / Python 비지원 명시 sentinel |
| nonStringMapKey | Python dict / JS Map의 숫자 key |
| naiveDateTime | Python naive datetime / JS offset 없는 명시 construction |
| fractionalMillisecondDateTime | Python sub-ms / JS Date 생성 전 sub-ms 검사 |
| outOfRangeDateTime | UTC 공통 범위 밖 |
| invalidDateTime | 유효하지 않은 시각 생성 요청, JS invalid Date 등 |

일부 값은 언어별 유효 native type으로 직접 구성할 수 없다. 특히 JS Date가 이미 millisecond 이하 정보를 버렸다면 실제 Date 값에서 원래 손실 여부를 알아낼 수 없다. Native construction 경계의 실제 rejection을 검사해야 한다. 없는 binding 오류를 가짜로 만들지 않고 해당 기능이 준비되지 않았다면 NOT RUN으로 기록한다. 이 부분의 정확한 binding 구현과 테스트는 P1에서 마련한다.

### 4.3. 비교 정규화

$$
10\equiv_D 10.0,\quad 0\equiv_D -0.0,\quad
1\not\equiv_D \mathrm{true}.
$$

$$
[u,v]\equiv_D[u',v']\iff
u\equiv_D u'\land v\equiv_D v'.
$$

Map key 집합과 대응 값의 재귀 동등성을 사용한다. Map/Entity set의 순서는 무시할 수 있지만 List 순서와 명시 정렬 결과는 보존한다. String 및 ID의 Unicode scalar sequence를 trim 또는 NFC/NFD normalize하지 않는다. 기본 query/deletedIds는 집합 의미이다. id-asc 지정 시 Unicode code point 사전식 순서를 검사한다. `$agraph`, `__proto__`는 일반 data key이다. Fixture 전용 `$fixture` key가 사용자 Map에 있다면 literal escape를 사용한다. 일반 ID와 같은 Attribute 문자열을 자동 참조로 해석하지 않는다(DP-24).

<a id="ct-5"></a>
## 5. CT-05 — 연산별 결과 및 상태 검증

### 5.1. P1 operation coverage

| OP | Logical operation | 대표 Scenario |
|---|---|---|
| OP-01 | CreateGraph | CT-001/002/013/014 |
| OP-02 | DescribeCapabilities | CT-001 |
| OP-03 | GetGraphInfo | CT-001/003/031/042 |
| OP-04 | AddVertex | CT-003~009/020~025 |
| OP-05 | AddEdge | CT-010~020/026 |
| OP-06 | GetEntity | CT-026/027/034 |
| OP-07 | ContainsEntity | CT-006/027 |
| OP-08 | UpdateAttributes | CT-028/030~032 |
| OP-09 | SetAttribute | CT-029/031/032 |
| OP-10 | RemoveAttribute | CT-029/033 |
| OP-11 | RemoveEntity | CT-036~038 |
| OP-12 | SelectEntities | CT-039/040 |
| OP-13 | OutEdges | CT-015/036/041 |
| OP-14 | InEdges | CT-015/036/041 |
| OP-15 | Neighbors | CT-015/041/056 |
| OP-16 | InspectEndpoints | CT-010/041/056 |
| OP-17 | ContentEquals | CT-043/044/052 |
| OP-18 | Validate | CT-001/036/042 |

### 5.2. 결과 계약

ReadResult context에는 graphId, revision, scope.kind=full 및 completeness=complete를 포함한다. MutationResult는 graphId, baseRevision, revision, changed와 operation value를 포함한다. CreateGraph는 생성한 Graph ID, DescribeCapabilities는 실제 선언된 필수 기능 projection, ContentEquals는 Boolean을 검사한다. 

- Query는 실제 Record 전체 또는 계약의 반환 타입을 비교한다. ID만 검사하지 않는다.
- GraphInfo는 profile, valueProfile, schema 및 Entity/Vertex/Edge count를 확인한다. Normalize field 이름은 production API 명칭을 재정의하지 않는다.
- Validate는 status, violations, unknownChecks를 비교한다. checked 목록은 실제 공리 검사 여부의 별도 증거로 확인한다. 검사 생략 후 valid를 선언해서는 안 된다.
- Reject 시 실제 공통 code를 검사한다. 같은 group 다중 위반에서는 허용 error code 집합 중 하나를 허용한다. stack/message는 공통 machine contract가 아니다.

모든 step에서 production Public API select / info 및 trusted read-only allocation projection으로 실제 상태를 독립 관찰한다. Graph의 물리 ledger 구조 또는 public mutable API를 강제하지 않는다. 기대 데이터를 실제 결과에 복사하면 안 된다.

```mermaid
flowchart LR
    A["Execute real operation"] --> R["Actual result"]
    A --> S["Observe committed state"]
    R --> Q{"Match expected?"}
    S --> Q
    Q -->|Yes| P["Step passes"]
    Q -->|No| F["FAIL at this step"]
    style P fill:#dcfce7,stroke:#65a77b
    style F fill:#fee2e2,stroke:#dc2626
```

*그림 4. Result와 State 둘 다 검증한다. 최종 Graph가 같더라도 중간 단계에 잘못된 결과나 상태가 있으면 실패이다.*

<a id="ct-6"></a>
## 6. CT-06 — Mutation, ID 및 Revision 사례

### 6.1. ID lifecycle

$$
\operatorname{status}(i)=
\begin{cases}
\text{Never allocated},&i\notin\operatorname{dom}(A),\\
\text{Live},&i\in\operatorname{dom}(X),\\
\text{Retired},&i\in\operatorname{dom}(A)\setminus\operatorname{dom}(X).
\end{cases}
$$

```mermaid
flowchart LR
    N["Never allocated"] -->|Reserve| P["Provisional"]
    P --> Q{"Commit?"}
    Q -->|Reject / rollback| N
    Q -->|Yes| L["Live"]
    L -->|Delete / cascade| D["Retired"]
    D -->|New add| R["ENTITY_ID_REUSED"]
    style L fill:#dcfce7,stroke:#65a77b
    style P fill:#fef3c7,stroke:#ca8a04
    style D fill:#fee2e2,stroke:#dc2626
```

*그림 5. 후보가 생성되었다고 확정 ID가 되는 것은 아니다. 확정 삭제 ID의 최초 Kind 증거를 유지한다.*

CT-006에서 Vertex A와 Edge e를 Cascade로 제거한 후 둘을 새 Vertex로 등록하면 ENTITY_ID_REUSED이다. CT-017에서는 duplicate Edge로 최초 Add가 실패한 e2가 확정 할당되지 않아 이후 정상 Edge로 등록할 수 있다. CT-007/008은 제어 Generator의 live/retired 충돌, 재시도 횟수 및 16회 제한을 검증한다. CT-009는 독립 권위에서 실제 UUID v4 shape/variant, 유일성과 조회 가능성을 확인한다. 유한 샘플 시험이 충돌 가능성 0을 증명하지 않는다.

### 6.2. Duplicate Edge와 원자성

```mermaid
flowchart TB
    A["Existing A to B edges<br/>e1: cost 10; e2: cost 20"] --> D{"Same endpoints and attrs?"}
    T["Propose e3: A to B, cost 10.0"] --> D
    D -->|Yes| R["DUPLICATE_EDGE"]
    D -->|No| C["Accept if all invariants hold"]
    style R fill:#fee2e2,stroke:#dc2626
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 6. 동일 끝점 Parallel Edge를 허용한다. 다른 ID라도 전체 Attribute가 의미상 동등하면 Reject한다.*

Update나 RemoveAttribute로 동일 내용 Edge가 생겨도 중복을 Reject한다. CT-032/033은 atomic patch 전체가 실패하고 이전 Record, Ledger, Revision과 주변 Graph가 보존되는지 시험한다. Alias나 직접 수정으로 이를 우회할 수 없어야 한다.

### 6.3. Revision 전이

Revision 자체를 제외한 상태의 의미적 변화를 $\Delta$라 정의한다.

$$
\Delta(S,S')=
\begin{cases}
0,&S\equiv S',\\
1,&S\not\equiv S'.
\end{cases}
$$

$$
r'=
\begin{cases}
r,&\text{read, reject, accepted no-op},\\
\text{new token},&\text{accepted changed}.
\end{cases}
$$

실제 Revision은 opaque String이다. r0/r1/r2는 기대 관계에 대한 symbolic label이다. Checker는 Graph별 actual token과의 대응을 만들고 token 재사용, context 및 baseRevision 불일치를 검사한다. CT-031/055는 no-op도 expectedRevision을 검증함을 확인한다.

```mermaid
flowchart TB
    S["State at r"] --> P["Check expected revision and candidate"]
    P -->|Reject| X["Same r / same state"]
    P -->|Valid no-op| N["Same r / changed=false"]
    P -->|Valid changed| C["New token / changed=true"]
    style X fill:#fee2e2,stroke:#dc2626
    style N fill:#dbeafe,stroke:#648dc0
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 7. Revision 전이의 세 경우. Reject와 read 때문에 Revision 또는 Ledger를 바꾸면 안 된다.*

<a id="ct-7"></a>
## 7. CT-07 — Query, Cascade, Snapshot 사례

### 7.1. Cascade 최소 고정점

$$
D_0=\{x\},\qquad
D_{k+1}=D_k\cup
\{e\in E\mid s(e)\in D_k\lor t(e)\in D_k\}.
$$

유한 Entity 집합에서 수렴한 $D^*$만 제거한다. 해당 Edge의 반대 endpoint는 별도 이유로 삭제 집합에 포함되지 않는 한 보존한다.

```mermaid
flowchart TB
    A["Delete A"] --> E1["Delete e1: A to B"]
    E1 --> E2["Delete e2: C to e1"]
    E1 --> E3["Delete e3: e1 to D"]
    E3 --> E4["Delete e4: H to e3"]
    E1 --- B["Keep B"]
    E2 --- C["Keep C"]
    E3 --- D["Keep D"]
    E4 --- H["Keep H"]
    style A fill:#fee2e2,stroke:#dc2626
    style E1 fill:#fee2e2,stroke:#dc2626
    style E2 fill:#fee2e2,stroke:#dc2626
    style E3 fill:#fee2e2,stroke:#dc2626
    style E4 fill:#fee2e2,stroke:#dc2626
    style B fill:#dcfce7,stroke:#65a77b
    style C fill:#dcfce7,stroke:#65a77b
    style D fill:#dcfce7,stroke:#65a77b
    style H fill:#dcfce7,stroke:#65a77b
```

*그림 8. CT-036의 재귀 삭제 의존성. B/C/D/H는 반대 endpoint로 살아남는다.*

실행 후 FE/BE, survivor ID/attrs, exact deletion set, ledger 및 단일 Revision 전이를 검사한다. 실제 저장된 Index가 있다면 Validate에서 incidence와 일치하는지 확인한다. CT-038의 Vertex-directed cycle 및 self-loop는 정상 관계이며 Cascade가 종료해야 한다.

### 7.2. Query와 endpoint inspection

```mermaid
flowchart LR
    A["A"] -->|"e1: member"| B["B"]
    A -->|"e2: manager"| B
    A -->|"self"| A
    C["C"] -->|"e3: describes"| E["e1 as Entity"]
```

*그림 9. e1 as Entity는 동일 Edge의 Entity 관점이다. C의 neighbor는 e1이며 A와 B로 자동 확장되지 않는다.*

CT-041에서 outEdges(A)는 e1, e2, self를 각각 반환한다. neighbors(A,both)는 A, B만 포함한다. neighbors(C,out)는 e1 Record를 반환한다. inspectEndpoints(e1)는 source=A,destination=B이다. CT-039/040은 attrsEq, hasAttrs, missingAttrs의 AND, null/absent 및 Unicode scalar order를 검사한다.

### 7.3. Snapshot과 alias 검증

```mermaid
flowchart TB
    G1["Graph r1: list [1,2]"] --> O["Saved read / mutation snapshot"]
    G1 --> U["Explicit update"]
    U --> G2["Graph r2: list [3]"]
    O --> S["Re-observe: still [1,2]"]
    O --> X["Alias edit: reject or detached copy"]
    X -->|"No change"| G2
    style S fill:#dbeafe,stroke:#648dc0
    style G2 fill:#dcfce7,stroke:#65a77b
```

*그림 10. 반환 Snapshot은 이후 Graph 변경으로 달라지면 안 된다. Alias 수정으로 현재 확정 Graph가 바뀌면 실패이다.*

| Runner probe | 검증 내용 |
|---|---|
| ProbeSavedResult | 저장한 실제 반환 객체의 이전 value/context 안정성 |
| ProbeReturnedAlias | 실제 반환 객체의 중첩 path 수정 시 Graph 불변 |
| ProbeInputAlias | 실제 전달한 attrs/patch.set의 alias 수정 시 Graph 불변 |
| ProbeAllocatorCalls | 실제 제어 Generator 호출 횟수 |
| ProbeDefaultUuid | 격리 authority에서 UUID v4, uniqueness, lookup |

보관 시 실제 반환 객체와 당시 정규화 값 모두 유지한다. Deep copy만 저장하면 실제 반환 객체의 변화가 숨겨질 수 있다. Read-only/frozen 객체의 수정 거부와 detached copy 수정은 모두 적격할 수 있다. Probe는 production API가 아니다.

<a id="ct-8"></a>
## 8. CT-08 — Runner Architecture 및 실행 절차

```mermaid
flowchart TB
    T["Same JSON fixture"] --> P["Python adapter: actual calls"]
    T --> J["JS adapter: actual calls"]
    P --> O1["Observed Python trace"]
    J --> O2["Observed JS trace"]
    T --> K["Independent expected oracle"]
    O1 --> C["Trace checker"]
    O2 --> C
    K --> C
    C --> R["PASS / FAIL / N-A / NOT RUN"]
    style K fill:#ede9fe,stroke:#9675cc
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 11. 실행 Adapter는 실제 결과를 수집하고 checker는 fixture expectation과 비교한다. Checker 자체는 AGraph 구현이 아니다.*

Adapter는 production API의 native input을 구성하고 actual return과 모든 Graph의 state를 관찰한다. 기대 state를 복사해 trace를 만드는 것은 금지한다. 공개 read 및 trusted ledger 증거를 확인한다. Actual trace의 최상위 traceFormat은 agraph-conformance-trace이고 fixtureVersion, implementation, capabilities, scenarios를 제공한다. 각 executed scenario의 step은 id, result, states를 가진다. capabilities에 actual apiVersion, operations, profiles, valueProfiles, features를 기록한다. Actual Revision은 raw token 그대로이며 checker가 symbolic label과의 대응을 만든다.

| File | Purpose |
|---|---|
| AGRAPH_CORE_TEST_FIXTURES.json | 56 scenario, 441 step |
| fixture.schema.json | JSON envelope validation |
| check_conformance.py | Fixture semantic validation 및 실제 trace 판정 |
| CONFORMANCE_TRACEABILITY.json | 전체 372개 원 명세 행, 관련 fixture |
| GETRANKPOINT_DEMO2_SCHEMA.json | P4 demo-2 Schema 입력 |
| GETRANKPOINT_DEMO2_GRAPH.json | P4 demo-2 Full Graph 입력 |
| README.md | Adapter protocol / native recipe / 실행 명령 |
| VALIDATION_REPORT.json | 실제 수행한 fixture/checker 검사 기록 |

Python/JavaScript 실제 binding adapter는 Core 구현과 함께 작성한다. 아래의 python_adapter.py, js_adapter.mjs는 아직 제공되지 않는 파일명의 예이다. 

```sh
python check_conformance.py --self-test
```

이 명령은 fixture structure, expected-state transition 및 synthetic checker test를 수행한다. 실제 adapter 작성 후 아래 명령으로 real trace를 생성하고 검사한다.

```sh
python python_adapter.py AGRAPH_CORE_TEST_FIXTURES.json \
  > python-trace.json
node js_adapter.mjs AGRAPH_CORE_TEST_FIXTURES.json \
  > js-trace.json
python check_conformance.py --trace python-trace.json \
  --trace js-trace.json --report report.json
```

Checker는 실제 adapter command 실행도 지원한다. 자세한 field 및 operation 매핑은 README에 정의한다. 비교기는 명시되지 않은 순서만 정규화하며 error code의 같은 group 허용 집합과 UUID 비결정성을 고려한다.

<a id="ct-9"></a>
## 9. CT-09 — Capability, 판정 및 CI

| Status | Meaning |
|---|---|
| PASS | 실제 target에서 실행 후 result/state 계약 충족 |
| FAIL | 실제 불일치, 또는 부적절한 skip |
| N/A | 명시 선택 기능의 absence-only test가 실제 지원 환경에 적용되지 않음 |
| NOT RUN | 실행 증거 없음, adapter/환경 미구비 |

N/A는 필수 기능 미지원 은폐 수단이 아니다. CT-013/046/047은 general profile, reconnect-edge, transactions 미지원 시 명시 Reject를 검사한다. 지원한다고 선언하면 그 부재 시험만 N/A이며 실제 기능 positive conformance는 별도 필요하다. 알 수 없는 profile이나 value profile은 언제나 Reject한다. 필수 OP/profile 미선언은 gate 실패이다.

```mermaid
flowchart TB
    F["Fixture / contract validation"] --> P["Python target trace"]
    F --> J["JavaScript target trace"]
    P --> C{"Both actual targets pass?"}
    J --> C
    C -->|No| X["Block / fix / repeat"]
    C -->|Yes| G["P1 conformance gate"]
    G --> R["P3 SOCS baseline and regression"]
    R --> S{"Domain results preserved?"}
    S -->|Yes| M["Approve SOCS integration"]
    S -->|No| X
    style G fill:#dcfce7,stroke:#65a77b
    style M fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 12. P1의 conformance gate와 P3의 응용 계산 Regression gate를 별도로 둔다.*

CI는 source commit, fixture/version, 구현 언어 및 버전, 실제 capability, report를 보존한다. Checker exit 0은 fixture validation이나 단일 target 검증에도 가능하다. 두 언어 release gate는 crossLanguageGate=true 여부와 actual independent Python/JS target provenance를 CI에서 확인해야 한다. Adapter label만 다르게 붙인 것을 독립 구현 증거로 이용하지 않는다. Fail/NOT RUN이면 gate를 통과하지 않는다.

<a id="ct-10"></a>
## 10. CT-10 — 전체 Traceability와 단계별 확장

### 10.1. Existing register

| Source | Rows | 영역 |
|---|---:|---|
| Formal Model C-01~212 | 212 | 전체 이론 및 구현 |
| API Contract AC-T01~32 | 32 | P1 및 후속 계약 |
| Interchange IF-T01~30 | 30 | P2 이후 |
| Domain Schema SS-T01~54 | 54 | P4 이후 |
| Application Generator AGT-01~44 | 44 | P4~P7 |
| Total | 372 | 실제 target NOT RUN |

원 요구가 여러 명세에 반복되므로 372를 독립 실행 테스트 수로 해석하지 않는다. 87개 원 항목에 56개 P1 fixture와 직접 또는 부분 관련 링크가 있다. C-99처럼 재시작/DB/migration도 포함한 원 항목은 P1 Graph ID 비교 사례만으로 전체를 검증했다고 주장할 수 없다. 전체 원 항목의 execution은 NOT RUN이며 relatedP1Fixtures는 authoring 관련성이다. earliestOrPrimaryPhase는 후속 구현을 위한 권장 분류다.

### 10.2. 후속 단계

| Phase | 추가 fixture 대상 |
|---|---|
| P2 | IF-T01~30, Full/Partial/checkpoint, Float64/DateTime codec, ID ledger restore, delta |
| P3 | SOCS Regression, Runtime profile, legacy ID/참조 mapping, Snapshot/DEVS/Decision/Optimizer |
| P4 | SS-T01~54, typed Schema/Type, Cardinality, Transaction, Partial Graph, traversal |
| P5 | MongoDB Layout B/C, Memory ↔ DB, crash/commit failure, checkpoint, ID lifetime |
| P6 | GetRankPoint 업무 Action, sync/OCC, retry/dedup, SQL migration, Ranking 비교 |
| P7 | Authorization, privacy scope, audit/history/recovery, public deployment gate |
| Optional | 필요에 따라 merge, general cycle, isomorphism, atomic batch, reconnect |

**P4-07 실행 주석:** [통합 reference gate](../tests/phase4/README.md)는 P1/P2 및 P4의 실제 공통 suite를 연속 실행하고, 각 결과·기대 건수·source SHA를 검증한다. [RUN-009](TEST_REPORT.md#run-009)는 실행 증거이며 모든 372개 source register 또는 실제 Domain/Storage/Authorization 구현의 인증을 뜻하지 않는다.


Demo-2 Schema 및 Full Graph JSON의 원 예제를 P4 시작 데이터로 kit에 포함하였다. 이 데이터는 아직 P4 실행 Fixture/Codec 통과 evidence가 아니다. SinglesMatch는 2 distinct Player, DoublesMatch는 2 distinct Team 및 각각 2 distinct Player, scores는 PlayedIn Edge Attribute이다. 경기 전체 4명의 중복 여부나 완료 scoring은 업무 검증이다. Match와 양 Team의 원자 생성/삭제 및 team minimum violation은 SS-T41~54로 확장한다.

<a id="ct-11"></a>
## 11. CT-11 — Security Boundary와 후속 테스트

### 11.1. Model transparency는 data disclosure가 아니다

Client Memory, Server Memory, Persistent Model이 하나의 추상 AGraph를 따르는 것은 개발과 검증을 단순화한다. 하지만 동일한 논리 Record 계약은 Client에게 모든 Entity/Edge/Attribute를 제공하라는 뜻이 아니다. Client의 JavaScript, memory, 네트워크 응답은 사용자가 관찰하고 변경할 수 있다고 가정한다. Schema 구조를 비밀로 하여 권한을 보호하려 하지 않는다. 민감한 값/운영 metadata/DB credential을 승인되지 않은 Client에 제공하지 않는다. UUID의 예측 곤란성이나 UI의 버튼 숨김은 권한 검사의 대체가 아니다.

```mermaid
flowchart TB
    C["Untrusted Client: JS AGraph"] --> R["Scoped request"]
    R --> S["Trusted Server: authorize + validate"]
    S --> V["Authorized Partial Graph / View"]
    V --> C
    S ---|"Read / atomic commit"| D["Persistent Graph / ledger / private data"]
    C -. "Direct DB access" .-> X["Reject"]
    style C fill:#dbeafe,stroke:#648dc0
    style S fill:#dcfce7,stroke:#65a77b
    style D fill:#ede9fe,stroke:#9675cc
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 13. 논리 모델을 유지하면서 신뢰 경계를 분리한다. Client는 승인된 representation만 받고 Server가 완전한 권위 상태에서 검증한다.*

서버에는 선수의 이름, 이메일, 역할 및 Ranking 이력이 있어도 일반 Client에는 공개 이름과 해당 리그의 승인 정보만 보내면 된다. 일부 Attribute가 생략된 경우 정규 Partial Graph가 아닌 Partial View로 표기한다. 누락을 실제 부재나 삭제로 해석하지 않는다(DP-30/DP-37). 권한 context가 바뀌면 Graph Revision이 동일해도 표현 범위가 달라질 수 있다.

공식 OWASP API Security Top 10 (2023)의 API1 및 API3은 ID 기반 객체 권한 누락 및 property 수준의 과다 공개/무권한 변경을 주요 위험으로 설명한다. AGraph의 endpoint와 Attribute에도 이 검증이 필요하다. DP-37 default deny, 최신 권한 검사 및 보호 정보 비누설을 실제 service에서 검증한다.

### 11.2. Security tests (future, NOT RUN)

| Test / 관련 요구 | 검증 목표 |
|---|---|
| SEC-01 (C-151~154) | 타 클럽 Entity ID 직접 입력 시 무권한 읽기/변경 거부 |
| SEC-02 (C-158/203/204) | 민감 Attribute, query/aggregate/error 비누설; 승인된 patch만 허용 |
| SEC-03 (C-157/205) | 보호 endpoint 및 재귀 Edge의 안전한 제외/제한 |
| SEC-04 (C-159) | 실제 Cascade 모든 보호 효과 권한 검사; 하나라도 미승인 시 전체 Reject |
| SEC-05 (C-156/160/206) | Client 주장 Role에 따른 자기 승인/권한 철회 이후 재사용 거부 |
| SEC-06 (C-161/207) | 직접 Mutation, delta/export/retry/checkpoint의 권한 우회 방지 |
| SEC-07 (AGT-28/29) | public 배포 시 정책 누락 차단, 직접 DB 접근 차단 |
| SEC-08 (AGT-31/32) | Server가 권한 및 base Revision 검사; retry/충돌 계약 검증 |

위 항목은 기존 DP-37/36의 요구를 구체화한 향후 테스트 계획이다. P1에 인증서버나 DB 보안 기능을 강제하지 않는다. P4~P7에서 신뢰 경계를 유지하고 public deployment 전 실제 security conformance 및 운영 보안 검토를 완료해야 한다. Full Authority Graph 전체를 기본 Client payload로 전송하지 않는다.

<a id="ct-12"></a>
## 12. CT-12 — Implementation plan 및 종료 기준

### 12.1. 이번 산출물 확인 사항

- 56개 Scenario / 441 step의 JSON 및 JSON Schema envelope validation.
- 공통 ID, Kind, endpoint closure, duplicate content, profile DAG, allocation/Revision transition을 검사하는 Python checker. Query의 기대 결과와 Cascade 집합의 독립 확인.
- Node.js에서 같은 JSON parse, 시나리오/단계 수 및 Float64 tag 검증.
- Synthetic trace 기반 checker self-test 10개. 중간 상태 오류, 잘못된 code, 미실행, 잘못된 N/A, token 재사용, ledger 손실 등 검출.

실제 확인 결과는 VALIDATION_REPORT.json에 기록한다. 실제 AGraph Python/JS Core 및 MongoDB는 실행하지 않았으므로 적합성 상태는 NOT RUN이다. 모든 기대 사례가 완전하다는 형식 증명이나 모든 가능한 입력을 검사했다는 뜻도 아니다.

### 12.2. 실제 구현 순서

1. Repository branch, Python/JavaScript 및 shared tests 구조 확정, 기존 source baseline pin.
2. 실제 P1 test adapter skeleton 및 CT-001~006부터 실행. 최초 실패/NOT RUN을 정직하게 표시.
3. Core ID/Kind/ledger, Vertex/Edge 생성, qualified ref, 초기 structural profile.
4. Portable Value/Float64/DateTime, copy isolation, duplicate/atomic patch/Revision.
5. Cascade/query/content equality/Validate/error precedence, P1 전체 fixture 양쪽 실행.
6. Property/fault-injection tests 및 성능 측정, 필요 Index 구현.
7. P1 gate를 통과한 뒤 P2 Codec 및 P3 SOCS 적용, P4~7 확장.

```mermaid
flowchart TB
    R["P0: repository / fixture format"] --> G["P1a: IDs / profiles / CRUD"]
    G --> V["P1b: portable values / mutation"]
    V --> Q["P1c: cascade / query / validation"]
    Q --> T["Run both adapters + all P1 fixtures"]
    T -->|Fail| V
    T -->|Pass| P["P2 Codec / P3 SOCS"]
    P --> S["P4 Schema / P5 DB / P6 app / P7 security"]
    style T fill:#dbeafe,stroke:#648dc0
    style P fill:#dcfce7,stroke:#65a77b
```

*그림 14. 전체 Domain 및 저장 기능을 기다리지 않고 검증 가능한 Core부터 개발한다.*

### 12.3. Fixture catalog (P1)

CT-001 등의 번호는 실행 Scenario ID이며 CT-01 등의 짧은 번호는 이 문서의 설계 결정 번호이다. 모든 단계 및 결과는 별도 JSON에 작성되어 있다.

| Scenario | Scope | Steps |
|---|---|---:|
| CT-001 | Default graph, capabilities and initial empty state | 5 |
| CT-002 | Explicit graph ID cannot be allocated twice | 4 |
| CT-003 | Shared identity space and namespace | 9 |
| CT-004 | Explicit ID/attrs omission versus null | 7 |
| CT-005 | Case, whitespace and Unicode normalization do not alter ID | 7 |
| CT-006 | Live, retired and never allocated | 13 |
| CT-007 | Custom candidates: live and retired collision retry | 6 |
| CT-008 | Custom allocator retries exactly 16 candidates | 6 |
| CT-009 | Default UUID v4 candidate strategy (property probe) | 1 |
| CT-010 | All four endpoint combinations, Edge-to-Edge and loop on existing edge | 10 |
| CT-011 | Vertex-only profile rejects edge endpoints but permits ordinary cycles | 10 |
| CT-012 | Missing endpoint versus explicit self dependency | 5 |
| CT-013 | General cyclic dependency profile when not declared | 2 |
| CT-014 | Unknown profile and value profile rejected, no downgrade | 3 |
| CT-015 | Directed cycles and Vertex self-loop in initial-general | 11 |
| CT-016 | Same endpoints different attrs; reversed direction is distinct | 8 |
| CT-017 | 10 and 10.0 duplicate; rejected provisional ID can be allocated | 7 |
| CT-018 | Recursive Map equality but List order matters | 7 |
| CT-019 | Boolean, number, String, Null and absent are distinct | 11 |
| CT-020 | Negative zero equals zero; explicit IEEE binary64 values | 7 |
| CT-021 | Reject unsafe, non-finite and unsupported native values | 12 |
| CT-022 | DateTime exact instant equality, different timezone; String distinct | 8 |
| CT-023 | Invalid DateTime inputs and unpaired Unicode scalar | 8 |
| CT-024 | Ordinary Map keys remain data, multilingual names | 4 |
| CT-025 | Explicit EntityRef forbidden inside attrs; ID string is data | 6 |
| CT-026 | Qualified local reference works; foreign ref rejects | 10 |
| CT-027 | Full lookup absence, strict mutation and adjacency | 10 |
| CT-028 | Patch replaces complete nested map; structural keys are attrs only | 4 |
| CT-029 | Set null is not remove; missing removal rejects | 7 |
| CT-030 | Atomic patch format violations and missing removal | 7 |
| CT-031 | No-op, same revision, stale OCC including no-op | 8 |
| CT-032 | Update duplicate rejects with no partial state; sequential swap rejects | 9 |
| CT-033 | Removing distinguishing attr creates duplicate and rejects | 7 |
| CT-034 | Read snapshots and MutationResult stable across subsequent changes | 13 |
| CT-035 | Input alias protection for nested AttrMap | 7 |
| CT-036 | Cascade transitive Edge dependencies and survivor endpoints | 22 |
| CT-037 | Delete Edge itself, not its endpoint vertices | 11 |
| CT-038 | Cascade with ordinary directed cycle and self-loop | 11 |
| CT-039 | Selection AND, attribute filter value equality, Null versus missing | 10 |
| CT-040 | Unicode scalar lexicographic order differs from UTF-16 | 8 |
| CT-041 | Parallel edge incidence, distinct neighbors, filter applies to Edge | 15 |
| CT-042 | Read-only queries, info and validation preserve revision and ledger | 12 |
| CT-043 | Explicit cross-Graph content equality; insertion order ignored | 13 |
| CT-044 | Content equality ignores revision, historical allocations and profile | 7 |
| CT-045 | Error priority: input scope then revision then ID then endpoint | 6 |
| CT-046 | Unsupported ReconnectEdge is explicit, never silent | 5 |
| CT-047 | Unsupported transactions are explicit, graph unchanged | 4 |
| CT-048 | One player in multiple clubs with independent relationships | 11 |
| CT-049 | Untyped ordinary type update, no mandatory schema | 5 |
| CT-050 | Attribute structure cannot bypass ID/Kind mutation | 5 |
| CT-051 | Read results reflect exact revision before/after mutation | 6 |
| CT-052 | Unicode-safe graph IDs and independent local identities | 7 |
| CT-053 | Same endpoint and no attrs is duplicate, failed ID reusable | 5 |
| CT-054 | Same-group error flexibility: invalid value or invalid endpoint | 3 |
| CT-055 | Mutation result and ledger unchanged on invalid expected revision | 6 |
| CT-056 | Different edge endpoint role yields distinct Edge-to-Edge content | 10 |

### 12.4. Review checklist

| Decision | 권장 기준 |
|---|---|
| CT-01 | 명세 기반 독립 기대값 |
| CT-02 | P1 필수 profile 및 전체 확정 관찰 상태 |
| CT-03 | Versioned JSON operation trace |
| CT-04 | Native input recipe / normalized value 분리 |
| CT-05 | 매 step result/state, error, revision 확인 |
| CT-06 | ID 생애주기, duplicate/atomic/no-op 검증 |
| CT-07 | Query, closure, nested alias 방어 |
| CT-08 | 실제 binding adapter / 독립 checker 분리 |
| CT-09 | PASS/FAIL/N/A/NOT RUN 및 CI provenance |
| CT-10 | 372개 source register 추적, authoring과 실행 분리 |
| CT-11 | 동일 논리 모델과 제한된 데이터 공개 분리 |
| CT-12 | 작은 Core부터 실제 양쪽 테스트 및 Regression |

이제 P1의 구현을 시작할 수 있게 초기 fixture 및 실행 문법을 제안하였다. 사용자 최종 승인 또는 Core conformance 통과를 주장하지 않는다. 기존 DP-01~38을 다시 논의하지 않고 구현 과정에서 필요한 상세 fixture를 보완한다.

<a id="ct-13"></a>
## 13. 참고 문서

- Formal Model v1.0.1: §12.8 C-01~C-212.
- Design Principles v1.0.1: DP-01~38.
- API Contract v0.1.0: AC-01~15, OP-01~18, §15.4 AC-T01~32.
- Interchange Format v0.1.0-draft.1: IF-01~12, IF-T01~30.
- Schema Specification v0.1.0-draft.2: SS-01~14, §15 demo-2, SS-T01~54.
- Application Generator Specification v0.1.0-draft.1: AG-01~15, AGT-01~44.
- AGraph Implementation Plan: Phase 0~7.
- OWASP API Security Top 10 (2023), API1/API3. [Official reference](https://api-security.owasp.org/editions/2023/en/0x11-t10/).

<a id="ct-index"></a>
## 주제 색인 (Index)

| Topic | Section |
|---|---|
| Alias / Snapshot | [§7.3](#ct-7) |
| Allocation Ledger / ID lifecycle | [§2](#ct-2), [§6.1](#ct-6) |
| API coverage | [§5.1](#ct-5), [§12.3](#ct-12) |
| Authorization / Data disclosure | [§11](#ct-11) |
| Capability / N/A | [§9](#ct-9) |
| Cascade / Closure | [§7.1](#ct-7) |
| CI / Exit criteria | [§9](#ct-9), [§12](#ct-12) |
| Conformance vs. Regression | [§1](#ct-1), [§9](#ct-9) |
| DateTime / Float64 | [§4](#ct-4) |
| Duplicate edge | [§6.2](#ct-6) |
| Error code / outcome | [§5.2](#ct-5) |
| Expected state / oracle | [§2](#ct-2), [§3](#ct-3), [§8](#ct-8) |
| JSON Fixture / recipe | [§3](#ct-3), [§4](#ct-4) |
| MongoDB / storage | [§10.2](#ct-10), [§11](#ct-11) |
| Partial Graph / Partial View | [§10](#ct-10), [§11](#ct-11) |
| Query / adjacency / neighbors | [§7.2](#ct-7) |
| Revision / OCC / no-op | [§6.3](#ct-6) |
| Runner / trace protocol | [§8](#ct-8) |
| Singles / DoublesMatch | [§10.2](#ct-10) |
| Traceability / future phase | [§10](#ct-10) |
| Unicode scalar | [§4.3](#ct-4), [§7.2](#ct-7) |
