# AGraph — Application Generator Specification

**Version:** 0.1.0-draft.1 · **Status:** Review draft · **Date:** 2026-12-28

**대상:** AGraph 기반의 Domain Schema로부터 여러 종류의 Web Application을 일관되게 구성하는 개발 프레임워크.

이 명세의 핵심은 Domain Schema가 Graph의 의미와 제약을 정의하고, Application Generator가 그 정의를 해석하여 일관된 UI, API, 검증 및 저장소 연동을 제공하는 것이다. 애플리케이션별 화면, 권한, 계산과 업무 흐름은 별도의 확장 계층으로 둔다. Python Server Memory, JavaScript Client Memory와 DB의 표현은 동일할 필요가 없지만, 동일한 AGraph 의미를 보존해야 한다.

본 문서는 AG-01~AG-15의 설계 제안이다. 확정된 DP-01~DP-38과 API, Interchange, Schema 명세의 제약을 상속한다. 여기에서 추가하는 JSON 형식과 API 예시는 검토 대상이며 기존 명세의 필드나 오류 코드를 재정의하지 않는다.

## 목차 (Contents)

| Section | Topic |
|---|---|
| [AG-01](#ag-1) | 자동 생성의 범위 |
| [AG-02](#ag-2) | 전체 아키텍처 |
| [AG-03](#ag-3) | Application Manifest |
| [AG-04](#ag-4) | 기본 UI 및 Graph 탐색 |
| [AG-05](#ag-5) | Presentation Schema |
| [AG-06](#ag-6) | Attribute Editor 및 타입 변환 |
| [AG-07](#ag-7) | 관계 편집과 Atomic Workflow |
| [AG-08](#ag-8) | Query, Search 및 Partial Graph |
| [AG-09](#ag-9) | Application API 및 동기화 |
| [AG-10](#ag-10) | Authorization 및 배포 보안 |
| [AG-11](#ag-11) | Business Logic 확장 |
| [AG-12](#ag-12) | Persistence 및 Storage Adapter |
| [AG-13](#ag-13) | Optional Code Generator |
| [AG-14](#ag-14) | Versioning 및 구현 단계 |
| [AG-15](#ag-15) | 적용 사례 |
| [16](#ag-16) | Conformance Test Plan |
| [17](#ag-17) | 설계 결정 요약 및 검토 사항 |
| [18](#ag-18) | 참조 명세 및 Index |
| [Index](#ag-index) | 주제 색인 |

<a id="ag-1"></a>
## 1. AG-01 자동 생성의 범위

### 1.1 Schema는 무엇을 정의하는가?

Domain Schema는 Entity Type, Vertex/Edge 역할, Attribute의 자료형 및 제약, Edge의 source/destination Type, Cardinality와 Graph의 유효성을 정의한다. UI에서 데이터를 편집할 때 필요한 많은 정보가 이미 이 정의에 존재한다.

그러나 Schema에 "선수의 경기 점수"가 정의되어 있다고 해서, 어떤 랭킹 알고리즘을 적용해야 하는지까지 자동으로 결정되지는 않는다. 마찬가지로 책의 대여 관계는 정의할 수 있지만 연체료 정책, 회원 자격 정지 및 이메일 발송은 별도의 업무 규칙이다.

### 1.2 자동 생성 수준

| 제공 기능 | Domain Schema만 | 추가 정의 |
|---|---|---|
| Entity 목록, 상세 화면, 기본 입력 폼 | 자동 | 화면 구성 필요 시 Presentation |
| Edge 생성·검색·삭제, 양 끝 Entity 선택 | 자동 | 도메인 특수 편집기 선택 가능 |
| 필수값, 타입, endpoint, cardinality 검사 | 자동 | 추가 constraint는 별도 명시 |
| 기본 그래프 탐색, 필터 및 정렬 | 자동 | 집계·업무 조회는 Query/Action 확장 |
| 다국어 이름 저장 | Schema에 정의 시 자동 | 표시 언어와 검색 정책 선택 |
| 사용자 권한 및 공개 서비스 | 불가 | 인증, Authorization Policy, 배포 설정 |
| 랭킹, 대여 상태 전이, 통계 | 의미 추론 불가 | Business Logic |
| 맞춤 UX 및 특수 시각화 | 일반 UI만 | Presentation 및 등록 Widget |
| Python/JS 코드 생성 | 선택적 | Code Generator 및 빌드 설정 |

```mermaid
flowchart TD
  S["Domain Schema"] --> G["Generic AGraph App<br/>목록·폼·관계·검증"]
  P["Presentation Schema"] --> G
  A["Authorization Policy"] --> G
  B["Business Logic / Actions"] --> G
  G --> U["Domain Web Application"]
  D["Deployment Configuration"] --> U
```

*그림 1. Domain Schema는 자동 생성의 출발점이며 추가 정의가 앱의 목적을 구체화한다.*

### 1.3 운영 프로파일

- **Development profile:** 신뢰된 개발자만 사용하는 격리된 실행. Domain Schema 단독으로 기본 CRUD를 시험할 수 있다. 권한 정의가 없다고 공개 네트워크에 노출해서는 안 된다.

- **Configured application:** Domain Schema와 Presentation, 필요한 Action 등록부를 선택한다. 별도 권한 정의가 없다면 신뢰된 환경에만 제한한다.

- **Production profile:** 인증, 명시적 권한 정책, 서버 측 검증, 적합한 Storage Adapter, 충돌 처리 및 감사/복구 요건을 충족한 후 공개 또는 다수 사용자에게 배포한다. 미충족 기능은 비활성화하거나 배포 자체를 거부한다.

**AG-01:** Domain Schema 단독으로 생성 가능한 최소 앱은 일반적인 Graph 편집 및 조회 앱이다. 업무 판단과 공개 서비스의 보안까지 자동으로 추론하지 않는다.

<a id="ag-2"></a>
## 2. AG-02 전체 아키텍처

### 2.1 Hybrid 방식

Generator는 하나의 Domain Schema를 검증하고 내부의 정규화된 Semantic IR(Intermediate Representation)으로 변환한다. IR에는 Entity Type, 적용 Attribute 규칙, 관계 역할, constraint, 선택적 표시 및 등록 가능한 action에 대한 검증된 메타데이터가 들어간다. IR은 실행 구현을 위한 중간 표현이지 또 하나의 Graph Data Format이 아니다.

Runtime Generator는 Schema 및 선택적 정의를 실행 시 해석한다. 생성된 모든 CRUD는 AGraph Core API를 이용한다. Code Generator는 동일 IR을 선택적으로 사용하여 개발자가 활용할 Python class, TypeScript type, JS facade, API client 등의 소스 코드를 만든다. 두 방식이 다른 의미의 검증기를 만드는 것은 금지한다.

```mermaid
flowchart TD
  DS["Domain Schema"] --> C["Schema Compiler / Semantic IR"]
  PS["Presentation Schema"] --> C
  POL["Policy reference"] --> C
  ACT["Action registry"] --> C
  C --> R["Runtime Generator<br/>필수"]
  C --> CG["Code Generator<br/>선택"]
  CG --> SDK["Typed facades / API client"]
  R --> UI["Browser UI<br/>JavaScript AGraph View"]
  SDK --> UI
  UI --> API["Authenticated App API"]
  API --> CORE["Python AGraph Runtime<br/>Query · Transaction · Validation"]
  ACT --> CORE
  CORE --> AD["Storage Adapter"]
  AD --> DB["MongoDB / Memory / other storage"]
```

*그림 2. Runtime과 Code Generation은 동일한 Semantic IR 및 AGraph Core를 이용한다.*

### 2.2 단일 권위 Graph

Browser가 보유하는 AGraph는 해당 principal에게 허용된 범위의 Partial Graph 및 projection일 수 있다. DB collection이나 문서를 브라우저에 직접 노출하지 않는다. Server는 authoritative Graph 및 ID Allocation Ledger에 대해 mutation을 승인하고, DB adapter는 논리적 commit을 보존한다.

일대일 대응해야 하는 것은 저장소 형상이 아니라 의미이다. 예를 들어 Graph를 논리적 모델 G라고 하고 각 구현의 encode/decode 쌍을 정의한다면, 허용된 전체 표현의 round trip은 기존 IF 의미 보존 조건을 만족한다. Partial View에 대해서는 전체 Graph와의 동일성 대신, 허용된 결과 및 scope를 보존한다.

$$
D_i(E_i(G)) \equiv G \quad (i \in \{\text{Python},\text{JavaScript},\text{DB}\})
$$

여기서 equivalence는 기존 Graph equality/Interchange 규칙에 따르며, 전체 데이터 전송을 요구하지 않는다. 권한상 감춰진 정보와 관측되지 않은 값은 equivalence 검증에서 함부로 가정할 수 없다.

**AG-02:** Runtime Generator를 기본 구현으로 하고 Code Generator는 선택적으로 제공한다. Core 명세 및 검증 규칙을 단일 권위로 삼는다.

<a id="ag-3"></a>
## 3. AG-03 Application Manifest

### 3.1 정의와 실행 설정 분리

App 자체의 정의에는 버전이 부여된 Domain Schema 참조와 Presentation/Policy/Action Set 참조를 넣는다. 실제 Graph identity, DB 접속 방법, 서버 주소 및 환경별 설정은 Deployment Configuration에 별도로 둔다. Credential과 비밀키는 어느 공개 manifest에도 들어가지 않는다.

다음은 신규 AG 형식의 예시이다. Domain Schema의 기존 schemaFormat, IF 레코드의 version과 혼동해서는 안 된다.

```json
{
  "appFormat": "agraph-app",
  "appFormatVersion": "1.0",
  "definition": {
    "id": "get-rank-point",
    "version": "1.0.0",
    "domainSchema": {
      "id": "sports",
      "version": "1.0.0"
    },
    "presentationRef": {
      "id": "sports-ui",
      "version": "1.0.0"
    },
    "policyRef": {
      "id": "sports-policy",
      "version": "1.0.0"
    },
    "actionSetRef": {
      "id": "sports-actions",
      "version": "1.0.0"
    }
  }
}
```

```json
{
  "app": {"id": "get-rank-point", "version": "1.0.0"},
  "graphId": "sports-graph",
  "profile": "development",
  "storageAdapter": "memory",
  "runtimeRef": "agraph-runtime@compatible-version"
}
```

Graph ID와 버전 표기는 설명용 값이다. 실제 값은 기존 identity 및 version grammar를 준수한다. Runtime 버전은 배포 시 구체 버전으로 고정한다.

### 3.2 Load 및 검증 규칙

1. 지원 가능한 appFormat/version인지 검사한다.

2. 정확한 버전의 Domain Schema와 참조된 정의를 registry에서 해석한다. 참조 유실/불일치 혹은 미지원 기능은 명시적으로 실패한다.

3. Graph에 활성화된 Schema 참조와 앱의 Domain Schema 참조가 일치하는지 검사한다.

4. 선택한 profile이 필요한 capabilities를 지원하는지 검사한다.

5. 인증을 수행한 후 사용자가 접근할 수 있는 데이터 및 기능만 반환한다.

App을 실행한다고 자동으로 새 Graph를 만들거나 기존 Graph의 Schema를 활성화하지 않는다. Presentation을 변경해도 Entity ID 및 Graph 의미가 바뀌지 않는다.

**AG-03:** Application 정의와 Deployment 설정을 분리하고 참조 대상의 정확한 버전을 고정한다.

<a id="ag-4"></a>
## 4. AG-04 기본 UI 및 Graph 탐색

### 4.1 자동 구성되는 화면

Vertex와 Edge는 같은 Entity이므로 UI도 둘 다 일급 편집 대상으로 다룬다. Type은 메뉴 및 목록에서 활용하고 kind와 type을 혼동하지 않는다. ID는 읽기 전용이다.

- **Navigation:** 허용된 Vertex/Edge Type과 등록된 Action.

- **List View:** 현재 principal이 읽을 수 있는 Entity, 허용된 Attribute, 검색 및 필터, 정렬, pagination.

- **Detail View:** 해당 Entity의 ID, kind, type, attributes, 관찰 가능한 관계. Edge일 경우 source/destination과 그 Edge를 참조하는 Edge도 표시 가능.

- **Editor:** 생성 및 수정 폼, 관계 선택기, 삭제 영향 확인 및 transaction 결과.

- **Graph Explorer:** 방향, 관계 Type, 최대 깊이/노드 수를 설정한 bounded traversal. Edge-to-Edge 및 self-loop도 데이터가 존재하고 profile이 지원하면 표현한다.

```mermaid
flowchart TD
  N["Navigation<br/>Player · League · Match · PlayedIn"] --> L["List View<br/>검색·필터·정렬"]
  L --> D["Entity Detail<br/>ID · kind · type · attrs"]
  D --> F["Attribute Editor"]
  D --> R["Relation Panels<br/>Incoming / Outgoing"]
  D --> X["Graph Explorer<br/>bounded traversal"]
  R --> E["Edge Detail<br/>source · destination · attrs"]
  E --> R
  F --> T["Transaction Result"]
```

*그림 3. Vertex와 Edge 모두 독립적으로 조회·편집 가능한 기본 UI.*

### 4.2 자동 메뉴 및 표시

사용자가 이름을 지정하지 않은 Type에는 Type 이름을 기본 label로 사용한다. 표시 Attribute를 명시하지 않으면 읽을 권한이 있는 간단한 값을 이용하되 ID를 fallback으로 사용한다. Type이 없는 Entity도 profile이 허용하는 경우 generic Entity 화면에서 접근할 수 있다.

화면에 데이터가 표시되지 않는다는 사실은 데이터 부재의 증명이 아니다. 데이터가 projection에서 빠졌거나 권한에 의해 감춰졌을 수 있다. 조회 결과로부터 권한이 없는 Entity의 존재를 추론할 수 없도록 처리한다.

**AG-04:** Generator는 모든 지원 Type에 대한 일반 UI를 제공하되 Graph의 Entity/Edge 구조와 Partial View 의미를 유지한다.

<a id="ag-5"></a>
## 5. AG-05 Presentation Schema

### 5.1 Domain Schema와의 책임 분리

동일한 Sports Graph를 운영자와 선수에게 다른 화면으로 나타낼 수 있다. 한 사용자가 여러 언어의 앱으로 같은 Graph를 사용할 수도 있다. 화면 구성과 영속 데이터의 유효성은 분리되어야 한다. Presentation Schema는 Domain Schema를 참조하지만 이를 변경하거나 제약을 약화할 수 없다.

별도 정의가 없으면 Runtime은 AG-04의 기본 UI를 사용한다.

```mermaid
flowchart LR
  DS["Sports Domain Schema"] --> P1["Admin Presentation"]
  DS --> P2["Player Presentation"]
  DS --> P3["Korean Presentation"]
  P1 --> G["동일한 Sports Graph"]
  P2 --> G
  P3 --> G
  AUTH["Server Authorization"] --> G
```

*그림 4. 서로 다른 Presentation은 동일한 Graph를 조회하지만 권한은 서버 정책으로 통제한다.*

### 5.2 최소 Presentation 형식

다음은 제안한 문법이다. 명시된 Attribute path는 배열로 표현한다. 예를 들어 `["name","ko"]`는 map 안의 한국어 이름을 나타내며 `["name.ko"]`라는 실제 문자열 key와 구별된다. 최초 구현은 list index 경로를 지원하지 않는다.

```json
{
  "presentationFormat": "agraph-presentation",
  "presentationFormatVersion": "1.0",
  "definition": {
    "id": "sports-ui",
    "version": "1.0.0",
    "domainSchema": {"id": "sports", "version": "1.0.0"},
    "views": [
      {
        "id": "player-list",
        "type": "Player",
        "label": {"en": "Players", "ko": "선수"},
        "columns": [
          {"attrPath": ["name", "en"], "label": "English"},
          {"attrPath": ["name", "ko"], "label": "한국어"}
        ],
        "createFields": ["name"],
        "editFields": ["name"],
        "searchFields": [["name", "en"], ["name", "ko"]],
        "relationPanels": [
          {"edgeType": "PlayedIn", "direction": "out", "label": "Matches"}
        ]
      }
    ]
  }
}
```

위 예는 names map 형식을 채택한 가상의 Player 정의이다. 실제 Domain Schema에서 Attribute 이름 및 경로가 다르면 그 정의에 맞춘다. Schema가 허용하지 않는 path/type/edgeType/direction 조합은 Manifest compiler에서 거부한다. map의 동적 언어 key는 Schema가 허용하는 경우에만 접근할 수 있다.

- label은 string 또는 language-tag 기반 map을 허용한다. 현재 locale, 기본 locale, 지정된 fallback, Type 이름 순으로 명확한 fallback을 사용한다.

- columns는 일반 Attribute의 표시 순서를 정한다. 구조적 ID와 kind는 별도의 기본 UI 요소다.

- createFields/editFields는 허용된 폼 항목의 목록이다. Schema가 요구하는 값은 사용자가 입력하거나 정식 default/action에서 공급되어야 한다. 충족할 수 없으면 create를 막는다.

- searchFields는 정의된 string 경로를 허용한다. 임의의 코드, SQL, MongoDB query, HTML을 저장해서 실행하지 않는다.

- relationPanels는 Type과 방향을 지정한다. 실제 관계 목록은 서버가 권한 및 scope에 따라 반환한다.

- Presentation에서 감춤은 UI 편의 기능이지 보안 규칙이 아니다.

**AG-05:** Presentation Schema는 선택적인 버전 정의이며 Domain Schema, Graph 데이터, 권한 정책과 독립적으로 관리한다.

<a id="ag-6"></a>
## 6. AG-06 Attribute Editor 및 타입 변환

### 6.1 기본 Editor Mapping

Schema의 논리적 데이터 타입 및 constraint에 따라 Widget을 선택한다. JS의 number 표현, Python int/float, BSON의 구체 타입 차이는 AGraph의 합의된 수치 규칙과 Interchange codec으로 처리한다.

| Schema 의미 | 기본 Editor | 주의점 |
|---|---|---|
| String | Text field | 다국어 Unicode 값 보존 |
| 정수 | Integer field | 허용 범위, 안전한 정수 검사 |
| 유한 실수 | Numeric field | NaN/Infinity 거부, 10과 10.0 동일 의미 |
| Boolean | Checkbox/Select | false는 missing이 아님 |
| Datetime | Date/time 입력 | Schema/IF에 맞는 timezone·정밀도 |
| Enum | Dropdown | 정의된 값만 |
| List | 반복 입력 | 순서 및 항목 타입 유지 |
| Map/Object | Key/value 또는 구조화된 fields | 문자열 key와 nested constraints |
| Nullable | 명시적 Set null | 미설정과 구별 |
| Optional | Set/Remove | 전체 form 초기화와 구별 |

### 6.2 값의 상태와 업데이트

필드가 없다는 것, 값이 null이라는 것, 빈 문자열/리스트라는 것, 관찰되지 않았다는 것은 다르다. Optional 값을 수정할 때에는 명시적인 set 혹은 remove를 사용한다. 관찰하지 못한 field를 자동 초기화해서는 안 된다. Server에서 정한 default의 존재 여부와 적용 시점은 Schema 규칙에 따르며, 일반 update가 default를 다시 적용하지 않는다.

최초 구현에서는 root Attribute 단위의 표현을 권장한다. nested map을 통째로 바꾸려면 완전 관찰된 기존 map과 의도적인 replacement가 필요하다. 감춰진 key가 포함되면 안전한 field-level patch를 지원할 때까지 편집을 거부하거나 별도의 권한 있는 Action을 사용한다. 변경되지 않은 필드는 mutation에 포함하지 않는다.

Type 및 Entity ID는 일반 Attribute Editor로 변경하지 않는다. Type 변경은 기존 DP-26/API Contract에 따른 명시적 ChangeType 연산에 위임한다. Entity ID는 불변이다.

```mermaid
flowchart TD
  F["User input"] --> V["Client validation<br/>사용성 향상"]
  V --> O["Explicit mutation<br/>set / remove"]
  O --> S["Server validates<br/>Schema + Authorization"]
  S --> C{"Valid candidate?"}
  C -->|Yes| W["Commit"]
  C -->|No| E["Reject entire operation"]
  W --> D["Refresh result and revision"]
```

*그림 5. Client Editor는 편의를 제공하며 Server의 검증을 대체하지 않는다.*

**AG-06:** Editor는 Schema와 IF에 따른 데이터 의미를 보존하고, partial/unknown 값을 함부로 수정하지 않으며, authoritative validation은 항상 Server에서 이루어진다.

<a id="ag-7"></a>
## 7. AG-07 관계 편집과 Atomic Workflow

### 7.1 일반 Edge Editor

Edge는 source, destination, kind/type 및 attributes를 가진 Entity이다. 관계 선택기는 Schema가 허용하는 endpoint Type의 후보만 검색하며, 기존 Graph ID 범위 및 read/write 권한을 모두 검사한다. Edge endpoint로 Edge를 선택하는 경우도 profile이 구현하여 지원한다면 같은 방식이다.

Parallel Edge는 기존 중복 정책(DP-11 등)에 따른다. 동일한 Edge 의미로 판정되는 생성은 기본 Reject이며 Merge는 명시적으로 요청한다. UI는 중복 생성을 성공으로 오인하지 않는다. 관계는 Attribute 내부의 Entity 참조로 저장하지 않는다.

### 7.2 Cardinality와 복합 생성

최소 cardinality가 1 이상이면 한 Entity만 생성하는 것으로 유효한 commit을 만들 수 없는 경우가 있다. 예로 SinglesMatch를 생성하려면 두 Player 참여 Edge가 함께 필요하다. Generator는 Schema의 incidence/cardinality로부터 필수 관계 입력 항목을 만들 수 있다. 독립된 정점과 관계를 모아서 **compound editor**에서 하나의 transaction을 요청해야 한다.

```mermaid
flowchart TD
  M["새 SinglesMatch 폼"] --> P1["Player A 선택 · scores"]
  M --> P2["Player B 선택 · scores"]
  M --> L["League 선택"]
  P1 --> T["Atomic transaction"]
  P2 --> T
  L --> T
  T --> C{"Core + Domain constraints"}
  C -->|Pass| G["Match + 관계 모두 commit"]
  C -->|Fail| N["변경 없음 · 오류 반환"]
```

*그림 6. 필요한 Vertex/Edge가 한 transaction에서 생성되어 최소 cardinality 위반을 방지한다.*

새 Entity는 transaction 내의 임시 alias로 참조할 수 있도록 Application 요청 계층에서 지원할 수 있다. 이는 영속 ID가 아니며 기존 ID Allocation Ledger를 수정하는 방식으로 취급하지 않는다. 요청을 Server가 기존 Transaction API의 합법적인 연산으로 해석하고, ID의 allocation 및 retirement는 AC-03의 규칙에 따른다.

서버는 ordered staged operation에서 structural invariant를 유지하고, 최종 candidate에 대해 schema constraint 및 authorization을 검사한 뒤 commit한다. Edge-to-Edge, 자체 참조, 순환 참조처럼 프로파일이 구현하지 않은 연산은 UI가 지원된다고 표시하지 않는다. 복잡한 cyclic creation 등의 특별한 staged API가 필요하면 기존 API Contract를 먼저 확장한 후 구현한다.

### 7.3 삭제와 cascade

Entity 삭제의 기본은 그 Entity를 source/destination으로 참조하는 Edge를 재귀적으로 삭제하는 Cascade Deletion이다. 단, Edge의 반대쪽 endpoint인 다른 Vertex까지 무조건 삭제되는 것은 아니다. 삭제 전 허용되는 범위에서 영향 preview를 제시하고, commit 시 권한과 현재 revision을 다시 확인한다.

Cascade가 결과 Domain Schema를 위반하면 전체 transaction은 실패한다. 추가 Entity를 삭제해야 해결된다면 명시적인 action으로 그 대상과 의도를 정의한다. Preview가 보여준 결과와 실제 commit 사이의 경쟁 조건은 revision 검사로 처리한다.

**AG-07:** 관계 편집 및 compound creation은 Graph transaction에 위임한다. 임의의 자동 관계 수정, 보이지 않는 복구, 도메인 규칙 위반 상태의 commit을 허용하지 않는다.

<a id="ag-8"></a>
## 8. AG-08 Query, Search 및 Partial Graph

### 8.1 기본 Query 기능

Generator는 AGraph Query/Traversal Semantics의 지원 범위에서 Type 필터, Attribute equality, 허용된 순서 비교, 명시적인 string search, 관계 Type 및 방향 필터, 제한된 depth traversal을 제공한다. arbitrary JavaScript, SQL, BSON query 또는 DB collection 이름을 Browser 요청으로 실행하지 않는다. 선택한 조회 연산과 path는 compiler와 Server에서 검사한다.

Graph ID, scope, schema reference 및 revision을 조회 응답에 포함하고, 결과의 종류를 구별한다.

- Full Graph: 권위 Graph 전체가 허용된 경우에만.

- Partial Graph: 기존 DP-30이 정의하는 closure를 만족하는 부분 Graph.

- Projected View: 일부 field 또는 관계를 표시하기 위한 조회 결과. endpoint closure 없는 projection을 유효한 Full/Partial AGraph로 위장하지 않는다.

### 8.2 검색, 정렬 및 페이지 이동

기본 값 비교는 AGraph의 의미적 동등성에 따른다. URI encoding, 문자열 대소문자 처리, Unicode normalization은 구별해야 한다. 예로 한국어 이름·영문 이름을 검색하려면 독립적으로 지정된 string path를 조회하고, accent/case-insensitive 등의 search projection은 별도 명세로 등록한다. 원본 이름의 문자열을 암묵적으로 변경하지 않는다.

Stable sort는 최종 tie-breaker로 Entity ID를 사용한다. cursor는 query, principal/authorization context, graph identity, schema version 및 snapshot revision에 결합되어야 한다. 지원되는 snapshot을 계속 읽을 수 없다면 stale cursor 오류를 반환하고 새 조회를 수행한다. 권한 정책이 바뀌었을 때 기존 cursor로 과거 권한을 재사용할 수 없다.

### 8.3 Unknown의 의미

Client 화면에서 관찰 가능한 관계 수와 전체 Graph에서 실제 존재하는 관계 수는 다를 수 있다. 예로 어떤 Player를 조회했지만 PlayedIn이 모두 로드되지 않았다면 “경기 0개”라는 단정을 하지 않는다. 허용된 완전 범위에 대한 서버 집계만 확정 숫자로 표시한다. 권한상 숨겨진 관계의 존재 여부를 드러내는 count나 constraint diagnostics도 허용하지 않는다.

```mermaid
flowchart TD
  U["Authoritative Graph"] --> Q["Authorized Query"]
  Q --> P["Partial Graph<br/>closed subset"]
  Q --> V["Projected View<br/>selected fields"]
  P --> UI["Client AGraph workspace"]
  V --> UI
  UI --> K{"Complete for question?"}
  K -->|Certified| A["Known result"]
  K -->|Not certified| B["Unknown or scoped result"]
  UI --> M["Explicit mutation request"]
  M --> U
```

*그림 7. 조회의 범위와 완전성은 Client가 전체 Graph를 알 수 없다는 점을 명시한다.*

**AG-08:** Query와 Search는 bounded, typed, authorized 연산으로 제공한다. Partial Graph와 projection은 Full Graph가 아니며, 관측되지 않은 정보를 없다고 간주하지 않는다.

<a id="ag-9"></a>
## 9. AG-09 Application API 및 동기화

### 9.1 논리적 서비스 계약

HTTP transport를 선택한다면 다음은 endpoint 구성의 한 예이다. 기존 AC/IF의 실제 method, wire envelope, validation error code는 해당 명세와 일치시킨다. 이 표가 별도의 AGraph core operation을 정의하지는 않는다.

| Application 기능 | HTTP 예시 경로 | 기존 규칙 |
|---|---|---|
| App Bootstrap | GET /app/manifest | 정확한 참조 버전 및 capability |
| Entity 목록 | GET /graphs/{graphId}/entities | Query scope 및 pagination |
| Entity 상세 | GET /graphs/{graphId}/entities/{id} | authorized projection |
| 관계 목록 | GET /graphs/{graphId}/entities/{id}/relations | 방향 및 endpoint 검사 |
| Compound mutation | POST /graphs/{graphId}/transactions | AC transaction contract |
| Domain action | POST /graphs/{graphId}/actions/{actionId} | 등록 Action, 동일 transaction semantics |
| 변경 수신 | Graph sync service | DP-36 / IF delta rules |

Mutation 요청은 graph identity, 필요한 schema/app compatibility 참조, expected revision, 그리고 ordered operation 또는 등록 Action 입력을 전달한다. 인증 주체는 서버의 session/token 검증을 통해 정해지며, body에서 임의 지정할 수 없다. 요청 본문은 IF Delta와 같은 객체가 아니다. Delta는 기존 명세에서 정의한 authoritative/replica 변환 및 동기화 의미를 유지한다.

### 9.2 변경 과정과 충돌

Client의 speculative 변화는 commit 사실이 아니다. Server가 필수 검사와 영속화를 성공한 뒤에만 확정 revision 및 결과를 돌려준다. 기존 revision에서 보내온 수정이 다른 변경과 충돌하면 서버가 정한 규칙으로 명시적으로 거부한다. Client는 refresh 후 diff를 보고 재적용할 수 있다. 자동 병합은 기존 conflict semantics에서 의미 보존을 증명할 수 있는 경우에만 제공한다.

```mermaid
sequenceDiagram
  participant C as Client AGraph
  participant A as App API
  participant G as Graph Runtime
  participant D as Storage Adapter
  C->>A: Mutation + expected revision
  A->>G: Authenticated request
  G->>G: Check revision, policy, candidate
  alt Valid candidate
    G->>D: Atomic persistence
    D-->>G: Durable commit
    G-->>A: Result + new revision
    A-->>C: Authorized result
  else Rejected
    G-->>A: Failure, no committed mutation
    A-->>C: Safe diagnostic / refresh
  end
```

*그림 8. Client가 제출한 변경은 Server의 commit 이후 확정된다.*

네트워크 장애로 응답이 끊기면 성공/실패가 불명확할 수 있다. 지원되는 request-deduplication contract가 있다면 동일 request ID로 결과 확인 또는 안전한 재전송을 할 수 있다. 아직 구현되지 않았다면 동일 작업을 무조건 다시 제출하지 않고 Server의 현재 상태를 확인한다. Client가 임의로 중복 작업을 병합하거나 새 ID로 재생성해서는 안 된다.

**AG-09:** Application API는 AGraph API Contract를 운반하고, 기존 revision, transaction, identity 및 sync semantics를 재사용한다.

<a id="ag-10"></a>
## 10. AG-10 Authorization 및 배포 보안

### 10.1 권한은 독립된 규칙

AGraph는 사람이 여러 리그 혹은 분야에 참여하는 관계를 자연스럽게 표현한다. 그렇지만 Graph 내에 연결되어 있다는 사실이 모든 연결 Entity를 볼 권한을 뜻하지 않는다. Vertex뿐 아니라 Edge 및 Edge의 Attribute에도 접근 제어가 필요하다.

Policy는 principal, action, graph, Entity Type, Attribute scope, relationship 조건 및 대상 instance/범위를 바탕으로 판정한다. 구체적인 Policy grammar는 DP-37 및 향후 별도 정책 명세에서 결정한다. 기본은 deny이며 공개 앱에서 아무 선언도 하지 않은 operation은 허용하지 않는다.

예로 League admin은 자신이 관리하는 리그의 Match를 수정 가능하지만 다른 리그 결과를 수정할 수 없고, 일반 선수는 허용된 순위 및 자신의 참여 정보를 볼 수 있다. Library에서 회원 연락처와 대여 기록은 별도의 보호 범위가 된다. 여기서 도메인 role 이름은 예일 뿐 공통 권한 모델의 고정 role이 아니다.

```mermaid
flowchart TD
  R["Authenticated principal"] --> P["Policy evaluator<br/>Graph + Type + instance + action"]
  V["Presentation<br/>button visibility"] --> UI["Browser UI"]
  P --> Q["Authorized reads / queries"]
  P --> M["Mutation authorization"]
  M --> E["Effective change set<br/>including cascade"]
  E --> C{"All required effects permitted?"}
  C -->|Yes| T["Validate and commit"]
  C -->|No| D["Reject transaction"]
  Q --> UI
```

*그림 9. 화면에서 버튼을 숨기는 것과 실제 데이터 접근을 승인하는 것은 서로 다른 책임이다.*

### 10.2 안전한 배포 기준

- 인증된 principal과 Graph scope를 Server가 결정한다. Client가 입력한 role/graph만 믿지 않는다.

- 검색 후보, counts, 변경 결과, relation panels, 오류 메시지와 동기화 event에도 동일한 read authorization을 적용한다.

- 쓰기 권한은 요청한 Entity만 아니라 effective mutation set을 검사한다. Cascade deletion에 의해 함께 삭제되는 Edge도 포함한다.

- 모든 공개 및 다수 사용자 실행에서는 안전한 transport, 인증/session 관리, request 제한, 감사 및 복구 등 운영 요건을 충족한다. Schema 개발용 화면을 기본 공개하지 않는다.

- DB 연결 credential은 Server에만 유지한다. 화면에 필요한 값만 가져오고, 사용자 입력은 코드 및 쿼리 문자열로 실행하지 않는다.

- 권한은 명시된 정책에서 가져온다. Generic CRUD API의 존재가 모든 사용자의 수정 권한을 의미하지 않는다.

**AG-10:** 공개 앱은 명시적 Authorization Policy와 지원되는 deployment/security capabilities를 요구한다. Server가 모든 효과에 대해 권한을 판정한다.

<a id="ag-11"></a>
## 11. AG-11 Business Logic 확장

### 11.1 왜 별도 계층이 필요한가?

Domain Schema의 구조와 constraint는 정적인 Graph 유효성을 설명한다. 업무 판단, 시간 흐름, 결과를 계산하는 알고리즘은 다른 종류의 정의이다.

예를 들어 GetRankPoint에서는 Match와 참가 선수의 점수를 고쳐도 랭킹 값이 어떤 공식으로 갱신되어야 하는지는 Schema로 결정되지 않는다. 도서관에서는 대여 이력이 모두 Borrowed Edge로 남더라도 한 장의 BookCopy가 동시에 두 회원에게 대여되지 않아야 한다. Cardinality를 전체 historical Borrowed에 적용하면 과거 기록까지 제약하게 되므로, 활성 대여 조건과 상태 전이를 명시해야 한다.

### 11.2 Registered Action

안전하게 등록하고 버전을 관리하는 Server-side module을 활용한다. Action은 명세화된 입력 타입을 받아 authoritative Graph를 읽고, 필요한 변경 candidate를 구성한 후 기존 Transaction API를 호출한다. 임의 코드 문자열을 Schema/Presentation JSON 안에서 실행하지 않는다.

Action registration에는 action ID/version, 입력 및 출력 계약, 필요한 정책/capability, 구현 module, 선택적 UI component reference를 둔다. 최초 구현은 Python action registry를 권장한다. JS/TS는 client facade를 생성할 수 있지만 Server의 업무 검증을 대체할 수 없다.

개념적 구현 형태(실제 AC method 이름에 맞추어 구현):

```python
def finalize_match(ctx, match_id, results, expected_revision):
    # This action is registered and authorized on the server.
    with ctx.begin_transaction(expected_revision) as tx:
        match = tx.require_entity(match_id)
        validate_match_result(tx, match, results)
        update_participation_scores(tx, match, results)
        update_match_status(tx, match, "completed")
        calculate_and_record_rankings(tx, match)
        return tx.commit()
```

위 예시는 transaction 기반 실행을 설명하는 pseudocode이다. Ranking 알고리즘 자체를 정의하거나 기존 GetRankPoint 구현과 동일하다고 주장하지 않는다. Transaction이 실패한다면 점수, 상태 및 같은 transaction에 포함된 랭킹 갱신은 commit되지 않는다.

외부 메일, 결제 또는 알림 등 Graph와 다른 시스템에 발생하는 효과는 DB transaction만으로 원자적으로 만들 수 없다. 최초 구현에서는 mutation commit 전 외부 side effect를 금지한다. 필요한 경우 별도의 durable outbox와 재시도/중복 제거 정책을 설계한다.

```mermaid
flowchart TD
  U["Finalize Match action"] --> A["Registered Python module"]
  A --> T["Transaction candidate"]
  T --> S["PlayedIn score update"]
  T --> M["Match completion"]
  T --> R["Rank calculation / history"]
  S --> V["Validate + authorize candidate"]
  M --> V
  R --> V
  V -->|Pass| C["Atomic commit"]
  V -->|Fail| F["Reject"]
  C --> O["Optional durable notification"]
```

*그림 10. 업무 동작은 여러 Graph 변경을 하나의 transaction으로 묶을 수 있다.*

### 11.3 Custom UI

Generator가 생성한 generic forms에 특수 Widget을 등록할 수 있다. 예를 들어 Tennis Scoreboard, Library circulation desk, Album track editor가 있다. Widget은 등록된 component ID/version을 사용하며 기존 API/action을 호출한다. 사용자에게 표시할 데이터와 수정 범위는 권한을 그대로 상속한다.

**AG-11:** Business Logic은 versioned, registered Server Action으로 분리한다. Custom UI 역시 등록 방식이며, 둘 다 Core validation을 우회하지 않는다.

<a id="ag-12"></a>
## 12. AG-12 Persistence 및 Storage Adapter

### 12.1 같은 앱에서 여러 물리 표현

Generator가 요구하는 것은 AGraph의 논리적인 API이지 특정 DB collection 구조가 아니다. DP-35에 합의한 Layout B와 C는 모두 가능한 adapter 표현이다. MongoDB adapter는 기존 DP에 따른 entity document 중심 layout 또는 graph 단위 embedding을 선택할 수 있으며, 앱의 Graph identity, Entity ID, edge 의미 및 transaction 결과를 바꾸지 않는다.

Layout B/C 명칭과 구체 저장 규칙은 정식 Storage Adapter 명세의 정의를 따른다. 아래 도식은 두 layout의 사용 목적을 설명하며 실제 MongoDB field 이름을 지정하지 않는다.

```mermaid
flowchart TD
  UI["동일한 Generated Application"] --> API["AGraph API"]
  API --> AD["Storage Adapter contract"]
  AD --> M["Memory adapter"]
  AD --> B["MongoDB Layout B<br/>Entity-oriented"]
  AD --> C["MongoDB Layout C<br/>Graph-oriented"]
  M --> G["동일한 논리적 Graph 의미"]
  B --> G
  C --> G
```

*그림 11. Storage Adapter가 물리 표현을 숨기므로 앱을 DB layout에 종속시키지 않는다.*

### 12.2 Index와 저장 제약

Schema 및 Presentation의 일반적인 검색/관계 패턴에서 DB index proposal을 산출할 수 있다. 예를 들어 graph identity/Entity ID lookup, Type 기반 조회, source/destination adjacency, 자주 검색하는 string path가 있다. 하지만 실제 index와 migration은 adapter의 개발/운영 도구가 계획 및 실행한다. Generator가 앱 실행 때마다 자동 DDL을 수행하거나 데이터를 이동해서는 안 된다.

DB의 physical uniqueness constraint 및 타입 표현은 validation을 보조한다. Cross-entity Cardinality, 타입 일관성, cascade, duplicate edge 의미, ID retirement ledger 등 논리 규칙 전체의 검증은 Core/Storage Contract에 따른다.

### 12.3 Backup/Recovery

읽기용 Full Graph Export만으로 동일 권위 Graph를 재구성하기에는 ledger 등 authority metadata가 부족할 수 있다. 기존 AC-14 및 Interchange Format에서 정의한 authority checkpoint를 복구의 기준으로 사용한다. Restore 이후 ID 재사용 금지, revision/history, schema reference, integrity 및 권한 설정의 복원 여부를 검증한다.

**AG-12:** App은 storage-independent이며, persistence/migration/backup은 Graph semantics를 보존하는 Adapter에 맡긴다.

<a id="ag-13"></a>
## 13. AG-13 Optional Code Generator

### 13.1 기본 생성 결과

Runtime Generator를 구현한 후, 동일 IR 기반으로 선택적인 개발 편의 코드를 제공한다. Type에 맞는 Python/JS/TypeScript facade, API client, editor descriptors, schema declarations 및 테스트 scaffold 등을 생성할 수 있다. Python/JS core 구현을 각각 생성하는 것은 최초 목표가 아니다.

예를 들어 Player의 TypeScript facade는 Player에 적용되는 Attribute 구조나 source/destination 선택 타입을 정적 검사에 활용한다. Runtime의 schema constraint 및 access control은 언제나 실행된다. Static type가 유효하다는 것은 Graph transaction이 성공한다는 뜻이 아니다.

### 13.2 Generated 코드와 수동 코드 분리

```text
sports-app/
  definitions/
    app.json
    domain-schema.json
    presentation.json
  generated/
    python/
    typescript/
    client/
    generation-manifest.json
  custom/
    python/
      rank_actions.py
    ui/
      TennisScoreboard.tsx
  tests/
    conformance/
    custom/
  deployment/
    example.config.json
```

생성된 파일은 source of truth가 아니다. 생성기의 입력은 버전이 고정된 정의, IR compiler 및 generator version/template이다. 사용자가 수동 수정한 generated 파일은 기본으로 덮어쓰지 않고 충돌을 보고한다. custom 파일은 regeneration 대상이 아니다.

동일 입력과 동일 generator version에 대해 deterministic output을 목표로 한다. 예를 들어 생성 파일 내용에 매번 달라지는 현재 시각을 넣지 않는다. Generation manifest에 입력 정의/version, compiler/generator 식별, 생성 결과의 hash를 기록한다.

### 13.3 Regeneration과 migration

Presentation 또는 코드 template이 변경되면 앱을 다시 생성할 수 있다. Graph Schema의 변경까지 발생하는 것은 아니다. Domain Schema 변경이라면 기존 DP-27의 명시적인 schema activation/migration 절차를 따른다. 새로운 Code Generator가 기존 Graph를 자동 변환하지 않는다.

**AG-13:** Code Generator는 선택적이고 결정론적으로 구성하며, Runtime API를 호출하는 facade를 생성한다. custom code 보존 및 생성 결과의 추적 가능성을 보장한다.

<a id="ag-14"></a>
## 14. AG-14 Versioning 및 구현 단계

### 14.1 Version 관계

App Manifest, Domain Schema, Presentation Schema, Policy, Action Set, Runtime/Generator는 독립 식별 및 버전을 가진다. 구체적인 compatibility 범위는 명시적으로 선언하며, 지원하지 않는 조합을 성공으로 처리하지 않는다.

| 변경 종류 | Graph revision / data 변경 | 필요한 동작 |
|---|---|---|
| UI label/column 순서 | 없음 | 새로운 Presentation/App build |
| Domain Schema version | 명시적 activation 시 변경 | migration plan·candidate 검사 |
| Server Action version | 배포 자체로 data 변경 없음 | action compatibility/test |
| Policy version | Graph 내용 자체는 변경 없음 | 권한 context 갱신·cursor 무효화 |
| Storage layout | 논리적 Graph 의미 유지 | adapter migration 및 검증 |
| Generator version | 없음 | regeneration 및 diff 검토 |

Application deployment/version을 갱신하는 일이 Entity ID를 변경하거나 Retired ID를 재사용하는 이유가 되지 않는다. Schema 편집이나 activation처럼 Graph의 권위 상태가 변하는 연산은 기존 정책을 따른다.

### 14.2 단계적 구현

기존 AGRAPH_IMPLEMENTATION_PLAN의 P1~P7과 충돌하지 않도록 Generator 구현을 진행한다. Generic UI가 아직 없는 Core functionality를 가상으로 지원하는 것처럼 보이면 안 된다.

```mermaid
flowchart TD
  P1["P1 Core / P2 Interchange"] --> P3["P3 SOCS integration"]
  P3 --> P4["P4 Schema · Transaction · Partial Query"]
  P4 --> A1["AG Stage 1<br/>Private memory CRUD prototype"]
  P4 --> P5["P5 Storage Adapter / MongoDB"]
  P5 --> A2["AG Stage 2<br/>Persistent generic app"]
  A1 --> A2
  P5 --> P6["P6 Synchronization"]
  P6 --> P7["P7 Authorization · History · Recovery"]
  A2 --> A3["AG Stage 3<br/>Presentation · custom actions · generator"]
  P7 --> A4["AG Stage 4<br/>Production readiness"]
  A3 --> A4
```

*그림 12. 기존 AGraph Core 개발과 별도로 Generator를 단계화한다.*

| Stage | 구현 내용 | 완료 조건 |
|---|---|---|
| AG-Stage 1 | schema compiler, generic list/detail/form, memory graph | typed CRUD, 중복/타입/필수값, compound transaction 검증 |
| AG-Stage 2 | Edge editor, partial query, MongoDB adapter 연동 | 저장 후 재로드·identity 및 의미 보존 |
| AG-Stage 3 | Presentation, localization, action registry, 선택적 code generation | 동일 Schema로 UI 교체, 세 도메인 시범 앱 |
| AG-Stage 4 | 인증 및 policy, revision conflict, sync, audit/recovery | 공개 운영 전 필수 보안 및 복구 적합성 통과 |

단계는 개발 순서를 나타낼 뿐 기능을 보장하는 일정이 아니다. 생성된 Web App을 먼저 신뢰된 단일 개발자 환경에서 검증할 수 있다. Public deployment는 Core와 Adapter가 마련되어 있어도 독립 보안/운영 gate를 통과해야 한다.

**AG-14:** schema activation과 앱 배포를 구별하고, Core capability의 구현 순서에 맞추어 Application Generator를 점진적으로 제공한다.

<a id="ag-15"></a>
## 15. AG-15 적용 사례

세 가지 도메인을 동일한 Generator의 acceptance example로 사용한다. 아래 정의는 설명용 Schema 모델이며, 구체적으로 정의되지 않은 Type/Attribute의 공식 이름은 향후 각 Domain Schema 문서에서 확정한다. GetRankPoint의 Singles/Doubles 구조는 이미 합의된 방향을 사용하되, 기존 SCHEMA_SPECIFICATION 파일에 반영할 개정 사항에 대해서는 별도 작업이 필요하다.

### 15.1 GetRankPoint: Tennis, Pickleball 및 확장 Sports Graph

한 명의 Player가 여러 클럽, 리그, 종목에 참가할 수 있으므로 Player를 종목 또는 League마다 중복 생성하지 않는 모델을 권장한다. 스포츠 전반의 연결이 필요한 범위에서 하나의 논리적 Sports Graph를 유지하고 명시된 Edge를 통해 참여 관계를 표현한다. 다른 독립적인 Graph는 기존 cross-graph 관계 정책을 따른다.

SinglesMatch는 두 Player의 PlayedIn Edge를 가진다. 각 Edge의 scores는 바로 그 선수의 경기 점수이며, Match에서 순위 결과를 계산하는 데 이용한다. 합의된 DoublesMatch에서는 두 팀과 팀별 PlayedIn을 이용한다.

```mermaid
flowchart LR
  A["Player A"] -->|"PlayedIn<br/>scores: 6, 4, 6"| M["SinglesMatch"]
  B["Player B"] -->|"PlayedIn<br/>scores: 3, 6, 2"| M
  M -->|"MatchIn"| L["League"]
```

*그림 13. SinglesMatch의 선수별 점수는 참여 Edge의 Attribute에 저장한다.*

```mermaid
flowchart LR
  P1["Player A"] -->|MemberOf| T1["DoublesTeam A"]
  P2["Player B"] -->|MemberOf| T1
  P3["Player C"] -->|MemberOf| T2["DoublesTeam B"]
  P4["Player D"] -->|MemberOf| T2
  T1 -->|"PlayedIn<br/>scores: 6, 6"| M["DoublesMatch"]
  T2 -->|"PlayedIn<br/>scores: 4, 3"| M
  M -->|MatchIn| L["League"]
```

*그림 14. DoublesMatch의 점수는 개인이 아니라 실제 참여자인 팀의 PlayedIn Edge에 저장한다.*

**Generic Generator가 지원할 부분:** Player/League/Match/Team List 및 Detail, Unicode 이름 및 점수 리스트, 관계 편집기, cardinality 검증, 복합 생성 transaction, Graph 탐색.

**부가 정의:** 점수판 형태의 GUI, 경기 종료 Action, 경기 규칙 검증, 순위 공식과 랭킹 History, 통계, 대진표 생성, League별 권한.

Match 구조의 주요 제약은 Singles의 참가자 2명, Doubles 참가 팀 2개, 팀당 멤버 2명 및 팀의 해당 경기 참여 1개이다. 두 팀의 멤버 4명은 서로 달라야 한다. 세트 점수 해석·일관성 및 경기 완료 조건은 명시적 domain business rules로 처리한다. score list가 Schema에 정의되어도 상대 점수와 항상 합법적인 tennis 결과를 이룬다는 보장은 없다. Match-specific 팀까지 같이 삭제할 필요가 있는 경우 팀 삭제를 compound action으로 명시한다. Cascade가 반대 endpoint Vertex를 자동 삭제한다고 해석하지 않는다.

### 15.2 Library Web Application

실제 대여 가능한 물리적 책의 한 권(BookCopy)과 제목/판본의 서지 Entity(Book)를 분리한다. Writer는 Book과 관계를 이루고 Member는 특정 BookCopy를 대여한다. Borrowed Edge의 attributes로 대여 시점, 기한, 반납 여부/시점을 관리한다.

```mermaid
flowchart LR
  W["Writer"] -->|Wrote| B["Book"]
  C1["BookCopy #1"] -->|CopyOf| B
  C2["BookCopy #2"] -->|CopyOf| B
  M["Member"] -->|"Borrowed<br/>borrowedAt · dueAt · returnedAt"| C1
  B -->|ClassifiedAs| S["Subject"]
```

*그림 15. 동일한 Book을 여러 Copy가 공유하며 대여는 특정 물리적 Copy를 대상으로 한다.*

**자동 생성:** 책/저자/분야/회원의 생성 및 검색, 보유 복본 목록, 관계 조회, 날짜 입력, Borrowed 관리, 대여 이력 탐색.

**별도 Action:** 대여 가능 여부 검사, Borrow/Return, 예약 및 연체 처리. 한 BookCopy에 대한 활성 대여가 최대 1건이어야 한다면 조건부 uniqueness/dynamic invariant를 업무 동작에서 검사한다. 전체 역사적 Borrowed 수를 1개로 제한하지 않는다. 동시 대여 시 transaction isolation/revision을 통해 경쟁을 처리한다. 회원 기록과 개인정보 접근은 Policy를 적용한다.

### 15.3 Music Catalog / 음반 DB

작곡된 음악 작품(Composition), 실제 녹음(Recording), 음반(Album)을 분리하면 동일 녹음이 여러 음반에 수록되고 동일 작품이 여러 연주로 녹음되는 관계를 표현할 수 있다. 수록 순서는 Album과 Recording을 연결하는 ContainsTrack Edge의 Attribute로 정의한다.

```mermaid
flowchart LR
  C["Composition"] -->|RealizedAs| R["Recording"]
  A["Artist"] -->|Performed| R
  L1["Album A"] -->|"ContainsTrack<br/>discNumber: 1 · trackNumber: 3"| R
  L2["Album B"] -->|"ContainsTrack<br/>discNumber: 2 · trackNumber: 1"| R
  L1 -->|"ContainsTrack<br/>discNumber: 1 · trackNumber: 4"| R2["Recording 2"]
```

*그림 16. 동일 Recording의 수록 정보는 Album마다 다른 Edge로 표현된다.*

**자동 생성:** Artist/Composition/Recording/Album 목록, 수록 관계 편집, 장르/발매연도 검색, 다국어 제목, 관계 중심 navigation.

**부가 정의:** 한 Album 내 discNumber/trackNumber 조합의 유일성, track 재배치, 다중 artist 역할, 맞춤형 앨범 화면과 통계. 동일 Recording을 다른 순서로 중복 수록하는 것은 Edge Attribute가 다르므로 기존 Parallel Edge 규칙과 함께 판단한다. 음원 자체 또는 재생 기능은 Schema만으로 생성되지 않는다. 별도의 권한 있는 media storage와 재생 정책을 설계한다.

### 15.4 비교

| 항목 | Sports | Library | Music Catalog |
|---|---|---|---|
| 주요 Vertex | Player, Match, Team | Book, BookCopy, Member | Album, Recording, Composition |
| 정보가 있는 Edge | PlayedIn | Borrowed | ContainsTrack |
| Edge Attribute | scores | dates/status | disc/track number |
| 주요 자동 constraint | 참가 cardinality | endpoint Type | endpoint Type, numeric range |
| Custom Action | FinalizeMatch, RecalculateRanking | Borrow, Return | ReorderTracks |
| Custom View | Scoreboard | Circulation desk | Album track editor |
| 보안 범위 예 | League별 관리 | 회원 데이터·대여 이력 | 편집/공개 범위 |

**AG-15:** Domain Schema만 달리하고 동일 Generic Runtime으로 세 도메인의 기본 화면을 구성하는 것을 목표로 한다. 각 도메인 고유의 의미와 업무 로직은 별도 정의해야 한다. 세 도메인의 예제가 모두 작동해야 Generator의 일반성을 평가할 수 있다.

<a id="ag-16"></a>
## 16. Conformance Test Plan

Generator의 성공은 브라우저에 화면이 보인다는 것만으로 판단하지 않는다. Python Core, JavaScript client, Interchange, Memory Adapter와 MongoDB Adapter가 동일한 논리 규칙을 보존하는지 검증한다. 아래 fixture는 구현 후 자동 검사 대상이며, 아직 실행된 테스트 결과는 아니다.

### 16.1 Definition compilation 및 UI

| Test ID | 상황 | 기대 결과 |
|---|---|---|
| AGT-01 | Domain Schema만 로드, private profile | 기본 Entity/Edge UI 생성 |
| AGT-02 | 잘못된 domainSchema reference/version | Bootstrap 실패 |
| AGT-03 | Presentation이 존재하지 않는 Attribute 경로를 지시 | Compile 거부 |
| AGT-04 | Presentation searchFields에 코드/비문자열 query 지정 | Compile 거부 |
| AGT-05 | Entity뿐 아니라 Edge에 Attribute 포함 | Edge 상세 및 편집기 제공 |
| AGT-06 | Edge-to-Edge endpoint가 지원되는 profile | 관계 선택 및 조회 가능 |
| AGT-07 | endpoint나 operation 미지원 profile | 명시적 unsupported, 기능 비활성 |
| AGT-08 | 같은 Graph로 영어/한국어 Presentation 전환 | 데이터/ID 불변 |
| AGT-09 | Presentation에서 required field 누락, default 없음 | 생성에 필요한 입력 제공 또는 create 차단 |

### 16.2 Attribute semantics 및 Graph transaction

| Test ID | 상황 | 기대 결과 |
|---|---|---|
| AGT-10 | 한글, 영어 등 원본 Unicode 문자열 저장/재로드 | 원본 의미 보존 |
| AGT-11 | 10과 10.0을 서로 다른 두 표현으로 입력 | 기존 숫자 동등성 유지 |
| AGT-12 | 안전 범위 초과 정수, NaN, Infinity 입력 | Core 규칙에 따라 거부 |
| AGT-13 | false, null, missing, empty, unknown 각각 처리 | 상태 구별, 암묵적 값 변경 없음 |
| AGT-14 | 불완전 관찰 map을 전체 교체 시도 | 안전한 patch 미지원이면 거부 |
| AGT-15 | Entity ID를 수정하거나 Retired ID로 Create | 거부 |
| AGT-16 | 일반 form으로 type 변경 | 거부; 명시적 ChangeType만 |
| AGT-17 | endpoint Type 위반 Edge 생성 | transaction 거부 |
| AGT-18 | Cross-Graph endpoint 참조 | 거부 |
| AGT-19 | 동일 semantic Edge 생성 | 기본 Reject; 명시적 Merge만 |
| AGT-20 | SinglesMatch + 정확한 2 Player 참여 동시 생성 | atomic commit |
| AGT-21 | 참가자 1명으로 SinglesMatch 생성 | 전체 rollback |
| AGT-22 | DoublesMatch 참가 팀 2개이나 Player 중복 | 등록 업무 검증에서 거부 |
| AGT-23 | Cascade 후 domain constraint 위반 | 전체 rollback |
| AGT-24 | Match 삭제 | 명시적 삭제되지 않은 다른 endpoint Vertex 생존 |

### 16.3 Query, Authorization, Synchronization

| Test ID | 상황 | 기대 결과 |
|---|---|---|
| AGT-25 | 관계 미로드 Partial View에서 count 요청 | unknown 또는 허용된 scope 결과 |
| AGT-26 | 커서의 snapshot/revision이 무효 | stale cursor 오류 |
| AGT-27 | list에서 숨겨진 Entity를 검색/집계/오류로 탐지 시도 | 비인가 정보 노출 없음 |
| AGT-28 | 앱을 public profile로 실행, Policy 누락 | 배포 또는 실행 거부 |
| AGT-29 | 숨긴 버튼 대신 직접 mutation API 호출 | Server 권한 규칙 적용 |
| AGT-30 | 미승인 Edge를 포함하는 cascade 삭제 | transaction 거부 |
| AGT-31 | 이전 revision 기반의 update | 충돌 거부/정의된 conflict 처리 |
| AGT-32 | 응답 유실 후 동일 mutation 결과를 확인 | 지원되는 dedup/reconciliation으로 처리 |
| AGT-33 | role 변경 후 이전 cursor 재사용 | 권한 context 재검사 및 거부 |
| AGT-34 | FinalizeMatch에서 랭킹 계산 실패 | score/완료 상태/랭킹 모두 미commit |

### 16.4 Persistence, Generation 및 복구

| Test ID | 상황 | 기대 결과 |
|---|---|---|
| AGT-35 | 동일 fixture를 Memory 및 Layout B adapter에서 실행 | 논리적으로 동등한 결과 |
| AGT-36 | Layout C가 지원될 때 동일 fixture 실행 | Layout B와 의미 동등 |
| AGT-37 | 동일 입력/버전으로 code 두 번 생성 | deterministic outputs |
| AGT-38 | 수동 수정 generated 파일과 custom 파일이 존재 | 충돌 보고, custom 보존 |
| AGT-39 | Presentation 변경 및 regeneration | Graph data/identity/revision 유지 |
| AGT-40 | 앱이 active schema와 다른 version 요구 | 자동 migration 없이 실행 거부 |
| AGT-41 | 권위 checkpoint로 삭제 ID가 있는 Graph 복구 | Ledger 보존 및 ID 재사용 거부 |
| AGT-42 | Library 동시 대여 2건 시도 | 한 건만 유효, 활성 대여 constraint 보존 |
| AGT-43 | Album 내 동일 disc/track 번호 두 번 지정 | 등록 업무 제약으로 거부 |
| AGT-44 | 동일 Runtime에서 Sports/Library/Music Schema 전환 | 공통 Core 변경 없이 기본 UI 작동 |

### 16.5 테스트 구현 원칙

공통 fixture는 언어 독립적인 JSON 및 해당 IF 형식으로 기록한다. 입력 Schema, 시작 Graph의 authority/replica 성격, mutation 및 principal/scope, 예상 결과 또는 기존 계약의 오류를 포함한다. 생성된 UUID 문자열이 비결정적일 수 있는 시험에서는 명시적인 assertion 또는 controlled allocator를 사용한다. 정규화된 논리 representation을 비교하되 authority 상태(특히 ledger 및 revision)를 필요한 경우 별도로 검사한다.

외부 DB 장애, stale query, authorization 변경, 부분 데이터, cascade 및 action rollback은 성공 경로만큼 중요하다. 표시 결과를 검사하는 UI 시험과 Core/Adapter의 상태를 검사하는 시험을 분리한다.

<a id="ag-17"></a>
## 17. 설계 결정 요약 및 검토 사항

| ID | 제안된 원칙 |
|---|---|
| AG-01 | Schema-only generic app, 공개 운영에는 명시적 추가 정의 |
| AG-02 | Runtime Generator 필수, Code Generator 선택 |
| AG-03 | App Manifest, Deployment 설정 및 정확한 버전 참조 분리 |
| AG-04 | Vertex/Edge를 동등한 Entity로 다루는 기본 UI |
| AG-05 | 독립적인 Presentation Schema, 권한과 분리 |
| AG-06 | Schema-aware Editor 및 unknown/missing/null 구별 |
| AG-07 | 관계 및 복합 생성/삭제를 atomic transaction으로 처리 |
| AG-08 | 제한된 typed/authorized query, Partial Graph 의미 보존 |
| AG-09 | Application API가 기존 AC/IF와 Sync semantics 재사용 |
| AG-10 | Default-deny Server authorization, 공개 배포 gate |
| AG-11 | Versioned Server Action 및 Custom Widget 확장 |
| AG-12 | Storage-independent app, B/C adapter 지원 |
| AG-13 | 결정론적 optional generation 및 custom code 보존 |
| AG-14 | 각 정의의 version 및 단계적 구현 |
| AG-15 | Sports, Library, Music 3개 도메인으로 일반성 검증 |

### 검토할 설계 선택

1. **Generator 위치:** 공통 AGraph repository 내 별도 package로 시작하고 안정화 후 독립 repository를 검토할 것을 제안한다. Core에 UI framework 의존성을 끌어들이지 않는다.

2. **Presentation Schema:** 첫 버전은 제한된 JSON 정의로 시작하고, visual designer나 임의 expression language는 나중에 검토한다.

3. **UI framework:** 언어 중립 Core contract를 먼저 완성하고 JavaScript client의 실제 요구에 맞추어 하나의 초기 framework를 선정한다. 초기 명세는 특정 framework를 강제하지 않는다.

4. **Business Logic:** Python Server-side registered action을 1차 대상으로 한다. 특수 Widget은 JS/TS로 확장할 수 있도록 등록 인터페이스를 둔다.

5. **공통 적합성 목표:** GetRankPoint의 prototype만 구현하여 Generator를 고정하지 않는다. Library와 Music 예제를 추가해 공통화 가능한 기능을 확인한다.

6. **도메인 Schema의 범위:** Schema 자체는 데이터 구조와 declarative constraint에 집중한다. 미래에 pattern constraint, 계산식, 상태 전이 DSL을 추가하려면 Core보다 높은 계층에서 정의하되 그 의미와 transaction 처리를 별도 검토한다.

### 결론

AGraph Application Generator의 가장 큰 장점은 이미 한 번 정의한 Graph 의미를 Python, JavaScript, DB 및 UI에 서로 다른 규칙으로 중복 구현하지 않아도 된다는 점이다. 개발자는 모든 도메인의 데이터 입력 및 탐색 기능을 처음부터 다시 작성하지 않고, 그 도메인에서 정말 필요한 업무 규칙과 사용자 경험에 집중할 수 있다. 이를 달성하려면 먼저 AGraph Core와 Schema validation의 신뢰성을 확보해야 한다.

<a id="ag-18"></a>
## 18. 참조 명세 및 Index

### 선행 문서

- [FORMAL_MODEL.md](https://chatgpt.com/library?file_id=libfile_636c982430b48191a2566654ef22063f&account_id=personal) — 수학적 Graph 모델, Entity/Edge, invariants.

- [DESIGN_PRINCIPLES.md](https://chatgpt.com/library?file_id=libfile_e89f885bb7808191afb7b8232750e078&account_id=personal) — DP-01~DP-38의 설계 원칙.

- [API_CONTRACT.md](https://chatgpt.com/library?file_id=libfile_e94b9bbdc7608191872872734323a8f3&account_id=personal) — API, structural profiles, ID ledger, transaction 및 checkpoint.

- [INTERCHANGE_FORMAT.md](https://chatgpt.com/library?file_id=libfile_e3af660349ec8191affea2fbb19e4f71&account_id=personal) — 논리 표현, 의미 보존 및 transfer.

- [SCHEMA_SPECIFICATION.md](https://chatgpt.com/library?file_id=libfile_719e8a1d205c8191b7bc015b9f4adf38&account_id=personal) — Domain Schema 및 validation.

- [AGRAPH_IMPLEMENTATION_PLAN_kr.md](https://chatgpt.com/library?file_id=libfile_533656266ed8819191c53ab543acd3f2&account_id=personal) — 기존 개발 단계.

<a id="ag-index"></a>
### Index

| 용어 | 장 / 관련 결정 |
|---|---|
| Action / Action Registry | 3, 11, 15 / AG-03,11,15 |
| Application Manifest | 3, 14 / AG-03,14 |
| Attribute Editor | 6 / AG-06 |
| Authorization / Policy | 8–10 / AG-08,09,10 |
| Business Logic | 1, 11, 15 / AG-01,11,15 |
| Cardinality Constraint | 7, 15 / AG-07,15 |
| Cascade Deletion | 7, 10 / AG-07,10 |
| Client AGraph | 2, 8, 9 / AG-02,08,09 |
| Code Generator | 2, 13 / AG-02,13 |
| Compound Editor | 7 / AG-07 |
| Conformance | 16 / AGT-01~44 |
| Deployment | 3, 10, 12, 14 / AG-03,10,12,14 |
| Domain Schema | 1–3, 5, 14 / AG-01,02,03,05,14 |
| Edge Editor | 4, 7 / AG-04,07 |
| Graph Identity & ID Ledger | 2, 3, 7, 12, 14 / AG-02,03,07,12,14 |
| Graph Query / Traversal | 4, 8 / AG-04,08 |
| International names / locale | 5, 6, 8 / AG-05,06,08 |
| MongoDB Layout B/C | 12 / AG-12 |
| Parallel Edge | 7, 15 / AG-07,15 |
| Partial Graph / Projection | 2, 6, 8 / AG-02,06,08 |
| Presentation Schema | 5 / AG-05 |
| Revision / Conflict | 8, 9, 14 / AG-08,09,14 |
| Runtime Generator / IR | 2, 13 / AG-02,13 |
| Schema activation | 3, 13, 14 / AG-03,13,14 |
| Sports / Library / Music | 15 / AG-15 |
| Transaction | 7, 9, 11 / AG-07,09,11 |
| Unknown / Missing / Null | 6, 8 / AG-06,08 |
| Versioning | 3, 13, 14 / AG-03,13,14 |
