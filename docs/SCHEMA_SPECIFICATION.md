# AGraph — Domain Schema Specification

**Document version:** 0.1.0-draft.2  
**Proposed schema format:** `agraph-schema / 1.0`  
**Status:** 사용자 검토용 초안. SS-01~SS-14는 권장 설계안이며 사용자 승인·구현 완료를 뜻하지 않는다. 15장은 합의된 SinglesMatch/DoublesMatch 참가·점수 모델을 반영한 개정안이다.  
**Date:** 2026-12-28  
**Design baseline:** Formal Model v1.0.1; DP-01-38; API Contract v0.1.0; Interchange Format v0.1.0-draft.1.  
**Target:** Phase 4의 Domain Schema와 Transaction (Phase 1–2 선행; P3 SOCS 통합은 독립적으로 보류 가능).

**목표.** 하나의 Domain Schema에서 Entity Type, Attribute, 관계, 제약을 선언한다. Python Server, JavaScript Client, MongoDB Persistence는 동일한 계약을 해석한다. Runtime Schema Engine을 중심으로 하고, Python Class / JavaScript·TypeScript binding / DB metadata 등은 선택적으로 생성한다. AGraph Core는 도메인과 DB에 독립적이다.

이 문서는 제안하는 최소 DSL의 정확한 문법, 검증 의미와 실행 경계를 정의한다. 실제 GetRankPoint의 운영 Schema, Ranking 알고리즘 또는 DB 배포 방법을 확정하지 않는다. 예제는 설명 및 conformance fixture용 가상 데이터다.

## 목차 (Contents)

| Section | Topic |
|---|---|
| [SS-01](#ss-1) | Hybrid Architecture |
| [SS-02](#ss-2) | Schema Document and Grammar |
| [SS-03](#ss-3) | Entity Typing and Attribute Declarations |
| [SS-04](#ss-4) | Value Constraints and Equality |
| [SS-05](#ss-5) | Defaults and Internationalization |
| [SS-06](#ss-6) | Edge Endpoint Constraints |
| [SS-07](#ss-7) | Cardinality and Pair Multiplicity |
| [SS-08](#ss-8) | Schema Engine and Atomic Validation |
| [SS-09](#ss-9) | Explicit Entity Type Change |
| [SS-10](#ss-10) | Registry, Versioning and Migration |
| [SS-11](#ss-11) | Partial Graph and Authorization |
| [SS-12](#ss-12) | Python and JavaScript Code Generation |
| [SS-13](#ss-13) | MongoDB and Storage Adapter |
| [SS-14](#ss-14) | API, Interchange and Errors |
| [15](#ss-15) | GetRankPoint: complete worked example |
| [16](#ss-16) | Conformance and implementation plan |
| [17](#ss-17) | Decision register and review checklist |
| [18](#ss-18) | References and scope |
| [Index](#ss-index) | 주제 색인 |

<a id="ss-1"></a>
## 1. SS-01 — Hybrid Architecture

### 1.1. Single Source of Truth

**권장 결정 SS-01.** Hybrid 방식의 핵심은 Code Generation을 실행의 필수 조건으로 삼지 않는 것이다. 하나의 불변 Domain Schema를 Runtime Schema Engine이 해석한다. Python Class, TypeScript declaration, Client form metadata, DB validator/index 제안은 그 계약의 파생물이다. Ranking 등 Business Logic은 Schema와 분리한다.

```mermaid
flowchart TB
    S["Domain Schema<br/>immutable contract"] --> E["Runtime Schema Engine"]
    S --> G["Optional Code Generator"]
    E --> P["Python Server<br/>authority"]
    E --> J["JavaScript Client<br/>local checks"]
    E --> A["Storage Adapter"]
    G --> T["Python / TS bindings<br/>form and index metadata"]
    style S fill:#ede9fe,stroke:#9675cc
    style E fill:#dcfce7,stroke:#65a77b
```

*그림 1. Schema 원본은 하나이다. Engine은 검증 의미를 구현하며 Generator는 개발 보조 파생물을 만든다. DB Adapter는 물리 계층이다.*

| 책임 | 담당 |
|---|---|
| Identity, Edge uniqueness, closure, Cascade | AGraph Core |
| Type, Attribute, endpoints, Cardinality | Schema + Schema Engine |
| Python/JS 개발 편의, 입력 metadata | 선택 Generator |
| Ranking, scoring, tournament scheduling | Application Business Logic |
| Atomic storage, indexes, durability | Storage Adapter |
| 인증, 권한 및 Audit | 권위 서비스 (DP-37/38) |

```mermaid
flowchart TD
    A["Application<br/>ranking and scheduling"] --> D["Domain Schema + Runtime Engine"]
    D --> C["AGraph Core<br/>identity / relations / values"]
    C --> M["Memory-only implementation"]
    C --> B["Optional Storage Adapter"]
    style D fill:#ede9fe,stroke:#9675cc
    style C fill:#dbeafe,stroke:#648dc0
```

*그림 2. 개념적인 계층. Core에 Player, Match, MongoDB나 생성된 Domain Class를 고정하지 않는다.*

같은 계약과 정보 범위의 Graph에 대한 두 conforming 구현 $i,j$에서,

$$
\operatorname{Validate}_i(G,\Sigma)
=\operatorname{Validate}_j(G,\Sigma).
$$

논리적 판정 및 정규화된 오류는 일치해야 한다. 실행 속도, 내부 객체 형식, 생성 파일의 byte equality를 요구하는 것은 아니다. DB validator가 Schema Engine을 대체한다는 뜻도 아니다.

### 1.2. Scope and non-goals

Schema는 opt-in이다. `domainSchema:null`이면 기존 Core 규칙만 적용한다. 선언된 Schema 제약은 권위 Graph에서 만족해야 하고 이해하지 못한 기능을 무시하지 않는다. 초기 DSL에 임의 실행 코드, Python/JS callback, SQL/Mongo query, regex, cross-Graph 참조, Type 상속/다중 Type, 복잡한 조건부 전역 규칙을 넣지 않는다. 실제 필요에 따라 별도 기능으로 확장한다.

<a id="ss-2"></a>
## 2. SS-02 — Schema Document and Grammar

### 2.1. Canonical document

**권장 결정 SS-02.** 교환 정의는 UTF-8 JSON이다. YAML 등은 선택적 authoring front end로 허용할 수 있지만 정확한 JSON 의미로 변환한 뒤 동일 Compiler를 통과한다. YAML의 implicit date, alias, object tag, numeric conversion을 계약 의미로 도입하지 않는다. v1에서 규범적으로 제안하는 문법은 JSON이다.

다음은 유효한 최소 document이다. `definition`은 IF-07의 `schemaDefinition`에 포함되는 완전한 계약이다.

```json
{
  "schemaFormat": "agraph-schema",
  "schemaFormatVersion": "1.0",
  "definition": {
    "id": "ExampleSchema",
    "version": "1.0",
    "valueProfile": "portable-v1",
    "typePolicy": "optional",
    "typeChanges": "allow",
    "types": {}
  }
}
```

| Field | Required / meaning |
|---|---|
| schemaFormat | yes, exact literal agraph-schema |
| schemaFormatVersion | yes, exact String 1.0 |
| definition | yes, object with following fields |
| id, version | yes, non-empty Unicode scalar Strings; exact 비교 |
| valueProfile | yes, portable-v1, Graph와 일치 |
| typePolicy | yes, optional 또는 required |
| typeChanges | yes, allow 또는 forbid |
| types | yes, Object: Type name -> TypeDecl |
| cardinality | optional, Array (default empty) |
| pairMultiplicity | optional, Array (default empty) |
| typeTransitions | optional, Array (whitelist, SS-09) |

외부 객체와 DSL 구조 object는 정의된 필드만 허용한다. Definition id/version은 Graph `domainSchema` ref와 일치한다. Schema Format Version, Domain Schema Version, Interchange Format Version 및 Graph Revision은 서로 독립적이다.

```mermaid
flowchart LR
    F["Schema format 1.0<br/>DSL syntax"] --> S["GetRankPoint demo-2<br/>domain contract"]
    S --> G["Sports Graph<br/>revision 26"]
    G --> C["Graph interchange 1.0"]
    style S fill:#ede9fe,stroke:#9675cc
```

*그림 3. DSL 문법, 도메인 계약, Graph 확정 상태, Graph 교환 문법의 식별자는 서로 다르다.*

### 2.2. Grammar and compile checks

| Nonterminal | Structure |
|---|---|
| TypeDecl | kind, attributes, additionalAttributes, optional endpoints |
| PropertyDecl | value (ValueSpec), required (Boolean), optional default (encoded Value) |
| ValueSpec | type + applicable options, optional nullable and enum |
| EndpointPair | src (Selector), dst (Selector) |
| Selector | kind, optional type |
| CardinalityRule | id, on (concrete typed Selector), edgeType, direction, min, max, optional count |
| PairRule | id, edgeType, max |
| TypeTransition | from (type name or null), to (type name) |

정확한 문법은 SS-03-09의 필드 표와 함께 적용한다. Type name 및 rule id의 초기 lexical grammar는 ASCII identifier이다: 첫 문자는 영문자 또는 underscore, 이후 영문자/숫자/underscore. 사람이 보는 이름을 제한하는 것이 아니라 안정적인 Schema symbol을 위한 제안이다. Attribute key는 IF-04의 Unicode Map key 규칙을 따르며 typed Entity에서 `type`만 특별 취급한다.

구조적 JSON의 길이/개수 등은 0 이상 safe integer의 정규 정수 token이다. Default, enum member와 numeric/DateTime bounds는 IF-04-06의 encoded logical Value 문법을 사용한다. 예를 들어 3.5는 Float64 tag이고 bare `10.0` wire token은 허용하지 않는다. DSL object와 encoded user Value Map의 문맥을 구분한다. Default Map 안의 예약 `$agraph` key는 IF-04의 Map escape를 적용한다.

Compiler는 lexical JSON, duplicate key, Unicode scalar, 지원 Format, exact grammar, symbol uniqueness, 등록된 Type 참조, Kind 일치, bounds와 default/enum의 의미, rule id의 전체 유일성, Type transition 및 endpoint pair 중복, 명시 capability를 검사한다. 일반적인 복잡 제약의 satisfiability 증명은 초기 필수 범위가 아니다. 실제 후보 Graph를 검증한다. JSON parsing만 성공했다고 컴파일, 발행 또는 활성화했다고 주장하지 않는다.

<a id="ss-3"></a>
## 3. SS-03 — Entity Typing and Attribute Declarations

### 3.1. Kind, Entity Type, Value Type

**권장 결정 SS-03.** DP-25에 따라 Domain Type은 `attrs.type`에서 읽는다. `kind`는 Vertex/Edge 구조 분류이며 바꿀 수 없다. Type을 독립적인 구조 field 또는 또 다른 Graph Entity로 변환하지 않는다.

| Policy | Missing attrs.type | Present attrs.type |
|---|---|---|
| No Schema | 일반 Attribute | 일반 Attribute; SOCS 호환 |
| optional | untyped Entity 허용 | 등록된 Type name 및 Kind 일치 |
| required | Schema violation | 등록된 Type name 및 Kind 일치 |

활성 Schema에서 `attrs.type:null`은 missing이 아니다. unknown Type, non-string, Kind mismatch를 Reject한다. optional의 untyped Entity에는 등록 Type별 Attribute Schema가 적용되지 않으나 Core 및 자신을 참조하는 Edge의 endpoint 조건은 적용된다.

```mermaid
flowchart TD
    X["Entity record"] --> K["kind: vertex / edge<br/>immutable"]
    X --> A["attrs map"]
    A --> T["type: Player / PlayedIn<br/>domain classification"]
    A --> V["name / points / dates<br/>portable values"]
    style K fill:#dbeafe,stroke:#648dc0
    style T fill:#ede9fe,stroke:#9675cc
```

*그림 4. Type은 Attribute다. Value Schema가 ID, Kind나 endpoint를 재정의하지 않는다.*

| TypeDecl field | Required / meaning |
|---|---|
| kind | yes, vertex 또는 edge |
| attributes | yes, Attribute key -> PropertyDecl; type key 금지 |
| additionalAttributes | yes, Boolean: extra general attributes 허용 여부 |
| endpoints | Edge only, optional; SS-06의 허용 pair 목록 |

Type 이름은 계약에 하나의 Kind만 대응한다. PropertyDecl의 value와 Boolean required는 필수이고 default는 선택 encoded Value이다. `attrs.type`은 TypeDecl의 이름에서 암묵적으로 정의된다. 추가 Attribute를 허용해도 Portable admission 및 DP-24 참조 금지는 적용한다.

```json
{
  "kind": "vertex",
  "attributes": {
    "names": {
      "required": true,
      "value": {
        "type": "map",
        "values": {"type": "string", "minLength": 1},
        "minEntries": 1
      }
    },
    "active": {
      "required": true,
      "value": {"type": "boolean"},
      "default": true
    }
  },
  "additionalAttributes": false
}
```

### 3.2. Attribute predicate

Type $u$의 선언 일반 key 집합을 $K_u$, 필수 key를 $R_u$, ValueSpec predicate를 $P_{u,k}$라 하자. $K(m)$은 Attribute Map $m$의 key에서 표준 type key를 제외한 집합이다.

$$
\begin{aligned}
S_u(m)\iff{}&m(\texttt{type})=u\\
&\land R_u\subseteq K(m)\\
&\land\bigwedge_{k\in K(m)\cap K_u}P_{u,k}(m(k))\\
&\land(\operatorname{additional}_u\lor K(m)\subseteq K_u).
\end{aligned}
$$

Kind 조건과 적용되는 전체 Graph 제약을 추가로 검사한다. Default는 predicate의 일부가 아니다. 기존 Record에 required key가 빠져 있으면 default 선언이 있어도 invalid이다.

<a id="ss-4"></a>
## 4. SS-04 — Value Constraints and Equality

### 4.1. Portable ValueSpec

**권장 결정 SS-04.** 모든 predicate는 Portable Profile의 허용 논리 값에 적용한다. 먼저 Decode/admit한 후 논리 Schema를 평가한다. Python class, JS typeof, BSON physical type 대신 DP-23 및 IF-05의 의미를 사용한다.

ValueSpec의 필수 field는 `type`이며 공통 option은 Boolean `nullable` (default false) 및 비어 있지 않은 encoded Value Array `enum`이다. Type별 허용 option 이외에는 Reject한다. enum은 다른 제약과 AND 관계이며 member는 나머지 predicate를 만족해야 한다. 의미상 중복된 member는 Compile에서 Reject한다. nullable=true는 null에 대해 base type/범위를 통과시키지만 enum이 있으면 null도 enum member여야 한다. nullable과 required는 독립이다.

| type | Logical predicate | Additional options |
|---|---|---|
| any | admitted Portable Value (nullable rule 적용) | 없음 |
| null | 오직 null; nullable option 금지 | 없음 |
| boolean | true 또는 false | 없음 |
| string | Unicode scalar sequence | minLength, maxLength |
| integer | 정확한 수치가 safe integer 범위의 정수 | min, max (safe integer values) |
| number | admitted finite Integer / Float64 | min, max (encoded number values) |
| datetime | Portable UTC millisecond instant | min, max (encoded datetime values) |
| list | 순서 있는 Portable List | items (required ValueSpec), minItems, maxItems |
| map | Portable Map | values 또는 properties (4.2절), minEntries, maxEntries |

`any`에서 null은 nullable=true로 명시해야 허용한다. `type:"null"`은 JSON null literal이 아니라 String "null"이다. 범위는 inclusive min/max, 생략 시 제한 없음. 문자열 길이는 Unicode scalar 수 (UTF-16 unit이나 grapheme cluster가 아님), List 길이와 Map entry 수는 실제 요소 개수다. 음수 길이, non-safe-integer, min > max는 Compile 오류다. 숫자는 epsilon 비교 없이 정확한 논리 순서를 사용하고 DateTime은 IF-06 UTC instant 순서를 사용한다. Regex, locale collation, Decimal, union, computed values 및 EntityRef는 초기 범위에 없다.

```mermaid
flowchart TD
    P["Python int / float"] --> D["Representation admission"]
    J["JavaScript Number"] --> D
    B["BSON Int / Double"] --> D
    D -->|Admitted| L["Logical number 10"]
    D -->|Lossy or unsupported| R["Reject representation"]
    L --> V["Integer predicate: valid"]
    style L fill:#dbeafe,stroke:#648dc0
    style V fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#bc7777
```

*그림 5. 같은 논리 값 10과 10.0의 판정은 일치한다. Admission 실패는 Schema 위반과 별개의 문제이다.*

$$
x\equiv_D y\implies P(x)=P(y).
$$

$M=2^{53}-1$이라 하면 Portable Integer predicate는 다음과 같다.

$$
P_{\mathrm{integer}}(v)\iff
v\in D_N\land \nu(v)\in\mathbb Z\land -M\le\nu(v)\le M.
$$

$D_N$은 허용된 Number, $\nu$는 정확한 수치 의미이다. Python Boolean은 subclass 여부와 무관하게 Number가 아니다. IF의 bit tag로 명시된 큰 Float64는 허용되더라도 safe 범위를 넘으면 Integer 제약에 실패한다.

### 4.2. Recursive maps and lists

Map은 새로운 logical type을 도입하지 않고 세 가지 방식을 제공한다.

- `values`만: 모든 present entry가 지정 ValueSpec을 만족한다.
- `properties`와 Boolean `additionalKeys`를 함께: key -> PropertyDecl 구조, required 및 additional key를 검사한다. nested PropertyDecl의 default는 초기 금지 (암묵 재귀 생성 방지).
- 위 두 mode 모두 없으면 모든 admitted Portable Map을 허용한다. `additionalKeys`를 properties 없이 사용하거나 values와 properties를 함께 쓰면 오류이다.

```json
{
  "type": "map",
  "properties": {
    "sets": {
      "required": true,
      "value": {
        "type": "list",
        "items": {"type": "integer", "min": 0}
      }
    },
    "retired": {
      "required": false,
      "value": {"type": "boolean"}
    }
  },
  "additionalKeys": false
}
```

Map 내부의 type key는 일반 key다. Structured Map extra key는 이미 admit된 Portable Value이면 된다. List/Map과 declaration은 유한한 비순환 tree다. Recursive self-reference/reusable Type ref는 v1에서 미지원이다. 구현 resource limit은 지원 범위로 문서화하고 초과 시 명시 Reject한다.

### 4.3. Boundary examples

| ValueSpec | Logical input | Result |
|---|---|---|
| integer, min 0 | 10 / 10.0 | 둘 다 valid |
| integer | explicit Float64 2^53 | invalid integer range |
| number | true | invalid |
| string, maxLength 1 | single scalar emoji | valid |
| string, maxLength 1 | e + combining acute | invalid (2 scalars) |
| string | null, nullable false | invalid |
| string, nullable true, enum ["x"] | null | invalid enum |
| list of strings | ["en", "ko"] | valid |
| map of numbers | {"en":"Moon"} | invalid |

이미 Decode/admit된 논리 값을 검사한 예이다. lexical rejection과 Schema rejection을 구별한다.

<a id="ss-5"></a>
## 5. SS-05 — Defaults and Internationalization

### 5.1. Missing, null and default

**권장 결정 SS-05.** Default는 새 typed Entity 생성 시 공통 Engine이 missing key에 한하여 materialize한다. 호출자의 present value (null 포함)를 덮어쓰지 않는다. Literal Portable Value의 독립 copy를 사용하며 현재 시각, random, ID 생성, DB 조회 등 computed defaults는 금지한다. Compiler는 default가 해당 ValueSpec에 맞는지 확인한다.

```mermaid
flowchart TD
    C["Create typed entity"] --> H{"Attribute present?"}
    H -->|Yes| V["Keep supplied value"]
    H -->|No| D{"Literal default declared?"}
    D -->|Yes| M["Materialize value copy"]
    D -->|No| K["Keep missing"]
    M --> S["Validate candidate"]
    V --> S
    K --> S
```

*그림 6. 새 Entity 생성 시에만 default를 적용한다. Missing과 명시 null은 다르다.*

| Operation | Auto-default |
|---|---|
| Create typed Entity, standalone or staged | yes, only missing keys |
| Update / RemoveAttribute | no |
| Validate / Query / Serialize / Decode / Restore | no |
| ChangeType | no; explicit patch |
| Schema Activation / Migration | no implicit defaults; explicit plan |

새 Entity 생성 입력에서 required key의 default를 생략할 수 있어도 저장된 Record의 missing은 invalid이다. Materialized attrs는 Core의 Edge duplicate equality에 참여한다. 다른 두 생성 입력이 같은 default로 동일 Edge 내용이 되면 Reject이지 Merge가 아니다. Transaction 실패 시 default 포함 candidate를 publish하지 않는다.

### 5.2. Multilingual names

하나의 Player ID에 모국어와 영어 이름을 저장한다. 다른 Entity를 만들거나 이름을 ID로 쓰지 않는다. Club, League, Book 또는 Robot label에도 같은 pattern을 적용한다.

```json
{
  "id": "P001",
  "kind": "vertex",
  "attrs": {
    "type": "Player",
    "names": {
      "ko": "김민수",
      "en": "Minsu Kim",
      "ja": "キム・ミンス"
    },
    "nativeLanguage": "ko",
    "active": true
  }
}
```

```mermaid
flowchart LR
    P["Player P001<br/>one identity"] --> N["names: Portable Map"]
    N --> K["ko: Korean name"]
    N --> E["en: Minsu Kim"]
    N --> J["ja: Katakana"]
    style P fill:#dbeafe,stroke:#648dc0
    style N fill:#dcfce7,stroke:#65a77b
```

*그림 7. 한 선수의 여러 언어 이름은 Map entry이다. 그림의 가지는 AGraph Edge가 아니다.*

Application convention으로 BCP 47 language tag (en, ko, zh-Hans, zh-Hant 등)를 권장한다. 한 언어의 별명/여러 표기가 필요하면 별도 list/map 선언으로 확장한다. v1 Map Schema는 값의 non-empty string과 최소 entry 수를 검사하지만 모든 language tag 유효성이나 nativeLanguage가 names의 key인지 여부는 검사하지 않는다. 추가 업무 규칙이며 Generator가 자동 보장하지 않는다. 표시 이름 선택은 명시 선호 언어, 언어 fallback, nativeLanguage, 정해진 available name 순서 등 앱 정책이다.

Unicode name 원문을 보존하고 ID/Attribute equality에 정규화, case folding, collation을 암묵 적용하지 않는다. 검색용 derived index/normalization은 논리 name/identity와 분리한다. MongoDB의 physical field encoding은 Adapter가 담당한다.

<a id="ss-6"></a>
## 6. SS-06 — Edge Endpoint Constraints

**권장 결정 SS-06.** Edge Type의 `endpoints`는 허용되는 Source/Destination selector pair의 OR 목록이다. 비어 있지 않은 Array이고 pair마다 정확히 src와 dst를 선언한다. Selector의 kind는 vertex 또는 edge (required), type은 선택 사항이다. type 생략은 해당 Kind 전체, null은 untyped만, String은 정확한 등록 Type을 뜻한다. required Type policy에서 null selector는 Compile Reject한다. endpoints 생략은 Core가 지원하는 모든 끝점을 허용한다. Vertex Type에는 endpoints field 금지다.

```json
{
  "kind": "edge",
  "attributes": {},
  "additionalAttributes": false,
  "endpoints": [
    {
      "src": {"kind": "vertex", "type": "Player"},
      "dst": {"kind": "vertex", "type": "Sport"}
    }
  ]
}
```

```mermaid
flowchart LR
    subgraph OK["Allowed Plays"]
        P["Player"] --> E["Plays edge"]
        E --> S["Sport"]
    end
    subgraph BAD["Not allowed Plays"]
        M["SinglesMatch"] --> X["Plays edge"]
        X --> C["Club"]
    end
    style E fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#bc7777
```

*그림 8. Kind와 Type을 검사한다. 독립적인 src/dst OR이 아니라 선언된 pair 전체를 매치한다.*

$L_u$가 Type $u$의 pair 목록 (생략 시 전체)이고 $\operatorname{match}$가 selector predicate인 경우,

$$
\Phi_{\mathrm{end},u}(e)=
\bigvee_{(p,q)\in L_u}
[\operatorname{match}(p,s(e))\land\operatorname{match}(q,t(e))].
$$

Edge도 Entity이므로 ParticipatesIn의 src selector가 `{"kind":"edge","type":"Plays"}`일 수 있다. Core Structural Profile의 제약을 완화하지 않으므로 Edge-to-Edge와 circular dependency/self-reference의 허용 여부는 구별한다. 같은 Graph의 Entity만 직접 참조 가능하다. 관계를 Attribute 안에 저장하지 않는다.

```mermaid
flowchart LR
    A["Player P001"] --- R["Plays E001"]
    R --- S["Sport S001"]
    R --> Q["ParticipatesIn E002"]
    Q --> L["League L001"]
    style R fill:#dcfce7,stroke:#65a77b
    style Q fill:#dcfce7,stroke:#65a77b
```

*그림 9. Plays는 Edge이며 ParticipatesIn의 Source이다. E001에서 Player와 Sport로 이어지는 선은 끝점 관계의 시각화이다.*

<a id="ss-7"></a>
## 7. SS-07 — Cardinality and Pair Multiplicity

### 7.1. Typed directional cardinality

**권장 결정 SS-07.** DP-28의 방향별 typed 관계 수를 검증한다. 각 rule은 AND로 결합한다. 선언하지 않은 기본 범위는 0..*이다.

| Field | Required / meaning |
|---|---|
| id | yes, unique rule symbol |
| on | yes, Selector with concrete registered type |
| edgeType | yes, registered Edge Type |
| direction | yes, incoming 또는 outgoing |
| min | yes, nonnegative safe integer |
| max | yes, nonnegative safe integer 또는 null (unbounded) |
| count | optional, edges (default) 또는 distinctEntities |

```json
{
  "id":"singlesPlayers",
  "on":{"kind":"vertex","type":"SinglesMatch"},
  "edgeType":"PlayedIn",
  "direction":"incoming",
  "min":2,
  "max":2,
  "count":"distinctEntities"
}
```

$F_G^r(x)=\{e\in E\mid s(e)=x,\tau(e)=r\}$, $B_G^r(x)=\{e\in E\mid t(e)=x,\tau(e)=r\}$라 하면,

$$
\begin{aligned}
c_{\mathrm{edge}}^+(x,r)&=|F_G^r(x)|,\\
c_{\mathrm{distinct}}^+(x,r)&=|\{t(e)\mid e\in F_G^r(x)\}|,\\
c_{\mathrm{edge}}^-(x,r)&=|B_G^r(x)|,\\
c_{\mathrm{distinct}}^-(x,r)&=|\{s(e)\mid e\in B_G^r(x)\}|.
\end{aligned}
$$

해당 on selector를 만족하는 Entity마다 count $c(x,r)$가 $l\le c(x,r)\le u$인지 검사한다. max=null은 $u=\infty$이고 min <= max여야 한다. 상대가 Edge여도 ID 집합으로 distinct count를 센다. 허용된 self-loop는 양 방향 각각 한 번 계산한다. untyped Edge는 typed rule에 포함되지 않는다.

```mermaid
flowchart LR
    P["Player A"] --> E1["PlayedIn E1<br/>role: first"]
    P --> E2["PlayedIn E2<br/>role: second"]
    E1 --> M["SinglesMatch M"]
    E2 --> M
    M --> C["Edge count: 2<br/>Distinct players: 1"]
    style C fill:#fee2e2,stroke:#bc7777
```

*그림 10. Parallel Edge 두 개의 속성이 다르더라도 상대 선수는 한 명이다. 두 명이 필요한 SinglesMatch rule은 실패한다.*

### 7.2. Pair multiplicity

선택 제약으로 특정 Edge Type의 같은 ordered endpoint pair 수의 상한을 정의한다. PairRule의 field는 정확히 id, edgeType, max이며 max는 0 이상 safe integer (null 불가). 별도 선언 없으면 Core의 exact duplicate rejection만 적용한다.

```json
{"id":"onePlayedInPerPair","edgeType":"PlayedIn","max":1}
```

$$
\forall x,y\in X:\quad
|\{e\in E\mid s(e)=x,t(e)=y,\tau(e)=r\}|\le u_r.
$$

여러 PairRule이 등록되면 모두 만족해야 한다. 서로 다른 Attribute의 같은 Type 관계를 별도로 제한할 수 있으나 다른 Type까지 중복으로 보지 않는다. DP-18/19의 같은 끝점과 같은 전체 Attribute Map Edge의 Core Reject는 독립적으로 유지한다. Merge는 명시 별도 연산이다.


<a id="ss-8"></a>
## 8. SS-08 — Schema Engine and Atomic Validation

### 8.1. Candidate validation

**권장 결정 SS-08.** Schema Engine은 compile, predicate evaluation, diagnostics, candidate validation을 담당한다. Core는 Schema 이전의 invariants를 보장한다. 단독 Mutation은 하나의 commit 단위이고 명시 Transaction은 staged Core-valid 연산들로 private candidate를 구성한다. 적용되는 Domain 제약은 최종 commit에서 모두 평가한다.

$$
\operatorname{Valid}_\Sigma(G)=
\operatorname{Valid}_{\mathrm{core}}(G)
\land\Phi_{\mathrm{attr}}\land\Phi_{\mathrm{end}}
\land\Phi_{\mathrm{card}}\land\Phi_{\mathrm{pair}}.
$$

```mermaid
flowchart TD
    G["Committed graph r"] --> T["Private transaction candidate"]
    T --> A["Create SinglesMatch"]
    A --> B["Add PlayedIn from Player A"]
    B --> C["Add PlayedIn from Player B"]
    C --> V{"Final core + schema valid?"}
    V -->|Yes| R["Atomic commit r next"]
    V -->|No| X["Reject all candidate changes"]
    style R fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#bc7777
```

*그림 11. 참가 선수가 필요한 경기의 중간 상태는 private이다. 단독 Match 생성은 실패할 수 있으나 전체 Transaction은 성공할 수 있다.*

AC-13의 fail-fast는 staged operation의 확정 Reject (예: 잘못된 endpoint, retired ID, Core duplicate)에 적용한다. 아직 충족되지 않은 최종 Domain 제약 때문에 합법적인 stage를 Reject하지 않는다. 생성 시 알려진 Type의 default materialization은 stage에서 처리한다. 당시 Type이 미등록이면 materialization할 정의가 없으며 최종 Type 검증은 commit에서 수행한다. Type이 후속 stage에서 바뀌어도 암묵 default backfill은 없다. Operation 형태와 Core/API precondition은 즉시 검사하며, required key, Type existence, endpoints/cardinality 등 Domain 규칙은 commit에서 확인한다.

Commit에서는 base Revision을 비교하고 권위 candidate의 Graph, Schema ref, allocation ledger와 Revision을 원자적으로 publish한다. No-op은 AC-06/13의 계약을 따른다. 실패한 staged 변경은 확정 ID 이력에 남기지 않는다. 성공 Transaction에서 생성 후 삭제되며 확정 할당된 ID의 retirement는 ledger에 남긴다.

### 8.2. Cascade deletion and invalid candidates

DP-22/28에 따라 삭제 Entity를 직접/간접 끝점으로 참조하는 Edge 전부의 Cascade closure를 계산한다. 삭제된 Entity에는 이후 Cardinality를 적용하지 않으나 생존 Entity의 최소 Cardinality를 위반할 수 있다.

```mermaid
flowchart LR
    A["Player A"] --> M["SinglesMatch M"]
    B["Player B"] --> M
    M --> K["Delete Player A<br/>Cascade PlayedIn"]
    K --> V{"Remaining match meets min 2?"}
    V -->|No| R["Reject deletion<br/>retain previous graph"]
    V -->|Yes| C["Commit deletion"]
    style R fill:#fee2e2,stroke:#bc7777
```

*그림 12. Cascade는 삭제 범위를 정의하지만 Schema를 무효화하지 않는다. 생존 Match의 최소 참가 조건 위반이면 전체 Reject한다.*

Application이 Match도 명시적으로 제거하거나 같은 Transaction에서 다른 선수를 연결할 수 있다. Engine은 자동 다른 Entity 생성/삭제/병합을 하지 않는다. Cascade 대상 ID retirement는 성공 commit에서만 반영한다.

GetRankPoint의 DoublesTeam은 경기 전용 Vertex이며 PlayedIn으로 정확히 하나의 DoublesMatch에 참가한다. DoublesMatch를 단독 삭제하면 PlayedIn이 cascade되지만 반대 endpoint인 두 팀 Vertex는 남아 cardinality를 위반한다. 경기 삭제 Action은 해당 Match와 두 팀을 명시적으로 같은 Transaction에서 삭제한다. MemberOf, PlayedIn, MatchIn은 Cascade 규칙에 따라 삭제되고 Player 및 League Vertex는 보존된다. 15.4절 그림 22를 참조한다.

### 8.3. Full and incremental validation

초기 Reference validator는 모든 Entity Attribute, Edge endpoints, Cardinality 및 pair rule을 검사한다. 후속 incremental 검증은 변경된 Entity의 incident Edge, 변경된 Edge의 기존/새 양 끝점, 삭제 closure와 생존 인접 Entity, Type 변경 전후 rule의 범위를 포함해야 한다. Edge도 다른 Edge의 endpoint이므로 Vertex만 추적하면 불충분하다.

$$
\operatorname{Valid}_{\mathrm{incremental}}(G',\Delta,\Sigma)
=\operatorname{Valid}_{\mathrm{full}}(G',\Sigma).
$$

기존 상태가 valid이고 영향을 빠짐없이 추적했다는 precondition 아래에서만 incremental 검증을 사용한다. Schema activation, cache contract mismatch, 영향 범위 불명 시 전체 검증으로 fallback한다. Index는 파생 자료구조로 rebuild 가능해야 한다.

<a id="ss-9"></a>
## 9. SS-09 — Explicit Entity Type Change

**권장 결정 SS-09.** DP-26의 기본은 explicit ChangeType이다. `typeChanges:forbid`이면 실제 Type 변화를 금지한다. allow이면 같은 Kind의 등록 Type으로 명시 변경할 수 있다. 선택 `typeTransitions`가 있으면 exact (from,to) whitelist도 만족해야 한다 (빈 배열은 실제 변화 모두 금지). forbid일 때 transition 목록 선언 금지. Transition은 정확히 from과 to를 가지며 from은 등록 Type 이름 또는 null (optional 정책의 untyped Entity), to는 등록 Type 이름이다. 두 등록 Type은 같은 Kind여야 한다. null로 untyping하는 연산은 v1 범위에서 제외한다. 동일 Type의 no-op은 whitelist 대상이 아니고 patch가 있으면 해당 일반 Attribute 규칙으로 검증한다.

```json
[
  {"from":"PracticeMatch","to":"RankedMatch"},
  {"from":"RankedMatch","to":"PracticeMatch"}
]
```

위 배열은 두 Type이 같은 vertex Kind로 등록되고 typeChanges=allow일 때 사용할 수 있는 whitelist 예다.

```mermaid
flowchart LR
    A["ID M001<br/>PracticeMatch"] --> T["Explicit ChangeType<br/>plus explicit patch"]
    T --> V{"Same kind, policy and schema valid?"}
    V -->|Yes| B["ID M001<br/>RankedMatch"]
    V -->|No| R["Keep previous state"]
    style B fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#bc7777
```

*그림 13. Type 변경은 동일 Entity의 분류 정정이다. ID, Kind, 모든 기존 구조적 관계를 보존한다.*

Typed Graph의 일반 UpdateAttributes, SetAttribute 및 RemoveAttribute는 type 추가/변경/제거의 통로가 아니다. 같은 type 값 전달도 명시 분류 연산과 구별하여 Reject하는 것을 권장한다. No Schema SOCS에는 일반 type Attribute 변경을 제한하지 않는다.

ChangeType은 ID/Kind, src/dst 및 ledger를 유지하고 type과 명시 일반 patch만 바꾼다. patch의 type key는 금지하고 target default를 자동 적용하지 않는다. 관련 Edge의 endpoint 제약 (Edge를 참조하는 Edge 포함), 기존/새 cardinality 및 pair rules, Core duplicate를 검증한다. Schema 위반으로 기존 관계를 자동 삭제/병합/수정하지 않는다. 명시 Tx에서는 policy와 target Type/Kind의 operation precondition을 확인하고 Domain validation은 최종 commit에서 수행한다. 독립 연산은 즉시 최종 검증한다. 동일 Entity의 정정과 다른 실세계 Entity를 대체하는 것을 혼동하지 않는다.

<a id="ss-10"></a>
## 10. SS-10 — Registry, Versioning and Migration

### 10.1. Immutable publication and resolution

**권장 결정 SS-10.** Schema lifecycle에서 Draft/Published 등록 상태와 Graph별 Active reference를 구분한다. Published definition은 id/version pair에서 불변이다. 같은 Schema를 여러 Graph에서 개별 활성화할 수 있고 Graph당 0개 또는 하나의 활성 계약을 허용한다. Draft는 자유롭게 편집할 수 있지만 authority의 validated schema ref가 아니다.

```mermaid
flowchart TD
    D["Draft S v1"] --> V["Compile and publish"]
    V --> P["Published S v1<br/>immutable"]
    P --> A["Graph A activates v1"]
    P --> B["Graph B activates v1"]
    P --> N["Draft S v2<br/>new definition"]
    N --> Q["Publish S v2"]
    Q --> M["Explicit activation or migration"]
    style P fill:#ede9fe,stroke:#9675cc
    style Q fill:#ede9fe,stroke:#9675cc
```

*그림 14. 발행과 활성화는 다른 행위다. 새 버전을 발행하더라도 기존 Graph는 자동 변경되지 않는다.*

Reference 예: `{"id":"GetRankPoint","version":"demo-2"}`. exact Unicode string 비교, version은 opaque string이다. 동일 id/version의 동일 정규화 정의 재발행은 idempotent이고 다른 정의는 Reject한다. 초기 비교는 normalized structural definition equality를 사용한다. JSON Map 순서 무시, optional syntax defaults (nullable=false 등)를 materialize, cardinality/pair rule arrays는 id 순서, endpoint pairs/transitions/enum은 집합 의미, encoded logical Values는 IF equality, 기타 List는 순서 보존. 의미적으로 다른 구문 간 논리 동치성을 증명하거나 byte-level hash를 요구하지 않는다.

Registry는 local trusted source여도 좋고 후속 서비스여도 된다. Embedded definition이 Graph ref와 일치하고 지원 DSL 및 신뢰 조건에서 immutable identity conflict가 없어야 한다. 외부 JSON의 경로나 프로그램을 실행하지 않는다. 검증 cache key에는 확인된 contract identity, format 및 value profile이 포함된다. 같은 이름/버전의 다른 정의로 cache를 대체하지 않는다.

### 10.2. Direct activation versus explicit migration

새 계약 $\Sigma_2$가 기존 데이터 $G$에서 직접 valid이면 데이터 content 변경 없이 활성 reference를 전환할 수 있다.

$$
\operatorname{Activate}(G,\Sigma_2)=
\begin{cases}
(G,\Sigma_2) & \operatorname{Valid}_{\Sigma_2}(G),\\
\mathrm{Reject} & \text{otherwise}.
\end{cases}
$$

첫 줄에서 $G$는 같은 Entity content라는 의미이다. 활성 Schema가 달라지면 metadata 및 확정 Revision은 새 상태로 변경한다. 완전히 같은 활성 ref/content의 no-op은 AC-06을 따른다. No Schema에서 typed 계약을 도입할 때도 동일하다. 최초 제안은 자동 Schema 해제 또는 다중 활성 계약을 지원하지 않는다.

Migration은 명시 plan이나 권한 있는 Application 코드가 private candidate를 수정한다.

$$
G'=M_{1\to2}(G),\qquad
\operatorname{Valid}_{\Sigma_2}(G')=\mathrm{True}.
$$

```mermaid
flowchart TD
    G["Graph r + schema v1"] --> T["Private migration candidate"]
    N["Published schema v2"] --> T
    T --> M["Explicit changes<br/>no automatic repair"]
    M --> V{"Valid target schema<br/>and base revision unchanged?"}
    V -->|Yes| C["Atomic publish<br/>Graph next r + v2"]
    V -->|No| R["Retain graph r + v1"]
    style C fill:#dcfce7,stroke:#65a77b
    style R fill:#fee2e2,stroke:#bc7777
```

*그림 15. 새 Schema 활성화와 데이터 변경을 하나의 logical commit으로 한다. 실패하면 이전 계약과 데이터가 모두 남는다.*

1. Target Schema를 compile/resolve하고 source ref 및 base Revision을 고정한다.
2. Direct activation은 data content 변경 없이 검사한다. Migration은 명시된 데이터 변화만 요청한다. DSL에 임의 실행 코드를 저장하지 않는다.
3. 중간 연산은 Core invariant를 만족하며 최종 candidate에는 target Schema를 적용한다.
4. Type 이름이 새 계약에만 존재할 수 있다. 계약 간 변경은 명시적인 old/new classification mapping 및 동일 Kind를 검사하는 migration step으로 기록한다. 이 step은 별도 migration 권한과 명시 mapping 승인으로 제한한다: 일반 ChangeType whitelist가 v1/v2 간 이름 변경을 막더라도 승인된 계약 전환 step으로 해당 Type을 변경할 수 있다. 일반 사용자 API가 policy를 우회하지 못하게 한다. 이 예외적 migration 규칙은 검토 대상이다.
5. 최종 전체 Graph, ledger, target reference, base Revision 및 권한을 확인하고 원자 publish한다. 새 할당/retirement 및 Cascade는 Core 규칙 유지. 자동 이름 변경, 삭제, default backfill, ID 발급은 없다.
6. 대량 migration의 offline staging, backup, index 준비는 Adapter/운영 후속 설계이며 최종 논리 전환의 원자성을 완화하지 않는다. 후보 검증 중 복구 불가능한 외부 부작용을 피한다.

ID 재기입은 일반 Schema Migration이 아니다. Legacy DB ID mapping, Graph fork/분할 및 독립 Graph import 계약으로 처리한다. 동일 Graph의 ID/ledger 이력은 유지한다.

### 10.3. Compatibility

| Change | Existing data |
|---|---|
| Add optional attr | missing은 허용; 기존 extra value 제약 확인 |
| Add required attr with default | 기존 missing invalid, 명시 backfill 필요 |
| Remove declaration | additionalAttributes=false이면 기존 key invalid |
| Narrow numeric bounds | 전체 검증 |
| optional -> required typing | untyped Entity의 명시 mapping 필요 |
| Tighten endpoints/cardinality | 관계 검증 및 명시 수정 |
| Rename Type | 명시 Type mapping, ID 유지 |

새 계약이 현재 데이터에서 valid하다고 구형 Client/writer와 호환되는 것은 아니다. 계약 ref와 지원 capability를 확인해야 한다. IF-10의 v1 Delta는 동일 schema ref를 요구하므로 활성 ref 변경 시 새 snapshot/checkpoint를 사용한다.

<a id="ss-11"></a>
## 11. SS-11 — Partial Graph and Authorization

### 11.1. Information-aware validation

**권장 결정 SS-11.** 권위 있는 Full Graph는 valid/invalid를 결정한다. Partial Graph는 endpoint-closed이지만 전체 관계가 완전하지 않을 수 있다. Partial View는 attrs 및 endpoint도 누락될 수 있다. 원본 Graph를 검증하는 경우 모르는 정보를 허위 absence로 해석하지 않는다.

```mermaid
flowchart TD
    G["Authoritative full graph"] --> P["Partial graph<br/>endpoint closure"]
    G --> V["Partial view<br/>projected attrs"]
    P --> C["Known local constraints"]
    V --> C
    C --> Q{"Enough evidence for this rule?"}
    Q -->|Yes| R["Valid or invalid<br/>within evidenced scope"]
    Q -->|No| U["Unknown"]
    style U fill:#fef3c7,stroke:#bc9955
```

*그림 16. Partial 정보는 Authority 전체의 validity를 보장하지 않는다. Unknown은 성공이나 실패가 아니다.*

검증 결과는 valid, invalid, unknown이다. 알려진 위반이 있으면 다른 rule이 Unknown이어도 invalid다. 규칙을 증명한 범위에서만 valid이고 전체 원본 valid는 Full coverage와 검증 근거가 필요하다. Validated target/ref, Graph ID, revision 및 scope를 결과와 함께 보존한다. Schema/Profile 미지원은 정상 Unknown이 아니라 명시 unsupported error다.

같은 원본/Revision/rule selection에 대한 실제 subset의 알려진 count를 $n_k$라 하면 $n_k\le n_{\mathrm{full}}$이다. 최대 초과를 이미 관찰하면 invalid, 최소 이상이면 min 제약은 만족할 수 있다. 최소 미달의 Reject 및 max 이하 증명은 필요한 관계가 완전하다는 근거 없이는 불가능하다. 별도 완전성 증명이 없으면 보수적으로 Unknown을 반환한다. ACL로 숨겨진 Entity의 존재나 개수는 공개하지 않는다.

| Observed Players, min=2, max=2 | Conclusion |
|---|---|
| 1 known, incomplete | unknown |
| 2 known, incomplete | min satisfied; max unknown |
| 3 known, verified distinct subset | max invalid (authorized context) |
| 2 known, complete for this rule | rule valid |

Projected attrs에서 required key 미관측도 unknown이다. 완전 Record에서 key가 빠졌으면 invalid. 확인된 present null은 실제 값이므로 nullable 제약을 검사할 수 있다. type 미관측이면 적용 Type rule 자체가 Unknown일 수 있다.

**P4-06 구현 주석:** [부분 정보 Schema 검사](P4_QUERY_IMPLEMENTATION_kr.md#sec-validation)는 관측된 최소 count 및 알려진 위반을 평가하고, scoped 전체 status는 valid를 주장하지 않는다. 초기에는 incidence completeness 증명을 지원하지 않으며 scope 열거 complete와 이를 구분한다. Partial View의 누락 attrs는 Unknown이고 관측된 값은 검증한다.

### 11.2. Server authority and UI

Client는 같은 Schema로 입력 안내 및 local preview check를 한다. Generated Client class나 Client validation 성공이 쓰기 권한을 부여하지 않는다. Server가 최신 Graph의 revision/schema ref, 권한, Core 및 Domain 제약을 최종 확인한다(DP-36/37). Derived UI label/help text/search projection은 별도 config로 두고 초기 DSL에 임의 field를 추가하지 않는다. Form metadata만으로 완성된 업무 UI가 생성된다고 가정하지 않는다.

Schema 자체가 민감한 업무 구조를 드러낼 수 있다. 제공 가능한 form metadata와 관리자용 definition을 구분하고, 권한 조회 전에 보호 상태나 상세 오류를 공개하지 않는다. 본 명세를 작성했다고 DP-37의 전체 Authorization이 구현됐다고 간주하지 않는다.

<a id="ss-12"></a>
## 12. SS-12 — Python and JavaScript Code Generation

### 12.1. Generator contract

**권장 결정 SS-12.** Runtime은 Schema를 compile하여 공통 constraint evaluator에서 해석한다. 생성된 Python Class, JS factory, TypeScript declaration, CLI/Form metadata는 선택적이다. Generator 없이도 Schema-aware 생성/수정/검증/Storage API를 실행할 수 있어야 한다.

```mermaid
flowchart TB
    S["Domain Schema JSON"] --> C["Compile to semantic IR"]
    C --> V["Runtime validator"]
    C --> G["Optional deterministic generator"]
    G --> P["Python typed facade"]
    G --> J["JS / TypeScript metadata"]
    G --> U["Form field metadata"]
    V --> T["Commit validation"]
    P --> T
    J --> T
    style C fill:#ede9fe,stroke:#9675cc
    style T fill:#dcfce7,stroke:#65a77b
```

*그림 17. Generator와 Runtime은 동일한 semantic IR에서 파생한다. 생성 코드는 Core와 Schema Engine을 우회하지 않는다.*

Manifest는 Schema id/version, schemaFormat/version, valueProfile, generator 이름/version 및 target/config를 기록한다. 동일 입력과 generator version/config에서 deterministic output을 권장한다. 생성 파일은 영문 generated/do not edit 주석과 함께 구분하고 사용자 코드는 별도 모듈에 둔다. Native identifier 매핑 시 keyword/collision을 검사한다. Attribute name은 원문을 보존하며 비영문 이름이나 dotted key를 유효 class identifier로 가정하지 않는다. 매핑 불가 시 명시 Diagnostic 또는 일반 Map interface로 fallback한다. 새 Schema로 다시 생성한 파일을 쓰더라도 기존 Graph를 자동 migrate하지 않는다.

### 12.2. Illustrative Python facade

다음은 개념 예제이다. 독립 실행 구현이 아니고 명칭/결과 wrapper는 AC 및 향후 binding 사양을 따른다. Facade는 함수/클래스 안에서 Graph 또는 Transaction API를 호출하고 실제 record의 mutable reference를 직접 expose하지 않는다.

```python
# Generated facade concept; not a stand-alone implementation.
from typing import Mapping

class PlayerFactory:
    TYPE = "Player"

    @staticmethod
    def create(graph, *, names: Mapping[str, str], **attrs):
        # The common binding checks the compiled schema reference.
        if "type" in attrs:
            raise ValueError("reserved factory argument")
        return graph.add_vertex(
            {"type": PlayerFactory.TYPE,
                   "names": dict(names), **attrs}
        )
```

Default active는 이 factory가 판단하지 않고 공통 Schema-aware create에서 materialize한다. 실제 구현의 오류는 AC carrier로 정규화한다. Python annotation만으로 runtime validation이 끝나지 않는다. Map deep copy 및 admission도 Core 계약을 따른다.

### 12.3. Illustrative JS / TypeScript facade

```typescript
// Generated facade concept; not a stand-alone validator.
export interface PlayerCreate {
  names: Record<string, string>;
  nativeLanguage?: string;
  active?: boolean;
}

export function createPlayer(graph: Graph, input: PlayerCreate) {
  // Check the actual input; TS declarations alone are insufficient.
  if (Object.hasOwn(input, "type"))
    throw new Error("reserved factory argument");
  return graph.addVertex({ ...input, type: "Player" });
}
```

TypeScript는 optional이다. JS-only module과 JSDoc/metadata도 생성할 수 있다. 실제 binding은 schema ref와 version 검사, runtime input admission, AC errors를 공통 처리해야 한다. Create input의 optional active는 default가 존재해서 생략할 수 있지만 valid committed Record에서는 required이다. Runtime types만으로 unsafe number나 DateTime을 승인하지 않는다. 생성 코드는 Graph ID, Revision, ledger 또는 authority를 새로 가지지 않는다. Graph/Tx Schema ref가 manifest와 다르면 stale 코드 호출을 명시 Reject한다.

### 12.4. 자동화 범위

| Artifact / Responsibility | Strategy |
|---|---|
| CRUD, cascade, index maintenance | 공통 Core/API |
| Runtime logical validation | Schema IR evaluator |
| Python/JS value binding | 공통 admission/codec + facade |
| TypeScript type / Python hints | 선택 generator |
| 필수 field, enum, 기본 form | schema-derived metadata |
| REST resource wrappers, common queries | 선택 generator; 앱이 정할 scope/권한 필요 |
| DB physical validator/index | adapter projection proposals |
| Ranking, tiebreak, sport eligibility | Application code |

AGraph는 선수가 경기를 이겼는지, 실제 Tennis set 점수가 유효한지, ranking point를 얼마 증가시켜야 하는지 알지 못한다. 초기 DSL이 표현하지 않는 업무 규칙은 Server Application이 명시 검증과 Mutation을 준비하고 Schema-aware Transaction으로 commit한다. 이 검증이 다른 writer에서도 필요하면 권위 쓰기 경로를 제한해야 한다. Schema validation 통과가 그 별도 업무 규칙까지 충족함을 뜻하지 않는다. 필요해진 공통 invariant는 후속 DSL/Capability로 논의한다.

<a id="ss-13"></a>
## 13. SS-13 — MongoDB and Storage Adapter

**권장 결정 SS-13.** DP-35의 Layout B (vertices + edges collections) 및 C (entities collection)를 모두 허용한다. Domain Schema는 논리 Record에 적용하며 저장 layout을 선언하지 않는다. MongoDB validator/index는 physical encoding 및 local constraints를 보조할 수 있지만 AGraph Schema 전체를 대체하지 않는다.

```mermaid
flowchart TD
    S["Domain Schema + Graph candidate"] --> V["Authority validator<br/>full graph rules"]
    V --> A["Storage Adapter<br/>atomic commit"]
    A --> B["Layout B<br/>vertices + edges"]
    A --> C["Layout C<br/>entities"]
    B --> M["Shared identity<br/>ledger + metadata"]
    C --> M
    style V fill:#dcfce7,stroke:#65a77b
```

*그림 18. 두 Layout은 같은 논리 Schema를 보존한다. Cross-collection ID, endpoint, ledger 및 Cardinality는 공통 권위 계약으로 검증한다.*

| Constraint | DB-level possibility | Authority requirement |
|---|---|---|
| Stored structure | Physical validator | Codec + Core + logical validation |
| Attribute type | Safe physical projection | Exact logical predicate |
| Graph-scoped ID | Unique key(s) | Across B collections and ledger |
| Edge uniqueness | Derived candidate index | Exact semantic equality |
| Endpoint kind/existence | Endpoint lookup index | Full candidate validation |
| Direction/count | Adjacency index | Atomic cardinality/pair validation |
| Revision/schema/ledger | Persistent metadata | Consistent committed state |

Integer predicate는 논리 10.0을 허용하지만 int-only DB validator는 적법한 double 표현을 거절할 수 있다. Projection은 해당 Adapter의 support encoding에서 valid한 Record를 잘못 거절하지 않도록 설계한다. Physical representation 검사와 논리 Schema 검사를 구분한다.

MongoDB physical recommendations (P5 입력):

- (graph ID, Entity ID) 접근 index, Layout B의 각 collection unique key만으로 cross-collection ID uniqueness를 보장할 수 없으므로 공통 authority ledger 및 원자적 확인 필요.
- Graph ID + src/dst + Edge Type 조회용 파생 index; 실제 storage field mapping에 따른 path 선정.
- Exact duplicate 판정은 hash 충돌 시에도 DP-23 의미 비교로 확인.
- 다국어 검색용 projection은 원문 이름 및 ID와 독립. User Map의 Unicode/dotted/reserved key를 안전하게 encoding.
- 여러 collection, metadata 및 ledger의 commit은 논리 원자성 보존. 필요한 DB capability를 갖추지 못하면 해당 authoritative adapter mode 미지원.
- Physical validator/index rollout이 Schema activation과 같지 않다. target physical deployment를 준비한 후 atomic logical activation하고 실패 시 이전 Graph/Schema가 사용 가능해야 한다. 대규모 데이터 운영 방식은 P5 설계에서 정의.

이 문서는 MongoDB DDL이나 특정 DB 서버/version의 기능을 테스트한 결과가 아니다. Memory Core와 공통 검증의 reference semantics를 먼저 구현하고 Adapter는 거기에 conform한다.

<a id="ss-14"></a>
## 14. SS-14 — API, Interchange and Errors

### 14.1. P4 logical API candidates

**권장 결정 SS-14.** 다음은 P4 확장 API의 의미이며 language binding 및 result carrier는 AC의 R/M/Transaction 계약에 연결한다. P1의 OP-01-18 필수 구현 범위에는 추가하지 않는다.

| Operation | Contract |
|---|---|
| compileSchema(document) | Grammar 및 의미 검증; immutable compiled IR |
| publishSchema(document) | Register immutable definition; authority |
| resolveSchema(ref) | Exact id/version resolve, no activation |
| validateGraph(snapshot, ref) | Read-only validate, bound to revision/scope/ref |
| validateCandidate(candidate, ref) | Internal authority validation; no publish |
| activateSchema(ref, expectedRevision) | Full validation, atomic activation |
| migrateSchema(ref, expectedRevision, plan) | Explicit transform; atomic activation |
| changeType(id, targetType, patch) | Explicit, preserve ID/Kind/endpoints |
| generateBindings(ref, target, options) | Optional derivation, no graph mutation |

validateGraph를 활성 ref와 다른 계약으로 실행하면 검사 target ref를 결과에 명시한다. 현재 active ref/Revision을 바꾸지 않는다. Internal candidate validation 성공을 client가 권위 승인으로 위조할 수 없어야 한다.

### 14.2. Interchange binding

IF-07의 `domainSchema`는 항상 필수이고 Schema 없으면 null이다. Embedded `schemaDefinition`은 SS-02의 완전한 SchemaDocument다. Document id/version은 Graph reference와 일치하고 valueProfile도 맞아야 한다. Strict JSON lexical validation, DSL compile, support/registry identity 검사, record decode 및 적용 Schema validation을 수행한다. IF의 record fields src/dst, attrs.type을 사용한다.

```json
{
  "domainSchema":{"id":"ExampleSchema","version":"1.0"},
  "schemaDefinition":{
    "schemaFormat":"agraph-schema",
    "schemaFormatVersion":"1.0",
    "definition":{
      "id":"ExampleSchema","version":"1.0",
      "valueProfile":"portable-v1",
      "typePolicy":"optional","typeChanges":"allow","types":{}
    }
  }
}
```

예는 완전 envelope가 아닌 fragment이다. `schemaDefinition` 생략 시 Registry로 resolve한다. 지원하지 않는 definition은 단순 metadata inspector에서 읽을 수 있지만 valid typed Graph 또는 writable authority를 주장하지 않는다. Full Graph와 authority Checkpoint의 구별, Partial/Delta scope와 base/target revision 계약은 IF-08-11, AC-14를 따른다.

### 14.3. Diagnostics and outcomes

AC의 Error Code를 유지한다. 새로운 public code를 임의 확정하지 않는다.

| Condition | Suggested AC code / outcome |
|---|---|
| Malformed local schema/operation | INVALID_ARGUMENT |
| Malformed embedded schema / ref mismatch | INVALID_PAYLOAD |
| Unsupported or unresolvable contract | UNSUPPORTED_FEATURE |
| Same published ref, different definition (local) | INVALID_ARGUMENT |
| Base revision conflict | REVISION_CONFLICT |
| Invalid value admission | INVALID_ATTRIBUTE_VALUE |
| Type / required / endpoint / value constraint | SCHEMA_VIOLATION |
| Cardinality / pair constraint | CARDINALITY_VIOLATION |
| Unauthorized request | AC / DP-37 result |
| Insufficient evidence for supported rule | validation unknown |

최소 논리 diagnostic은 category, schema ref, 허용된 Entity ID, rule id 또는 attribute path, stage이다. 예: SCHEMA_VIOLATION, P001, path ["names","ko"], rule minLength. Path는 Map key/List index component Array (delimiter join 금지). Compile diagnostics는 schema-relative path이다. 여러 위반의 순서와 message text가 동일할 필요는 없으며 tests는 code/stage/rule/path/상태 보존을 비교한다. Mutation error precedence는 AC의 단계 순서를 유지하며 동일 단계에서 Attribute/Type/endpoint failure를 cardinality보다 우선하는 것을 권장한다. 보호 정보는 authorization에 맞춰 redaction한다.



<a id="ss-15"></a>
## 15. GetRankPoint: complete worked example

### 15.1. Domain design

한 선수가 Tennis 및 Pickleball을 치고 서로 다른 클럽들의 리그에도 참여한다고 가정한다. 모든 활동이 같은 Sports Graph에 속해 Player P001의 identity는 하나이다. Sport 참여 자체를 Plays Edge, 해당 참여가 각 League에 속한다는 관계를 ParticipatesIn Edge로 모델링하면 종목별 및 리그별 관계를 확장할 수 있다. Club, League, Match도 독립 Entity다. 운동과 관계가 없는 별도 독서 Graph의 동일 인물은 자동 동일 Entity가 아니다 (DP-09/32).

```mermaid
flowchart LR
    P["Player P001"] --> T["Plays E001"]
    P --> K["Plays E002"]
    T --> S["Tennis"]
    K --> Q["Pickleball"]
    T --> R["ParticipatesIn E008"]
    K --> W["ParticipatesIn E009"]
    R --> L["League A"]
    W --> N["League B"]
    style P fill:#dbeafe,stroke:#648dc0
    style T fill:#dcfce7,stroke:#65a77b
    style K fill:#dcfce7,stroke:#65a77b
```

*그림 19. 한 선수 ID가 여러 종목의 Plays Edge를 공유한다. ParticipatesIn의 Source는 Plays Edge다. 화살표는 Edge record와 그 끝점을 설명하기 위한 도식이다.*

#### 15.1.1. 공통 Match 모델과 경기 점수

각 League에는 한 Club 및 한 Sport가 연결되며, 각 Match에는 하나의 League가 연결된다. Player는 여러 Sport/League에서 활동할 수 있다. SinglesMatch와 DoublesMatch는 서로 다른 Vertex Type이며 공통 참가 Edge Type인 PlayedIn을 이용한다. Ranking point는 예시로 nonnegative safe integer를 사용한다. 실제 rating에서 소수가 필요하면 number 제약을 선택한다.

**합의된 모델:** 점수는 Match 자체 또는 Player 자체의 일반 Attribute가 아니라 경기 참가 관계인 PlayedIn Edge의 Attribute이다. Singles에서는 Player가 참가 주체이며, Doubles에서는 경기에 참가하는 DoublesTeam이 주체이다. MemberOf는 선수와 팀의 관계를 표현하지만 점수의 소유자는 아니다. 각 DoublesTeam은 특정 경기의 참가 팀이며 다른 경기에서 재사용하지 않는다.

| Entity Type | Kind | Purpose |
|---|---|---|
| Player, Sport, Club, League | Vertex | 선수와 종목/조직 |
| SinglesMatch | Vertex | 단식 경기 |
| DoublesMatch | Vertex | 복식 경기 |
| DoublesTeam | Vertex | 복식 경기 전용 참가 팀 |
| Plays | Edge | Player -> Sport |
| Operates | Edge | Club -> League |
| LeagueSport | Edge | League -> Sport |
| ParticipatesIn | Edge | Plays (Edge) -> League |
| MemberOf | Edge | Player -> DoublesTeam |
| PlayedIn | Edge | Player -> SinglesMatch 또는 DoublesTeam -> DoublesMatch |
| MatchIn | Edge | SinglesMatch 또는 DoublesMatch -> League |

PlayedIn의 일반 Attribute `scores`는 선택적이며, 값이 존재하면 순서가 있는 비어 있지 않은 List이다. 각 요소는 대응하는 세트의 게임 점수를 표현하는 nonnegative safe integer이다. `role`은 기존의 optional String으로 유지하며 참가자를 식별하는 데 필요한 정보는 endpoint가 담당한다.

```json
{
  "scores": {
    "required": false,
    "value": {
      "type": "list",
      "items": {"type": "integer", "min": 0},
      "minItems": 1
    }
  }
}
```

점수를 아직 입력하지 않은 scheduled 경기에서는 `scores` key를 생략한다. Empty List, null, 음수, non-integer, Boolean 또는 safe integer 범위를 넘는 수는 허용하지 않는다. 6과 6.0은 논리적으로 동일한 Integer이며 IF와 SS-04의 규칙을 상속한다. 별도의 default나 두 선수/팀의 점수를 복제하여 Match에 저장하지 않는다.

#### 15.1.2. SinglesMatch

하나의 SinglesMatch에는 정확히 두 개의 서로 다른 Player가 동일한 방향의 PlayedIn을 통해 연결된다. 각 (Player, Match) pair의 PlayedIn은 최대 하나이다.

```mermaid
flowchart LR
    A["Player P001"] -->|"PlayedIn E010<br/>scores: 6, 4, 6"| M["SinglesMatch M001<br/>status: completed"]
    B["Player P002"] -->|"PlayedIn E011<br/>scores: 3, 6, 2"| M
    M -->|MatchIn E012| L["League L001"]
    style M fill:#dbeafe,stroke:#648dc0
    style L fill:#ede9fe,stroke:#9675cc
```

*그림 20. 선수별 경기 점수는 Player에서 SinglesMatch로 이어지는 각각의 PlayedIn Edge에 저장한다. Match에는 참가자별 점수를 중복 저장하지 않는다.*

예를 들어 P001의 `scores=[6,4,6]` 및 P002의 `scores=[3,6,2]`는 동일한 세트 순서에 따른 대응 점수이며 결과는 6–3, 4–6, 6–2이다. 승자·세트 결과·랭킹은 업무 알고리즘으로 산출한다.

#### 15.1.3. DoublesMatch

하나의 DoublesMatch에는 정확히 두 개의 DoublesTeam이 PlayedIn으로 연결된다. 각 팀에는 정확히 두 명의 서로 다른 Player가 MemberOf로 연결되며 해당 팀은 정확히 하나의 DoublesMatch에 참여한다. 같은 선수는 서로 다른 경기에서 다른 팀을 구성할 수 있다. 두 팀 전체가 네 명의 서로 다른 Player로 이루어지는 조건은 15.5의 domain rule로 검사한다.

```mermaid
flowchart TB
    A["Player P001"] -->|MemberOf E018| T1["DoublesTeam T001"]
    B["Player P002"] -->|MemberOf E019| T1
    C["Player P003"] -->|MemberOf E020| T2["DoublesTeam T002"]
    D["Player P004"] -->|MemberOf E021| T2
    T1 -->|"PlayedIn E022<br/>scores: 6, 6"| M["DoublesMatch M002<br/>status: completed"]
    T2 -->|"PlayedIn E023<br/>scores: 4, 3"| M
    M -->|MatchIn E024| L["League L001"]
    style T1 fill:#dcfce7,stroke:#65a77b
    style T2 fill:#dcfce7,stroke:#65a77b
    style M fill:#dbeafe,stroke:#648dc0
    style L fill:#ede9fe,stroke:#9675cc
```

*그림 21. DoublesMatch에서 점수는 DoublesTeam의 PlayedIn Edge에 한 번만 저장한다. Player는 MemberOf를 통해 참가 팀과 연결되며 팀의 점수를 개인별로 복제하지 않는다.*

#### 15.1.4. Declarative constraints

| on Type | Edge Type 및 방향 | count | min..max |
|---|---|---|---|
| SinglesMatch | PlayedIn / incoming | distinctEntities | 2..2 |
| DoublesMatch | PlayedIn / incoming | distinctEntities | 2..2 |
| DoublesTeam | MemberOf / incoming | distinctEntities | 2..2 |
| DoublesTeam | PlayedIn / outgoing | edges | 1..1 |
| SinglesMatch | MatchIn / outgoing | edges | 1..1 |
| DoublesMatch | MatchIn / outgoing | edges | 1..1 |
| League | Operates / incoming | edges | 1..1 |
| League | LeagueSport / outgoing | edges | 1..1 |

MemberOf와 PlayedIn에는 각각 pairMultiplicity max=1을 적용한다. 따라서 같은 Player–Team 또는 Player/Team–Match에 scores, role 등 속성이 서로 다른 여러 Edge가 생기는 것을 방지한다. 기존 Core exact duplicate reject와 별도인 명시적인 domain 제약이다. Player에 대한 전체 MemberOf/PlayedIn의 max는 설정하지 않으므로 한 선수의 여러 경기 참여가 허용된다.

PlayedIn의 allowed endpoint pairs는 (Player, SinglesMatch)와 (DoublesTeam, DoublesMatch) 두 개이다. 독립적인 source 및 destination 집합의 곱으로 해석하지 않는다. Player -> DoublesMatch, DoublesTeam -> SinglesMatch, Player -> DoublesTeam의 PlayedIn은 모두 Reject한다. MemberOf는 (Player, DoublesTeam) 한 pair만 허용한다.

### 15.2. Complete Schema Document (demo-2)

아래는 SS-02의 완전한 AGraph DSL JSON 원본이다. Required Type policy 및 추가 Attribute 금지 정책은 기존 예제대로 유지한다. 이미 정의된 GetRankPoint/demo-1과 다른 정의이므로 새 버전 demo-2를 부여한다. Schema format 자체는 1.0으로 유지하며 새 DSL feature를 추가하지 않는다.

```json
{
  "schemaFormat": "agraph-schema",
  "schemaFormatVersion": "1.0",
  "definition": {
    "id": "GetRankPoint",
    "version": "demo-2",
    "valueProfile": "portable-v1",
    "typePolicy": "required",
    "typeChanges": "allow",
    "types": {
      "Player": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {
          "names": {
            "required": true,
            "value": {"type":"map","values":{"type":"string","minLength":1},"minEntries":1}
          },
          "nativeLanguage": {"required":false,"value":{"type":"string","minLength":1}},
          "active": {"required":true,"value":{"type":"boolean"},"default":true}
        }
      },
      "Sport": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {"name":{"required":true,"value":{"type":"string","minLength":1}}}
      },
      "Club": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {"name":{"required":true,"value":{"type":"string","minLength":1}}}
      },
      "League": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {"name":{"required":true,"value":{"type":"string","minLength":1}}}
      },
      "SinglesMatch": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {
          "status": {
            "required": true,
            "value": {"type":"string","enum":["scheduled","completed"]},
            "default": "scheduled"
          }
        }
      },
      "DoublesMatch": {
        "kind": "vertex",
        "additionalAttributes": false,
        "attributes": {
          "status": {
            "required": true,
            "value": {"type":"string","enum":["scheduled","completed"]},
            "default": "scheduled"
          }
        }
      },
      "DoublesTeam": {"kind":"vertex","additionalAttributes":false,"attributes":{}},
      "Plays": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {},
        "endpoints": [{"src":{"kind":"vertex","type":"Player"},"dst":{"kind":"vertex","type":"Sport"}}]
      },
      "Operates": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {},
        "endpoints": [{"src":{"kind":"vertex","type":"Club"},"dst":{"kind":"vertex","type":"League"}}]
      },
      "LeagueSport": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {},
        "endpoints": [{"src":{"kind":"vertex","type":"League"},"dst":{"kind":"vertex","type":"Sport"}}]
      },
      "ParticipatesIn": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {"rankingPoint":{"required":true,"value":{"type":"integer","min":0},"default":0}},
        "endpoints": [{"src":{"kind":"edge","type":"Plays"},"dst":{"kind":"vertex","type":"League"}}]
      },
      "MemberOf": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {},
        "endpoints": [{"src":{"kind":"vertex","type":"Player"},"dst":{"kind":"vertex","type":"DoublesTeam"}}]
      },
      "PlayedIn": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {
          "role": {"required":false,"value":{"type":"string"}},
          "scores": {"required":false,"value":{"type":"list","items":{"type":"integer","min":0},"minItems":1}}
        },
        "endpoints": [
          {"src":{"kind":"vertex","type":"Player"},"dst":{"kind":"vertex","type":"SinglesMatch"}},
          {
            "src": {"kind":"vertex","type":"DoublesTeam"},
            "dst": {"kind":"vertex","type":"DoublesMatch"}
          }
        ]
      },
      "MatchIn": {
        "kind": "edge",
        "additionalAttributes": false,
        "attributes": {},
        "endpoints": [
          {"src":{"kind":"vertex","type":"SinglesMatch"},"dst":{"kind":"vertex","type":"League"}},
          {"src":{"kind":"vertex","type":"DoublesMatch"},"dst":{"kind":"vertex","type":"League"}}
        ]
      }
    },
    "cardinality": [
      {
        "id": "singlesPlayers",
        "on": {"kind":"vertex","type":"SinglesMatch"},
        "edgeType": "PlayedIn",
        "direction": "incoming",
        "min": 2,
        "max": 2,
        "count": "distinctEntities"
      },
      {
        "id": "doublesTeams",
        "on": {"kind":"vertex","type":"DoublesMatch"},
        "edgeType": "PlayedIn",
        "direction": "incoming",
        "min": 2,
        "max": 2,
        "count": "distinctEntities"
      },
      {
        "id": "doublesTeamMembers",
        "on": {"kind":"vertex","type":"DoublesTeam"},
        "edgeType": "MemberOf",
        "direction": "incoming",
        "min": 2,
        "max": 2,
        "count": "distinctEntities"
      },
      {
        "id": "teamMatch",
        "on": {"kind":"vertex","type":"DoublesTeam"},
        "edgeType": "PlayedIn",
        "direction": "outgoing",
        "min": 1,
        "max": 1,
        "count": "edges"
      },
      {
        "id": "matchLeague",
        "on": {"kind":"vertex","type":"SinglesMatch"},
        "edgeType": "MatchIn",
        "direction": "outgoing",
        "min": 1,
        "max": 1,
        "count": "edges"
      },
      {
        "id": "doublesMatchLeague",
        "on": {"kind":"vertex","type":"DoublesMatch"},
        "edgeType": "MatchIn",
        "direction": "outgoing",
        "min": 1,
        "max": 1,
        "count": "edges"
      },
      {
        "id": "leagueClub",
        "on": {"kind":"vertex","type":"League"},
        "edgeType": "Operates",
        "direction": "incoming",
        "min": 1,
        "max": 1,
        "count": "edges"
      },
      {
        "id": "leagueSport",
        "on": {"kind":"vertex","type":"League"},
        "edgeType": "LeagueSport",
        "direction": "outgoing",
        "min": 1,
        "max": 1,
        "count": "edges"
      }
    ],
    "pairMultiplicity": [
      {"id":"onePlaysPerSport","edgeType":"Plays","max":1},
      {"id":"onePlayedInPerPair","edgeType":"PlayedIn","max":1},
      {"id":"oneMemberOfPerPair","edgeType":"MemberOf","max":1},
      {"id":"oneParticipationPerPair","edgeType":"ParticipatesIn","max":1}
    ]
  }
}
```

### 15.3. Complete canonical Full Graph

다음 예제의 Graph는 GetRankPoint/demo-2 계약을 Registry에서 resolve한다고 가정한다. 두 경기의 모델을 하나의 Sports Graph에 포함하는 설명용 독립 fixture이다. Revision은 예제 값이며 기존 운영 Graph에 실제로 migration을 수행했다는 뜻이 아니다. 초기 Full Graph wire에는 authority ID ledger가 없으므로 writable authority 복원 파일이 아니다. Required default는 이미 materialize되어 있다. 초기 general Profile에서 허용되는 비순환 Edge-to-Edge 구조다.

```json
{
  "format": "agraph-json",
  "formatVersion": "1.0",
  "valueProfile": "portable-v1",
  "structuralProfile": "initial-general",
  "graphId": "SPORTS-001",
  "revision": "26",
  "payloadKind": "fullGraph",
  "domainSchema": {"id":"GetRankPoint","version":"demo-2"},
  "scope": {"kind":"full"},
  "entities": [
    {"id": "P001", "kind": "vertex",
     "attrs": {"type":"Player","names":{"ko":"김민수","en":"Minsu Kim"},"nativeLanguage":"ko","active":true}},
    {"id": "P002", "kind": "vertex",
     "attrs": {"type":"Player","names":{"en":"Alex Lee"},"active":true}},
    {"id": "P003", "kind": "vertex",
     "attrs": {"type":"Player","names":{"en":"Jordan Park"},"active":true}},
    {"id": "P004", "kind": "vertex",
     "attrs": {"type":"Player","names":{"en":"Casey Choi"},"active":true}},
    {"id": "S001", "kind": "vertex",
     "attrs": {"type":"Sport","name":"Tennis"}},
    {"id": "S002", "kind": "vertex",
     "attrs": {"type":"Sport","name":"Pickleball"}},
    {"id": "C001", "kind": "vertex",
     "attrs": {"type":"Club","name":"Club A"}},
    {"id": "C002", "kind": "vertex",
     "attrs": {"type":"Club","name":"Club B"}},
    {"id": "L001", "kind": "vertex",
     "attrs": {"type":"League","name":"Tennis League A"}},
    {"id": "L002", "kind": "vertex",
     "attrs": {"type":"League","name":"Pickleball League B"}},
    {"id": "M001", "kind": "vertex",
     "attrs": {"type":"SinglesMatch","status":"completed"}},
    {"id": "M002", "kind": "vertex",
     "attrs": {"type":"DoublesMatch","status":"completed"}},
    {"id": "T001", "kind": "vertex",
     "attrs": {"type":"DoublesTeam"}},
    {"id": "T002", "kind": "vertex",
     "attrs": {"type":"DoublesTeam"}},
    {"id": "E001", "kind": "edge", "src": "P001", "dst": "S001",
     "attrs": {"type":"Plays"}},
    {"id": "E002", "kind": "edge", "src": "P001", "dst": "S002",
     "attrs": {"type":"Plays"}},
    {"id": "E003", "kind": "edge", "src": "P002", "dst": "S001",
     "attrs": {"type":"Plays"}},
    {"id": "E004", "kind": "edge", "src": "C001", "dst": "L001",
     "attrs": {"type":"Operates"}},
    {"id": "E005", "kind": "edge", "src": "C002", "dst": "L002",
     "attrs": {"type":"Operates"}},
    {"id": "E006", "kind": "edge", "src": "L001", "dst": "S001",
     "attrs": {"type":"LeagueSport"}},
    {"id": "E007", "kind": "edge", "src": "L002", "dst": "S002",
     "attrs": {"type":"LeagueSport"}},
    {"id": "E008", "kind": "edge", "src": "E001", "dst": "L001",
     "attrs": {"type":"ParticipatesIn","rankingPoint":1200}},
    {"id": "E009", "kind": "edge", "src": "E002", "dst": "L002",
     "attrs": {"type":"ParticipatesIn","rankingPoint":800}},
    {"id": "E010", "kind": "edge", "src": "P001", "dst": "M001",
     "attrs": {"type":"PlayedIn","scores":[6,4,6]}},
    {"id": "E011", "kind": "edge", "src": "P002", "dst": "M001",
     "attrs": {"type":"PlayedIn","scores":[3,6,2]}},
    {"id": "E012", "kind": "edge", "src": "M001", "dst": "L001",
     "attrs": {"type":"MatchIn"}},
    {"id": "E013", "kind": "edge", "src": "P003", "dst": "S001",
     "attrs": {"type":"Plays"}},
    {"id": "E014", "kind": "edge", "src": "P004", "dst": "S001",
     "attrs": {"type":"Plays"}},
    {"id": "E015", "kind": "edge", "src": "E003", "dst": "L001",
     "attrs": {"type":"ParticipatesIn","rankingPoint":0}},
    {"id": "E016", "kind": "edge", "src": "E013", "dst": "L001",
     "attrs": {"type":"ParticipatesIn","rankingPoint":0}},
    {"id": "E017", "kind": "edge", "src": "E014", "dst": "L001",
     "attrs": {"type":"ParticipatesIn","rankingPoint":0}},
    {"id": "E018", "kind": "edge", "src": "P001", "dst": "T001",
     "attrs": {"type":"MemberOf"}},
    {"id": "E019", "kind": "edge", "src": "P002", "dst": "T001",
     "attrs": {"type":"MemberOf"}},
    {"id": "E020", "kind": "edge", "src": "P003", "dst": "T002",
     "attrs": {"type":"MemberOf"}},
    {"id": "E021", "kind": "edge", "src": "P004", "dst": "T002",
     "attrs": {"type":"MemberOf"}},
    {"id": "E022", "kind": "edge", "src": "T001", "dst": "M002",
     "attrs": {"type":"PlayedIn","scores":[6,6]}},
    {"id": "E023", "kind": "edge", "src": "T002", "dst": "M002",
     "attrs": {"type":"PlayedIn","scores":[4,3]}},
    {"id": "E024", "kind": "edge", "src": "M002", "dst": "L001",
     "attrs": {"type":"MatchIn"}}
  ]
}
```

### 15.4. Validation effects

| Requested change | Expected final outcome |
|---|---|
| Add English spelling in P001 names | valid, same ID |
| Add P001 third league activity | valid if endpoint/type and other rules satisfied |
| Add another Plays from P001 to S001 with same attrs | Core duplicate Reject |
| Add PlayedIn for same participant and match, different scores | pair rule Reject |
| Create standalone SinglesMatch or DoublesMatch | Cardinality violation |
| Stage SinglesMatch + two distinct Player participation edges + League | valid candidate if all rules satisfied |
| Stage DoublesMatch + two match-specific teams + four distinct Players + member/participation/League edges | valid candidate if all rules satisfied |
| Add Player -> DoublesMatch or DoublesTeam -> SinglesMatch via PlayedIn | Endpoint pair violation |
| Scheduled match without scores | allowed |
| scores is null, empty, negative, fractional, Boolean or out of safe integer range | attribute constraint violation |
| Each team individually has two players, but same Player appears on both teams | Schema may pass; registered domain validation Reject |
| Completed match with absent scores or unequal score list lengths | Schema may pass; registered domain validation Reject |
| Delete P001 alone | Cascade violates surviving M001 / T001 min; whole Reject |
| Delete DoublesMatch M002 alone | T001/T002 survive with no PlayedIn; teamMatch minimum fails |
| Delete M002 + T001 + T002 in one transaction | Cascade removes their MatchIn, PlayedIn and MemberOf; validate final candidate |
| Delete SinglesMatch M001 | Cascade PlayedIn and MatchIn; Players and League remain |
| Change League to Sport with old incident edges | Schema violation |
| Change name by writing unrelated Entity ID in attrs | no automatic Entity reference; DP-24 applies |
| Omit active in imported Player record | Schema violation (default not applied) |

```mermaid
flowchart TD
    G["DoublesMatch M002<br/>Teams T001 / T002"] --> D["Delete M002 alone"]
    D --> C["Cascade MatchIn + PlayedIn"]
    C --> T["Teams survive<br/>teamMatch count = 0"]
    T --> R["Reject entire transaction"]
    G --> A["Explicit delete M002 + T001 + T002"]
    A --> B["Cascade MatchIn + PlayedIn + MemberOf"]
    B --> V{"Final candidate<br/>valid + authorized?"}
    V -->|Yes| K["Atomic commit<br/>Players and League remain"]
    V -->|No| R
    style R fill:#fee2e2,stroke:#bc7777
    style K fill:#dcfce7,stroke:#65a77b
```

*그림 22. 경기만 삭제하는 Cascade는 다른 endpoint인 팀 Vertex까지 삭제하지 않는다. 경기와 경기 전용 팀 두 개를 명시적인 동일 Transaction에서 삭제하면 Player 및 League는 유지된다. 생성/삭제는 모두 최종 candidate에 대한 검증과 권한 판정을 따른다.*

### 15.5. Business Logic, transaction and migration

초기 Schema DSL이 표현하는 조건과 Domain Business Logic이 보장해야 하는 조건을 구별한다. Graph의 구조적·선언적 유효성만 확보했다고 해서 경기 결과가 유효한 것은 아니다.

- DoublesMatch의 두 팀 T1, T2의 각각의 멤버 집합을 M(T1), M(T2)라 하면, Schema는 각 집합 크기가 2임을 보장한다. 별도 domain validation은 두 집합의 교집합이 공집합임을 확인하여 총 4명의 독립 Player를 보장한다. 전역 Player별 MemberOf 최대 개수를 1로 제한하는 방식은 다른 경기 참여를 막으므로 사용하지 않는다.

- 경기 완료 Action은 양쪽 PlayedIn에 scores가 존재하는지, 같은 세트 순서와 동일 List 길이를 사용하는지, 종목 및 경기 형식의 점수 규칙을 만족하는지 확인한다. 경기 점수 합법성, 승자 및 tie-break/retirement 등의 세부 규칙과 Ranking 공식은 이 DSL에서 임의로 정의하지 않는다.

- 양쪽 점수 입력, 완료 상태 갱신 및 기존 서비스의 필요한 ranking 갱신을 하나의 Schema-aware Transaction candidate에 준비하고, domain validation과 authority/authorization을 적용한 후 commit한다. Completed 상태로의 일반 변경 경로가 업무 검증을 우회하지 않도록 제한한다.

- DoublesMatch 생성은 Match, 두 DoublesTeam, MemberOf 네 개, PlayedIn 두 개, MatchIn 하나를 하나의 Transaction으로 구축한다. Core structural stage 규칙을 유지하되 최종 cardinality를 commit에서 검사한다. 경기 삭제는 그림 22와 같이 explicit action으로 구성한다.

- Partial Graph에서는 전체 네 명의 중복 여부 및 상대 팀의 score를 관찰하지 못하면 Unknown으로 표시하고, 최종 판정은 Server가 한다. 권한 없는 Entity 정보를 통해 존재를 노출하지 않는다.

- demo-1 계약은 불변 상태로 유지한다. demo-2는 새 Type·endpoint pair 및 optional scores를 추가하지만 활성화는 SS-10에 따른 명시적 publish/activate이고 기존 Graph의 형식/자료 변경은 필요하면 동일 atomic migration으로 처리한다. 기존 SinglesMatch의 점수 없는 PlayedIn은 구조적 Schema상 그대로 허용한다. 이미 completed인 옛 경기의 누락된 점수는 실제 원본 경기 기록으로만 보완하며, 가짜 점수를 생성하거나 무조건 default로 복구하지 않는다. 새 업무 규칙을 활성화하기 전에 기존 completed 기록을 검토하고 필요한 migration을 계획한다.

본 예제의 데이터와 이름은 가상 데이터다. 실제 GetRankPoint의 league eligibility, tennis scoring와 ranking history 정책은 별도 도메인 구현에서 정의한다.

<a id="ss-16"></a>
## 16. Conformance and implementation plan

> **P4-01~03 구현 주석 · 2026-12-29.** P2 기반 별도 phase-4 브랜치에서 [Python/JS reference compiler 및 validator](../tests/schema/README.md)를 구현했다. 이는 SS-02~07 및 SS-10의 local publication 부분의 실제 검증이며, Graph 활성 Schema, 권위 mutation/transaction, ChangeType, migration, partial 및 typed interchange는 아직 지원하지 않는다. SS-05의 생성용 default materialization은 현재 명시적인 준비 helper; 기존 Core AddVertex/AddEdge가 자동 호출하지 않는다. Default 포함 후보는 Core의 기존 의미 중복 검사를 받는다. 해당 결정은 P4-04에서 통합할 때 유지한다.

> **P4-04 구현 주석 · 2026-12-29.** [TransactionalGraph](P4_TRANSACTION_IMPLEMENTATION_kr.md)에서 exact ref의 최초 활성화, creation default, staged 후보와 commit-only Domain validation, direct mutation atomic rejection, 일반 type patch 금지, revision/ledger 포함 OCC를 구현하고 검증했다. ChangeType/migration/typed interchange는 P4-04 당시 대기 항목이었다. 기존 Core 단독과 reference validator의 의미는 보존한다.

> **P4-05 구현 주석 · 2026-12-29.** SS-09 explicit ChangeType 및 SS-10의 source/current ref, target version, approved old/new mapping, OCC와 final domain validation에 따른 atomic activation/migration을 [구현 및 설명](P4_MIGRATION_IMPLEMENTATION_kr.md)했다. Runtime-local contract pin은 이전에 활성화한 ref의 정의 충돌도 차단한다. Typed full/checkpoint codec은 검증된 Registry/embedded definition만 해석한다. Trust/권한 및 durable registry/restore는 후속 단계.
>
> Compile 입력은 UTF-8 bytes 또는 JSON text만 받으며 P2 strict JSON gate를 그대로 사용한다. Normalized definition도 4 MiB/64 container levels 한도를 만족해야 한다. Local immutable registry는 semantic normalized structural equality로 발행하며, compile 결과 및 반환 ref/definition은 별칭을 공유하지 않는다. 진단은 Entity별 첫 Attribute 위반, 적용되는 endpoint와 cardinality/pair 위반을 포함한다. Full validation은 선택된 Schema ref 및 읽은 revision/scope에 묶이며 기존 Graph state 또는 default를 변경하지 않는다. 미지원 partial scope를 valid로 표시하지 않는다.
>
> [RUN-006](TEST_REPORT.md#run-006): 양 언어 127/127 공통 사례, 실제 GetRankPoint demo-2 38 entities(설명용 데이터); 원본 P1/P2 회귀 gate 유지. 두 검증 계약의 status를 전체 P4 완료로 해석하지 않는다.

```mermaid
flowchart LR
    D["Schema JSON"] --> C["Strict compile"]
    C --> R["Immutable local registry"]
    G["Full Core graph or P2 snapshot"] --> V["Read-only domain validator"]
    R --> V
    V --> O["Status + diagnostics + revision"]
    V -. "P4-04 next" .-> T["Private candidate / atomic commit"]
```

**그림 23-a.** 구현된 검사 경로와 아직 구현하지 않은 권위 commit 경계를 구분한다.

### 16.1. Required reference implementation and optional generation

앞서 합의한 Implementation Plan의 P1 Core 및 P2 Codec 범위를 변경하지 않는다. 본 문서의 초기 DSL과 Engine은 P4로 유지한다. Generator까지 P4 Core의 필수 요구로 만들지 않는다.

```mermaid
flowchart TB
    F["Shared fixtures<br/>schema + record + operations"] --> P["Python Schema Engine"]
    F --> J["JavaScript Schema Engine"]
    P --> R["Compare normalized results<br/>and committed state"]
    J --> R
    R --> A["Adapter conformance<br/>Layout B / C"]
    R --> G["Optional generated binding tests"]
    style R fill:#dcfce7,stroke:#65a77b
```

*그림 23. 같은 logical fixtures로 두 런타임의 판정, 오류, committed state를 대조한다. 이후 Adapter와 Generator도 같은 contract를 검증한다.*

| Phase | Required outcome |
|---|---|
| P1/P2 | Untyped Core 및 Portable Codec; IF validation; 공통 fixtures |
| P3 | SOCS integration regression; no compulsory Schema |
| P4-a | Schema compiler/registry, full reference validator, value semantics |
| P4-b | Transactions, cardinality/pair, ChangeType, activated schemas/migration |
| P4-c | Partial/unknown query checks, shared conformance runner |
| Optional generator | Python/JS/TS facade + manifest, differential tests |
| P5 | MongoDB Adapter B/C, physical projection + atomic state |
| P6/P7 | sync, authority, authorization, history/recovery |

Implementation 순서는 의존성 기준의 제안이며 선택 기능의 상세 API는 이후 확정한다. 기존 SOCS는 untyped regression을 유지하고 기존 type Attribute를 암묵 재해석하지 않는다.

### 16.2. Proposed conformance fixtures

아래는 향후 공통 실행 fixture로 변환할 기대 조건이다. 문서 작성 단계에서 예제 검증을 수행하더라도 전체 Runtime/DB conformance를 구현하거나 실행한 것으로 간주하지 않는다.

| Fixture | Expected behavior |
|---|---|
| SS-T01 | No Schema: SOCS existing attrs.type ordinary value |
| SS-T02 | optional: missing type allowed; unknown present type rejected |
| SS-T03 | required: missing/null type rejected; Kind mismatch rejected |
| SS-T04 | duplicate JSON key / unknown DSL field rejected |
| SS-T05 | unsupported schema version/profile rejected |
| SS-T06 | unknown endpoint/transition Type reference rejected at compile |
| SS-T07 | invalid min/max, duplicate rule id, invalid default/enum rejected |
| SS-T08 | 10 and 10.0 equal Integer predicate result after admission |
| SS-T09 | Boolean not Number; unsafe integer admission separate |
| SS-T10 | explicit Float64 2^53 Number valid, Integer invalid |
| SS-T11 | nullable, missing, required and enum distinguished |
| SS-T12 | Unicode scalar length, combining mark, emoji parity |
| SS-T13 | nested Map/List invalid item path diagnostics |
| SS-T14 | extra attribute forbidden vs allowed; type special key |
| SS-T15 | default materialized only on typed creation; fresh value copy |
| SS-T16 | decode, validation, update do not backfill default |
| SS-T17 | default makes edge content duplicate; Core reject |
| SS-T18 | valid Player/Sport endpoint pair; invalid swapped pair |
| SS-T19 | exact pair OR (not independent src/dst OR) |
| SS-T20 | Edge-to-Edge endpoint valid; disabled Profile reject |
| SS-T21 | same graph only; cross-graph ref rejected even if ID exists |
| SS-T22 | Parallel Edges count vs distinct Entity count |
| SS-T23 | pair limit separate from exact Core duplicate rule |
| SS-T24 | min/cardinality standalone failure; atomic match build success |
| SS-T25 | Cascade min violation rejects whole delete and ledger unchanged |
| SS-T26 | ChangeType preserves ID/Kind, validates incident Edges |
| SS-T27 | generic type patch denied, explicit forbidden/whitelist checked |
| SS-T28 | publish same ref same definition idempotent; different reject |
| SS-T29 | incompatible direct activation keeps existing ref/revision |
| SS-T30 | explicit migration success commits Graph and schema ref together |
| SS-T31 | migration or base revision conflict rolls back candidate |
| SS-T32 | schema-ref change prohibits same-schema v1 delta |
| SS-T33 | missing projection -> unknown, present null checked |
| SS-T34 | known max violation vs incomplete min; no unauthorized leak |
| SS-T35 | Full Graph with definition resolves read-only, no ledger authority |
| SS-T36 | stale generated manifest rejected; typed and generic APIs parity |
| SS-T37 | Layout B/C both enforce shared ID and exact semantic validation |
| SS-T38 | DB commit failure keeps graph, ledger, schema and revision together |
| SS-T39 | Incremental validator results equal full reference validator |
| SS-T40 | Two-language name round trip unchanged; same ID and equality |
| SS-T41 | SinglesMatch participant cardinality: exactly two distinct Players, each pair at most one |
| SS-T42 | DoublesMatch exactly two distinct teams; each team exactly two distinct Player members |
| SS-T43 | PlayedIn endpoint pair OR: Player/Singles and Team/Doubles valid; swapped pairs rejected |
| SS-T44 | MemberOf endpoint Player -> DoublesTeam, duplicate pair rejected even if attrs differ |
| SS-T45 | DoublesTeam exactly one outgoing PlayedIn; reuse in two Matches rejected |
| SS-T46 | scores optional when scheduled; present scores must be nonempty ordered list |
| SS-T47 | scores reject negative, fractional, Boolean, null, unsafe integer; 6 and 6.0 have same meaning |
| SS-T48 | Completed match missing either side scores: domain action validation Reject |
| SS-T49 | Completed scores different lengths or unlawful sport scoring: domain action validation Reject |
| SS-T50 | Player present in both DoublesTeams: structural Schema can pass; domain validation Reject |
| SS-T51 | Create match and all required teams/participation/member/league edges atomically |
| SS-T52 | Delete DoublesMatch alone: teamMatch minimum fails; entire transaction and ledger unchanged |
| SS-T53 | Delete DoublesMatch plus both teams atomically: cascade edges, preserve Player and League IDs |
| SS-T54 | demo-2 publication immutable; explicit activation and validation, no score defaults or invented scores |

### 16.3. Acceptance criteria

P4 Schema support가 완료됐다고 주장하려면 우선 지원 DSL/Profiles, valid/invalid/unknown과 error outcomes, compile/publish/activate lifecycle, full logical validator, core/domain distinction, transaction rollback 및 migration constraints를 공통 tests로 입증해야 한다. Generator 생성 여부와 관계없이 같은 semantics를 검증하고, portable-v1 Typed graph를 IF format으로 교환했을 때 schema ref와 logical value가 보존되어야 한다. 지원하지 않는 항목은 명시 Unsupported로 처리한다.

<a id="ss-17"></a>
## 17. Decision register and review checklist

| Decision | Recommendation | Basis |
|---|---|---|
| SS-01 | Runtime + optional generator, singular schema authority | DP-25/34 |
| SS-02 | Strict JSON inert DSL, exact fields, compiler | DP-25/33, IF-07 |
| SS-03 | Optional/required typing, attrs.type, explicit extra attrs | DP-25/16 |
| SS-04 | Portable recursive ValueSpec, semantic equality | DP-14/23/24 |
| SS-05 | Creation-only literal defaults, multilingual Map | DP-23/25 |
| SS-06 | Allowed endpoint selector pairs, any Entity Kind | DP-09/25 |
| SS-07 | Typed directional cardinality + optional pair limit | DP-18/28 |
| SS-08 | Full reference validation, private candidate, no repair | DP-13/22/29 |
| SS-09 | Explicit Type change, policy/whitelist | DP-11/26 |
| SS-10 | Immutable versions, atomic explicit migration | DP-20/27/29 |
| SS-11 | Information-aware validation and server authority | DP-30/36/37 |
| SS-12 | Optional generated classes/TS, manifest, no bypass | DP-34 |
| SS-13 | Both storage layouts; physical projection only | DP-35 |
| SS-14 | P4 API candidates and IF-07 embedding | AC-12-14, IF-07 |

### 17.1. 우선 검토할 사항

1. **JSON DSL:** YAML은 편집용으로 추후 지원하되 JSON을 공식 정의로 유지할 것인가?
2. **Default:** 새 Entity 생성에만 적용하고 기존 데이터의 missing을 자동 복구하지 않으며 nested default는 v1에서 제외할 것인가?
3. **Type policy:** required/optional, 추가 Attribute 허용, explicit Type change whitelist, untyping 미지원에 동의하는가?
4. **Pair rule:** Parallel Edge의 Core 원칙은 유지하면서 특정 도메인만 같은 pair의 최대 수를 제한할 것인가?
5. **Migration:** 새 버전 활성화는 원자적 검증, 계약 간 Type rename은 명시 migration 권한으로만 수행할 것인가?
6. **Schema DSL 범위:** 복잡한 cross-field/전역 business rule은 초기 언어 밖에 두고 실제 재사용 필요가 생길 때 확장할 것인가?
7. **Hybrid:** Runtime Engine 필수, Generator 선택, 생성 코드는 절대 validation이나 저장 계약을 대체하지 않는 방식에 동의하는가?
8. **Multilingual names:** 원문 Unicode 보존, names map, 검색/표시 정책은 별도 Application pattern으로 할 것인가?

### 17.2. 다음 작업

검토 후 SS-01-14를 확정하고 Interchange Format의 IF-07 및 P4 API 확장과 교차 확인한다. Formal Model/DP의 기본 설계를 변경할 근거가 필요하면 별도 합의한다. Schema compiler 및 공통 fixture 문법/runner를 구현하고 Python/JS 동일 판정을 확인한다. P1~P3와 P4의 완료를 구별하여 관리한다. Optional Generator 및 MongoDB mapping은 reference semantics가 수립된 뒤 검증한다.

<a id="ss-18"></a>
## 18. References and scope

- [FORMAL_MODEL.md](https://chatgpt.com/library?file_id=libfile_636c982430b48191a2566654ef22063f&account_id=personal), v1.0.1: 5.1-5.4 Portable Values/Type, 8.2.2 Type change, 8.5 Schema version, 8.6 Cardinality, 6.4 partial scope, 8.7 Transaction 및 관련 DP.
- [DESIGN_PRINCIPLES.md](https://chatgpt.com/library?file_id=libfile_e89f885bb7808191afb7b8232750e078&account_id=personal), v1.0.1: 특히 DP-09/11/13/14/16/18-30/33-38.
- [API_CONTRACT.md](https://chatgpt.com/library?file_id=libfile_e94b9bbdc7608191872872734323a8f3&account_id=personal), v0.1.0: AC-01-15, 11장 error, 12장 Transaction/확장, 13장 Interchange/Storage.
- [INTERCHANGE_FORMAT.md](https://chatgpt.com/library?file_id=libfile_e3af660349ec8191affea2fbb19e4f71&account_id=personal), v0.1.0-draft.1 (검토 초안): IF-04-07/09-12. 본 SS 문서는 IF-07의 definition payload 문법 구체화 제안이다.
- [AGRAPH_IMPLEMENTATION_PLAN_kr.md](https://chatgpt.com/library?file_id=libfile_533656266ed8819191c53ab543acd3f2&account_id=personal): Phase 분리 및 SOCS 통합 방향.
- [APPLICATION_GENERATOR_SPECIFICATION.md](https://chatgpt.com/library?file_id=libfile_b6172c588af08191b02378ae5a51fa1b&account_id=personal), v0.1.0-draft.1: AG-07 compound editor, AG-11 registered business actions, AG-15 Sports example.

본 문서는 새 권장 설계 초안이다. 이전 Formal Model, Design Principles, API Contract, Interchange Format 파일 및 실제 프로젝트 코드는 수정하지 않았다. P4 Schema Engine, Python/JS generator 및 MongoDB adapter는 구현하지 않았다. YAML frontend, schema language extensions, advanced global predicates, migration orchestration, DDL 및 UI generation의 상세 구현은 후속 범위이다.

<a id="ss-index"></a>
## 주제 색인 (Index)

| Term | Section |
|---|---|
| Additional attributes / structured maps | [SS-03](#ss-3), [SS-04](#ss-4) |
| Atomic activation and migration | [SS-10](#ss-10) |
| Authorization / Authority | [SS-11](#ss-11), [SS-13](#ss-13) |
| Cardinality / distinct Entity count | [SS-07](#ss-7), [SS-08](#ss-8) |
| Cascade deletion and rollback | [SS-08](#ss-8) |
| Code Generation / manifest | [SS-12](#ss-12) |
| Compiler / IR / grammar | [SS-02](#ss-2), [SS-12](#ss-12) |
| Conformance fixtures | [16](#ss-16) |
| Default / Missing / Null | [SS-04](#ss-4), [SS-05](#ss-5) |
| Edge-to-Edge / endpoint pair | [SS-06](#ss-6), [15](#ss-15) |
| Entity Kind / Type | [SS-03](#ss-3), [SS-09](#ss-9) |
| Error diagnostics | [SS-14](#ss-14) |
| GetRankPoint example | [15](#ss-15) |
| SinglesMatch / DoublesMatch / DoublesTeam | [15](#ss-15) |
| MemberOf / PlayedIn / scores | [15](#ss-15) |
| Match-specific team deletion | [SS-08](#ss-8), [15](#ss-15) |
| Match completion / ranking Business Logic | [15](#ss-15) |
| Hybrid architecture / SSOT | [SS-01](#ss-1), [SS-12](#ss-12) |
| Interchange / domainSchema | [SS-02](#ss-2), [SS-14](#ss-14) |
| Logical equality / Integer | [SS-04](#ss-4) |
| MongoDB Layout B/C | [SS-13](#ss-13) |
| Multilingual names | [SS-05](#ss-5), [15](#ss-15) |
| Pair multiplicity / Parallel Edge | [SS-07](#ss-7) |
| Partial Graph / Unknown | [SS-11](#ss-11) |
| Registry / immutable Schema | [SS-10](#ss-10) |
| Schema Engine / full validator | [SS-08](#ss-8) |
| Type change policy | [SS-09](#ss-9) |
| User review | [17](#ss-17) |
