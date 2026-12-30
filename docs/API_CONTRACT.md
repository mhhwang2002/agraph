# AGraph — Common API Contract

**Version:** 0.1.0  
**Status:** Phase 0 — API contract baseline; AC-01–AC-04 user-approved; AC-05–AC-15 decided under delegated authority. Implementation and conformance execution pending.  
**Date:** 2026-12-28  
**Normative basis:** AGraph Formal Model v1.0.1 and Design Principles DP-01–DP-38.  
**Implementation target:** Python and JavaScript memory-only Core (Phase 1); subsequent adapters and capabilities preserve the same semantics.

> 이 문서는 합의한 수학적 모델을 변경하지 않는다. 이론 명세가 무엇이 유효한 AGraph인지 정의한다면 이 문서는 유효한 AGraph를 생성·조회·변경하는 연산의 계약을 정의한다. AC-01~04는 사용자와 개별 합의하였고 AC-05~15는 2026-12-28 사용자 위임에 따라 권장 정책으로 확정하였다. 후속 Phase의 구체적 wire format, adapter, schema 언어, Runtime Profile 및 전체 테스트 실행 문법은 별도 사양으로 정한다. 명세 확정은 구현 또는 Conformance 통과를 뜻하지 않는다.

## 목차 (Contents)

1. [목적과 명세 계층](#ac-1)
2. [지원 범위와 Capability](#ac-2)
3. [공통 타입, ID 및 값 계약](#ac-3)
4. [연산 결과 및 상태 전이](#ac-4)
5. [Core API 목록과 Language Bindings](#ac-5)
6. [Graph와 Entity 생성 및 조회](#ac-6)
7. [Attribute 변경 및 Edge 재연결](#ac-7)
8. [Cascade Deletion](#ac-8)
9. [Query, Adjacency, Neighbor](#ac-9)
10. [Graph 동등성 및 검증](#ac-10)
11. [Error Contract 및 우선순위](#ac-11)
12. [Transaction 및 후속 Capability](#ac-12)
13. [Portable Interchange 및 Storage 계약](#ac-13)
14. [SOCS 통합과 Runtime Profile](#ac-14)
15. [Conformance Fixture 및 종료 기준](#ac-15)
16. [API 결정 사항 및 검토 상태](#ac-16)
17. [근거와 범위](#ac-17)
18. [주제 색인](#ac-index)

<a id="ac-1"></a>
## 1. 목적과 명세 계층

```mermaid
flowchart TB
    M["Formal Model v1.0.1<br/>DP-01 ~ DP-38; I-01 ~ I-24"] --> A["Common API Contract<br/>Inputs, outcomes, transitions"]
    A --> P["Python binding"]
    A --> J["JavaScript binding"]
    A --> C["Future Storage / Service adapters"]
    A --> W["Interchange Format<br/>Separate wire contract"]
    P --> T["Common conformance fixtures"]
    J --> T
    C --> T
```

*그림 1. 구현 언어, 저장 기술 및 실제 인터페이스가 달라도 의미 계약을 공유한다.*

- **Formal Model:** Entity, Identity, Attributes, Edge, Invariants와 추상 연산의 의미를 정의한다.
- **API Contract:** 각 지원 연산의 입력, 전제조건, 관찰 가능한 성공/실패 결과, 사후조건 및 검증 시점을 정의한다.
- **Language Binding:** Python의 snake_case, JS의 camelCase, 객체·예외 표현 등 언어별 인터페이스이다.
- **Interchange Format:** Canonical Record를 JSON 등으로 표현하는 별도 문서이다. API의 논리 타입과 필드명이 자동으로 확정 Wire Format이 되는 것은 아니다.

DP-16에 따라 기존 SOCS/Python 및 JS 코드와 호출부, 클래스, 내부 자료구조를 변경할 수 있다. 새 API의 하위 호환성은 선택 사항이며 기존 응용의 계산 정확성과 명시적 데이터 Migration은 검증한다.

<a id="ac-2"></a>
## 2. 지원 범위와 Capability

### 2.1. Structural Profile (AC-01 agreed)

**AC-01 — Default Structural Profile (합의, 2026-12-28).** 새 AGraph의 기본 Structural Profile은 `initial-general`이고 초기 Value Profile의 기본값은 `portable-v1`이다. Phase 1에서는 `initial-general`과 선택적으로 더 엄격한 `vertex-only`를 하나의 공통 AGraph Core로 지원한다. Profile이 별도의 Core 구현 또는 별개의 클래스 계층을 요구하지 않는다. 추상 `general` Profile은 Edge의 자기 참조 및 순환 의존성을 허용하지만, 실제 사용처가 생기기 전까지는 구현하지 않는다. 지원하지 않는 Profile이나 구조를 요청하면 명시적으로 Reject하고 묵시적으로 하위 Profile로 바꾸거나 관계를 삭제하지 않는다. 이론의 DP-09/16/17 및 선택적 Runtime Profile 원칙은 그대로 유지한다.

| 연결 형태 | `vertex-only` | `initial-general` | `general` |
|---|:---:|:---:|:---:|
| Vertex → Vertex | ✓ | ✓ | ✓ |
| Vertex → Edge | — | ✓ | ✓ |
| Edge → Vertex | — | ✓ | ✓ |
| Edge → Edge | — | ✓ | ✓ |
| Vertex Self-loop | ✓ | ✓ | ✓ |
| 일반 Directed Cycle | ✓ | ✓ | ✓ |
| Edge 자기 참조 | — | — | ✓ |
| Edge 간 순환 참조 | — | — | ✓ |

세 Profile의 허용 상태 집합에는 다음과 같은 진포함 관계가 성립한다.

$$
\mathcal{G}_{V} \subsetneq \mathcal{G}_{Init} \subsetneq \mathcal{G}_{General}.
$$

```mermaid
flowchart TB
    subgraph G["General (필요 시 구현)"]
        direction TB
        GC["Edge 자기 참조 / 순환 의존성"]
        subgraph I["Initial General (기본)"]
            direction TB
            IC["네 가지 endpoint 조합; Edge dependency DAG"]
            subgraph V["Vertex-only (선택)"]
                VC["V-to-V; 일반 loop/cycle 허용"]
            end
        end
    end
    style G fill:#ede9fe,stroke:#9675cc
    style I fill:#dbeafe,stroke:#648dc0
    style V fill:#dcfce7,stroke:#65a77b
```

*그림 2. Structural Profile의 포함 관계. Vertex-only는 Initial General의 제한적 Profile이고, Initial General은 추상 General Profile의 부분집합이다.*

```mermaid
flowchart LR
    A(("A")) -->|"e1"| B(("B"))
    B -->|"e2"| A
    classDef ok fill:#dcfce7,stroke:#16a34a
    class A,B ok
```

*그림 3. 허용되는 일반 Directed Cycle. e1과 e2의 끝점은 모두 Vertex이므로 Edge dependency graph에는 이 순환이 존재하지 않는다.*

```mermaid
flowchart LR
    E1["Edge e1"] -->|"references as endpoint"| E2["Edge e2"]
    E2 -->|"references as endpoint"| E1
    classDef bad fill:#fee2e2,stroke:#dc2626
    class E1,E2 bad
```

*그림 4. 초기에는 미지원하는 Circular Edge Dependency. 그림의 화살표는 Edge 자신의 source/destination이 다른 Edge를 참조하는 의존성이다. e1과 e2가 서로를 참조한다. DP-17에 따라 실제 사용처가 생기면 일반 Profile에서 구현한다.*

```mermaid
flowchart LR
    A((A)) -->|e1| B((B))
    B -->|e2| A
    B -->|e3| B
    C((C)) -->|e4| E["e1: Edge Entity"]
    E -->|e5| D((D))
    E -->|e6| E
```

*그림 5. A↔B, B→B는 일반 directed cycle과 Self-loop이며 허용된다. e4, e5, e6의 끝점 중 e1은 기존 Edge Entity이다. e6은 e1의 Self-loop이며 e6 자신을 참조하지 않으므로 초기 Profile에서도 허용될 수 있다.*

초기 구현에서 금지하는 순환은 Endpoints의 방향만으로 만들어지는 일반 순환이 아니라 다음과 같이 Edge가 다른 Edge를 끝점으로 참조하는 의존 관계의 순환이다.

$$
H_G=(E,R_G),\qquad
R_G=\{(e,f)\in E^2\mid f=s(e)\lor f=t(e)\}.
$$

지원하는 초기 상태는 $H_G$가 DAG인 상태이다. 예를 들어 e1과 e2가 서로를 끝점으로 참조하거나 e1이 자기 자신을 끝점으로 참조하는 상태는 Reject한다. 이는 이론의 금지가 아니라 DP-17에 따른 지원 범위이다.

#### 2.1.1. 응용별 Profile 선택과 생성 API

| 응용 | 권장 Structural Profile |
|---|---|
| SOCS A* Path Planning | Vertex-only |
| SOCS Decision Tree | Vertex-only |
| SOCS DEVS | Vertex-only |
| GetRankPoint | Initial General |
| 도서관리 시스템 | Initial General |
| 범용 AGraph 응용 | Initial General |

이 표는 응용별 권장 사항이지 강제 설정은 아니다. SOCS에도 Edge-to-Edge 관계가 필요한 경우 Initial General을 선택할 수 있다. GetRankPoint에서는 League Vertex에서 Match Edge로의 관계 등 범용 연결을 이용할 수 있다.

```python
graph = AGraph.create()                         # initial-general, portable-v1
restricted = AGraph.create(profile="vertex-only")
```

```javascript
const graph = AGraph.create();                  // initial-general, portable-v1
const restricted = AGraph.create({profile: "vertex-only"});
```

기본 생성과 Vertex-only 선택 모두 같은 AGraph API를 이용한다. 기존 코드의 Version/Profile 또는 함수 Attribute를 이유로 새 Core의 공리를 완화하지 않는다. SOCS의 Runtime Profile 지원은 Phase 3의 실제 요구에 맞춰 별도 정의한다.

### 2.2. Value Profile과 기능 선언

| Capability | Phase 1 목표 | 확장 단계 |
|---|---|---|
| Core Entity CRUD / adjacency / semantic equality | 필수 | — |
| `portable-v1` 값 영역 (AC-01 기본값) | 필수 | P2에서 Codec |
| `vertex-only`, `initial-general` (AC-01 기본값은 initial-general) | 필수, 공통 Core | 실제 General cyclic dependency는 필요 시 |
| `reconnect-edge` | 계획상 후속, 초기에는 미지원 가능 | P4 또는 필요한 시점 |
| `portable-interchange`, `checkpoint` | 미지원 | P2 |
| `runtime-values` | 미지원 | P3 SOCS |
| `typed-schema`, `transactions`, `partial-query`, `traversal` | 미지원 | P4 (P3에서 필요한 원자 composition 선행 가능) |
| `atomic-batch`, `edge-merge`, `graph-merge`, `isomorphism`, `general-cyclic` | 미지원 | 구체적 사용처에 따라 선정 |
| `persistence`, `synchronization`, `authorization`, `history` | 미지원 | P5~P7 |

Phase 1 목표는 향후 구현에 요구하는 범위이지 현재 기능 지원 선언이 아니다. 실제 라이브러리는 `describeCapabilities()`를 통해 구현 버전, API 버전, 지원 Profile 및 연산별 Capability를 명시한다. Graph 인스턴스는 자신의 활성 structural/value profile과 schema 정보 및 사용 가능한 기능을 별도로 알려준다. 지원하지 않는 연산의 호출은 부분 성공이나 조용한 downgrade가 아니라 `UNSUPPORTED_FEATURE`로 거부한다. 기능 자체를 선언하지 않는 언어 binding에도 공통 Runner는 이 결과를 재현할 수 있어야 한다.

<a id="ac-3"></a>
## 3. 공통 타입, ID 및 값 계약

### 3.1. Logical Record

다음 TypeScript 스타일 정의는 언어 독립적 논리 타입을 간결하게 표현한 것이다. AC-02에서 GraphId, EntityId 및 EntityRef의 기본 의미를 합의했으나 실제 TypeScript 코드 또는 JSON Schema 확정본은 아니다.

```typescript
type GraphId = string;
type EntityId = string;
type Revision = string;   // opaque commit token
type MutationOptions = { expectedRevision?: Revision };
type AddOptions = MutationOptions & { id?: EntityId };
type EntityKind = "vertex" | "edge";
type EntityRef = { graphId: GraphId; id: EntityId };
type EntityKey = EntityId | EntityRef;

type AttrMap = ReadonlyMap<string, Value>;
type VertexRecord = { id: EntityId; kind: "vertex"; attrs: AttrMap };
type EdgeRecord = {
  id: EntityId; kind: "edge";
  src: EntityId; dst: EntityId; attrs: AttrMap;
};
type EntityRecord = VertexRecord | EdgeRecord;

type StructuralProfile = "vertex-only" | "initial-general" | "general";
type GraphOptions = {
  profile?: StructuralProfile;
  valueProfile?: string;
  graphId?: GraphId;
  // Allocator injection is available only at a trusted local boundary.
};
```

`EntityRecord`는 소속 Graph의 context에서 해석한다. `EntityRef`는 조회 또는 연산의 **식별자 입력**으로만 이용한다. Graph-local ID 문자열은 호출 대상 Graph에서 해석하므로 다른 Graph의 핸들을 local 문자열로 자동 변환하지 않는다. Qualified ref의 Graph ID가 다르면 `CROSS_GRAPH_REFERENCE`이다. Foreign Entity 객체를 전달하여 자동 참조하도록 허용하지 않는다.

```json
{"id":"P001","kind":"vertex","attrs":{"type":"Player","name":"Moon"}}
```

```json
{"id":"E001","kind":"edge","src":"P001","dst":"C001","attrs":{"type":"MemberOf"}}
```

위 JSON은 개념 설명용 record 예이고 실제 집합 직렬화의 완전한 payload는 아니다. 구조적 필드 `id`, `kind`, `src`, `dst`와 사용자 Attribute 공간은 분리한다. 예를 들어 `attrs.id`라는 일반 값이 있더라도 구조적 ID가 아니다. Typed profile을 활성화할 때만 `attrs.type`에 Domain Type 규칙을 적용한다.

### 3.2. Entity ID, Graph ID와 할당 정책 (DP-02/03/04/09/11/20/21/32)

#### 3.2.1. Graph ID / Entity ID 자료형과 Qualified ID (AC-02 agreed)

**AC-02 — ID representation (합의, 2026-12-28).** 신규 API의 GraphId와 EntityId는 서로 다른 논리적 역할을 가지되 공통된 물리적 자료형 String으로 표현한다. Graph 내부에서는 Local Entity ID를, Graph 외부에서는 (GraphId, EntityId)의 Qualified ID를 사용한다. Vertex와 Edge는 동일 Graph 내 하나의 Entity ID 공간을 공유한다. Namespace를 포함한 사용자 지정 ID를 허용하며 UUID 형식을 강제하지 않는다. 기존 ID는 명시적으로 충돌 없는 Mapping을 정의하여 보존하고, 암묵적 타입 변환 또는 재할당을 금지한다.

| ID 후보 자료형 | 장점 | 고려 사항 |
|---|---|---|
| Integer | 간결하고 비교가 단순 | JS 정수 표현 범위, 복합 Namespace 제약 |
| String | 언어 및 저장소 독립적, UUID·Namespace·업무 ID 표현 가능 | 문자열 저장 및 비교 비용 |
| UUID 전용 타입 | 표준화한 표현 | 모든 기존 ID에 적합하지 않음 |
| Object | 복합 식별자 표현 가능 | 비교 및 직렬화 복잡성 |

Python과 JS의 논리 binding은 각각 String과 string을 사용한다. 이는 Graph ID와 Entity ID가 논리적으로 상호교환 가능하다는 뜻이 아니다. ID는 비어 있지 않은 유효 Unicode scalar sequence로 제한하며 대소문자, 공백, Unicode normalization form을 암묵적으로 변경하지 않는다. 숫자 `1`을 문자열 `"1"`로 자동 변환하지 않는다. Graph ID의 불변성은 DP-32, 같은 Graph의 Entity ID 및 Kind 불변성은 DP-11에 따른다.

어떤 Entity의 전체 식별자가 Graph ID $g$와 Local Entity ID $i$의 쌍이면

$$
\operatorname{Identity}(x)=(g,i),
$$

$$
(g_1,i_1)=(g_2,i_2)\iff g_1=g_2\land i_1=i_2.
$$

```mermaid
flowchart LR
    subgraph G1["Graph G1"]
        P1(("P001"))
        T1["Tennis Player"]
        P1 --- T1
    end
    subgraph G2["Graph G2"]
        P2(("P001"))
        T2["Library Member"]
        P2 --- T2
    end
    G1 --- R1["(G1, P001)"]
    G2 --- R2["(G2, P001)"]
    R1 -.- NE["Different qualified identities"]
    R2 -.- NE
    style G1 fill:#dbeafe,stroke:#648dc0
    style G2 fill:#dcfce7,stroke:#65a77b
```

*그림 6. 독립 Graph G1과 G2에 동일한 Local ID P001이 존재할 수 있다. Qualified ID가 다르므로 동일 Entity가 아니다.*

Graph가 이미 주어진 경우에는 Local ID가 충분하다. 예: `graph.get_entity("P001")`. Graph 밖에서 식별할 때는 다음과 같은 구조적 EntityRef를 이용한다.

```json
{"graphId":"G001","id":"P001"}
```

EntityRef는 식별 및 조회/연산의 context 검증을 위한 값이지 다른 Graph와 직접적인 Edge를 만드는 권한이 아니다. 서로 다른 Graph의 qualified reference를 한 Graph의 Edge endpoint로 사용하면 local ID가 우연히 같아도 Reject한다(DP-09/32). DP-24에 따라 논리적 참조를 Attribute 내부로 숨기지 않는다.

**Legacy Migration 예:** 여러 relational table의 Primary Key가 같은 숫자라도 stable 논리 Namespace를 통해 통합 Graph에서 구별하도록 명시적으로 Mapping할 수 있다.

| 기존 Table | 예시 Primary Key | Mapping 예시 (새 논리 ID) |
|---|---:|---|
| Players | 101 | `player:101` |
| Clubs | 101 | `club:101` |
| Leagues | 101 | `league:101` |
| Matches | 101 | `match:101` |

위 ID는 설명을 위한 예시에 불과하다. Namespace는 반드시 DB 또는 Table 이름일 필요가 없으며, 물리 이름이 바뀌어도 유지되는 논리적 Namespace를 선택한다. 원본 시스템에서 숫자 1과 문자열 "1"을 다른 ID로 사용한 경우에는 둘의 구별을 보존하는 가역적인 codec 또는 명시적 Mapping을 적용한다. Python object key 역시 의미가 확인된 명시적 대응으로 변환한다. 실제 GetRankPoint schema를 확인하기 전까지 이 예시를 운영 Migration 규칙으로 확정하지 않는다.

```mermaid
flowchart TB
    L["Logical Entity ID<br/>player:101"] --> P["PostgreSQL<br/>Players.id = 101"]
    L --> M["MongoDB<br/>entities collection"]
    P --- K["Storage migration<br/>same Graph ID and Entity ID"]
    M --- K
    style L fill:#dcfce7,stroke:#65a77b
    style P fill:#dbeafe,stroke:#648dc0
    style M fill:#ede9fe,stroke:#9675cc
```

*그림 7. 물리적 저장 구조가 PostgreSQL에서 MongoDB로 바뀌더라도 동일 논리 Entity의 ID는 유지한다(DP-03).*

`"P001"`, `"player:101"`, `"decision:42"`, `"550e8400-e29b-41d4-a716-446655440000"` 같은 유효한 String 후보를 허용할 수 있다. UUID는 ID의 생성 전략이지 필수 표현 형식이 아니다. Namespace의 구분자/escaping과 Legacy ID Encoding의 정확한 문법은 INTERCHANGE_FORMAT.md에서 정의한다(AC-14). 

#### 3.2.2. ID 발급 및 할당 (AC-03 agreed)

**AC-03 — ID generation and allocation (합의, 2026-12-28).** 기본 ID 후보는 UUID v4로 생성한다. Custom Generator와 사용자가 지정한 String ID를 허용한다. ID Generator는 후보를 생성할 뿐이며 AGraph의 권위 있는 ID Allocator가 유일성 및 비재사용을 확인하고 원자적으로 할당한다. 자동 생성/Custom Generator의 충돌은 최대 16회 후보 검사 범위에서 재시도하며 실패 시 `ID_ALLOCATION_FAILED`로 Reject한다. 명시한 ID는 충돌 시 즉시 Reject하고 자동으로 다른 ID로 바꾸지 않는다. 확정 할당 이력의 비재사용 보장은 필수이며 전체 History/Audit은 선택 사항이다. Graph ID도 생성과 할당 책임을 같은 방식으로 분리한다. 미확정 임시 ID 재사용 및 Rollback의 상세 계약은 AC-05(§3.2.3)에 따른다.

```mermaid
flowchart TD
    G["ID Generator<br/>UUID v4 / Custom"] --> A["Authoritative AGraph ID Allocator"]
    U["Application<br/>Explicit ID"] --> A
    A --> K{"Never allocated in the relevant ID space?"}
    K -->|Yes| C["Validate and allocate atomically<br/>with Add / Create"]
    K -->|Automatic candidate collision| RT["Next candidate; at most 16 checks"]
    RT -->|Remaining attempts| G
    RT -->|Limit reached| R["ID_ALLOCATION_FAILED"]
    K -->|Explicit ID collision| X["Reject immediately"]
    style C fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 8. ID Generator와 ID Allocator의 책임 분리. 후보의 생성만으로 ID를 확정 할당하지 않는다. 실패한 연산의 provisional ID 정책은 AC-05를 따른다.*

##### UUID default and custom generation

UUID v4는 122비트의 무작위 후보 공간을 가진다. 균등하고 독립적인 생성 가정 및 작은 충돌 확률 조건에서,

$$
N=2^{122}, \qquad P_{\mathrm{collision}}(n)\approx\frac{n(n-1)}{2N}.
$$

| 생성된 UUID 수 | 하나 이상의 충돌 확률 (근사) |
|---:|---:|
| 1,000 | $9.4\times10^{-32}$ |
| 1,000,000 | $9.4\times10^{-26}$ |
| 1,000,000,000 | $9.4\times10^{-20}$ |

이 확률은 정상적인 균등 독립 난수 생성의 근사이며, 잘못된 Generator까지 포함한 유일성 보증은 아니다. Python에서는 `str(uuid.uuid4())`, JavaScript에서는 지원 환경의 `crypto.randomUUID()` 등을 기본 후보 생성에 이용할 수 있다.

```python
graph.add_vertex({"name": "Moon"}, id="P001")  # explicit candidate
graph.add_vertex({"name": "Moon"})            # default generator
```

| 후보 지정 방식 | 충돌 시 |
|---|---|
| UUID v4 자동 생성 | 다른 후보를 생성하고 한도 내 재검사 |
| 사용자 지정 ID | 활성 ID와 충돌 시 `DUPLICATE_ENTITY_ID`, retired ID와 충돌 시 `ENTITY_ID_REUSED` |
| Custom Generator | 자동 생성과 같은 후보 검사 한도 및 할당 검증 |

16회는 후보 검사 **전체 횟수**의 상한(첫 번째 검사 포함)이다. 알고리즘의 이론적 공리가 아닌 비정상 Generator 등에 대한 실행 제한이다. Custom Generator 주입은 신뢰된 실행 경계에서 지원하고 결과는 AC-02의 정상 ID 형식을 만족해야 한다.

##### ID Allocation Ledger: 무엇을 기억하는가?

현재 활성 Entity ID 집합을 $X$, 해당 논리 Graph에서 과거부터 현재까지 **실제 확정 할당된 ID 전체**의 집합을 $A$라고 하자.

$$
X\subseteq A,\qquad D=A\setminus X.
$$

$D$는 현재 retired ID 집합이다. 신규 Add의 ID 적격 조건은 $i\notin A$이다. 삭제 또는 병합에 의해 기존 Entity가 제거되더라도 $A$는 축소하지 않는다.

Allocation Ledger는 ID의 생애주기 할당 증거를 제공한다. 초기 P1의 명시적 표현은 `allocated[id] = originalKind` Map이다. 활성 record를 저장한 `entities` Map은 별도로 존재한다. 따라서 retired 여부를 위해 별도 전체 Graph 이력이나 각 삭제 Entity record를 저장할 필요가 없다.

```mermaid
flowchart TB
    subgraph A["Allocation ledger A: all committed allocated IDs"]
        direction TB
        subgraph X["Live entities X"]
            X1["V001 : vertex"]
            X2["V002 : vertex"]
            X3["E003 : edge"]
            X4["E004 : edge"]
        end
        subgraph D["Retired IDs = A minus X"]
            D1["V005 : vertex"]
            D2["E006 : edge"]
        end
    end
    style A fill:#ede9fe,stroke:#9675cc
    style X fill:#dcfce7,stroke:#65a77b
    style D fill:#fee2e2,stroke:#dc2626
```

*그림 9. Allocation Ledger는 확정 할당된 ID들과 최초 Kind를 기억한다. 활성 저장소에 존재하지 않고 Ledger에 있는 V005와 E006은 retired이다. 이전 Attribute나 Graph Revision별 전체 내용은 이 Ledger의 필수 정보가 아니다.*

```python
# Conceptual internal state; not a public mutable API.
entities = {
    "V001": {"kind": "vertex"},
    "V002": {"kind": "vertex"},
    "E003": {"kind": "edge", "src": "V001", "dst": "V002"},
    "E004": {"kind": "edge", "src": "V002", "dst": "V001"},
}
allocated = {
    "V001": "vertex", "V002": "vertex",
    "E003": "edge",   "E004": "edge",
    "V005": "vertex", "E006": "edge",
}

def allocation_status(id):
    if id in entities:
        return "live"
    if id in allocated:
        return "retired"
    return "never_allocated"
```

위는 내부 ID 분류의 개념 설명이며 완전한 Entity record나 구현 코드가 아니다. 실제 내부에서 두 Map의 mutable reference를 API 밖으로 노출하지 않으며 $X\subseteq A$와 최초 Kind의 보존을 유지한다.

| ID 상태 | entities에 존재? | allocated에 존재? | 신규 Add |
|---|:---:|:---:|---|
| Never allocated | No | No | 다른 Core 조건 충족 시 허용 |
| Live | Yes | Yes | Reject (활성 ID 충돌) |
| Retired | No | Yes | Reject (ID 재사용) |

예를 들어 V005를 삭제할 때 활성 Vertex 및 Cascade로 삭제할 모든 Edge는 `entities`와 파생 Index에서 제거하지만 해당 ID들의 `allocated` entry를 제거하지 않는다. 별도 retired Boolean을 저장하지 않아도 두 Map의 membership으로 알 수 있다. 저장 방법으로 retired flag를 쓰거나 동등한 비재사용 보장 기법을 채택할 수 있으나 최초 Kind 및 생애주기 무결성을 보존해야 한다(DP-11/20). P1의 명시적 방식은 확정 할당 ID 수에 비례하는 메모리가 필요하다. 임의 ID의 재사용을 허용하지 않는 계약을 유지하는 한, 단순 시간 만료를 이유로 retired 증거를 삭제할 수 없다.

기억해야 하는 정보는 **실제로 어떤 ID가 할당된 적이 있는가와 최초 Kind**이다. 모든 ID 생성 후보, 각 Attribute의 변경 시각/과거 값, 삭제되기 전 Entity 전체, 전체 Revision별 Graph snapshot, 삭제 이유와 actor는 이 Ledger의 필수 필드가 아니다. DP-38의 State History와 Audit은 별도의 선택적 기능이다. DP-20의 요구는 물리적으로 모든 ID의 완전한 로그를 영구 저장하라는 뜻이 아니라 정확한 생애주기 비재사용 보장이다. 예를 들어 ID 정책이 제한된 경우 단조 할당기 등 동등한 증명이 가능하지만, 초기의 임의 명시 String ID는 명시적 Ledger가 단순하고 정확하다.

```mermaid
flowchart LR
    N["Never allocated"] -->|successful Add| L["Live"]
    L -->|Delete / Merge| R["Retired"]
    L -->|"new Add: Reject"| Z["No allocation"]
    R -->|"new Add: Reject"| Z
    R -. "DP-38: explicit same-entity restore" .-> L
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 10. Retired ID는 신규 Entity에 재사용할 수 없다. 동일 원래 Entity의 명시적 복원은 DP-38의 별도 지원 연산이며 초기 Core에서는 제공하지 않는다.*

##### Atomic allocation and multiple authority boundaries

```mermaid
flowchart TD
    A["Client A<br/>Candidate X"] --> G["Authoritative AGraph<br/>Atomic check + allocate + mutation"]
    B["Client B<br/>Candidate X"] --> G
    G --> C["First accepted commit<br/>X allocated"]
    G --> R["Other request for same new ID<br/>not allocated"]
    style C fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 11. 서로 다른 Client에서 같은 ID 후보를 만들더라도 권위 있는 동일 Graph의 원자적 검증 및 확정 때문에 신규 Entity의 동일 ID 할당은 하나만 성공한다. 자동 후보 충돌은 필요 시 다른 ID로 재시도할 수 있다.*

- Memory-only SOCS에서는 Graph의 Core가 해당 권위를 담당한다. MongoDB 등 영속 Adapter가 있으면 권위 저장 계층에서 Ledger, 활성 record, 관계와 Revision의 확정을 같은 원자적 논리 변경 경계에서 보장한다. 물리적 저장 B/C 두 방식에도 공통 Entity ID 공간을 적용한다.
- Client-side Partial Graph의 현재 조회 데이터만으로 retired ID의 비재사용 또는 확정 할당을 보장한다고 주장하지 않는다.
- Full Graph 복제는 Graph ID를 유지하지만 단순 Full Graph payload에서 Ledger 보장 정보가 누락되면 변경 권위로 사용하지 않는다. 실제 복구를 위해서는 Checkpoint 또는 권위 상태에서 Allocation Ledger 또는 동등한 보장 상태를 복원해야 한다. History retention, 재시작, Cascade, Migration은 해당 생애주기 보장을 약화시키지 않는다. 독립 Fork에는 새 Graph ID를 부여한다.
- 새 Graph에는 고유 Graph ID를 부여한다. 기본 후보는 UUID v4, 명시 Graph ID와 Custom Generator 역시 해당 발급 권위에서 신규 ID임이 확인된 경우에만 허용한다. P1 local graph-allocation registry는 독립 프로세스나 저장 계층까지 전역 유일성을 증명하지 않는다. 동일 Graph ID에 두 독립 writable 권위 상태를 만드는 것을 피하고, 서로 독립적인 발급 권위의 Graph ID 충돌이 확인되면 두 Graph를 동일하다고 추론하지 않는다.

#### 3.2.3. 미확정 임시 ID 할당 (AC-05 decided)

**AC-05 — Provisional ID allocation and rollback (위임 확정, 2026-12-28).** ID 생성 후보, 미확정 할당, 확정 할당을 구별한다. 단독 연산의 확정 Reject 또는 Transaction의 확정 Rollback에만 존재했던 ID는 확정 Ledger에 포함하지 않으며 신규 할당 후보로 다시 사용할 수 있다(최신 권위에서 여전히 미할당이어야 함). 성공한 Transaction에서 생성 후 삭제되거나 병합된 Entity의 ID 역시 확정 할당 이력에 포함되어 retired가 된다. Ledger는 확정 Graph 상태와 원자적으로 Commit한다.

예: 기존 E001이 A→B, cost=10이면 다음 두 호출은 순차 실행 시 의미가 다르다.

```python
graph.add_edge("A", "B", {"cost": 10}, id="E002")  # Reject
graph.add_edge("A", "B", {"cost": 20}, id="E002")  # Accept
```

첫 호출의 실패는 E002의 신규 할당을 확정하지 않는다. 이전부터 live 또는 retired였던 ID는 실패로 인해 해제하지 않는다. 자동 Generator의 내부 난수 상태까지 Rollback할 필요는 없다.

```mermaid
flowchart TD
    N["Never allocated"] -->|Reserve| P["Provisional ID"]
    P -->|Confirmed rollback / reject| N
    P -->|Commit| L["Live; register in ledger"]
    L -->|Delete / Merge| D["Retired; keep ledger entry"]
    P -->|"Commit after create + delete"| D
    style P fill:#fef3c7,stroke:#ca8a04
    style L fill:#dcfce7,stroke:#65a77b
    style D fill:#fee2e2,stroke:#dc2626
```

*그림 12. ID의 미확정 예약과 확정 생애주기. Rollback된 예약은 재할당할 수 있지만 retired ID는 신규 Entity에 재사용할 수 없다.*

Transaction 시작 시의 확정 Ledger ID 집합을 $A$, 해당 후보에서 성공적으로 예약한 신규 ID 집합을 $P$라 하자. 성공적으로 추가된 이후 같은 후보에서 삭제된 ID도 $P$에서 제거하지 않으며 후보 내부에서 다른 Entity에 재배정하지 않는다. Commit 직전 최신 권위 상태에 대해 ID 유일성 조건을 다시 검증한다.

$$
A\cap P=\varnothing,\qquad
A'=\begin{cases}
A\cup P & \text{Commit},\\
A & \text{Rollback}.
\end{cases}
$$

동시 Commit이 있다면 Rollback은 다른 요청에서 확정된 Ledger를 되돌리지 않는다. Commit은 최신 권위 상태의 원자적 Revision 및 ID 검증을 만족해야 한다.

| Transaction 결과 | 최종 활성 Entity | 신규 Ledger entry | 신규 Entity ID 재사용 |
|---|:---:|:---:|---|
| 생성 후 Commit | Yes | Yes | 불가 |
| 생성 후 Rollback | No | No | 다른 확정 할당 없으면 가능 |
| 생성·삭제 후 Commit | No | Yes | 불가 |
| 생성·삭제 후 Rollback | No | No | 다른 확정 할당 없으면 가능 |

```mermaid
flowchart TD
    S["Committed graph + ledger"] --> T["Private transaction candidate"]
    T --> P["Stage P001 and E001"]
    P --> V{"Final validation + revision"}
    V -->|Accept| C["Atomic commit: graph + ledger + revision"]
    V -->|Reject| R["Discard candidate; retain committed state"]
    style C fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 13. Graph, Ledger와 Revision의 원자성. Commit 전에 staged ID를 확정 Entity reference로 공개하지 않는다.*

Provisional ID는 해당 Transaction 내 후속 참조에만 사용할 수 있다. 후보 record는 staged라는 문맥을 가지며 AC-04의 확정 ReadResult/MutationResult로 오인해서는 안 된다. Transaction 내부의 provisional handle을 이후 다른 Transaction의 확정 참조로 자동 승격하지 않는다. Commit Outcome Unknown은 확정 Rollback이 아니므로 권위 요청 결과를 확인하기 전 재할당 가능하다고 단정하지 않는다(AC-11/DP-36). Phase 1은 단독 연산 경계를 구현하고 명시 Transaction 지원은 P4로 둔다.

### 3.3. Portable Value (AC-10 decided)

DP-14, DP-23, DP-24에 따른 논리 타입은 Null, Boolean, safe Integer, finite Float64, String, DateTime, List, Map이다.

| Value | Python binding | JS binding | 의미 및 Admission |
|---|---|---|---|
| Null | None | null | 부재 또는 undefined와 다름 |
| Boolean | bool | boolean | 숫자와 별개 |
| Integer | int (bool 제외) | safe integer Number | $\lvert n\rvert\le 2^{53}-1$ |
| Float64 | finite float | finite Number; 필요한 경우 명시적 Float64 wrapper | 정확히 표현된 유한 binary64 값 |
| String | str | string | scalar sequence 동일, 자동 trim/normalize 금지 |
| DateTime | timezone-aware datetime | valid Date | UTC millisecond instant, 공통 표현 가능 범위 |
| List | list | dense Array | 유한 순서 있는 값, 빈 slot 불가 |
| Map | string-keyed Mapping | plain data object 또는 Map with string keys | key 집합 + 재귀 값; 순서 없음 |

**AC-10 — Portable value admission (위임 확정).** 다음 공통 admission 규칙을 적용한다. 값 동등성은 DP-23, 논리 관계는 DP-24를 유지한다.

1. Python int의 범위 초과는 `INVALID_ATTRIBUTE_VALUE`. Float64에서 명시적으로 입력한 유한 큰 수는 허용하며, safe integer schema로는 판정하지 않는다.
2. JS Number로의 변환 전에 손실된 정수를 나중에 복원할 수 없다. JS의 기본 Number 입력 중 safe integer 범위를 넘어 정수-valued인 값은 입력 의도가 모호하므로 명시적 Float64 구성 API(예: `float64(value)`)가 있을 때만 해당 Float 의미(이미 표현된 유한 binary64 값)로 수용한다. BigInt의 암묵 Number 변환은 불허한다. Python의 large finite float와 JS의 명시 Float64는 동일 논리 값을 표현한다. 정확한 wrapper 클래스 및 JSON 숫자 태그 문법은 구현/Codec 사양에서 확정한다. P1은 명시 Float64 생성을 지원해야 한다.
3. NaN, ±Infinity, undefined, BigInt, binary object, 함수, 임의 class/Proxy/accessor, unsupported Runtime value는 기본 Portable에서 수용하지 않는다. 데이터 입력의 부작용을 실행해 Graph를 변경하지 않도록 안전한 value construction을 사용한다. 사용자 정의 객체의 암묵 변환이나 arbitrary code evaluation을 지원하지 않는다.
4. DateTime의 초기 공통 범위는 UTC 연도 0001~9999의 밀리초 시점이다. Python의 naive datetime, UTC 변환 후 범위 밖, microsecond가 밀리초에 정확히 대응하지 않는 입력 및 JS invalid Date를 거부한다. 날짜 문자열은 명시적 DateTime construction 없이는 String이다.
5. Unicode scalar sequence 기준으로 문자열과 Map key를 비교한다. Unpaired surrogate는 거부하고 NFC/NFD를 자동 통합하지 않는다. MongoDB field escaping, tagged value encoding은 Wire/Adapter 문서에서 결정한다. 일반 Map 내 `$agraph`, `__proto__` 등 문자열 key가 자동으로 태그 또는 host prototype이 되어서는 안 된다.
6. List/Map은 유한하고 순환하지 않는 값 트리이다. 같은 container를 두 곳에서 재사용했다면 독립된 값에 해당한다. 입력 및 반환의 nested mutable alias는 Graph 확정 상태에 영향을 주지 못한다.
7. Graph Entity 객체나 명시 EntityRef를 Attribute 안의 관계 대신 사용하지 않는다. 일반 문자열 또는 일반 Map을 Entity ID와 우연히 같다는 이유로 참조라고 판정하지 않는다. DP-24는 값의 모양만이 아니라 응용 의미에 관한 계약이다. 외래 키 등 숨겨진 논리 관계는 Schema/업무 모델/Migration에서 Edge로 변환해야 한다. Runtime 값에도 동일한 제한을 적용한다.

숫자 해석은 다음처럼 분리한다. JS의 명시 Float64 construction은 원래 손실된 정수를 복구하는 연산이 아니다. Python의 큰 정수는 자동 float 변환하지 않고 호출자가 명시적으로 Float64 의도를 표현해야 한다.

```mermaid
flowchart TD
    I["Input numeric value"] --> Q{"Safe integer value?"}
    Q -->|Yes| A["Admit; exact numeric equivalence"]
    Q -->|No| F{"Explicit finite Float64 or nonintegral finite Number?"}
    F -->|Yes| B["Admit represented binary64 value"]
    F -->|No| R["INVALID_ATTRIBUTE_VALUE"]
    style A fill:#dcfce7,stroke:#65a77b
    style B fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 14. 수치 입력의 admission과 DP-23의 동등성은 다른 단계이다. Python out-of-range int와 JS의 모호한 unsafe integral Number는 묵시적으로 반올림하지 않는다.*

### 3.4. Value Equivalence와 Edge 중복

임의의 허용된 수치 $u,v$가 정확히 같은 수치를 나타내면 $u\equiv_D v$이다. Boolean, String, DateTime, Null의 타입 의미를 보존하고 List는 순서대로, Map은 key 집합 및 값의 재귀 동등성으로 비교한다.

| A | B | Equivalent? |
|---|---|---|
| 10 | 10.0 | Yes |
| +0 | -0.0 | Yes |
| 1 | true | No |
| 10 | "10" | No |
| null | missing key | No |
| [1,2] | [2,1] | No |
| {"a":1,"b":2} | {"b":2.0,"a":1.0} | Yes |

Edge content는 $\sigma(e)=(s(e),t(e),a(e))$이다. 다른 활성 Edge $f$와 다음 조건을 모두 만족하면 중복이다.

$$
s(f)=s(e)\land t(f)=t(e)\land a(f)\equiv_{\mathcal M}a(e).
$$

Entity ID는 이 비교에 포함하지 않는다. 해시나 인덱스는 후보 탐색을 위한 구현 선택이며 같은 의미의 후보를 누락하지 않고 충돌 시 정확한 비교로 판정해야 한다. 새 Edge 등록, Attribute 변경, Reconnect, Type 변경 등 모든 관련 연산에 적용된다.

<a id="ac-4"></a>
## 4. 연산 결과 및 상태 전이

### 4.1. 공통 상태

P1의 논리 확정 상태를 $S=(g,G,A,r,p)$로 두자. $g$는 Graph ID, $G$는 활성 Entity/관계/Attribute, $A$는 확정 ID 할당 정보, $r$은 Revision, $p$는 활성 Profile이다. 이후 typed schema 및 권위 metadata가 추가된다.

$$
\operatorname{Exec}_o(S,i)=
\begin{cases}
(S',\operatorname{Accepted}(v)), & \text{success},\\
(S,\operatorname{Rejected}(c)), & \text{rejection}.
\end{cases}
$$

다른 동시 확정 변경이 없는 경우 Reject의 전체 관찰 가능 상태(활성 Record, 관계, Revision, 기존 확정 ID ledger, Schema)가 보존된다. 동시 실행에서는 다른 연산의 이미 확정된 변경까지 되돌리지 않는다.

### 4.2. Entity 접근 및 반환 결과 타입 (AC-04 agreed)

**AC-04 — Entity access and return semantics (합의, 2026-12-28).** Entity 접근 및 변경은 ID를 기반으로 하고, 내부 mutable Entity reference를 공개하지 않는다. 조회와 성공한 변경은 결과의 Revision에 해당하는 안정적인 관찰값을 반환한다. Graph 데이터 조회는 `ReadResult<T>`, 성공한 Entity 변경은 `MutationResult<T>`로 표현한다. 모든 Entity 변경은 명시적 AGraph API의 검증 및 원자적 확정 경계를 거쳐야 한다. 결과의 물리적 구현은 강제하지 않는다.

#### 4.2.1. Entity access 및 변경 권한

| 접근 방식 | 특성 | 결정 |
|---|---|---|
| Live Object Reference | 내부 mutable object를 Application에 직접 반환 | 불허 |
| Entity Record Snapshot | 조회 또는 성공한 변경의 확정 시점에 대응하는 안정적인 관찰값 | 기본 계약 |
| Managed Proxy | 변경을 감지하여 Graph의 승인 및 검증을 거치는 별도 인터페이스 | 필요 시 검토; Core의 mutable reference 금지 및 Snapshot 계약을 우회할 수 없음 |

Application은 Entity 객체의 주소가 아니라 Local EntityId 또는 AC-02의 Qualified EntityRef를 사용하여 조회·변경한다. Record는 상태를 기술하는 값이지 변경 권한을 부여하는 내부 객체 핸들이 아니다.

두 Parallel Edge E001, E002가 같은 양 끝점을 갖되 cost가 각각 10 및 20이라면 유효하다. 나머지 Attribute가 모두 같은 상황에서 E001의 cost를 20으로 직접 바꾸면 DP-18의 중복 금지 조건을 위반할 수 있다.

```mermaid
flowchart LR
    A((A))
    B((B))
    A -->|"E001: cost = 10"| B
    A -->|"E002: cost = 20"| B
```

*그림 15. 같은 방향과 양 끝점을 가진 Edge라도 Attribute가 다르면 유효한 Parallel Edge이다. E001의 cost를 20으로 변경하면 다른 Attribute까지 동일한 경우 중복이 발생한다.*

```python
# Forbidden semantic pattern: mutating a live internal object.
# edge.attrs["cost"] = 20

# Public operations use Entity ID and pass all validation boundaries.
record = graph.get_entity("E001").value
graph.set_attribute("E001", "cost", 20)
```

두 번째 호출은 위 중복 예시에서 Reject되어 기존 두 Edge와 Revision을 보존한다. Snapshot의 복사본을 수정하는 것은 Graph 변경이 아니다.

```mermaid
flowchart TD
    A["Application: set_attribute(E001, cost, 20)"] --> B["AGraph: validate ID and attribute value"]
    B --> C["Check duplicate Edge and applicable invariants"]
    C --> D{"All conditions valid?"}
    D -->|Yes| P["Accept: atomic commit"]
    D -->|No| R["Reject: no state change"]
    style P fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 16. Entity 변경은 AGraph가 관리한다. 명시적 API 경로에서 입력, 중복 여부와 적용되는 Invariant를 검증한다.*

#### 4.2.2. Entity Record Snapshot

```python
record1 = graph.get_entity("E001").value  # cost = 10
graph.set_attribute("E001", "cost", 15)
record2 = graph.get_entity("E001").value  # cost = 15
# record1 still describes the old value: cost = 10.
```

```mermaid
flowchart LR
    subgraph R1["Revision 100"]
        G1["Graph: E001 cost = 10"] --> S1["record1: cost = 10"]
    end
    G1 -->|"set_attribute(E001, cost, 15)"| G2
    subgraph R2["Revision 101"]
        G2["Graph: E001 cost = 15"] --> S2["record2: cost = 15"]
    end
    style S1 fill:#dbeafe,stroke:#60a5fa
    style S2 fill:#dcfce7,stroke:#65a77b
```

*그림 17. 변경 이후에도 이미 반환한 record1은 이전 확정 시점의 값을 유지한다. Revision 100/101은 예시 token이며 실제 token의 외부 의미는 AC-06을 따른다.*

Snapshot은 조회한 Entity Record 또는 결과 집합의 안정성을 의미하며 매 조회에서 Graph 전체를 복제할 의무가 아니다. 결과와 그 context는 동일한 확정 상태에서 관찰해야 한다. Read-only 값, 불변 객체, Detached Copy, Copy-on-write 또는 안전한 구조적 공유 등 물리적 구현 선택은 자유롭다.

중첩 List/Map 등을 포함한 결과를 통해 Graph 내부의 mutable 객체를 변경할 수 없어야 한다. Detached mutable copy를 반환하는 구현에서는 Application의 복사본 수정이 Graph에 전파되지 않으며, 이후 Graph 변경도 이전 결과를 변경하지 않는다. 이 원칙은 성공한 MutationResult의 Record에도 적용한다.

#### 4.2.3. ReadResult와 MutationResult

```typescript
type ReadContext = {
  graphId: GraphId;
  revision: Revision;
  scope: { kind: "full" };
  completeness: "complete";
};

type ReadResult<T> = {
  context: ReadContext;
  value: T;
};

type MutationResult<T> = {
  graphId: GraphId;
  baseRevision: Revision;
  revision: Revision;
  changed: boolean;
  value: T;
};
```

- 단일 Graph의 데이터 조회는 `ReadResult<T>`로 원본 Graph와 Revision, 범위를 명시한다. P1은 **full graph** 전용으로 complete이다. P4 이후에는 별도 scope/validity/completeness를 가진 부분 결과 타입을 추가한다. Full Graph의 absent와 Partial Graph의 unknown을 혼동하지 않는다. Graph 생성, 정적 Capability 조회 및 두 Graph를 비교하는 ContentEquals의 별도 반환 계약은 §5 및 §10에 둔다.
- Mutation 성공은 `MutationResult<T>`를 반환한다. 확정된 Reject는 공통 오류를 반환/throw한다. Python 및 JS binding은 공통 AGraphError 예외 방식을 사용한다(AC-11). Runner는 공통 Accepted/Rejected 결과로 정규화한다.
- 결과 Record 및 List/Map은 read-only 관찰값이다. Detached mutable copy를 반환하는 구현은 수정을 Graph에 전파하지 않아야 한다. 이미 반환한 결과의 논리 값/Revision은 이후 Graph 변경에 따라 몰래 바뀌지 않는다.
- `changed`는 논리적 확정 상태의 변화를 의미한다. 결과 객체 주소 또는 인덱스 재구성 여부와 관계없다. Revision 생성, no-op 및 동시성 검증은 AC-06을 따른다.

다음은 논리적인 반환 결과의 예이며 JSON wire format의 확정은 아니다.

**ReadResult — get_entity("E001")**

```json
{
  "context": {
    "graphId": "G001",
    "revision": "100",
    "scope": {"kind": "full"},
    "completeness": "complete"
  },
  "value": {
    "id": "E001",
    "kind": "edge",
    "src": "A",
    "dst": "B",
    "attrs": {"cost": 10}
  }
}
```

**MutationResult — set_attribute("E001", "cost", 15)**

```json
{
  "graphId": "G001",
  "baseRevision": "100",
  "revision": "101",
  "changed": true,
  "value": {
    "id": "E001",
    "kind": "edge",
    "src": "A",
    "dst": "B",
    "attrs": {"cost": 15}
  }
}
```

| Field | 의미 |
|---|---|
| graphId | 조회/변경 대상 Graph의 논리 ID |
| context.revision | 관찰된 확정 Revision |
| scope / completeness | 조회 범위와 완전성 |
| baseRevision / revision | 변경 직전 및 확정 결과의 Revision |
| changed | 논리적 확정 상태가 변경되었는가 |
| value | 연산별 결과값 |

```mermaid
flowchart TD
    C["Client-side AGraph<br/>JavaScript: G001, Revision 100"]
    S["Server-side AGraph<br/>Python: G001, Revision 101"]
    D[("MongoDB<br/>Persisted G001, Revision 101")]
    C -->|"Mutation request with base revision"| S
    S -->|"MutationResult with committed revision"| C
    S -->|"Persistence"| D
    D -->|"Restoration"| S
```

*그림 18. Client Memory, Server Memory 및 DB가 동일한 논리 Graph를 서로 다른 확정 시점에서 표현할 수 있다. GraphId와 Revision이 포함된 결과 계약은 후속 동기화에 필요한 관찰·변경 문맥을 제공한다. 실제 동기화 및 저장 동작은 후속 Phase의 역할이다.*

### 4.3. Revision과 no-op (AC-06 decided)

**AC-06 — Revision, no-op and optimistic concurrency (위임 확정).** Revision은 외부에서 불변의 opaque String token이다. P1의 신규 local Graph 기본 발급기는 `"0"`부터 성공한 상태 변경마다 단조 증가한 정수의 문자열을 부여한다. 호출자는 number나 정렬 가능한 시간으로 해석하지 않고 token의 동일성으로 비교한다. 동일 Graph의 확정된 서로 다른 논리 상태에 같은 Revision을 재발급하지 않는다. Checkpoint 복원/복제는 기존 Revision을 보존하며 새 권위 변경은 기존 발급 이력과 충돌하지 않게 한다.

- 성공한 일반 logical mutation으로 실제 의미 상태가 바뀌면 새 Revision 하나가 확정된다.
- 값 동등성 기준으로 no-op인 Update 또는 동일 Reconnect는 **성공, changed=false, 동일 Revision**으로 처리한다. No-op에도 입력과 대상 및 expectedRevision은 검증한다. Add는 중복된 내용의 idempotent 성공으로 취급하지 않는다.
- Reject, read-only Query, validate, serialization으로 Revision을 변경하지 않는다.
- Optional `expectedRevision`을 Mutation 옵션으로 제공한다. 지정한 경우 최종 직렬화/확정 경계에서 현재 Revision과 정확히 일치하는지 확인한다. 불일치 시 `REVISION_CONFLICT`. 생략은 P1 단일 로컬 권위에서만 허용한다. 분산 환경의 base revision/request 계약은 P6에서 확장한다.

논리 상태 변화에는 활성 Entity/Attribute/관계 외에 Ledger 및 적용 Schema/Profile 등 그 상태 계약에 포함된 정보가 포함된다. ID 생성 후 삭제까지 한 Commit의 Ledger가 증가했다면 changed=true이다. 선택적 요청 deduplication, 감사 기록, 물리적 index 복구만의 변화는 별도 운영 metadata이며 그 자체만으로 Graph Revision 증가를 강제하지 않는다. 동일 Request ID의 재시도는 후속 P6에서 저장된 결과를 조회한다. 과거 상태로 recovery/compensation하더라도 이전 확정 Revision을 새 변경에 재사용하지 않는다.

```mermaid
flowchart TD
    S["State at Revision r"] --> V["Validate expectedRevision and candidate"]
    V -->|Invalid or conflict| R["Reject; revision r"]
    V -->|Valid, equivalent state| N["Accept; changed=false; revision r"]
    V -->|Valid, changed state| C["Accept; changed=true; new revision"]
    style R fill:#fee2e2,stroke:#dc2626
    style N fill:#dbeafe,stroke:#648dc0
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 19. 정상 변경, 의미적 no-op과 Reject의 Revision 전이. no-op도 검증을 생략하지 않는다.*

### 4.4. 검증 경계 및 구현 자유

```mermaid
flowchart TD
    I["Operation + input"] --> B["Validate binding, capability, graph/ID"]
    B --> C["Build isolated candidate"]
    C --> K["Core invariants<br/>ID / Kind / endpoint / values / duplicates"]
    K --> D["Domain constraints at commit<br/>if declared"]
    D --> O["Atomic publish + revision"]
    B -->|invalid| R["Reject; committed state unchanged"]
    K -->|invalid| R
    D -->|invalid| R
```

*그림 20. 전제조건부터 확정 후보까지 보호한다. Schema 미선언 P1에서는 Domain 검증 단계가 비어 있다.*

DP-13/29: 성공한 개별 logical operation은 Core를 만족해야 하며 단독 연산은 적용 Domain 제약도 만족해야 한다. 명시적 Transaction 내부만 일시적 Domain 위반을 허용하고 commit에서 검증한다. 후보 상태는 확정 읽기에 노출하지 않는다. 구현은 staged copy, change set, lock, journal 등을 자유롭게 선택할 수 있다. Graph 전체를 매 연산 복제하라는 계약이 아니다.

<a id="ac-5"></a>
## 5. Core API 목록과 Language Bindings

다음 표는 논리 연산명과 초기 공통 binding 이름을 고정한다. P1 대상은 18가지 연산(생성 및 capability 조회 포함), 후속 API는 별도 표에서 정의한다. 반환의 `R<T>`, `M<T>`는 각각 `ReadResult<T>`, `MutationResult<T>`의 약자이다.

| ID | Logical operation | Python binding | JavaScript binding | Result |
|---|---|---|---|---|
| OP-01 | CreateGraph | `AGraph.create` | `AGraph.create` | Graph |
| OP-02 | DescribeCapabilities | `AGraph.describe_capabilities` | `AGraph.describeCapabilities` | Capability description |
| OP-03 | GetGraphInfo | `graph.info` | `graph.info` | `R<GraphInfo>` |
| OP-04 | AddVertex | `add_vertex` | `addVertex` | `M<VertexRecord>` |
| OP-05 | AddEdge | `add_edge` | `addEdge` | `M<EdgeRecord>` |
| OP-06 | GetEntity | `get_entity` | `getEntity` | `R<EntityRecord or null>` |
| OP-07 | ContainsEntity | `has_entity` | `hasEntity` | `R<Boolean>` |
| OP-08 | UpdateAttributes | `update_attributes` | `updateAttributes` | `M<EntityRecord>` |
| OP-09 | SetAttribute | `set_attribute` | `setAttribute` | `M<EntityRecord>` |
| OP-10 | RemoveAttribute | `remove_attribute` | `removeAttribute` | `M<EntityRecord>` |
| OP-11 | RemoveEntity | `remove_entity` | `removeEntity` | `M<Deletion>` |
| OP-12 | SelectEntities | `select_entities` | `selectEntities` | `R<EntityRecord[]>` |
| OP-13 | OutEdges | `out_edges` | `outEdges` | `R<EdgeRecord[]>` |
| OP-14 | InEdges | `in_edges` | `inEdges` | `R<EdgeRecord[]>` |
| OP-15 | Neighbors | `neighbors` | `neighbors` | `R<EntityRecord[]>` |
| OP-16 | InspectEndpoints | `inspect_endpoints` | `inspectEndpoints` | `R<Endpoints>` |
| OP-17 | ContentEquals | `content_equals` | `contentEquals` | Boolean |
| OP-18 | Validate | `validate` | `validate` | `R<ValidationReport>` |

모든 instance method는 Graph를 명시적으로 소유하는 객체에 호출한다. Python은 키워드 인자가 자연스러운 부분을 keyword-only로, JS는 options object로 받는다. 두 언어 API의 입력/출력 의미는 일치하며 exact class/exception/typing syntax는 구현과 함께 상세화한다.

### 5.1. Python binding 예

```python
graph = AGraph.create(profile="initial-general", value_profile="portable-v1")
a = graph.add_vertex({"name": "A"}, id="A")
b = graph.add_vertex({"name": "B"}, id="B")
e = graph.add_edge("A", "B", {"cost": 10}, id="e1")

record = graph.get_entity("e1").value
graph.set_attribute("e1", "cost", 20, expected_revision=e.revision)
edges = graph.out_edges("A").value
report = graph.validate().value
```

### 5.2. JavaScript binding 예

```javascript
const graph = AGraph.create({
  profile: "initial-general", valueProfile: "portable-v1"
});
const a = graph.addVertex({name: "A"}, {id: "A"});
const b = graph.addVertex({name: "B"}, {id: "B"});
const e = graph.addEdge("A", "B", {cost: 10}, {id: "e1"});

const record = graph.getEntity("e1").value;
graph.setAttribute("e1", "cost", 20, {expectedRevision: e.revision});
const edges = graph.outEdges("A").value;
const report = graph.validate().value;
```

P1 로컬 Core는 동기 실행을 초기 binding으로 한다. 미래 I/O Adapter나 service가 비동기 API를 제공하는 것은 허용하되 확정 결과 의미는 동일하다. 위 코드는 구현 전 예시이다.

<a id="ac-6"></a>
## 6. Graph와 Entity 생성 및 조회

### OP-01 — CreateGraph

`createGraph(options?: GraphOptions) -> Graph`

- 입력: structural profile(기본 `initial-general`), value profile(기본 `portable-v1`), 선택한 신규 Graph ID/allocator(제어된 발급 권위 또는 테스트에서). Phase 1에서 임의 기존 Schema, DB connection, 활성 이력은 받지 않는다.
- 전제: 구현이 선택한 Profile을 지원하고 새 Graph ID가 다른 논리 Graph에 이미 할당되지 않았음이 해당 발급 권위에서 확인되어야 한다.
- 성공: 빈 $V,E,A$, 무변경 초기 Revision, 불변 Graph ID. 초기 index도 논리적으로 비어 있다.
- 실패: `INVALID_ARGUMENT`, `INVALID_ID`, `DUPLICATE_GRAPH_ID`, `ID_ALLOCATION_FAILED`, `UNSUPPORTED_FEATURE`.
- CreateGraph는 restore/import가 아니다. 기존 Graph ID를 생성자나 새 Graph 생성 API에 넣어 이전 할당 이력을 우회할 수 없다.

### OP-02/03 — DescribeCapabilities / GetGraphInfo

`describeCapabilities() -> CapabilityDescription`  
`info() -> R<GraphInfo>`

CapabilityDescription에는 API version, implementation version, supported profiles, capability identifiers, supported operation IDs를 포함한다. GraphInfo에는 활성 structural/value profile, active schema(없으면 null), 현재 entity/vertex/edge count 및 활성 capabilities를 포함한다. ID allocation 전체나 내부 index의 직접 mutable reference는 공개하지 않는다.

### OP-04 — AddVertex

`addVertex(attrs: AttrMap = {}, options?: {id?, expectedRevision?}) -> M<VertexRecord>`

전제조건: 해당 Graph에서 사용 가능한 새 ID, Profile에 맞는 완전한 Attribute Map. ID 옵션 생략 시 allocator가 생성한다. 명시 `id:null`은 생략이 아니라 invalid input이다. attrs 생략과 `attrs:null`도 구별한다.

$$
i\notin A,\quad
V'=V\cup\{i\},\quad E'=E,\quad a'(i)=m,\quad A'=A\cup\{i\}.
$$

성공: 새 VertexRecord, changed=true. 기존 Entity/Edge는 변경하지 않는다. 활성 ID 충돌(`DUPLICATE_ENTITY_ID`)과 retired ID(`ENTITY_ID_REUSED`)를 구분한다.

### OP-05 — AddEdge

`addEdge(src: EntityKey, dst: EntityKey, attrs: AttrMap = {}, options?: {id?, expectedRevision?}) -> M<EdgeRecord>`

전제조건:

1. 새 ID이며 Vertex/Edge 공간과 ledger에 충돌하지 않는다.
2. 양 끝점은 **같은 Graph**의 기존 Entity이다. Profile이 해당 Kind 조합을 허용한다.
3. 초기 dependency graph에 금지된 cycle이 형성되지 않는다. 자신의 ID를 끝점으로 지정하는 자기 참조도 초기에는 거부된다.
4. attrs 값이 유효하며 다른 활성 Edge와 전체 내용이 중복되지 않는다.
5. 적용 선언 Schema가 있으면 DP-13/29의 검증 경계에 따른다.

$$
s,t\in X,\quad i\notin A,\quad
\nexists f\in E:\ s(f)=s\land t(f)=t\land a(f)\equiv_{\mathcal M}m.
$$

성공: $E'=E\cup\{i\}$, $V'=V$, 새 $s(i),t(i),a(i)$ 및 ID ledger, index를 동일 후보에서 적용한다. 기존 모든 Entity는 변경하지 않는다.

```mermaid
flowchart LR
    A((A)) -->|e1: cost=10| B((B))
    A -. "e2: cost=10.0 — Reject" .-> B
    A -->|e3: cost=20 — Accept| B
    classDef v fill:#dbeafe,stroke:#2563eb
    class A,B v
    linkStyle 1 stroke:#dc2626,stroke-dasharray:4 4
```

*그림 21. 같은 끝점을 갖더라도 전체 Attribute가 다르면 Parallel Edge이다. 다른 ID만으로 동일 내용 Edge를 만들 수 없다.*

일반 AddEdge는 이미 있는 끝점을 연결한다. 초기 순환적 import/생성은 지원하지 않고 구조적 의미가 다른 Edge로 변경하지 않는다.

### OP-06/07 — GetEntity / ContainsEntity (AC-08 decided)

`getEntity(key: EntityKey) -> R<EntityRecord | null>`  
`hasEntity(key: EntityKey) -> R<boolean>`

Full Graph에서 유효한 local ID가 활성 상태에 없으면 각각 null, false를 반환한다. Retired ID도 현재 Entity 조회 관점에서는 absent이다. 잘못된 형태의 ID, 다른 Graph의 qualified reference는 성공한 absent가 아니라 오류이다. Mutation 및 adjacency 등 **이미 존재하는 Entity**가 전제인 연산에서는 absent를 `ENTITY_NOT_FOUND`로 처리한다.

EntityRecord 조회 결과에는 현재 전체 Attribute, 구조 Kind 및 Edge의 두 끝점 ID가 포함된다. Record의 id/kind/attrs를 바꿔도 Graph를 직접 변경할 수 없다.

**AC-08 — Lookup absence versus error (위임 확정).** Full Graph에서 유효한 ID의 부재는 존재 확인 API의 정상 결과이다. 존재를 전제한 Mutation/Adjacency는 strict `ENTITY_NOT_FOUND`이다. 잘못된 ID/foreign qualified ref는 모든 경우 입력 오류이고 Partial Graph의 미조회 범위는 Unknown이며 Null/false를 권위 있는 부재로 해석하지 않는다.

```mermaid
flowchart TD
    I["ID lookup"] --> V{"Valid ID and Graph scope?"}
    V -->|No| X["Input / scope error"]
    V -->|Yes| L{"Live Entity exists?"}
    L -->|Yes| A["Record or true"]
    L -->|No, full lookup| N["null or false"]
    L -->|No, existence required| E["ENTITY_NOT_FOUND"]
    L -->|Incomplete knowledge| U["Unknown in partial capability"]
    style X fill:#fee2e2,stroke:#dc2626
    style E fill:#fee2e2,stroke:#dc2626
    style U fill:#fef3c7,stroke:#ca8a04
```

*그림 22. 부재의 의미는 연산의 전제조건과 조회 범위에 따라 다르다. P1은 full graph 조회만 지원한다.*

<a id="ac-7"></a>
## 7. Attribute 변경 및 Edge 재연결

### OP-08 — UpdateAttributes (AC-07 decided)

```typescript
type AttrPatch = {
  set?: AttrMap;       // upsert whole values at top-level keys
  remove?: string[];  // remove listed top-level keys
};
```

`updateAttributes(key: EntityKey, patch: AttrPatch, options?: MutationOptions) -> M<EntityRecord>`

- 전제: 대상이 활성 Entity이고 patch의 형식이 유효하다. `set`과 `remove` key의 교집합은 없어야 하고 remove 내 중복도 불허한다. 없는 key를 제거하는 것은 `ATTRIBUTE_NOT_FOUND`이다.
- Set은 top-level key의 신규 생성 또는 전체 값 교체이다. 암묵적 deep merge 또는 List index patch를 하지 않는다. 같은 key의 nested Map 일부를 변경하려면 수정된 완전한 값을 넘긴다. Null 설정과 key 제거는 완전히 다르다.
- 한 Entity의 전체 patch를 **하나의 logical operation**으로 적용한다. 여러 key를 갱신하다가 중간 단계의 값을 확정 상태에 노출하지 않는다.
- 구조 ID, Kind, Edge endpoints를 변경하지 않는다. Typed profile에서는 `type` Attribute의 변경/최초 부여/제거를 일반 patch로 우회하지 않는다. 명시 ChangeType 및 Schema 정책을 따른다. P1의 untyped `type`은 일반 값이다.
- 대상이 Edge라면 변경된 전체 attrs로 다른 Edge 내용과 중복되지 않는지 확인한다. 기존 자기 자신은 중복 후보에서 제외한다.
- 성공: 대상의 같은 ID/Kind를 가진 갱신 Record, 다른 Entity/관계/ledger 불변. 논리 값이 동일하면 no-op. 실패하면 patch 전체 Reject.

새 Attribute Map의 형태:

$$
a'(x)=(a(x)\setminus R)\oplus S,
$$

$R$은 제거할 key 집합, $S$는 명시적 set Map이며 $\oplus$는 해당 key 전체 교체이다. 성공 조건은 $R\cap\operatorname{dom}(S)=\varnothing$ 및 최종 공리 만족이다.

**AC-07 — Attribute patch (위임 확정).** 최상위 key의 set(upsert)/remove를 하나의 atomic patch로 제공한다. 새 값은 완전한 값 교체이며 deep merge를 하지 않는다. 없는 key 제거 또는 set/remove 중복을 허용하지 않아 오타와 부분 성공을 방지한다. 빈 patch는 정상 no-op이지만 대상과 Revision을 검증해야 한다.

```mermaid
flowchart LR
    A["Before: cost=10; rank=5"] --> P["Patch: set cost=15; remove rank"]
    P --> C["After: cost=15; rank absent"]
    P -->|Invalid or duplicate edge| R["Reject; before state retained"]
    style C fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#dc2626
```

*그림 23. patch 전체를 한 번에 검증한다. rank=null을 set하는 것은 rank key를 remove하는 것과 다르다.*

### OP-09/10 — SetAttribute / RemoveAttribute

`setAttribute(key, name: string, value: Value, options?) -> M<EntityRecord>`  
`removeAttribute(key, name: string, options?) -> M<EntityRecord>`

각각 UpdateAttributes의 single-key 편의 연산이다. 동일한 사전조건, 중복 검증, revision, 실패 의미를 적용해야 한다. 제거 대상이 따로 존재한다는 점에서 SetAttribute(null)과 다르다.

예를 들어 e1과 e2의 끝점이 같고 각각 cost=10, cost=20일 때:

```python
graph.set_attribute("e2", "cost", 10.0)  # DUPLICATE_EDGE
```

실패 이후 e1/e2 및 양쪽 Attribute·Revision은 그대로 유지된다. 순차적으로 두 독립 operation을 실행하여 서로 값을 바꾸는 것이 항상 가능한 것은 아니다. 서로 배타적으로 충돌하는 여러 Entity 변경은 필요 시 별도 Atomic Batch로 제공한다(DP-19/29).

### OP-19 (후속) — ReconnectEdge

`reconnectEdge(key: EntityKey, src: EntityKey, dst: EntityKey, options?) -> M<EdgeRecord>`

계약은 이 초안에서 정의하되 기능 선언은 별도이다. 대상은 활성 Edge이어야 하고 새 끝점은 AddEdge와 같은 same-graph/profile/closure/DAG 조건을 만족해야 한다. 변경된 내용이 다른 Edge와 중복되지 않아야 한다. 성공하면 ID, Kind, Attribute, ledger를 보존하고 s,t만 변경하며 FE/BE 등 파생 index를 동시에 교체한다. Edge를 참조하는 다른 Edge의 ID는 바꾸지 않는다. 동일 src/dst라면 no-op이다. Typed Schema/자체 끝점 제약도 만족해야 한다. P1에서 미구현이면 `UNSUPPORTED_FEATURE`.

<a id="ac-8"></a>
## 8. Cascade Deletion

### OP-11 — RemoveEntity

`removeEntity(key: EntityKey, options?: MutationOptions) -> M<Deletion>`

`Deletion = { deletedIds: EntityId[] }` (집합 의미, 기본 반환 순서 보장 없음).

삭제 대상은 활성 Entity이고 같은 Graph에 존재해야 한다. 존재하지 않는 Entity를 조용히 성공 처리하지 않고 `ENTITY_NOT_FOUND`로 Reject한다. 삭제 정책의 기본값은 Cascade이고, 다른 삭제 정책은 초기 지원하지 않는다.

삭제 대상 집합 $D_0=\{x\}$에서 시작하여

$$
D_{k+1}=D_k\cup
\{e\in E\mid s(e)\in D_k\lor t(e)\in D_k\}
$$

인 최소 고정점 $D^*$를 계산한다. 구현은 FE/BE에서 의존 Edge ID를 찾고 visited set을 사용한다. Edge의 다른 endpoint를 삭제 집합으로 자동 추가하지 않는다.

```mermaid
flowchart LR
    A((A)) -->|e1| B((B))
    C((C)) -->|e2| E1["e1 as entity"]
    E1 -->|e3| D((D))
    H((H)) -->|e4| E3["e3 as entity"]
    classDef del fill:#fee2e2,stroke:#dc2626
    classDef keep fill:#dcfce7,stroke:#16a34a
    class A,E1,E3 del
    class B,C,D,H keep
    linkStyle 0,1,2,3 stroke:#dc2626
```

*그림 24. A 삭제 → e1 삭제 → e2/e3 삭제 → e4 삭제. B,C,D,H는 남는다. 다이어그램의 e1/e3 as entity는 동일 Edge의 Entity 관점을 나타내며 중복 Vertex가 아니다.*

성공 사후조건:

$$
X'=X\setminus D^*,\quad
V'=V\setminus D^*,\quad E'=E\setminus D^*,\quad A'=A.
$$

나머지 Entity의 ID, Kind, attrs 및 s,t는 그대로 유지하며 삭제된 Edge의 forward/backward index와 중복 조회 index를 정합적으로 제거한다. Revision은 전체 Cascade에 대해 하나만 확정한다. 나머지 Graph는 endpoint-closed이다. Domain 제약을 선언했다면 최종 후보 전체를 검증하고 위반 시 삭제 전체 Reject. Partial Client의 로컬 데이터만으로 권위 삭제 범위를 확정할 수 없다. Authorization이 적용되면 전체 영향 집합에 대한 권한을 검증해야 한다.

**반환된 삭제 ID 목록을 이용해 UI를 갱신할 수 있다.** 다만 향후 Authorization 활성화 시 보호 Entity 정보를 삭제 결과 또는 오류 상세로 누설하지 않도록 권위 서비스가 결과 Scope를 적용한다.

<a id="ac-9"></a>
## 9. Query, Adjacency, Neighbor

### 9.1. 공통 Query 표현 (AC-09 decided; P1 최소 범위)

```typescript
type Filter = {
  kind?: "vertex" | "edge";
  attrsEq?: AttrMap;
  hasAttrs?: string[];
  missingAttrs?: string[];
};
type QueryOptions = {
  order?: "unspecified" | "id-asc";
};
```

- 모든 필터 조건을 AND 결합한다. 옵션 생략 또는 빈 Filter는 전부 통과. 알 수 없는 필드/연산자는 오류를 반환한다. Attribute 값에는 DP-23 equality를 적용한다.
- `attrsEq`는 지정 key가 존재하고 동등한 값을 갖는지 검사한다. 전체 Map의 완전한 동등성을 뜻하지 않는다. `attrsEq: {"rank": null}`은 rank가 존재하면서 Null인 경우만 선택한다.
- `hasAttrs`, `missingAttrs`는 존재/부재만 검사한다. 동일 key가 서로 배타적으로 요청된 경우 AND 결과는 빈 집합이다.
- 기본 반환 순서는 보장하지 않는다(집합 의미). `id-asc` 지정 시 Unicode scalar code point의 사전식 순서를 사용하고 tie는 ID 유일성으로 없어진다. JS의 기본 UTF-16 정렬과 항상 같지는 않으므로 동일한 계약의 comparator를 구현한다.
- P1의 언어 독립 공통 Query는 임의 함수 predicate나 문자열 코드를 평가하지 않는다. Python/JS local extension은 별도 Runtime 지원 범위에서 설계하며 Graph mutation, side effect, SQL injection, arbitrary script evaluation을 허용하는 공통 쿼리 문법으로 대체하지 않는다.

**AC-09 — Declarative Query & deterministic option (위임 확정).** 초기 필터는 kind, attrsEq, hasAttrs, missingAttrs의 AND 조합으로 한정한다. 기본은 집합 의미(순서 미보장), `order="id-asc"`는 Unicode scalar lexicographic order이다. 알고리즘에 필요한 업무 순서는 별도 명시 order를 사용한다. 공통 API는 arbitrary predicate code를 실행하지 않는다. Filter의 unknown option/key/구문은 `INVALID_ARGUMENT`으로 Reject한다.

```mermaid
flowchart LR
    X["Active entity set"] --> F["Declarative AND filter"] --> M["Matching records"]
    M -->|Default| U["Unspecified set order"]
    M -->|"id-asc"| O["Unicode scalar ID order"]
```

*그림 25. 선택 의미는 정렬과 독립이다. 같은 Graph Revision과 filter에서 같은 Entity 집합을 반환한다.*

### OP-12 — SelectEntities

`selectEntities(filter?: Filter, options?: QueryOptions) -> R<EntityRecord[]>`

모든 $X$의 Entity에 filter를 적용하고 조건을 만족하는 활성 Entity의 완전한 Record를 반환한다. 기본적으로 모든 Vertex와 Edge를 대상으로 한다. 필터가 일치하지 않으면 빈 List(확정 full graph에서 complete)를 반환한다.

### OP-13/14 — OutEdges / InEdges

`outEdges(key: EntityKey, filter?: Filter, options?: QueryOptions) -> R<EdgeRecord[]>`  
`inEdges(key: EntityKey, filter?: Filter, options?: QueryOptions) -> R<EdgeRecord[]>`

대상이 활성 Entity이어야 한다. 결과는 각각 $F_G(x)=\{e\in E:s(e)=x\}$, $B_G(x)=\{e\in E:t(e)=x\}$ 중 filter를 만족하는 Edge들이다. Parallel Edge를 구별한다. 자기 자신을 끝점으로 갖는 일반 Self-loop Edge는 in/out에서 각각 한 번씩 집계된다. Filter는 상대 Entity가 아니라 **조회 대상 Edge**에 적용된다. 상대 Entity filter는 Phase 4 query capability에서 확장한다.

### OP-15 — Neighbors

`neighbors(key: EntityKey, direction: "out"|"in"|"both", edgeFilter?: Filter, options?: QueryOptions) -> R<EntityRecord[]>`

대상 Entity의 해당 방향 incidence Edge만 조회하고 실제 상대 endpoint Entity를 반환한다. Edge filter 적용 후 ID 기준으로 중복을 제거한다. `both`는 두 방향의 union이다. Self-loop가 있을 경우 자신도 neighbor로 한 번 포함된다. 상대 Entity가 Edge인 경우 그 Edge Record 자체는 반환하되 그 Edge 자신의 양 끝점으로 자동 확장하지 않는다.

$$
N^+(x)=\{t(e)\mid e\in F_G(x)\},\qquad
N^-(x)=\{s(e)\mid e\in B_G(x)\}.
$$

### OP-16 — InspectEndpoints

`inspectEndpoints(key: EntityKey) -> R<{source: EntityRecord; destination: EntityRecord}>`

대상이 활성 Edge이면 해당 Edge의 source와 destination Record를 구조적으로 검사한다. Source/Destination은 순서와 역할이 있는 pair이며 Self-loop에서도 두 필드를 모두 보존한다. 해당 Edge를 인접 관계처럼 traversal하는 연산이 아니다. 대상이 Vertex면 `INVALID_ENTITY_KIND`.

```mermaid
flowchart LR
    A((A)) -->|e1: member| B((B))
    A -->|e2: manager| B
    C((C)) -->|e3: describes| E["e1 as entity"]
```

*그림 26. outEdges(A)=[e1,e2], neighbors(A,out)=[B], neighbors(C,out)=[e1]. inspectEndpoints(e1)=(A,B). C의 1-hop 조회에서 A와 B를 자동 결과에 포함하지 않는다.*

모든 Query는 원본 Graph/Attribute/ledger/revision을 변경하지 않는다. 조회 중 construction, copy, iteration 실패도 mutation을 남기지 않는다.

<a id="ac-10"></a>
## 10. Graph 동등성 및 검증

### OP-17 — ContentEquals

`contentEquals(other: FullGraph, options?: { compareLocalIds?: boolean }) -> boolean`

두 완전한 graph 상태를 각각 stable Revision에서 읽고, ID-preserving content equality를 검사한다(FORMAL_MODEL §9.1). 동일 Graph ID의 표현에서는 공통 ID 공간을 사용한다. 다른 Graph ID를 비교하는 경우에는 호출자가 `compareLocalIds: true`를 명시하여 두 local ID 문자열을 구조 비교용 공통 좌표로 사용하겠다는 뜻을 밝혀야 한다. 생략하면 `INCOMPARABLE_ID_SPACE`를 반환한다(임의 동일 Entity 추론 금지). 이 옵션은 Graph merge, 논리 ID mapping 또는 참조 권한을 부여하지 않는다.

$$
X_1=X_2,\qquad
\forall x\in X_1:\ \operatorname{kind}_1(x)=\operatorname{kind}_2(x),
\quad a_1(x)\equiv_{\mathcal M}a_2(x),
$$
$$
\forall e\in E:\ s_1(e)=s_2(e)\land t_1(e)=t_2(e).
$$

Graph ID, Revision, ledger, Schema 및 Profile은 상태의 다른 의미이므로 **content 자체의 비교와 구별**한다. 예를 들어 독립 Graph가 우연히 같은 local ID와 attrs를 사용하고 비교 옵션을 명시했다면 ContentEquals는 true일 수 있지만 같은 Graph라거나 동기화 가능한 복제라는 의미는 아니다. 두 graph의 value profile 간 명시된 공통 동등성 계약이 없으면 `UNSUPPORTED_FEATURE`. Graph identity 비교는 info의 Graph ID, state identity는 (Graph ID, Revision), persistent state equivalence는 Schema와 ledger 등도 비교하는 별도 계약이다. Partial Graph에 대해 전체 ContentEquals를 주장하지 않는다. 구조 Isomorphism(다른 ID 사이 전단사 탐색)은 별도 Capability이다.

### OP-18 — Validate

`validate() -> R<ValidationReport>`

```typescript
type ValidationReport = {
  status: "valid" | "invalid" | "unknown";
  checked: string[];      // invariant IDs or named checks
  violations: Violation[];
  unknownChecks: string[];
};
```

P1의 Full Graph validation은 적용 가능한 I-01~05, I-07~10, structural profile(DAG 등), Graph metadata, 공개 가능한 Core/operation 계약의 현재 상태 증거를 검사한다. 구현이 index를 저장한다면 원본 incidence와의 일치도 검증한다. 선언되지 않은 schema는 검증 미충족으로 처리하지 않는다. 현재 상태만으로 과거 모든 연산의 무결성을 증명한다고 주장하지 않고 ledger 기록·전이 테스트 및 Conformance를 별도로 사용한다. I-08/09와 같이 history 일부가 필요한 조건은 검증 가능한 현재 ledger 및 fixture로 확인한다.

- 정상 Full Graph는 core validation상 valid이어야 한다.
- 결함이 발견되면 invalid와 논리 diagnostic code를 반환한다. 내부 corrupted state를 외부에 유효한 Graph로 제공하거나 자동 수리하지 않는다.
- Partial capability의 정보 부족은 unknown으로 보고한다. valid와 invalid가 확정된 검사 결과와 unknownChecks가 혼재할 수 있으며, 하나라도 실제 위반이면 invalid, 위반이 없고 미결 검사만 있으면 unknown이다.
- 입력/환경의 잘못으로 검사 실행 자체가 실패하면 명시 오류이다. 검사 결과 invalid/unknown과 실행 실패가 다르다.
- 검증은 read-only이며 index repair나 data migration 연산이 아니다.

<a id="ac-11"></a>
## 11. Error Contract 및 우선순위

### 11.1. Error 구조 (AC-11 decided)

```typescript
type Rejection = {
  outcome: "rejected";
  code: ErrorCode;
  operation: string;        // OP number or common logical name
  message?: string;         // diagnostic, not a machine contract
  details?: Record<string, Value>;
};
```

Python binding은 `AGraphError(code, operation, details)` 계열, JS binding은 `AGraphError extends Error` 계열을 사용한다. 개별 subclass, 사람이 읽는 메시지, stack trace는 공통 테스트 계약이 아니다. 허용 권한 및 scope가 적용된 안전한 정보만 전송한다. 표의 code와 outcome은 논리 비교 기준이며 향후 HTTP mapping은 별도 service contract에서 정의한다.

| Code | 발생 조건 | 단계 |
|---|---|---|
| INVALID_ARGUMENT | 필수 인자/patch/filter/options 형식 오류, 미지원 option 구문 | P1 |
| INVALID_ID | 비문자열·빈 문자열·잘못된 Unicode 등 ID 형식 오류 | P1 |
| DUPLICATE_GRAPH_ID | 신규 Graph ID가 해당 할당 권위에서 이미 할당됨 | P1 |
| DUPLICATE_ENTITY_ID | 명시 ID가 활성 Entity에 배정됨 (Kind 무관) | P1 |
| ENTITY_ID_REUSED | 명시 ID가 과거 할당되었고 현재 retired | P1 |
| ID_ALLOCATION_FAILED | 자동 후보 생성/안전한 확정 불가 | P1 |
| ENTITY_NOT_FOUND | 존재가 전제인 대상 Entity가 현재 없음 | P1 |
| INVALID_ENTITY_KIND | Edge 전용 연산에 Vertex 입력 | P1 |
| CROSS_GRAPH_REFERENCE | 다른 Graph의 qualified EntityRef | P1 |
| INVALID_ENDPOINT | src/dst가 현재 Graph에 존재하지 않음; 지원 프로파일의 Kind 조건 위반 | P1 |
| UNSUPPORTED_FEATURE | Profile/Capability 미지원, 초기 금지 Edge 의존 cycle 포함 | P1 |
| INVALID_ATTRIBUTE_VALUE | 값을 선언 Profile에 수용할 수 없음 | P1 |
| ATTRIBUTE_NOT_FOUND | 엄격한 RemoveAttribute/patch의 key 부재 | P1 |
| LOGICAL_REFERENCE_NOT_ALLOWED | 명시 EntityRef/Entity 참조를 Attribute 관계로 사용 | P1 |
| IMMUTABLE_IDENTITY | 구조 ID/Kind 변경을 요구하는 연산 시도 (일반 patch는 구조 필드를 아예 수용하지 않음) | 적용 시 |
| DUPLICATE_EDGE | 다른 활성 Edge와 내용 동등 | P1 |
| REVISION_CONFLICT | expected/base Revision 불일치 | P1 (expectedRevision); P4 (tx base) |
| SCHEMA_VIOLATION | 선언 Schema 및 Type/관련 endpoint 제약 위반 | P4 |
| CARDINALITY_VIOLATION | 선언한 관계 수 제약 위반 | P4 |
| SCHEMA_VERSION_CONFLICT | 발행 Version/활성 Version 전제 불일치 | P4 |
| TRANSACTION_CLOSED | 종료된 tx 재사용 | P4 |
| TRANSACTION_ABORTED | 실패로 무효화된 tx 확정 시도 | P4 |
| INVALID_PAYLOAD | 교환 표현의 구조/metadata/encoding 오류 | P2 |
| SCOPE_INCOMPLETE | 권위 mutation/완전 상태가 필요한 연산에 불완전 scope | P4~ |
| INCOMPARABLE_ID_SPACE | 독립 Graph의 local ID를 비교하기 위한 명시적 공통 비교 규칙 없음 | P1 |
| MERGE_CONFLICT | 명시 reconciliation에 미해결 충돌 | 후속 |
| REQUEST_ID_CONFLICT | 같은 Request ID에 다른 요청 내용 | P6 |
| AUTHORIZATION_DENIED | 권위 환경에서 거부/판단 불가 | P7 |
| INTERNAL_ERROR | 불변성 위반 또는 확인된 실행 실패; 안전하게 Reject한 경우에만 | P1~ |

Type 전용 변경 API와 명시 ID/Kind 교체 연산이 추가되면 계약에 따라 immutable 또는 schema error를 명시한다. 단순 attrs의 일반 key 이름이 `id`라는 이유만으로 구조 ID 변경 오류를 반환하지 않는다.

### 11.2. 다중 위반의 검증 순서

초기에는 다음 group 순서를 기본으로 한다. 같은 group 안에 둘 이상의 위반이 발견되면 해당 group의 허용 오류 코드 중 어느 하나를 반환할 수 있다. deterministic fixture는 일반적으로 위반 하나만 구성한다.

| 순서 | Group | 주요 오류 |
|---|---|---|
| 1 | API 호출의 구조/지원 Profile/Capability | INVALID_ARGUMENT, UNSUPPORTED_FEATURE |
| 2 | ID 형태/Graph scope 및 권위 경계 | INVALID_ID, CROSS_GRAPH_REFERENCE, SCOPE_INCOMPLETE |
| 3 | Revision precondition | REVISION_CONFLICT |
| 4 | 신규 할당 또는 활성 대상의 존재·Kind | DUPLICATE_ENTITY_ID, ENTITY_ID_REUSED, ENTITY_NOT_FOUND, INVALID_ENTITY_KIND, ID_ALLOCATION_FAILED |
| 5 | Attribute admission/patch/endpoint/profile | INVALID_ATTRIBUTE_VALUE, ATTRIBUTE_NOT_FOUND, LOGICAL_REFERENCE_NOT_ALLOWED, INVALID_ENDPOINT, UNSUPPORTED_FEATURE (cycle) |
| 6 | 전체 후보 Core 검증 | DUPLICATE_EDGE, IMMUTABLE_IDENTITY |
| 7 | 적용되는 최종 Domain 검증 | SCHEMA_VIOLATION, CARDINALITY_VIOLATION |

초기 AddEdge(id="e", src="e", ...)처럼 명시한 신규 Edge 자신을 끝점으로 지정한 경우는 계획상 self-reference 미지원인 `UNSUPPORTED_FEATURE`로 구분한다(새 ID 여부 검증 후 group 5). 단순히 등록하지 않은 다른 끝점은 `INVALID_ENDPOINT`. Qualified ref의 Graph ID가 다르면 끝점 local ID가 우연히 존재해도 `CROSS_GRAPH_REFERENCE`. Authorization 활성화 시 권한 확인이 보호 상태 조회 및 상세 오류 제공에 선행해야 하므로 P7의 비누설 정책이 이 순서를 제약한다.

**AC-11 — Common error and outcome contract (위임 확정).** 오류의 논리 code 및 그룹 우선순위는 두 구현이 공유한다. 같은 그룹 내에서는 해당하는 code 중 하나를 반환해도 적합하다. 먼저 평가될 그룹의 오류가 있다면 뒤 그룹 오류를 대표 원인으로 반환하지 않는다. 권한, 보안, 정보 비누설은 항상 상위 경계에서 적용된다. 단일 위반 fixture 및 명시적 허용 code 집합으로 다중 위반을 검증한다. 확인된 Reject만 일반 AGraphError로 정규화하고 Commit Unknown, Validation Unknown은 별도 결과 유형으로 보존한다.

```mermaid
flowchart TD
    A["Operation"] --> K{"Outcome known?"}
    K -->|No| U["Commit Outcome Unknown"]
    K -->|Yes| V{"Enough knowledge to validate?"}
    V -->|No| W["Validation Unknown"]
    V -->|Yes| S{"Accepted?"}
    S -->|Yes| C["Accepted result"]
    S -->|No| E["Rejected; common error code"]
    style C fill:#dcfce7,stroke:#65a77b
    style E fill:#fee2e2,stroke:#dc2626
    style U fill:#fef3c7,stroke:#ca8a04
    style W fill:#fef3c7,stroke:#ca8a04
```

*그림 27. 알 수 없는 원격 Commit 결과와 정보 부족으로 인한 검증 Unknown을 확정 Reject로 섞지 않는다.*

### 11.3. 확정 실패, 정보 부족, Commit Unknown

| Outcome | 의미 |
|---|---|
| Accepted | 반환값 및 사후조건 충족, 확정 변경 또는 명시적 no-op |
| Rejected | 해당 요청 변경의 미확정이 확인됨 |
| Validation Unknown | 부분 정보 때문에 판단 불가, 최종 권위 승인이 아님 |
| Commit Outcome Unknown | 원격 통신/장애 등으로 실제 확정 여부를 알 수 없음 |

Commit Unknown을 `INTERNAL_ERROR`로 바꿔 확정 Reject라고 보고하거나 성공을 가정하지 않는다. 권위 요청 결과 확인은 DP-36에 따르며 초기 메모리 단일 실행의 일반 outcome과 구별한다.

<a id="ac-12"></a>
## 12. Transaction 및 후속 Capability

이 절은 P1부의 즉시 구현 목록이 아니라 이후 기능이 의미 계약과 충돌하지 않도록 구획한 **확장 후보 API**이다. 세부 Signature/Schema 언어/동시 실행 binding 및 wire는 해당 Phase에서 확정한다.

### 12.1. Transaction (AC-13 decided; DP-13/29)

```text
beginTransaction({baseRevision?}) -> Transaction
tx.addVertex(...) / tx.addEdge(...) / tx.updateAttributes(...)
tx.removeEntity(...) / tx.query(...)
tx.commit() -> CommitResult
tx.rollback() -> RolledBack
```

- 하나의 논리 Graph, base committed state, 격리된 candidate. 외부 Graph query는 이전 또는 다른 확정 Revision을 보며 candidate를 보지 않는다.
- tx 내부의 성공은 **staged**, 확정 MutationResult를 반환하지 않는다. provisional Entity ID는 내부 operation에 사용할 수 있지만 아직 새 확정 Entity로 공개하지 않는다.
- 개별 연산이 Core 공리를 만족한다. 일시적 Domain 위반이 가능하나, 최종 commit은 모든 Core 및 선언 Domain 제약을 검증한다.
- 초기 Transaction 정책은 fail-fast: 어느 operation이 확정 Reject하면 tx는 aborted로 표시하고 해당 후보 변경 모두 폐기한다. Savepoint/부분 commit 미지원. 정상 종료 후 tx 재사용 금지.
- commit은 base Revision을 권위 상태에서 원자적으로 확인하고 전체 후보의 논리 상태 및 확정 ID ledger를 한 번에 publish한다. 다른 권위 확정 변경은 되돌리지 않는다. 전체 논리 상태(ledger 포함)가 그대로면 AC-06 no-op 정책을 적용하고 동일 Revision을 유지한다. **생성 후 삭제된 ID라도 성공 Tx의 확정 할당으로 포함된 경우 ledger에는 남으므로 no-op으로 취급하지 않는다.**
- Python context manager 및 JS callback 또는 명시 transaction handle을 지원할 수 있다. graph 자체를 직접 변경하지 않고 tx 객체를 통해 후보를 다룬다.

```mermaid
flowchart LR
    S["Committed G(r)"] --> T["Private tx candidate"]
    T --> O1["Core-valid operation"]
    O1 --> O2["Core-valid operation"]
    O2 --> V{"Final Schema + base revision valid?"}
    V -->|Yes| C["Commit G(r')"]
    V -->|No| R["Reject; no tx changes"]
```

*그림 28. 개별 Core 검증과 최종 Domain 검증의 경계를 구분한다.*

**AC-13 — Explicit transaction boundary (위임 확정).** Phase 4의 초기 Transaction은 단일 Graph를 대상으로 하는 private candidate, read-your-staged-writes, fail-fast, no savepoint/부분 commit으로 제한한다. Tx 내부의 모든 성공은 staged이며 적용되는 Core 조건을 매 연산에서 유지한다. 최종 Domain 조건은 commit에서 검사한다. Tx 생성 시 base Revision을 기록하고 commit에서 권위 있는 최신 Revision과 원자적으로 비교한다. 명시 Rollback은 후보를 종료한다. 실패한 tx는 aborted, 이후 stage/commit은 `TRANSACTION_ABORTED`; 성공한 commit 또는 명시 rollback 이후에는 closed이며 재사용은 `TRANSACTION_CLOSED`이다. 실제 Transaction 지원이 선언되지 않은 P1에서는 `UNSUPPORTED_FEATURE`이다. 개별 데이터 API의 staged 결과와 확정 R/M wrapper를 혼동하지 않으며 구체 Tx wrapper와 언어별 handle은 P4의 사양에서 정의한다.

**P4-01~03 구현 주석 (2026-12-29):** P2에서 분기하여 [local compiler, registry, default preparation, full reference validator](../tests/schema/README.md)를 구현했다. P1 Core API와 capability는 바꾸지 않았고 활성 schema 및 Transaction은 아직 UNSUPPORTED_FEATURE 범위이다. 위 AC-13의 권위 후보, commit/rollback/OCC 경계를 다음 P4-04에서 연결한다. 후보의 독립 Read-only Validation을 권위 승인 또는 atomic transaction으로 간주하지 않는다.

**P4-04 구현 주석 (2026-12-29):** opt-in `TransactionalGraph`가 AC-13을 구현한다. [구체 binding, 결과 형식, 초기 Schema 활성화, 상태기계, 테스트 및 그림](P4_TRANSACTION_IMPLEMENTATION_kr.md). 기존 P1 AGraph는 여전히 untyped 및 UNSUPPORTED_FEATURE를 유지한다. ChangeType/schema migration/typed interchange는 P4-05 이후이며 P4-04 당시의 지원 범위에 포함하지 않았다.

**P4-05 구현 주석 (2026-12-29):** [explicit ChangeType, source-ref pinned activation, explicit migration mapping 및 Typed Interchange](P4_MIGRATION_IMPLEMENTATION_kr.md)를 구현·검증했다. AC-13 원자 commit 및 기존 untyped codec의 계약은 유지한다. Partial/delta, distributed authority/restore는 후속 범위.

### 12.2. API 확장 register (AC-12 decided)

**P4-06 구현 주석 (2026-12-29):** [QuerySnapshot binding 및 scope/Unknown/Traversal 의미](P4_QUERY_IMPLEMENTATION_kr.md)를 구현했다. 별도 read-only 모듈에서 Full/Partial Graph와 Partial View를 구별한다. 기존 P1 API의 full authority 및 AC-08/09를 변경하지 않는다. 부분 Scope를 Full로 승격하거나 쓰기 권한을 발급하지 않는다.

**AC-12 — Phase 1 scope and deferred extensions (위임 확정).** P1은 OP-01~18과 초기 Profile/Value, 공통 Error 및 결과 계약을 필수 구현 범위로 고정한다. OP-19 Reconnect는 의미 계약만 확정하고 실제 사용처가 있을 때 활성화한다. Merge, Atomic Batch, General circular dependency, Isomorphism, Schema/Type, Partial Graph, 장기 History 등은 명세의 의미를 유지하되 Core 구현을 비대하게 만들지 않도록 명시된 Phase 또는 실제 사용처까지 연기한다. 미지원 연산은 성공처럼 흉내내거나 축소 변환하지 않고 명시 Reject한다.

```mermaid
flowchart TD
    P["P1 required: OP-01 to OP-18"] --> C["Memory-only common core"]
    C --> R["Reconnect: contract defined; implement on demand"]
    C --> T["P4: schema + transaction + partial query"]
    C --> D["Later: storage + sync + authorization + history"]
    C --> M["Optional: merge / atomic batch / general cycles"]
```

*그림 29. P1의 종료 기준과 후속 선택 Capability를 분리한다. 의존적인 후속 Phase를 완료했다고 간주하지 않는다.*

| Logical operation (후보) | Phase | 반드시 보존할 계약 |
|---|---|---|
| AtomicBatch(changes) | 필요 시 P4 | 전체 후보를 하나의 logical operation으로 검증; 동일 내용 중복 및 ID/Kind 공리를 우회하지 않음 |
| ChangeType(entity, targetType, patch) | P4 | 동일 ID/Kind/구조 보존, 명시 변경·관련 Edge/Schema 제약 검증 |
| PublishSchema(id, version, definition) | P4 | 발행 정의 불변, domain/codec validation 분리 |
| ActivateSchema(ref, migration?) | P4 | 유효한 전체 후보와 Schema 원자 활성화, 실패 시 이전 상태 |
| ExtractSubgraph(selection) | P4 | 원본 Graph ID/revision/scope 및 전체 Attribute, 최소 재귀 endpoint closure |
| QueryView(projection) | P4 | 불완전 View를 별도 타입으로 반환, Unknown 명시, 누락을 삭제로 해석 금지 |
| Traverse / FindPaths | P4 | 방향, 깊이, 반복 방문 정책과 통과 Edge ID 명시, 별도 endpoint inspection |
| MergeEdges(survivor, victims, reconciliation) | 필요 시 | 명시 요청, 참조 이전 및 전체 무결성, 제거 ID 비재사용, 자동 merge 금지 |
| MergeGraphs(target, source, mapping, reconciliation) | 필요 시 | 원본 보존, 대상에 단일 원자 commit, 독립 ID mapping, 미해결 충돌 Reject |
| IsIsomorphic(other, options) | 필요 시 | 구조·Attribute 보존 전단사, content/identity와 구별 |
| ForkGraph(snapshot, newGraphId?) | P3 또는 필요 시 | 독립 논리 Graph, 새 ID, 가상 분기와 권위 복원 구별 |
| Encode / Decode / RestoreCheckpoint | P2~P5 | DP-33/35, §13의 의미 계약 |
| SubmitMutation(request) / ApplyDelta / GetRequestOutcome | P6 | base revision 충돌, request dedupe, 정보 부족 및 scope 이탈 |
| AuthorizeOperation / QueryPolicyView | P7 | 기본 Deny, 권위 강제, 현재 정책 context, 비누설, 실제 Cascade 전체 효과 검증 |
| ReadHistory / Compensate / Recover | P7 | 확정 이력 Append-only, 새 Revision 보정, ID·Request 이력 보장 및 Recovery |

후속 API도 현재 Core 공리를 완화하지 않는다. P4의 Schema 및 Cardinality 조건은 선언한 도메인에 적용하고 P1 untyped graph에 Type을 강제하지 않는다. 선택 기능은 선언 지원 범위에서 검증하며 실제 배포 전에 접근 통제 및 운영 복구를 준비한다.

<a id="ac-13"></a>
## 13. Portable Interchange 및 Storage 계약 (AC-14 decided)

P2의 INTERCHANGE_FORMAT.md는 정확한 field 이름, tag/escape, ID Codec, 숫자/DateTime 표현, validation grammar 및 버전을 확정한다. API는 다음 의미를 유지해야 한다.

```mermaid
flowchart TB
    G["Logical graph: g, revision r"] --> F["Full Graph<br/>all active records"]
    G --> P["Partial Graph<br/>endpoint closed + scope"]
    G --> V["Partial View<br/>incomplete projection"]
    G --> D["Delta<br/>explicit changes + base/target"]
    G --> K["Checkpoint<br/>full graph + ID ledger + schema"]
```

*그림 30. Payload의 목적과 정보 범위를 명시하며 Full Graph와 Checkpoint를 혼동하지 않는다.*

| Payload / API | 기본 의미 |
|---|---|
| exportFullGraph / importFullGraph | 같은 논리 Graph의 ID, Revision, 전체 활성 record 등 보존. ID 이력 정보 없으면 읽기용 표현으로 제한하고 새 권위 writable graph로 자동 승격 금지 |
| exportCheckpoint / restoreCheckpoint | Graph ID, 확정 Revision, Schema, Profile 및 ID non-reuse 보장을 복원; 지원되는 완전 검증 후 publish; 실제 권위 상태의 recovery와 가상 복제 구별 |
| encodePartial / decodePartial | 원본·revision·scope 기록, endpoint closure 유지, 부족 정보 Unknown |
| encodeView / decodeView | 별도 Partial View representation, normal graph/checkpoint로 해석 금지 |
| exportDelta / applyDelta | 명시 base/target Revision, 순서 및 scope의 올바른 변경, 원자 적용 |
| StorageAdapter.load / commit / checkpoint | 물리 결과와 권위 논리 상태 정합성, 원자 commit 및 충돌/unknown 구분 |

**AC-14 — Exchange versus authoritative checkpoint (위임 확정).** Full Graph payload는 활성 논리 Record와 원본 Graph ID 및 Revision을 전달한다. Full은 조회/관찰 범위의 완전성을 뜻하며, 그 자체만으로 신규 ID 발급 권한을 부여하지 않는다. 권위 복원에는 검증된 Checkpoint와 해당 Graph의 쓰기 권위, 지속적인 ID non-reuse 보장, 적용 Schema/Profile 및 Revision 정보가 필요하다. 같은 Graph ID를 가진 Full 복제본에 독립 writable authority를 자동 부여하지 않는다. 독립 변경용 복사에는 명시 Fork(new Graph ID), 권위 승계에는 제어된 Restore를 사용한다. 선택 History/Audit 전체는 필수 Checkpoint와 동일하지 않으며 Request deduplication 등 해당 Capability의 필수 운영 metadata는 복원 시 보존한다.

```mermaid
flowchart TD
    F["Full Graph: active records + graph ID + revision"] --> R["Read-only representation"]
    R -->|Explicit fork| N["New independent graph ID"]
    K["Checkpoint: full state + ledger + required metadata"] --> V{"Validated and authorized restore?"}
    V -->|Yes| A["Resume same graph authority"]
    V -->|No| X["Reject; no new authority"]
    style A fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 31. Full Graph 복제, Fork 및 권위 있는 Checkpoint 복원의 목적을 구별한다.*

DP-35에 따라 MongoDB Layout B(Vertex/Edge 별도 collections)와 C(공통 entities collection) 모두 허용한다. 두 방식 모두 Graph ID, shared Entity ID space, 할당 ledger, exact Edge content uniqueness 및 원자적 변경을 보장해야 한다. 파생 FE/BE는 재구성 가능하다. DB의 물리 `_id`나 Collection 이름이 논리 ID나 Kind를 바꾸지 않아야 한다. Memory-only SOCS가 MongoDB에 의존하지 않는 구조를 유지한다.

<a id="ac-14"></a>
## 14. SOCS 통합과 Runtime Profile

Phase 0 기존 코드 조사 및 Phase 3 적응 방향:

| 기존 호출/API | 신규 계약 방향 |
|---|---|
| `V[vertex]`, `E[src]`, `BE[dst]`, JS `VE[id]` | read-only Entity 조회, select/out/in API |
| `edge.attrs.cost = 20`, `attrs.count += 1` | 명시적 update/set_attribute; 가변 참조로 Core 우회 금지 |
| Edge Python 객체 identity, `DecisionTree.attrs.edge_id` | 공통 Entity ID, 기존 domain numbering은 명시 Mapping 또는 domain value |
| Python Guard/Action/Decision/Snapshot | 선언된 Runtime type의 equality/ownership/복사 및 reference 의미 정의 |
| 기존 adjacency 삽입 순서 | 알고리즘이 순서에 의존하면 명시 domain ordering 또는 별도 ordering capability |
| Legacy numeric/string 또는 object key | 가역적 충돌 없는 논리 ID 대응, 무단 재할당 금지 |

SOCS의 Memory-only Runtime 값은 Portable로 자동 변환하지 않는다. Runtime의 값 동등성도 반사·대칭·추이를 만족하고 Edge duplicate 검증에 이용할 수 있어야 한다. Callback registry와 Snapshot/Decision의 값 의미를 정하고, 숨겨진 논리 Entity 참조는 Edge로 분리한다. JSON이 지원하지 않는 값은 명시 codec/projection 또는 Reject. 기존 함수 Attribute를 위해 포인터 주소를 duplicate bypass 용도로 사용하지 않는다.

DP-16에 따라 compatibility shim은 선택 사항이고 새 API 사용을 위해 호출부/테스트를 변경할 수 있다. 기존 DecisionTree, DEVSph, Petri Net, Snapshot/Restore, Optimizer와 AGV 예제의 계산 결과 및 정확성 기준은 독립 Regression에서 검증한다. 테스트의 기존 비적합 API 기대값을 수정하는 것과 계산 기대값을 완화하는 것은 다르다.

<a id="ac-15"></a>
## 15. Conformance Fixture 및 종료 기준

### 15.1. 공통 테스트 실행 모델 (AC-15 decided)

같은 초기 Graph, 같은 Profile, 통제된 ID 생성기, 같은 논리 operation 순서를 Python과 JavaScript Runner로 실행한다. 결과 코드 및 성공값, Graph identity, Revision 변화 관계, 현재 Entity Record/ids/끝점, 기존 ID ledger 보장, 조회 범위와 index 정합성을 각 단계에서 검사한다.

$$
\operatorname{Trace}_P(S_0,T)\equiv
\operatorname{Trace}_J(S_0,T).
$$

최종 결과만 같다고 통과 처리하지 않는다. 독립 실행의 자동 UUID 문자열을 동일할 것을 요구하지 않으며, fixture ID 또는 명시 mapping을 쓰고 도메인 의미로 비교한다. 집합은 지정 순서 없이는 순서 무시; List와 Path의 순서는 계약대로 비교. JSON byte equality는 별도 필요 시 검증. P0의 Fixture 문법/Runner 구현 및 212개 scenario 전체 traceability register는 별도 작업이다.

**AC-15 — Cross-language conformance (위임 확정).** Python/JavaScript runner는 동일 fixture의 각 단계의 관찰 가능한 결과와 상태를 정규화하여 비교한다. 의미적으로 동일한 값, ID 대응, 오류 code/우선순위, Revision의 변화 관계와 Ledger 보장, 결과 scope 및 capability를 검사한다. 미지원 선택 기능은 N/A로 표시하되 미지원 호출 자체의 Reject 계약을 별도로 검증한다. 지원 기능의 미실행은 NOT RUN이다. SOCS 회귀는 API 적합성 검증과 별도로 요구하며 기존 계산 정확성 기준을 약화시키지 않는다.

```mermaid
flowchart TD
    F["Shared fixture: initial state + operations"] --> P["Python runner"]
    F --> J["JavaScript runner"]
    P --> A["Normalized step trace"]
    J --> B["Normalized step trace"]
    A --> C["Compare each step + invariants"]
    B --> C
    C --> O["PASS / FAIL / N/A / NOT RUN"]
    style C fill:#dbeafe,stroke:#648dc0
```

*그림 32. 같은 fixture로 연산별 결과와 상태를 비교한다. 최종 상태만 같은 것으로 통과시키지 않는다.*

### 15.2. 대표 fixture (후속 실행 문법 초안)

다음은 C-40/C-117의 기초 operation trace 예이다. 실제 fixture version 및 primitive/typed value encoding은 Wire/fixture 사양에서 확정한다.

```json
{
  "scenario": "C-40",
  "profile": "initial-general",
  "valueProfile": "portable-v1",
  "graphId": "g-test",
  "initialOperations": [
    {"op":"AddVertex","id":"A","attrs":{}},
    {"op":"AddVertex","id":"B","attrs":{}}
  ],
  "steps": [
    {
      "op": "AddEdge",
      "id": "e1", "src": "A", "dst": "B",
      "attrs": {"cost": 10},
      "expect": {"outcome": "accepted", "changed": true}
    },
    {
      "op": "AddEdge",
      "id": "e2", "src": "A", "dst": "B",
      "attrs": {"cost": 10.0},
      "expect": {"outcome": "rejected", "code": "DUPLICATE_EDGE",
                 "committedStateUnchanged": true}
    }
  ],
  "final": {
    "activeIds": ["A","B","e1"],
    "allocatedIds": ["A","B","e1"]
  }
}
```

`allocatedIds` 검증은 공개 mutable ledger 접근을 뜻하지 않는다. Runner에 안전한 test introspection 또는 재할당 probe를 제공할 수 있다. JSON 파싱 후 JS에서 10과 10.0이 같은 Number가 되는 것은 이 시나리오의 의미에 부합한다. Python/JS 원시 입력 admission의 차이를 따로 확인하는 Fixture도 추가해야 한다.

### 15.3. Phase 1 최소 Conformance traceability

| 검증 영역 | 관련 Formal Model 시나리오 | API/기대 결과 |
|---|---|---|
| 공통 ID 공간, 신규 Namespace 대응 | C-01/02/16 | OP-04/05; Vertex/Edge ID 충돌 Reject, 구별되는 namespace ID; Legacy mapping 자체는 P2/P3 |
| Parallel Edge와 끝점 | C-03/04/05/15/17/18/19 | OP-05; 4종 조합, missing endpoint, 정상 loop 및 cyclic dependency 구별 |
| 값 동등성 | C-06/36~40/117/183~186 | OP-04/05/08/12; null/absent, Boolean, numeric/Map/List, safe-int, DateTime; Schema 항목은 P4 |
| ID 불변과 재사용 금지 | C-24/25/29/35/188/189/208 | OP-04/05/08/11; retired ID 및 다른 Kind 재등록 Reject; 동일 ID 유지 |
| Cascade | C-11/31/32 | OP-11; Edge-to-Edge transitive closure, self-loop visited, 다른 endpoint 보존 |
| 관계는 Edge | C-42/43/44 | OP-04/05/08; 명시 참조 Attribute Reject, ordinary ID-valued scalar 허용 |
| 읽기 및 탐색 기초 | C-91~94/98 | OP-06/07/12~16; complete 조회, distinct neighbors, inspect endpoints, read-only |
| Graph identity/content | C-99~101 | OP-01/03/17; Graph ID & revision 구분, 동일 content; persistence는 P5 |
| 변경 제어 및 실패 상태 | C-20/21/116~125/177~179 | OP-05/08/09/10/11; duplicate update Reject, nested alias 차단, no partial mutation; domain tx는 P4 |
| Cross Graph | C-198 | OP-05; 다른 qualified Graph ref를 source/destination으로 사용 시 Reject |
| SOCS 및 Legacy | C-14/23/28/180~182 | P0 baseline, P3 integration; 계획된 변경과 계산 정확성 검증 |

위 표는 P1 핵심 semantic test와 후속 의존성을 표시한 대표 mapping이며 전체 212개 scenario의 실행 증거가 아니다. P2 이후 각 capability에 해당하는 미실행 항목을 따로 추적한다.

### 15.4. 추가 경계 실험 목록 (API-specific)

| Fixture | 기대 결과 |
|---|---|
| AC-T01 | explicit ID ""/1/null 거부; "1"과 명시 namespace-qualified string은 서로 다름 |
| AC-T02 | getEntity(missing) = null, hasEntity(missing) = false; removeEntity(missing) Reject |
| AC-T03 | 동일 값 update 성공, changed=false, 동일 Revision |
| AC-T04 | unknown expectedRevision을 제공한 mutation은 REVISION_CONFLICT, 이전 상태 유지 |
| AC-T05 | patch의 set/remove 같은 key 또는 중복 remove key: INVALID_ARGUMENT |
| AC-T06 | 없는 Attribute 제거는 ATTRIBUTE_NOT_FOUND; null 설정은 key 존재 |
| AC-T07 | duplicate Edge 생성 실패 후 그때만 시도한 미확정 ID의 정상 새 할당 허용 |
| AC-T08 | 일반 Map 내부 "__proto__" 및 "$agraph" key가 그대로 값으로 유지 |
| AC-T09 | nested input/output 변경으로 원본 Record가 바뀌지 않음 |
| AC-T10 | ID Unicode ordering은 scalar order; 이모지/비-BMP 문자 포함 fixture |
| AC-T11 | DateTime timezone 표현 다르지만 동일 UTC ms이면 값 동등; String과는 비동등 |
| AC-T12 | 큰 Float64 명시 입력 허용, Python unsafe int/JS ambiguous unsafe integral Number는 거부 |
| AC-T13 | Graph ID 동일 local key를 가진 독립 Graph qualified ref 거부, local key는 호출 Graph 기준 |
| AC-T14 | lookup/validation/ContentEquals 전후 Revision 및 ledger 불변 |
| AC-T15 | 동일 content를 가진 다른 Graph의 기본 비교는 INCOMPARABLE_ID_SPACE; 명시 compareLocalIds에서 true, identity는 다름 |
| AC-T16 | 지원하지 않는 Profile/후속 operation 호출 결과 UNSUPPORTED_FEATURE, 상태 불변 |
| AC-T17 | 삭제한 Edge에 의존하는 Edge를 재귀 삭제; surviving vertex/edge 및 반대편 index 보존 |
| AC-T18 | 명시 ID 반복 충돌은 재배정하지 않음; 제어된 자동 allocator가 충돌 제시 시 retry/명시 실패 |
| AC-T19 | getEntity 및 성공 mutation의 반환 Record/중첩 List/Map은 이후 Graph 변경으로 값이 달라지지 않음; detached copy 수정은 Graph에 영향 없음 (AC-04) |
| AC-T20 | ReadResult의 context와 value는 동일 확정 상태에 대응하고 MutationResult의 value는 결과 Revision의 상태에 대응함 (AC-04); Revision token/전이 세부 검사는 AC-06에 따름 |
| AC-T21 | 실패한 Add 후보 ID는 이후 유효 Add에 쓸 수 있음; 이미 live/retired인 ID 충돌은 기존 ledger 유지 (AC-05) |
| AC-T22 | 성공 tx에서 add 후 remove된 ID는 retired; rollback된 신규 ID는 예약 해제; 후보 내 재할당 금지 (P4, AC-05/13) |
| AC-T23 | no-op patch도 expectedRevision 검증; 성공한 변경만 새 token; ledger-only 변경은 changed=true (AC-06) |
| AC-T24 | 빈 patch 정상 no-op; set/remove 겹침/없는 key 제거는 전체 Reject; null과 missing 구별 (AC-07) |
| AC-T25 | full graph absent는 get null/has false; invalid/foreign key는 오류; partial 정보 부족은 Unknown(후속 capability) (AC-08) |
| AC-T26 | attrsEq AND, key missing/null, scalar sorting 및 미지원 predicate Reject (AC-09) |
| AC-T27 | float64 explicit admission; unpaired surrogate, unsafe integer, out-of-range/fractional-ms DateTime Reject (AC-10) |
| AC-T28 | 그룹 간 오류 priority, 동일 그룹 허용 code, 확정 Reject와 Commit Unknown distinction (AC-11; 원격 outcome은 P6) |
| AC-T29 | 선언 미지원 OP-19/General circular dependency 호출 Reject, 초기 Core state 불변 (AC-12) |
| AC-T30 | Tx staged isolation, read-your-writes, abort/closed handle, rollback, OCC conflict, commit domain validation (P4 AC-13) |
| AC-T31 | Full Graph payload를 writable authority로 묵시 승격하지 않음; checkpoint ledger 복원 뒤 retired Add Reject (P2/P5 AC-14) |
| AC-T32 | Runner가 final state만 비교하지 않음; 지원 미실행 NOT RUN / 선택 미지원 N/A / 오류 상태 보존 검증 (AC-15) |

### 15.5. 통합 승인 기준

- `PASS`: 선언한 operation/capability의 검증 결과를 실제 획득.
- `FAIL`: 테스트 실행 후 계약 불충족.
- `N/A`: 명시적 비지원 capability로 적합성 범위 밖; 비지원 호출의 오류 계약은 검증.
- `NOT RUN`: 미실행 또는 환경 미구비. PASS와 혼동하지 않는다.

API baseline은 확정하였다. P1 코드 구현 전에 essential fixture의 실행 문법을 확정하고 runner를 작성한다. CI는 실패 시 nonzero 종료한다. P3 integration 전 SOCS의 기존 baseline을 확보하고, 적용 가능한 신규 Conformance와 기존 시뮬레이션·최적화 Regression을 통과한 뒤 통합을 승인한다.

<a id="ac-16"></a>
## 16. API 결정 사항 및 검토 상태

아래는 이론 명세의 DP 번호와 다른 **API 구현 정책 결정 register**이다. AC-01~AC-04는 개별 사용자 합의, AC-05~AC-15는 사용자가 권장 정책 결정 권한을 위임하여 2026-12-28 확정하였다. 이미 확정된 DP를 다시 표결하는 것이 아니라 구현에 필요한 세부 사항을 요약한다.

| ID | Decision | 확정 방식 및 근거 절 |
|---|---|---|
| AC-01 | **Agreed.** Phase 1 default = initial-general + portable-v1; vertex-only 선택 가능; 공통 Core; General 순환 참조 기능은 필요 시 구현; 미지원 구조 명시 Reject | **합의 완료 (2026-12-28)** — [§2.1](#ac-2), §2.2, OP-01 |
| AC-02 | **Agreed.** GraphId/EntityId 공통 String; Graph-local shared ID 공간 및 (GraphId, EntityId) Qualified ID; Namespace와 사용자 지정 ID 허용; UUID 형식 비강제; 정확한 문자 의미 및 명시적 Legacy Migration | **합의 완료 (2026-12-28)** — [§3.1–3.2.1](#ac-3) |
| AC-03 | **Agreed.** UUID v4 기본 후보, Custom Generator 및 명시 ID 허용, 권위 Allocator의 원자적 검사/할당, 자동 최대 16회 후보 검사, 명시 충돌 즉시 Reject, 확정 ID Ledger 및 최초 Kind 보존, retired는 allocation과 live membership으로 판정 | **합의 완료 (2026-12-28)** — [§3.2.2](#ac-3); 미확정 ID는 AC-05 |
| AC-04 | **Agreed.** ID 기반 접근, 내부 mutable reference 금지, 안정적인 Record/결과 Snapshot, 명시적인 변경 API, 단일 Graph 데이터 조회 R<T> 및 성공한 Entity 변경 M<T>, 물리적 Snapshot 구현 자유 | **합의 완료 (2026-12-28)** — [§4.2](#ac-4); Revision 세부사항은 AC-06 |
| AC-05 | **Decided.** 미확정 ID rollback 후 재할당 가능; 확정 ledger와 Graph 원자성; 성공 tx에서 생성 후 삭제된 ID는 retired; commit unknown 구별 | **위임 확정 (2026-12-28)** — [§3.2.3](#ac-3) |
| AC-06 | **Decided.** Opaque Revision; 실제 논리 상태 변경 시 새 token, no-op/Reject/read 불변; expectedRevision OCC | **위임 확정 (2026-12-28)** — [§4.3](#ac-4) |
| AC-07 | **Decided.** 원자적 top-level set/remove patch; 없음/중복 remove는 엄격 Reject; null과 missing 구분 | **위임 확정 (2026-12-28)** — [§7](#ac-7) |
| AC-08 | **Decided.** Full lookup absent null/false; 존재 전제 연산은 ENTITY_NOT_FOUND; partial unknown 및 잘못된 ref 구분 | **위임 확정 (2026-12-28)** — [§6](#ac-6) |
| AC-09 | **Decided.** 최소 선언적 AND filter; 순서 미보장 기본 + id-asc scalar comparator | **위임 확정 (2026-12-28)** — [§9](#ac-9) |
| AC-10 | **Decided.** 명시 Float64 admission, 정확 Unicode scalar, UTC 0001~9999 ms, 거부 값 계약 | **위임 확정 (2026-12-28)** — [§3.3](#ac-3) |
| AC-11 | **Decided.** 공통 AGraphError code, grouped priority, outcome Unknown 구별 | **위임 확정 (2026-12-28)** — [§11](#ac-11) |
| AC-12 | **Decided.** P1 OP-01~18; Reconnect 계약만 확정, 기타 확장 단계별 또는 필요 시 | **위임 확정 (2026-12-28)** — [§12.2](#ac-12) |
| AC-13 | **Decided.** 단일 Graph private staged transaction, fail-fast, no savepoint, OCC, no-op, atomic ledger | **위임 확정 (2026-12-28)** — [§12.1](#ac-12) |
| AC-14 | **Decided.** Full Graph 교환과 권위 checkpoint 복원 분리; Fork는 새 Graph ID; ledger 등 보존 | **위임 확정 (2026-12-28)** — [§13](#ac-13) |
| AC-15 | **Decided.** 공통 fixture와 단계별 trace 검증; PASS/FAIL/N/A/NOT RUN; SOCS regression 분리 | **위임 확정 (2026-12-28)** — [§15](#ac-15) |

**일관성 확인 및 다음 단계:** AC-01~15의 정책 결정을 완료했다. AC-05/06/13은 동일 원자적 정합성 경계(Ledger, Graph, Revision)를 사용하고, AC-04/08/09/11은 안정된 조회 문맥 및 정보 부족을 구분한다. AC-07/10은 DP-18/19/23/24의 중복·값 의미를 유지하고, AC-12/14는 DP-16/33/35의 단계별 구현 및 권위 복원을 구분한다. AC-15는 DP-34의 공통 적합성 평가를 운영 가능한 검증 항목으로 연결한다. 이 검토는 문서 수준의 정책 일관성 검토이며 구현 실행 또는 형식 증명은 아니다. 다음 Phase 0 산출물은 INTERCHANGE_FORMAT.md의 초기 계약, CONFORMANCE fixture/runner 사양 및 SOCS Runtime Value survey이다. 이후 P1 Python/JS Core 작업으로 진행한다.

<a id="ac-17"></a>
## 17. 근거와 범위

- [FORMAL_MODEL.md](https://chatgpt.com/library?file_id=libfile_636c982430b48191a2566654ef22063f&account_id=personal), v1.0.1 — 특히 §3.4–3.5, §4–10, §12, §13–16, 전체 212 Conformance register.
- [DESIGN_PRINCIPLES.md](https://chatgpt.com/library?file_id=libfile_e89f885bb7808191afb7b8232750e078&account_id=personal), v1.0.1 — DP-01~38 및 §6 Repository and compatibility policy.
- [AGRAPH_IMPLEMENTATION_PLAN_kr.md](https://chatgpt.com/library?file_id=libfile_533656266ed8819191c53ab543acd3f2&account_id=personal) — Phase 0~7 및 기존 구현 리뷰.
- 기존 소스 분석 기준은 계획서에 기록한 SOCS main `a7392d1e...`, agraph master `d1999c8c...`이다. 이번 작업에서 GitHub 소스나 확정 이론 문서를 변경하지 않았다.

이 문서는 **API 계약 baseline (0.1.0)**이다. AC-01~04는 개별 사용자 합의, AC-05~15는 사용자 위임에 의한 권장 결정이다. Python/JavaScript 클래스 및 Runner 구현과 테스트 실행은 아직 이루어지지 않았다. Wire/Adapter/Schema/Runtime 및 향후 Capability의 상세 interface는 이 계약을 보존하여 해당 사양에서 확정한다.

<a id="ac-index"></a>
## 주제 색인 (Index)

| Term | Section |
|---|---|
| AddEdge / AddVertex | [§6](#ac-6) |
| Adjacency / Neighbor / Endpoint inspection | [§9](#ac-9) |
| API 결정 사항 / AC-01~AC-15 | [§16](#ac-16) 및 각 결정의 근거 절 |
| Attribute Map / Portable values | [§3](#ac-3) |
| Attribute patch / Set / Remove | [§7](#ac-7) |
| Capability / Profile | [§2](#ac-2) |
| Cascade Deletion / transitive closure | [§8](#ac-8) |
| Conformance / Fixture | [§15](#ac-15) |
| Content equality / Validation | [§10](#ac-10) |
| Cross-Graph reference / EntityRef | [§3](#ac-3), [§11](#ac-11) |
| Entity ID / Kind / Graph ID / Qualified ID / Allocation ledger / Retired ID | [§3](#ac-3) |
| Entity Record Snapshot / ID-based access / ReadResult / MutationResult | [§4.2](#ac-4), [§5](#ac-5) |
| Error codes / precedence / Unknown | [§11](#ac-11) |
| Graph metadata / Revision / No-op | [§4](#ac-4), [§6](#ac-6) |
| Language Binding | [§5](#ac-5) |
| MongoDB / Canonical / Checkpoint | [§13](#ac-13) |
| Parallel Edge / Duplicate | [§3.4](#ac-3), [§6](#ac-6), [§7](#ac-7) |
| Partial Graph / View / Scope | [§12](#ac-12), [§13](#ac-13) |
| Runtime / SOCS / Regression | [§14](#ac-14) |
| Transaction / Atomic Batch | [§12](#ac-12) |
