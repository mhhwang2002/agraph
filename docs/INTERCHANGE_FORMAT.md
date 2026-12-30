# AGraph — Interchange Format Specification

**Document version:** 0.1.0-draft.1  
**Proposed wire format:** agraph-json / 1.0  
**Status:** Phase 0 — Recommended specification for user review; IF-01–IF-12 proposed, not yet user-approved.  
**Date:** 2026-12-28  
**Implementation note (2026-12-29):** P2 초기 필수 범위 및 read-only checkpoint codec이 [I-004](DESIGN_DECISIONS.md#i-004)에 따라 구현되었다. [RUN-004](TEST_REPORT.md#run-004)에서 두 runtime의 검증 결과를 확인할 수 있다. 이 주석은 후속 IF 정책 전체의 승인 및 writable restore 지원을 뜻하지 않는다.

**Normative basis:** Formal Model v1.0.1, DP-01–DP-38, API Contract v0.1.0 (AC-01–AC-15).  
**Initial target:** Portable JSON interchange between Python, JavaScript and future storage adapters.

> 이 문서는 AGraph의 개념과 연산을 새로 정의하지 않는다. 이미 확정된 논리 모델과 API가 서로 다른 언어 및 저장소에서 같은 의미를 보존하도록 교환 문법, 검증 규칙 및 변환 경계를 제안한다. 구현, 테스트 통과, 사용자 승인 또는 MongoDB Layout 확정을 의미하지 않는다. 여기서 MUST/SHALL은 **이 검토 초안이 채택될 경우** 구현이 따라야 하는 요구를 뜻한다.

## 목차 (Contents)

1. [IF-01 Canonical Graph Representation](#if-1)
2. [IF-02 Entity Record Representation](#if-2)
3. [IF-03 ID and Qualified Identity Encoding](#if-3)
4. [IF-04 Attribute Value Encoding](#if-4)
5. [IF-05 Numeric Value Normalization](#if-5)
6. [IF-06 DateTime Encoding](#if-6)
7. [IF-07 Schema Representation](#if-7)
8. [IF-08 ID Allocation Ledger Encoding](#if-8)
9. [IF-09 Full Graph, Partial Graph and Partial View](#if-9)
10. [IF-10 Graph Delta Representation](#if-10)
11. [IF-11 Checkpoint and Restoration](#if-11)
12. [IF-12 Serialization, Deserialization and Validation](#if-12)
13. [Python, JavaScript, MongoDB 변환 설계](#if-13)
14. [GetRankPoint 통합 예제](#if-14)
15. [Conformance and Implementation Scope](#if-15)
16. [결정 Register 및 Review Checklist](#if-16)
17. [근거 및 범위](#if-17)
18. [주제 색인](#if-index)

<a id="if-1"></a>
## 1. IF-01 — Canonical Graph Representation

### 1.1. 세 계층의 분리

AGraph 철학의 출발점은 DB와 Server Memory, Client Memory가 물리적으로 동일해야 한다는 것이 아니다. 동일 논리 Graph가 서로 다른 표현으로 변환될 때 관계와 값, 정체성을 보존하는 것이다.

```mermaid
flowchart TB
    M["Abstract AGraph<br/>Entity / relationship / identity"] --> C["Canonical logical representation"]
    C --> J["JSON interchange v1.0"]
    C --> P["Python memory"]
    C --> S["JavaScript memory"]
    C --> D["MongoDB storage adapter"]
    style M fill:#dbeafe,stroke:#648dc0
    style C fill:#dcfce7,stroke:#65a77b
```

*그림 1. 추상 모델, Canonical Representation 및 물리 표현의 분리. 모든 내부 연산이 JSON을 경유해야 하는 것은 아니다.*

추상 상태를 $G=(g,r,X,E,s,t,a,\Sigma)$라고 하자. $g$는 논리 Graph ID, $r$은 확정 Revision, $X$는 활성 Entity ID 집합, $E\subseteq X$는 Edge 집합, $a$는 Attribute 함수, $\Sigma$는 선택적 활성 Schema 계약이다. 할당 이력 $A$와 권위 운영 상태를 포함하는 Checkpoint는 별도로 정의한다.

표현 $R_i$에서 Canonical Representation으로의 변환을 $c_i$, 역변환을 $d_i$라고 할 때 지원하는 값과 Capability 범위에서,

$$
d_i(c_i(G))\equiv G,\qquad
d_j(c_i(G))\equiv G.
$$

여기서 $\equiv$는 DP-23, DP-32의 의미 보존이다. Byte string 또는 객체 주소의 동일성을 뜻하지 않는다. Partial Graph와 View에는 정보 범위가 추가되므로 원본 전체 Graph와의 동등성을 주장하지 않는다.

**권장 결정 IF-01.** 초기 교환 인코딩은 UTF-8 JSON이다. 모든 Entity를 통합 목록으로 표현하고, metadata의 의미를 명시한다. Canonicalization은 의미적 정규화가 필수이고 byte-level canonicalization은 별도 필요 시 정의한다.

### 1.2. Envelope

다음은 초기 Full Graph의 완전한 wire 예제이다.

```json
{
  "format": "agraph-json",
  "formatVersion": "1.0",
  "valueProfile": "portable-v1",
  "structuralProfile": "initial-general",
  "graphId": "G001",
  "revision": "12",
  "payloadKind": "fullGraph",
  "domainSchema": null,
  "scope": {"kind": "full"},
  "entities": [
    {"id": "C001", "kind": "vertex", "attrs": {"name": "Tennis Club"}},
    {"id": "P001", "kind": "vertex", "attrs": {"name": "Moon"}},
    {"id": "E001", "kind": "edge", "src": "P001", "dst": "C001",
     "attrs": {"type": "MemberOf"}}
  ]
}
```

| Common field | Required type and meaning |
|---|---|
| format | 정확히 String `agraph-json` |
| formatVersion | 정확히 String `1.0` (제안 wire version) |
| valueProfile | `portable-v1`; 다른 Profile은 지원 계약 없으면 Reject |
| structuralProfile | `vertex-only`, `initial-general`, `general` 중 지원되는 값 |
| graphId | 비어 있지 않은 Unicode scalar sequence String |
| revision | 비어 있지 않은 opaque String; 대상/원본의 확정 Revision |
| payloadKind | `fullGraph`, `partialGraph`, `partialView`, `delta`, `checkpoint` |
| domainSchema | `null` 또는 정확한 Schema reference (`7) |
| scope | 전체/부분 범위를 명시하는 object (`9) |

이 아홉 필드는 모든 payload에 필수다. payload별 추가 필드는 아래 표대로 정한다. 모든 구조적 object는 별도로 허용하지 않는 필드를 Reject한다. `domainSchema` 부재를 `null`로 추론하지 않는다. 임의 Attribute key는 구조적 object의 확장 필드가 아니다.

| Payload kind | Additional required fields | Optional fields |
|---|---|---|
| fullGraph | entities | schemaDefinition (조건부) |
| partialGraph | entities | schemaDefinition (조건부) |
| partialView | entities | schemaDefinition (조건부) |
| delta | baseRevision, targetKind, deltaId, changes | ledgerAdds, revisionIssuer (checkpoint delta에서 필수), schemaDefinition |
| checkpoint | entities, allocationLedger, revisionIssuer, capabilities | schemaDefinition |

용어상 `revision`은 Delta에서 target Revision이다. 별도의 중복 `targetRevision` 필드를 두지 않는다. IF-10의 `targetKind`와 IF-11의 Capability 조건이 `ledgerAdds` 등 추가 필드의 적용 여부를 규정한다.

### 1.3. Version과 Graph Identity

```mermaid
flowchart LR
    G["Graph G001"] --> R["Revision 12<br/>committed state"]
    G --> S["Schema v2<br/>domain contract"]
    G --> F["Format 1.0<br/>wire grammar"]
    style R fill:#dbeafe,stroke:#648dc0
    style S fill:#ede9fe,stroke:#9675cc
```

*그림 2. Graph ID, Revision, Schema Version 및 Format Version은 서로 독립적인 의미를 갖는다.*

Format Version은 decoder가 이해할 문법의 식별자다. Schema Version은 Domain 규칙의 버전이며 Graph Revision은 확정 논리 상태의 불변 token이다. Format 재인코딩 자체로 Graph Revision이 증가하지 않는다. 지원하지 않는 version/profile을 발견하면 명시적으로 Reject하며 자동 Schema Migration을 수행하지 않는다.

### 1.4. Semantic canonicalization

- Entity 목록은 집합 의미이다. Encoder의 기본 출력은 Entity ID의 Unicode scalar 사전식 순서를 권장한다. Ledger entries 및 changes(해당 ID 기준)에도 같은 순서 규칙을 권장한다. Decoder는 순서와 무관하게 읽는다.
- Map key 순서, JSON 공백과 Escape 표기는 의미에 영향을 주지 않는다. JSON Array로 표현하는 Attribute List의 순서는 의미에 속한다.
- Encoder는 numerical normalization(`5), DateTime normalization(`6), 예약 key escaping(`4)을 적용한다.
- 별도 byte-level 규칙 없이는 JSON 문자열의 직접 비교, 해시, 서명으로 Graph 동등성을 증명하지 않는다. Transport 서명이나 byte hash는 후속 독립 규격으로 정의한다.

<a id="if-2"></a>
## 2. IF-02 — Entity Record Representation

### 2.1. Unified Entity Record

**권장 결정 IF-02.** Canonical `entities`에는 Vertex와 Edge를 같은 Record 계열로 저장한다. 구조적 필드와 사용자 Attribute Map은 분리한다. Type은 구조적 Kind와 다르다.

| Field | Vertex | Edge |
|---|---|---|
| id | required EntityId | required EntityId |
| kind | literal `vertex` | literal `edge` |
| attrs | required encoded Map | required encoded Map |
| src | forbidden | required EntityId |
| dst | forbidden | required EntityId |

```json
{"id":"P001","kind":"vertex","attrs":{"type":"Player","name":"Moon"}}
```

```json
{"id":"E001","kind":"edge","src":"P001","dst":"S001","attrs":{"type":"Plays","rating":4}}
```

`attrs`는 빈 Map `{}`도 허용한다. `attrs.kind`, `attrs.id` 등의 사용자 key는 구조적 필드와 별개이다. 지원되는 typed profile에서만 Domain Type 규칙을 적용한다.

### 2.2. Edge-to-Edge

현재 Sports Graph의 선수 P001이 Tennis S001에 참가하고, 그 활동 E001이 League L001에 참가한다고 하자.

```mermaid
flowchart LR
    R["Edge Entity E001"] -->|src| P((P001))
    R -->|dst| S((S001))
    R -->|E002: ParticipatesIn| L((L001))
    style R fill:#dcfce7,stroke:#65a77b
```

*그림 3. E001은 Tennis를 연결하는 Edge인 동시에 다른 Edge의 끝점이 될 수 있다. 그림의 E001의 src/dst 화살표는 구조적 끝점 참조이고 별도의 AGraph Edge가 아니다.*

```json
[
  {"id":"E002","kind":"edge","src":"E001","dst":"L001",
   "attrs":{"type":"ParticipatesIn","points":1200}},
  {"id":"L001","kind":"vertex","attrs":{"type":"League"}},
  {"id":"E001","kind":"edge","src":"P001","dst":"S001",
   "attrs":{"type":"Plays","rating":4}},
  {"id":"P001","kind":"vertex","attrs":{"type":"Player","name":"Moon"}},
  {"id":"S001","kind":"vertex","attrs":{"type":"Sport","name":"Tennis"}}
]
```

위 목록은 Entity Record fragment이다. 독립적으로 완전한 payload는 아니다. 순서에 관계없이 먼저 전체 ID와 Kind를 확인한 후 끝점을 검증한다. Entity ID는 Vertex/Edge 통합 공간에서 유일해야 한다.

Structural Profile별 검증:

- `vertex-only`: Edge 끝점은 Vertex만 허용.
- `initial-general`: Edge 끝점은 Vertex 또는 Edge를 허용하되 Edge 자기 참조와 Edge 의존 순환은 Reject. 일반 Vertex Self-loop와 일반 directed cycle은 허용.
- `general`: 이론적으로 허용하되 실제 decoder가 기능을 선언했을 때만 수용. 초기 Phase에서 미지원할 수 있다.

Edge의 내용 중복 판정은 $\sigma(e)=(s(e),t(e),a(e))$이며 ID 자체는 포함하지 않는다. 동일한 끝점과 의미적으로 동일한 전체 Attribute인 두 Edge는 Reject한다(DP-18/19). Decoder는 자동 Merge하거나 ID를 다시 발급하지 않는다.

<a id="if-3"></a>
## 3. IF-03 — ID and Qualified Identity Encoding

### 3.1. Logical scope

**권장 결정 IF-03.** GraphId와 EntityId는 UTF-8로 직렬화할 수 있는 non-empty Unicode scalar sequence String이다. Revision도 non-empty String이지만 ID와 별개의 opaque token이다. 임의 공백 제거, 대소문자 변경, Unicode normalization, 숫자 coercion을 금지한다.

$$
\operatorname{Identity}(x)=(g,i),
\qquad i\in X_g.
$$

```mermaid
flowchart LR
    subgraph G1["Sports Graph G001"]
        P1["P001: Moon"]
    end
    subgraph G2["Reading Graph G002"]
        P2["P001: Moon"]
    end
    P1 --> I1["(G001, P001)"]
    P2 --> I2["(G002, P001)"]
    style G1 fill:#dbeafe,stroke:#648dc0
    style G2 fill:#dcfce7,stroke:#65a77b
```

*그림 4. 같은 local ID를 가진 독립 Graph의 Entity는 다른 논리 Identity이다. 같은 실세계 인물일 수 있지만 자동 동일시하지 않는다.*

Graph의 경계는 Application, DB, Table, Collection 또는 메모리 객체 경계와 반드시 일치하지 않는다. Sports Graph 내 Tennis와 Pickleball을 같은 Player로 표현할 수 있고, 독서 활동은 독립 Reading Graph로 모델링할 수 있다. 같은 논리 Graph의 분산 복제본은 동일 ID 공간을 공유한다. Federation/Identity reconciliation은 별도 설계이며 Cross-Graph Edge를 허용하지 않는다.

### 3.2. Qualified ID representation

API boundary에서 다른 Graph를 구별해야 하는 식별자는 다음 두 필드 객체로 표현한다.

```json
{"graphId":"G001","id":"P001"}
```

이 객체는 EntityRef의 구조적 사용 위치에만 해석한다. 이미 Graph context가 정해진 Record의 `id`, `src`, `dst`에는 local ID String만 사용한다. `src`에 Qualified Ref 객체를 넣으면 INVALID_PAYLOAD이다. 독립 Graph의 Edge가 다른 Graph의 Entity를 자동 참조하는 것은 금지한다.

Attribute 안에서 우연히 같은 형태의 일반 Map이 발견되더라도 wire decoder가 EntityRef로 자동 변환하지 않는다. 그러나 실제 Domain 관계를 숨겨진 Attribute 참조로 사용하는 것은 DP-24 위반이다. 형식 검증만으로 업무 의미까지 완전히 판별할 수 없으므로 Schema와 Migration 검토가 필요하다.

### 3.3. Legacy ID

새 UUID 후보와 사용자 지정 String ID를 동일한 방식으로 표현한다. 기존 SQL numeric ID 또는 Python의 서로 다른 타입 ID를 임의로 `str(id)`에 전달하면 충돌할 수 있다.

예: 원본 DB의 numeric 101과 text "101"을 각각 `legacy:players:int:101`와 `legacy:players:str:101`로 옮길 수 있다. 실제 Migration에서는 namespace/component encoding, 원본 key의 고유성, 충돌 방지 및 역변환을 명시한다. 이 문자열은 예시다. 일반 Entity ID에 특정 delimiter를 강제하지 않는다. 모든 Entity ID, Edge endpoint, 기존 Allocation Ledger를 하나의 매핑으로 변환하고 검증한다.

<a id="if-4"></a>
## 4. IF-04 — Attribute Value Encoding

### 4.1. Portable value grammar

**권장 결정 IF-04.** JSON native type을 가능한 안전한 범위에서 사용하고, 나머지는 명시적인 `$agraph` 태그를 사용한다. 값의 종류가 JSON의 형태만으로 안전하게 구별되지 않는 경우 tagged encoding을 적용한다.

```text
Value :=
    null
  | Boolean
  | SafeIntegerToken
  | UnicodeString
  | [Value, ...]
  | PlainMap
  | {"$agraph":"map", "entries":[[String,Value], ...]}
  | {"$agraph":"float64", "bits":Hex16}
  | {"$agraph":"datetime", "value":UtcMillisString}

PlainMap := JSON object with no "$agraph" key
Hex16    := exactly 16 lowercase hexadecimal characters
```

이 문법은 값 위치에만 적용한다. Envelope, Entity Record, Delta change 그리고 Scope 등의 구조 object는 해당 구조의 exact-field grammar에 따라 검증한다. 태그 구조에 허용되지 않은 extra field, 중복 key, 미지원 tag가 있으면 Reject한다.

| Logical value | Proposed encoding | Notes |
|---|---|---|
| Null | `null` | key 부재와 다름 |
| Boolean | `true`, `false` | 숫자 0/1이 아님 |
| Integer | bare safe integer token | `5 |
| Float64 | safe integer로 정규화 또는 bits tag | `5 |
| String | JSON string | Unicode exact |
| List | JSON array | 순서 및 중첩 값 유지 |
| Map | ordinary object 또는 tag-map | 모든 사용자 key 보존 |
| DateTime | datetime tag | `6 |

### 4.2. 예약 Key와 Map Escape

일반 Map에 `$agraph`라는 사용자 key가 들어갈 수 있다. 이를 무조건 태그로 해석하면 원래 논리 값이 변한다. 따라서 encoder는 해당 key가 있는 모든 Map을 `map` 태그로 escape한다.

원본 논리 Map:

```json
{"$agraph":"datetime","value":"some user data"}
```

올바른 Wire Value:

```json
{
  "$agraph":"map",
  "entries":[
    ["$agraph","datetime"],
    ["value","some user data"]
  ]
}
```

```mermaid
flowchart TD
    V["Logical user Map"] --> K{"Contains reserved key $agraph?"}
    K -->|No| P["Plain object; encode all values"]
    K -->|Yes| E["Tagged map; encode key/value pairs"]
    E --> D["Decode as ordinary data Map"]
    P --> D
    style D fill:#dcfce7,stroke:#65a77b
```

*그림 5. 일반 Map과 tagged type은 명시적으로 구분한다. Escape된 Map의 key에 대해 태그 판정을 다시 수행하지 않는다.*

`entries`의 각 원소는 길이 2인 JSON Array이며 첫 원소가 String key, 두 번째가 Wire Value이다. Entries key의 중복을 Reject한다. 모든 중첩 값에 규칙을 재귀 적용한다. Encoder는 `$agraph`가 없는 Map에서 plain object를 사용한다. Decoder는 `$agraph`가 없는 Map을 map tag로 포장했더라도 의미 보존형의 유효한 표현으로 수용할 수 있고, re-encode 시 plain object로 정규화한다. `__proto__`, `constructor`, `prototype` 등의 key도 데이터로 보존한다. JS 구현은 일반 prototype mutation을 유발하지 않는 Map/무프로토타입 data storage를 사용한다. 임의 class/Proxy/getter를 평가하여 직렬화하지 않는다.

### 4.3. 지원되지 않는 값

NaN, Infinity, BigInt, cyclic containers, Python/JS callback, arbitrary object, 무한 트리 또는 지원되지 않는 Runtime 값은 portable-v1에서 Reject한다. 순환 Graph와 순환 Attribute container는 서로 다른 문제다. Entity를 참조하는 관계는 Edge로 표현한다. Runtime Profile은 별도의 명시적 codec과 의미 계약을 선언하기 전에는 무손실 교환을 주장하지 않는다.

<a id="if-5"></a>
## 5. IF-05 — Numeric Value Normalization

### 5.1. Why strict wire numbers?

Python의 정수와 JavaScript Number의 허용 범위가 다르다. JSON 숫자를 먼저 JavaScript Number로 파싱하면 원본 토큰의 정밀도를 잃을 수 있다. 그 후 입력 의도를 복구할 수 없다.

$$
M=2^{53}-1=9007199254740991.
$$

**권장 결정 IF-05.** 값 위치에서 bare numeric token은 안전 범위의 정수 문법만 허용한다. 모든 다른 유한 Float64는 명시적 IEEE 754 binary64 bit pattern을 16자리 lowercase hexadecimal String으로 표현한다. Python과 JS의 decimal formatting 차이, 큰 값의 암묵 반올림, underflow/overflow 및 표기 차이 문제를 피한다.

이것은 JSON 자체가 소수 표현을 금지한다는 뜻이 아니다. **AGraph JSON v1.0의 Value codec을 엄격하게 제한하는 설계 선택**이다. 일반 JSON import나 CSV Migration을 위한 별도 입력 parser와 동일하지 않다.

### 5.2. Exact encoding

정수 토큰의 제한 문법은 `-?(0|[1-9][0-9]*)`이다. 정수의 절댓값이 $M$보다 크면 decoder는 값 변환 전에 Reject한다. `-0` 입력은 0으로 정규화한다. +1, 01, 10.0, 1e1 같은 bare token은 Wire Value로 허용하지 않는다. API의 10.0 입력은 유효하며 encoder에서 10으로 정규화된다.

Float64 $f$의 값이 finite이며 safe integer와 정확히 같은 수치이면 숫자 정수 토큰으로 정규화한다. 그렇지 않으면 binary64 bits를 big-endian byte order의 정확한 16자리 hex로 encode한다.

```json
{"$agraph":"float64","bits":"3ff8000000000000"}
```

이 값은 정확히 1.5이다. Tagged Float64 bit pattern을 복원한 뒤 exponent field가 모두 1이면 NaN 또는 Infinity이므로 Reject한다. Tag가 나타내는 유한 safe integral 값과 음의 0은 decoder에서 의미적으로 정규화할 수 있다. 0의 부호와 Integer/Float 원시 호스트 타입의 구분은 DP-23의 논리 값 의미에 속하지 않는다.

```mermaid
flowchart TD
    N["Admitted numeric value"] --> I{"Exact safe integer?"}
    I -->|Yes| J["Bare integer token"]
    I -->|No| B["Finite Float64<br/>encode exact 64-bit pattern"]
    J --> V["Same exact numeric semantics"]
    B --> V
    style V fill:#dcfce7,stroke:#65a77b
```

*그림 6. 안전 정수는 자연스럽게 출력하고 다른 Float64는 명시적 bit encoding을 사용한다. 입장 검증과 논리 값 동등성은 별개이다.*

| API input / logical value | Wire output |
|---|---|
| 10 (Integer) | `10` |
| 10.0 (Float64) | `10` |
| -0.0 | `0` |
| 1.5 | `{"$agraph":"float64","bits":"3ff8000000000000"}` |
| 0.1 (binary64) | `{"$agraph":"float64","bits":"3fb999999999999a"}` |
| $2^{53}$ (explicit Float64) | `{"$agraph":"float64","bits":"4340000000000000"}` |
| Minimum positive subnormal | `{"$agraph":"float64","bits":"0000000000000001"}` |
| Python integer $2^{53}$ | Reject before encode |
| JS ambiguous unsafe integral Number | Reject unless explicit Float64 construction |
| NaN / Infinity | Reject |

### 5.3. Equality and round-trip

허용된 숫자 $x,y$가 같은 정확한 mathematical value를 나타내면

$$
x\equiv_D y
\implies \operatorname{Decode}(\operatorname{Encode}(x))\equiv_D
\operatorname{Decode}(\operatorname{Encode}(y)).
$$

Python `True`는 Integer로 간주하지 않는다. `"10"`은 String이다. 반복적인 JSON 변환으로 0.1의 decimal 이상적 실수 표현을 얻는 것이 아니라 이미 허용된 binary64 값을 정확히 보존한다. Edge 중복 및 Schema predicate에는 DP-23의 같은 동등성을 사용한다.

### 5.4. Explicit Float64 and codec examples

다음은 언어별 bit encoding의 참고 코드이며 전체 AGraph codec이 아니다. Python의 일반 Integer admission, JS의 명시 Float64 생성, finite 검증은 실행 전 별도 적용한다.

```python
import math
import struct

def float64_bits(value: float) -> str:
    if not isinstance(value, float) or not math.isfinite(value):
        raise ValueError("finite float expected")
    return struct.pack(">d", value).hex()
```

```javascript
function float64Bits(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new TypeError("finite number expected");
  }
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value, false);
  return Array.from(new Uint8Array(view.buffer),
    x => x.toString(16).padStart(2, "0")).join("");
}
```

JS parser는 bare 숫자를 Number로 읽기 전에 원본 lexical token의 형식과 정확한 safe bound를 검사해야 한다. `JSON.parse` 단독으로 validation을 완료할 수 없다. Encoder도 JSON stringify에 숫자와 Date를 무조건 넘기는 방식으로는 계약을 지킬 수 없다.

<a id="if-6"></a>
## 6. IF-06 — DateTime Encoding

**권장 결정 IF-06.** DateTime은 UTC millisecond instant로 표현하고 tag 값은 정확히 `YYYY-MM-DDTHH:mm:ss.SSSZ` 형식의 String을 사용한다. 연도 범위 0001~9999, 실제 Gregorian calendar 날짜, 00~23 시, 00~59 분/초, 000~999 밀리초를 검사한다. Leap second 표기, timezone 누락, 24:00, 잘못된 일자, 초과 정밀도는 Reject한다. API의 timezone-aware 입력은 동일 UTC instant로 변환하고 정밀도 손실 없이 정규화한다.

```json
{"$agraph":"datetime","value":"2026-12-28T15:30:00.000Z"}
```

```mermaid
flowchart LR
    P["Python aware datetime"] --> T["UTC millisecond instant"]
    J["JavaScript Date"] --> T
    T --> E["datetime tagged string"]
    E --> D["Decode to native DateTime"]
    style T fill:#dcfce7,stroke:#65a77b
```

*그림 7. 시간대 표기 자체가 아니라 UTC instant를 보존한다. 일반 String은 DateTime으로 자동 변환하지 않는다.*

| Input or wire case | Result |
|---|---|
| 2026-12-28 10:30:00-05:00 (API) | normalized to 15:30:00.000Z |
| 2026-12-28T15:30:00.000Z (tag) | Accept |
| same text without tag | String |
| Python naive datetime | Reject |
| 2026-02-30T00:00:00.000Z | Reject |
| 2026-12-28T15:30:00.0001Z | Reject |
| 2026-12-28T15:30:00+00:00 (wire tag) | Reject; canonical wire form required |

DateTime value는 String과 동등하지 않다. 인코딩 전 시간대 오프셋을 UTC로 변환하되 conversion resulting year가 범위를 벗어나거나 표현할 수 없는 소수 밀리초를 포함하면 Reject한다. JavaScript Date의 parsing convenience 함수를 유효성 판정의 유일한 근거로 삼지 않는다.

<a id="if-7"></a>
## 7. IF-07 — Schema Representation

### 7.1. Schema reference rather than implicit typing

**권장 결정 IF-07.** Envelope의 `domainSchema`는 필수이며, 활성 Schema가 없는 경우 `null`을 사용한다. 활성 Schema가 있다면 불변의 contract identity를 다음과 같이 표현한다.

```json
{
  "id":"GetRankPoint",
  "version":"2.1"
}
```

이 객체는 `domainSchema` 필드 값이다. id/version은 non-empty Unicode String, exact comparison이다. 계약의 실제 의미는 동일 id/version에 대해 변경되어서는 안 된다(DP-27).

Schema 자체의 DSL은 Phase 4에 정의하므로 v1.0 interchange는 다음 두 가지 resolution 방식만 정의한다.

| Resolution | Meaning |
|---|---|
| Registry | 신뢰할 수 있는 immutable Schema Registry에서 정확한 id/version 계약을 해석 |
| Embedded | 명시적으로 지원되는 `schemaDefinition` encoding을 해석 및 immutable identity 확인 |

선택적 `schemaDefinition`의 exact outer shape:

```json
{
  "schemaFormat":"agraph-schema",
  "schemaFormatVersion":"1.0",
  "definition":{"description":"Example only; not a supported schema DSL"}
}
```

위 값은 **외곽 envelope의 예시**이며 definition의 의미 문법이나 실제 지원을 주장하지 않는다. `schemaFormat`, `schemaFormatVersion`은 decoder가 명시적으로 지원하는 exact string이다. `definition`은 그 format이 정의한 inert data 문법으로 해석한다. 기본 JSON 파싱, duplicate key 및 Unicode 검증은 적용한다. 별도 DSL의 의미적 문법 없이는 검증 가능한 Schema라고 주장하지 않는다. `domainSchema:null`이면 `schemaDefinition`은 금지한다. Embedded definition이 있으면 registry에 해석된 동일 id/version 계약과 의미적으로 일치해야 한다. Registry가 없더라도 명시된 Schema format 자체가 지원되고 definition이 완전하며 신뢰 경계에서 identity conflict가 배제될 때 사용할 수 있다.

```mermaid
flowchart TD
    E["Graph envelope"] --> Q{"domainSchema is null?"}
    Q -->|Yes| C["Core validation only"]
    Q -->|No| R["Resolve immutable Schema contract"]
    R --> V{"Supported and consistent?"}
    V -->|Yes| D["Core + applicable domain validation"]
    V -->|No| X["Reject authoritative decode / restore"]
    style D fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 8. Schema reference와 실제 Schema 계약이 구별된다. Version 문자열만 있다고 Schema 검증이 끝난 것이 아니다.*

### 7.2. Validation and migration

초기 P2 decoder의 필수 범위는 untyped `domainSchema:null`이다.

**P4-05 구현 주석 (2026-12-29):** [typed_interchange 구현](P4_MIGRATION_IMPLEMENTATION_kr.md#6-typed-interchange)은 opt-in module로 exact registry reference 또는 명시 trusted embedded definition을 resolve하고 Core 및 전체 Domain 검증을 수행한다. Typed read-only Full Graph/Checkpoint을 지원하되 Registry 자동 publication, 자동 migration, partial/delta 및 authority restore는 미지원이다. P2 legacy codec의 untyped 제한은 그대로 유지한다.
 Schema가 있는 payload는 지원 선언과 해석이 가능한 경우만 정상 Graph로 decode한다. 단순 metadata inspector는 해석하지 못한 파일을 자료로 보여줄 수 있지만 이를 유효한 Graph, writable checkpoint 또는 validated result로 선언할 수 없다.

Partial Graph/View의 Domain constraint는 원본 전체를 검증할 수 없는 경우 Unknown이다. 단지 일부 Constraint가 참이라는 이유로 전체 valid라고 주장하지 않는다. Schema 버전 전환은 명시적 Domain Migration이며 기존 payload를 읽을 때 자동 변환하지 않는다. Schema가 변경된 target은 v1 Delta의 동일-schema 조건에서 벗어나므로 새 snapshot 또는 checkpoint를 사용한다.

<a id="if-8"></a>
## 8. IF-08 — ID Allocation Ledger Encoding

### 8.1. Required lifetime guarantee

**권장 결정 IF-08.** 초기 writable Checkpoint의 ID Allocation Ledger는 명시적인 `explicit-v1` 목록으로 표현한다. 확정 할당된 모든 Entity ID와 최초 Kind를 보존한다. Ledger는 선택적 History/Audit 전체와 구별한다.

$$
X_g\subseteq A_g,\qquad
D_g=A_g\setminus X_g.
$$

$D_g$는 Retired ID 집합이다. 신규 ID 할당 조건은 $i\notin A_g$이다. Never allocated ID는 따로 저장하지 않는다.

```json
{
  "strategy":"explicit-v1",
  "entries":[
    {"id":"C001","kind":"vertex"},
    {"id":"E001","kind":"edge"},
    {"id":"P001","kind":"vertex"},
    {"id":"P999","kind":"vertex"}
  ]
}
```

이 예에서 활성 목록에 P999가 없으면 P999는 Retired이다. `entries` ID는 통합 ID 공간에서 유일해야 하고 Kind는 최초 할당 Kind를 보존한다. 활성 Entity마다 정확히 하나의 일치하는 Ledger entry가 필요하다. 활성 Record와 Ledger Kind 불일치는 무효이다.

```mermaid
flowchart TB
    subgraph A["Allocation ledger A"]
        subgraph L["Live IDs X"]
            P["P001 vertex"]
            E["E001 edge"]
        end
        subgraph D["Retired IDs A minus X"]
            R["P999 vertex"]
        end
    end
    N["Never allocated: outside A"]
    style A fill:#ede9fe,stroke:#9675cc
    style L fill:#dcfce7,stroke:#65a77b
    style D fill:#fee2e2,stroke:#dc2626
```

*그림 9. ID 상태는 Graph-local Ledger와 활성 Entity의 membership으로 판단한다. Never allocated ID는 저장하지 않는다.*

### 8.2. Lifecycle and persistence

- Provisional ID는 권위 Transaction 후보에만 존재한다. Confirmed Reject/Rollback에서 확정된 적 없는 ID는 Ledger에 넣지 않는다.
- 성공 Transaction에서 생성 후 삭제된 ID 역시 최초 Kind와 함께 Ledger에 남아야 한다(AC-05).
- Cascade 또는 Merge로 삭제된 Entity의 Ledger entry를 제거하지 않는다.
- Full Graph payload의 활성 목록만으로 과거 할당 여부를 추론하지 않는다. Partial Graph 또는 읽기 전용 Client는 미관찰 ID가 never allocated인지 retired인지 판단할 수 없다.
- 권위 상태를 복원할 때 원본 ID 비재사용을 계속 보장해야 한다. Ledger의 단순 만료/삭제를 허용하지 않는다.
- 다른 allocation strategy(예: 제한된 ID namespace의 단조 발급기)는 동등한 보장을 증명하고 별도 format capability를 제공할 때만 허용한다. 초기 explicit-v1에서 임의 ID를 정확하게 처리한다.

검증된 Checkpoint에 누락된 과거 ID가 없다는 사실은 snapshot bytes만으로 증명할 수 없다. 따라서 신뢰된 생성/보관 경로, 권위 Revision 및 복원 정책이 필요하다.

<a id="if-9"></a>
## 9. IF-09 — Full Graph, Partial Graph and Partial View

### 9.1. Scope and completeness

**권장 결정 IF-09.** 원본 Graph ID와 관찰 Revision을 유지하면서 payload의 범위와 정보 완전성을 분명히 기록한다. Partially loaded graph를 독립 논리 Graph로 취급하지 않는다.

| Representation | Records | Endpoints | Scope |
|---|---|---|---|
| fullGraph | 모든 활성 Entity의 전체 attrs | 전체 closure | full |
| partialGraph | 포함된 Entity의 전체 attrs | 재귀 endpoint-closed | scoped |
| partialView | 허용된 Entity/필드의 일부 관찰값 | 누락/unknown 가능 | scoped |
| checkpoint | 전체 활성 상태 + 권위 정보 | 전체 closure | full |

Full Graph/Checkpoint의 scope는 정확히 `{"kind":"full"}`이다. `full`은 부분 권한 범위 전체가 아니라 원본 논리 Graph 전체를 뜻한다. 권한상 일부만 제공 가능한 경우 partialGraph/view이어야 한다.

Partial Graph/View scope의 exact shape:

```json
{
  "kind":"scoped",
  "scopeId":"Q-LTT-2026",
  "scopeVersion":"7",
  "coverage":"complete"
}
```

`scopeId` 및 `scopeVersion`은 권위 있는 조회 계약 및 권한 문맥을 식별하는 non-empty opaque String이다. `coverage`는 `complete` 또는 `incomplete`이다. complete는 해당 scope의 열거 범위가 다 포함되었다는 권위 발행자의 주장이지 전체 원본 Graph 존재/부재의 증명은 아니다. Partial View는 열거 coverage가 complete여도 individual fields가 unknown일 수 있다. scope descriptor는 권한 token 또는 인증 수단이 아니며, 내부 정책/금지된 Entity ID를 노출할 필요가 없다. Scope 조건이 같은 이름으로 바뀌어도 version을 변경하며 권한 철회는 graph Revision과 별개로 작동한다.

**P4-06 구현 주석:** [query codec](P4_QUERY_IMPLEMENTATION_kr.md#sec-closure)은 Full Graph, Partial Graph 및 Partial View의 exact grammar, structural gate, typed registry resolution을 지원한다. 기존 P2 및 P4-05 codec의 지원 범위는 유지한다. scoped decode는 권위 등록이나 checkpoint/restore가 아니며 Domain 위반 및 Unknown은 별도 report에서 확인한다.

### 9.2. Partial Graph closure

선택된 ID 집합을 $Y$라고 하자. 포함된 Edge의 모든 끝점을 반복적으로 추가하는 최소 고정점을 계산한다.

$$
Y_{k+1}=Y_k\cup
\{s(e),t(e):e\in E\cap Y_k\},\qquad
\operatorname{Cl}_G(Y)=\bigcup_{k\geq0}Y_k.
$$

유한 Graph에서는 수렴한다. 다른 인접 Edge 또는 주변 관계는 자동으로 포함하지 않는다.

```mermaid
flowchart LR
    Q["Selected League relation E002"] --> E["Endpoint E001: Match Edge"]
    Q --> L["Endpoint L001"]
    E --> A["Endpoint T001"]
    E --> B["Endpoint T002"]
    X["Other adjacent edge<br/>not selected"] 
    style Q fill:#dbeafe,stroke:#648dc0
    style E fill:#dcfce7,stroke:#65a77b
    style L fill:#dcfce7,stroke:#65a77b
    style A fill:#dcfce7,stroke:#65a77b
    style B fill:#dcfce7,stroke:#65a77b
```

*그림 10. 선택된 Edge-to-Edge의 재귀 closure. 별도 인접 Edge는 closure만으로 자동 포함되지 않는다.*

Partial Graph는 일반 Entity Record 문법을 그대로 사용하며 내부 관계의 구조적 무결성은 반드시 성립한다. 권한 없는 끝점 또는 전체 Attribute가 필요한 Entity를 누설해 closure를 완성하지 않는다. 권한 제한 Scope로 명시적으로 좁히거나 Partial View로 표현하거나 거부한다. `coverage` 완전성은 실제 제한 범위에 대해 정확해야 한다.

### 9.3. Partial View record

Partial View에서는 Entity ID와 Kind 자체를 공개할 권한이 있을 때만 record를 반환한다. 정확한 shape:

| Field | Rule |
|---|---|
| id, kind | Required, regular ID / Kind semantics |
| attrs | Required encoded Map of observable attrs only |
| attrsCompleteness | Required `complete` or `partial` |
| src, dst | Vertex 금지; Edge는 각각 known authorized ID일 때만 포함 |
| other | Forbidden |

```json
{
  "id":"P001",
  "kind":"vertex",
  "attrs":{"name":"Moon"},
  "attrsCompleteness":"partial"
}
```

```json
{
  "id":"E001",
  "kind":"edge",
  "src":"P001",
  "attrs":{},
  "attrsCompleteness":"partial"
}
```

두 번째 예시의 dst는 미확인 또는 비공개이다. 가짜 Vertex, null endpoint나 placeholder ID를 임의로 넣지 않는다. 관찰된 endpoint ID는 허용된 정보이고 View 내 record가 없을 수 있다. attrsCompleteness가 partial인 경우 누락 key의 부재를 확정할 수 없다. 해당 사유나 숨겨진 key 목록을 누설할 필요가 없다.

```mermaid
flowchart TD
    A["Authoritative full entity record"] --> P["Partial Graph<br/>complete attrs + closure"]
    A --> V["Partial View<br/>authorized projection"]
    V --> U["Unobserved field: Unknown"]
    P --> C["Locally valid structure<br/>global constraints may be Unknown"]
    style U fill:#fef3c7,stroke:#ca8a04
```

*그림 11. 정규 Partial Graph는 전체 Attribute와 closure를 유지하고, View는 정보 부족을 명시한다.*

어느 payload에서도 원본에서 빠진 ID를 삭제된 것으로 해석하지 않는다. 완전한 Full Graph와 활성 ID absence를 구별하고, Ledger가 없는 경우에는 retired 여부를 단정하지 않는다. Mutation은 별도 명시 요청으로 권위 있는 처리 주체가 검증한다.

### 9.4. Complete examples: scope and projection

다음 Partial Graph는 SPORTS-001에서 League A 관계 E003을 선택했을 때의 예시이다. E003의 끝점 E001과 L001, E001의 끝점 P001 및 S001만 포함한다. `coverage`는 해당 발행 scope 계약 기준이다.

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"SPORTS-001",
  "revision":"25",
  "payloadKind":"partialGraph",
  "domainSchema":null,
  "scope":{"kind":"scoped","scopeId":"LEAGUE-A",
           "scopeVersion":"1","coverage":"complete"},
  "entities":[
    {"id":"P001","kind":"vertex","attrs":{"type":"Player","name":"Moon"}},
    {"id":"S001","kind":"vertex","attrs":{"type":"Sport","name":"Tennis"}},
    {"id":"L001","kind":"vertex","attrs":{"type":"League","name":"Tennis League A"}},
    {"id":"E001","kind":"edge","src":"P001","dst":"S001",
     "attrs":{"type":"Plays","rating":4}},
    {"id":"E003","kind":"edge","src":"E001","dst":"L001",
     "attrs":{"type":"ParticipatesIn","rankingPoint":1200}}
  ]
}
```

다음은 같은 원본 Graph의 다른 권한 Scope에서 일부 관찰값만 반환하는 예시이다. `attrsCompleteness:partial`이므로 다른 사용자 Attribute에 대한 부재를 확정하지 않는다.

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"SPORTS-001",
  "revision":"25",
  "payloadKind":"partialView",
  "domainSchema":null,
  "scope":{"kind":"scoped","scopeId":"PUBLIC-NAMES",
           "scopeVersion":"3","coverage":"complete"},
  "entities":[
    {"id":"P001","kind":"vertex","attrs":{"name":"Moon"},
     "attrsCompleteness":"partial"}
  ]
}
```



<a id="if-10"></a>
## 10. IF-10 — Graph Delta Representation

### 10.1. Delta is a committed transition, not mutation request

**권장 결정 IF-10.** Delta는 권위 Graph의 확정 상태 간 명시적 변경 정보이다. Client의 Pending Mutation Request와 다르며 권위 Actor의 승인이나 요청 deduplication을 대신하지 않는다.

$$
\operatorname{Apply}(R_i,\Delta_{i,j})\equiv R_j.
$$

$R_i,R_j$는 같은 Graph와 동일한 representation scope 조건에서 관찰된 확정 상태이다.

```mermaid
flowchart LR
    B["Graph G001<br/>Revision 12"] --> D["Committed Delta<br/>base 12 / target 13"]
    D --> T["Revision 13"]
    M["Pending client mutation"] --> S["Authority validation"]
    S --> D
    style T fill:#dcfce7,stroke:#65a77b
    style M fill:#fef3c7,stroke:#ca8a04
```

*그림 12. 권위에서 확정된 Delta와 Client 변경 요청을 구별한다. 적용 전에 정확한 base Revision을 확인한다.*

Delta Envelope의 공통 `revision`은 target이다. 추가 필드:

| Field | Required semantics |
|---|---|
| baseRevision | exact committed base token; must differ from revision |
| targetKind | fullGraph, partialGraph, partialView, checkpoint |
| deltaId | non-empty opaque String; 발행자가 해당 Graph/target scope 및 Version에서 고유하게 지정 |
| changes | 명시적 ID별 변경 record의 배열 |
| ledgerAdds, revisionIssuer | checkpoint Delta에서만 둘 다 필수 |

Format/Profile/Schema 및 scope id/version이 base와 target에서 동일해야 한다. Scoped coverage까지 동일해야 한다. 범위/권한/Schema/Profile/coverage가 변하면 v1에서 새 일관된 snapshot을 받아 교체한다. 여러 Revision을 하나의 Delta에 합칠 수 있고 target을 숫자로 비교하지 않는다. 원본 Revision이 바뀌었으나 해당 관찰 scope의 논리 내용이 바뀌지 않으면 changes의 빈 배열을 허용한다. 권위 checkpoint에서는 Ledger-only 변화도 별개로 포함할 수 있다.

### 10.2. Change grammar

모든 change record가 영향을 주는 ID는 `record.id` 또는 `id`로 얻는다. 같은 Delta에서 같은 ID가 두 번 등장하면 Reject한다. Changes는 순차 공개되는 command log가 아니라 최종 상태로의 정규화된 명시 차이 집합이다. 전체 후보에 적용한 뒤 검증한다. 공통 값 grammar와 exact field를 지킨다.

| Change shape | Full/Checkpoint | Scoped | Meaning |
|---|---|---|---|
| `{"op":"add","record":Record}` | Yes | Yes* | 원본 신규 생성 및 대상에 추가 |
| `{"op":"replace","record":Record}` | Yes | Yes | 동일 id/kind 전체 관찰 record 교체 |
| `{"op":"delete","id":"E001"}` | Yes | Yes* | 원본에서 실제 삭제됨 |
| `{"op":"enterScope","record":Record}` | No | Yes | 범위 포함 |
| `{"op":"leaveScope","id":"E001"}` | No | Yes | 범위 제외; 삭제 단정 금지 |

*Scoped add/delete는 원본 생성/삭제 사실을 공개할 수 있고 그 사실이 확인된 경우에만 허용한다. 그렇지 않으면 enterScope/leaveScope를 사용한다. Partial View Record는 `9.3 문법을 사용한다. 다른 target의 Record는 정규 Entity Record이다. `replace`는 전체 record replacement이므로 이전 View에서 보이던 필드가 새 record에서 빠질 수 있다. 이때 원본 Attribute 삭제로 해석하지 않는다.

Receiver precondition: add/enter는 대상 로컬 표현에 ID가 없어야 하고, replace/delete/leave는 있어야 한다; replace는 id/kind를 유지한다. Full/Checkpoint에서 endpoint가 전환된 record는 권위에 의해 확정된 관계 변경을 의미한다. 해당 적용 Capability 및 구조적 계약을 지원해야 하며, payload 형식만으로 변경 권한이 생기지 않는다. Delta의 적용은 API의 일반 Add 또는 Update를 순차 호출하는 것과 다르므로 단일 중간 상태마다 외부에 공개하지 않는다.

초기 v1은 명시적 동일 과거 Entity 복원(DP-38)의 별도 `restore` change를 정의하지 않는다. 해당 기능이 활성화된 권위에서 과거 retired ID가 재활성화되는 전이는 일반 `add`로 둔갑시키지 않고 새 검증된 snapshot/checkpoint를 사용하거나 다음 version의 명시 복원 contract를 정의한다. (Scoped enterScope는 관찰 범위 변화이지 원본 ID 할당이 아니다.)

### 10.3. Full delta example

아래 payload는 `1.2 Full Graph의 E001에 종목별 points를 추가하는 확정 변경 예이다.

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"G001",
  "revision":"13",
  "payloadKind":"delta",
  "domainSchema":null,
  "scope":{"kind":"full"},
  "baseRevision":"12",
  "targetKind":"fullGraph",
  "deltaId":"D-12-13",
  "changes":[
    {"op":"replace",
     "record":{"id":"E001","kind":"edge","src":"P001","dst":"C001",
     "attrs":{"type":"MemberOf","points":1200}}}
  ]
}
```

### 10.4. Scoped changes and deletion

```mermaid
flowchart TD
    S["Player within League scope"] --> Q{"Player absent from new scope"}
    Q -->|Actually deleted; authorized| D["delete"]
    Q -->|No longer selected or not disclosed| L["leaveScope"]
    D --> U["Remove local record with related scope changes"]
    L --> U
    L --> X["Do not retire original ID"]
    style L fill:#fef3c7,stroke:#ca8a04
    style X fill:#dcfce7,stroke:#65a77b
```

*그림 13. 범위 이탈을 원본 Entity 삭제로 해석하지 않는다. 정보를 노출할 수 없는 경우 범위 변화만 전달한다.*

Full Delta는 삭제된 Entity와 Cascade로 제거된 Edge를 모두 명시해야 한다. Receiver는 누락된 Edge를 임의 삭제하여 그 메시지를 성공으로 보정하지 않는다. Full 최종 상태가 closure를 위반하면 Reject한다. Exact Cascade가 원본 요청에 해당하는지는 권위 Mutation 검증 및 History에서 확인한다. Scoped Delta도 모든 필요한 scope/closure 변화를 함께 적용하고 최종 부분 Graph를 검증한다.

### 10.5. Checkpoint delta, retry and failure

Checkpoint Delta에는 `ledgerAdds`를 Ledger entry 배열로 필수 포함하고 target `revisionIssuer`를 포함한다. Ledger의 기존 entry는 제거 또는 수정하지 않는다. 신규 active record의 ID는 기존 A에 없고 ledgerAdds에 필수 존재하며 최초 Kind와 일치해야 한다. 신규 retired ID(예: 한 Transaction 안에서 생성 후 삭제) 역시 ledgerAdds에 포함할 수 있다. 이미 retired였던 ID를 신규 add하는 Delta는 Reject. Base와 변경분을 합친 후 target checkpoint에 대한 모든 조건을 검증한다.

Receiver는 Graph ID, base Revision, 권위 scope, version을 검사하고 모든 내용을 isolated candidate에 적용한다. 임의 수정으로 conflict를 해결하지 않는다. Same deltaId의 재전송은 해당 신뢰된 Delta가 이미 적용되었다고 기록되어 있고 동일 내용/ID 계약이 확인되는 경우 기존 결과를 재사용할 수 있다. 이미 target Revision을 갖고 있으나 해당 메시지 적용 여부를 모르는 경우 단순히 재적용하지 않는다. 발행자 확인, 누락 Delta 연쇄 또는 snapshot으로 재동기화한다. 같은 deltaId가 다른 내용이면 Reject. Request deduplication과 Delta 적용 기록은 서로 별개의 계약이다.

Checkpoint v1의 권위 Delta는 `11에서 정의한 capabilities 빈 배열인 초기 지원 범위로 제한한다. Request history, 권한 및 Audit state 관련 보호/복원 metadata가 있는 Authority는 해당 확장 format이 정의되기 전에는 이 Delta를 완전한 지속성 복제 수단으로 사용하지 않는다.

### 10.6. Checkpoint Delta example: ledger-only change

`11.2 Checkpoint의 Revision 13에서 새로운 Vertex ID X900을 Transaction 내부에 생성한 후 삭제하고 같은 Transaction을 성공적으로 확정했다고 가정한다. 최종 활성 Record는 그대로지만 Ledger 및 Revision은 변경되었다(AC-05/06).

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"G001",
  "revision":"14",
  "payloadKind":"delta",
  "domainSchema":null,
  "scope":{"kind":"full"},
  "baseRevision":"13",
  "targetKind":"checkpoint",
  "deltaId":"D-13-14",
  "changes":[],
  "ledgerAdds":[{"id":"X900","kind":"vertex"}],
  "revisionIssuer":{"strategy":"local-counter-v1","next":"15"}
}
```

적용 후 X900은 Retired ID이며 새 Entity에 재할당할 수 없다. 일반 Full Graph 표현의 Delta에서는 이 authority-only 정보를 교환하지 않는다. 따라서 활성 record 수준에서는 changes가 비어 있어도 동일 원본 Graph의 새로운 확정 Revision으로 갱신될 수 있다. Counter를 사용하는 checkpoint delta에서 target revision은 base보다 커야 하고 새 next가 base next보다 커야 한다. 이 숫자 관계는 해당 전략 내부에서만 검사한다.



<a id="if-11"></a>
## 11. IF-11 — Checkpoint and Restoration

### 11.1. Read-only exchange versus authority

**권장 결정 IF-11.** Full Graph는 같은 Graph ID의 모든 활성 Record를 교환하는 완전한 관찰 표현이다. Checkpoint는 이 정보와 함께 권위 재개에 필요한 ID 이력 및 Revision 발급기 보장 정보를 담는다. 일반 import가 독립적으로 동일 Graph ID의 쓰기 권위를 생성하는 방식은 금지한다.

```mermaid
flowchart TD
    F["Full Graph payload"] --> R["Read-only graph representation"]
    R -->|Explicit fork| N["New graph ID<br/>independent authority"]
    K["Checkpoint payload"] --> V{"Validated and authorized recovery?"}
    V -->|Yes| A["Resume same graph authority"]
    V -->|No| X["Reject"]
    style A fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 14. 관찰용 Full Graph, 독립 Fork 및 권위 복원은 서로 다른 연산이다.*

### 11.2. Checkpoint shape and Revision issuer

초기 Checkpoint의 논리 상태:

$$
K=(g,r,G,\Sigma,A,I,C),
$$

$I$는 Revision 발급기의 복원 가능한 상태이며 $C$는 복원에 필요한 선언 Capability 정보이다. 모든 공통 필드와 정규 `entities`, `allocationLedger`, `revisionIssuer`, `capabilities`를 사용한다.

다음은 완전한 Checkpoint 예제.

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"G001",
  "revision":"13",
  "payloadKind":"checkpoint",
  "domainSchema":null,
  "scope":{"kind":"full"},
  "entities":[
    {"id":"P001","kind":"vertex","attrs":{"name":"Moon"}},
    {"id":"C001","kind":"vertex","attrs":{"name":"Tennis Club"}},
    {"id":"E001","kind":"edge","src":"P001","dst":"C001",
     "attrs":{"type":"MemberOf","points":1200}}
  ],
  "allocationLedger":{
    "strategy":"explicit-v1",
    "entries":[
      {"id":"P001","kind":"vertex"},
      {"id":"C001","kind":"vertex"},
      {"id":"E001","kind":"edge"},
      {"id":"P999","kind":"vertex"}
    ]
  },
  "revisionIssuer":{"strategy":"local-counter-v1","next":"14"},
  "capabilities":[]
}
```

`local-counter-v1`은 AC-06의 초기 신규 권위 Graph에 사용하는 counter 전략이다. `revision`과 `next`는 정규 nonnegative decimal String(선행 0은 0 자체 제외 금지)으로 해석하고 해당 발급기 안에서만 arbitrary-precision 정수로 비교한다. `next`가 `revision`보다 커야 한다. 발급기는 이후 같은 Graph에서 확정된 token을 재발급하지 않는 권위를 보장해야 하며, checkpoint delta의 next 역시 base issuer보다 작을 수 없고 target보다 커야 한다. 외부 일반 Revision 처리에는 이 규칙을 확장해 적용하지 않는다. 다른 opaque token 전략은 확장 checkpoint codec과 유일성 보장 계약이 있을 때만 지원한다.

`capabilities`는 복원에 별도 state가 요구되는 활성 운영 Capability ID 목록이다. v1의 initial-authority profile은 빈 배열을 요구한다. 이는 structuralProfile/valueProfile 등 공통 필드에 선언된 기본 기능이 없다는 뜻이 아니다. Request execution history를 요구하는 분산 요청 처리, durable audit policy 등 확장 Capability가 활성인 권위는 빈 배열인 것으로 위장하여 교환/복원할 수 없다. 해당 state의 format 확장은 P6/P7에 정의한다. 이후 버전은 Capability와 대응 state를 필수로 검증해야 한다.

### 11.3. Trust boundary

```mermaid
flowchart TD
    K["Stored checkpoint"] --> V["Validate format, state, ledger, schema"]
    V --> A["Verify authority and durable revision continuity"]
    A --> Q{"Safe to resume?"}
    Q -->|Yes| R["Rebuild indexes and publish authority"]
    Q -->|No| X["Keep unavailable / reject"]
    style R fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 15. Checkpoint의 구조가 유효하다는 사실만으로 쓰기 권한이 생성되지 않는다. 권위의 연속성을 확인해야 한다.*

- Restore는 Graph ID와 그 Revision, 활성 Record, Ledger, Schema 및 선언 지원 state를 유지한다. 새 Graph 생성 API로 위장하지 않는다.
- 오래된 Checkpoint를 현재 같은 Graph ID의 새 authority로 그대로 복원하면 이후 확정 ID와 Revision이 재발급될 수 있다. 따라서 최신 확정 권위 상태를 증명할 수 있을 때만 직접 resume한다. 낡은 baseline이면 확인된 확정 Delta/저널 및 최신 Ledger로 replay하거나 명시적 복구 정책을 따른다. 과거 상태를 활성화하는 compensation은 새 Revision으로 처리한다. 불확실하면 Reject 또는 복구 대기 상태를 유지한다.
- 동일 Graph ID의 독립 writable branch를 생성하지 않는다. 독립 branch/fork는 새 Graph ID를 발급하고 해당 Graph의 ID 공간 및 Ledger를 새로 구성한다. Fork에 포함된 현재 활성 ID를 그대로 쓰는 경우는 독립 Graph의 신규 할당이며 원본 retired Ledger 전체를 무조건 복사해야 하는 것은 아니다. 명시 mapping/reconciliation 및 authorization은 별도 Fork 계약에서 정한다.
- Allocation Ledger는 필수. Request Execution History는 DP-36 지원 시 필수이며 State History/Audit는 별도 선택 기능이다.
- 물리 DB에서 원자 commit과 장애 복구를 보장하는 방법은 DP-35의 Storage Adapter 설계에 속한다. JSON checkpoint는 필요한 상태 의미를 기술할 뿐 DB transaction 자체를 구현하지 않는다.

<a id="if-12"></a>
## 12. IF-12 — Serialization, Deserialization and Validation

### 12.1. Lexical and structural validation

**권장 결정 IF-12.** strict decode, isolated candidate validation, atomic publish를 적용한다. 입력 형식이 잘못된 경우 손실을 감춘 정상 Graph 생성이나 자동 데이터 수정은 금지한다.

UTF-8 JSON byte stream을 기본으로 하며 BOM, 잘못된 UTF-8 및 unpaired surrogate를 Reject한다. JSON object의 중복 key는 escape 해석 후 정확한 Unicode key 기준으로 모든 위치에서 Reject한다. 예: `"a"`와 `"\u0061"`는 같은 key이다. Host parser가 마지막 값을 덮어쓰도록 방치하지 않는다. Bare numeric Value 검증은 lexical token으로 수행한다. 태그 shape, string bounds 및 모든 필수/금지 필드를 검사한다.

```mermaid
flowchart TD
    I["UTF-8 JSON bytes"] --> L["Lexical validation<br/>tokens, duplicates, Unicode"]
    L --> M["Envelope + supported versions"]
    M --> R["Decode records and values"]
    R --> G["Collect IDs; link endpoints; check invariants"]
    G --> S["Applicable schema / scope / ledger"]
    S --> Q{"Accepted?"}
    Q -->|Yes| P["Build derived indexes; publish"]
    Q -->|No| X["Reject; no state change"]
    style P fill:#dcfce7,stroke:#65a77b
    style X fill:#fee2e2,stroke:#dc2626
```

*그림 16. Parsing과 Graph의 논리 공리 검증은 분리한다. Entity 순서와 무관하게 전체 후보를 검증한다.*

### 12.2. Validator contract

1. Decode strict UTF-8/JSON syntax 및 lexical duplicate key/number token.
2. Check format/version, kind 및 receiver의 지원 Profile.
3. Validate common metadata, exact field grammar, Schema reference 및 scope 형태. Payload kind를 변경해서 맞추지 않는다.
4. Decode Attribute values, ID/Kind 및 Record 중복 검증. 활성 Record와 Ledger/Delta 각각의 고유성 검증.
5. Build complete ID table. 지원되는 구조 Profile, closure, endpoint reference, Edge dependency DAG(필요 시), Edge content duplicate를 확인.
6. Resolve Schema 및 적용 scope. 완전한 Graph/Checkpoint의 Domain 검증 및 Ledger state validation incl. revision issuer. 부분 범위의 global checks는 Unknown.
7. Delta가 적용되는 경우 base identity/revision/scope를 권위 경계에서 확인하고 isolated candidate의 target 조건을 확인.
8. 파생 FE/BE, attribute index 등을 원본 Record에서 복원. 기존 authority state를 수정하기 전 완전한 validation 성공을 확인하고 원자적으로 publish.

실행 순서는 구현 자유가 있지만 일부 상태 공개, 불완전 성공, 비지원 Profile 강등은 허용되지 않는다. 구현은 지원 범위를 명시하고 입력 크기, Entity 수, 최대 JSON depth, 재귀 budget 등에 resource limit을 둘 수 있다. 제한 초과로 중단하면 성공 payload로 반환하지 않는다. 제한 값은 각 구현 환경에 문서화하며, 논리적으로 허용되는 데이터 자체와 구분한다.

### 12.3. Errors and outcomes

API Contract AC-11의 공통 오류 code를 재사용한다. 개별 decoder diagnostic의 상세 문구 및 offset은 인터페이스의 별도 안전한 정보이며 공통 논리 결과 code와 구별한다. 다중 오류의 우선순위는 API의 grouped error precedence를 보존한다. 이 표는 대표 단일 위반에 대한 mapping이다.

| Condition | Outcome / error |
|---|---|
| Invalid UTF-8, JSON, duplicate key, missing/extra field | INVALID_PAYLOAD |
| Invalid wire id syntax / structure | INVALID_ID (well-formed record field); INVALID_PAYLOAD (wrong shape) |
| Unsupported formatVersion, profile, schema codec | UNSUPPORTED_FEATURE |
| Unknown/ill-shaped tag or invalid lexical token | INVALID_PAYLOAD |
| Invalid portable decoded value | INVALID_ATTRIBUTE_VALUE |
| Duplicate local Entity ID in snapshot | INVALID_PAYLOAD (malformed snapshot; not Add request) |
| Duplicate semantic Edge content | DUPLICATE_EDGE |
| Missing endpoint in closed representation | INVALID_ENDPOINT |
| Ledger missing entry / wrong kind / invalid issuer | INVALID_PAYLOAD |
| No rights to expose or restore authority | AUTHORIZATION_DENIED or scope-appropriate non-disclosing error |
| Exact base revision mismatch | REVISION_CONFLICT |
| Wrong scope for operation requiring full state | SCOPE_INCOMPLETE |
| Partial global validation unobservable | Validation Unknown; not Accepted authority |
| Remote commit acknowledgement unavailable | Commit Outcome Unknown; not definite Reject |

Validation failure leaves any existing committed state unchanged. Authority access checks may precede informative error details to preserve DP-37 non-disclosure. Resource limit refusal is a safe failure (initial INVALID_PAYLOAD if input exceeds documented decoder limit; separate diagnostic), not a claim of mathematical invalidity. `deserialize` does not issue new Entity IDs or advance Revision. Error and outcome carriers remain governed by API Contract; this format does not define HTTP status or network synchronization protocol.

<a id="if-13"></a>
## 13. Python, JavaScript, MongoDB 변환 설계

### 13.1. Mapping table

이 절은 물리 구현 권장 방식이며 Canonical JSON 자체와 분리한다. 특히 MongoDB Layout B/C 선택은 실제 workload 및 benchmark 이후 확정한다.

| Logical data | Python memory | JavaScript memory | DB adapter |
|---|---|---|---|
| GraphId / EntityId | str | string | exact string |
| Entity records | Map/dict, immutable snapshots | Map, immutable snapshots | logical record fields |
| Integer | safe int | safe Number | safe integer-preserving value |
| Float64 | finite float | finite Number / explicit wrapper | finite binary64 or exact encoded bits |
| DateTime | timezone-aware datetime | Date / immutable equivalent | UTC ms instant or tagged data |
| Map | safe string-keyed dict | Map or safe data object | recursively reversible encoding |
| Edge endpoints | ID String | ID String | local ID String |
| Ledger | id-kind registry | id-kind registry (authority only) | dedicated authoritative store or embedded state |

Native DB field names and host object property semantics need not match all allowed AGraph keys. An adapter may **store encoded Attribute values as data**: for example Map uses arrays of [key, encoded value] in the physical DB layout. The key itself is a value, not interpolated into a path expression. The layout must be reversible, preserve equality and not reinterpret reserved tags. Native optimized projections/indexes are derived; their exact design and query plans are adapter responsibilities. No automatic coercion of timestamps, JSON null, arbitrary big integers, or foreign-key scalars into logical Edge references.

### 13.2. Layout B and C

```mermaid
flowchart TB
    C["Common canonical entity list"] --> B["Layout B<br/>vertices collection + edges collection"]
    C --> U["Layout C<br/>unified entities collection"]
    B --> A["One logical Graph ID / shared ID namespace"]
    U --> A
    A --> L["Ledger + atomic state contract"]
    style A fill:#dcfce7,stroke:#65a77b
```

*그림 17. Canonical 표현은 하나지만 MongoDB 물리 Layout은 둘 다 허용한다. 동일 그래프 내 Vertex/Edge ID 공간을 분리해서는 안 된다.*

물리적인 DB ID는 AGraph의 logical entity ID와 반드시 같을 필요가 없다. DB 내부 key가 전체 Record를 유일하게 식별하도록 Graph ID와 Entity ID를 함께 관리한다. 단일 Collection/복수 Collection 여부와 상관없이 공통 ID 공간, semantic duplicate Edge 검사, Cascade deletion, Graph/Schema/Revision/Ledger의 원자성을 보장해야 한다. 여러 Club/League의 공유 Player는 같은 Sports Graph 내 하나의 논리 Entity가 될 수 있다.

Physical read/write 성능 때문에 index를 사용하더라도 index는 파생구조다. Base relation을 삭제하거나 수정하지 않고도 cache rebuild가 가능해야 한다. Authority persistence는 기존 DP-35대로 관리하며 DB transaction과 memory publish 순서, commit unknown handling은 후속 Adapter contract에서 검증한다.

### 13.3. Memory-only core

SOCS의 Python memory-only AGraph가 MongoDB나 JSON parser에 의존할 필요는 없다. Adapter/Codec 모듈은 순수 logical state와 명시된 snapshot API를 이용한다. Core의 성능 최적화를 위해 직접 변환을 제공할 수 있지만 결과는 공통 logical/Codec contract와 동일한 의미를 유지해야 한다.

<a id="if-14"></a>
## 14. GetRankPoint 통합 예제

다종목 Sports Graph에서 한 선수의 종목별 활동을 Edge로 만들고 League별 Ranking Point를 별도의 관계 Attribute에 저장한다. 아래는 실제 회원 정보가 아니라 설명용 가상 데이터다.

```mermaid
flowchart LR
    E1["E001 Plays"] -->|src| P((P001))
    E1 -->|dst| T((Tennis))
    E2["E002 Plays"] -->|src| P
    E2 -->|dst| B((Pickleball))
    E1 -->|E003| L1((League A))
    E2 -->|E004| L2((League B))
    style E1 fill:#dcfce7,stroke:#65a77b
    style E2 fill:#dbeafe,stroke:#648dc0
```

*그림 18. 동일 Player의 종목/League별 관계를 별도 Edge Entity로 표현한다. E001/E002는 각각 Edge Entity이고 src/dst 화살표는 구조적 참조이며 별도 AGraph Edge가 아니다.*

다음은 완전한 wire payload이다.

```json
{
  "format":"agraph-json",
  "formatVersion":"1.0",
  "valueProfile":"portable-v1",
  "structuralProfile":"initial-general",
  "graphId":"SPORTS-001",
  "revision":"25",
  "payloadKind":"fullGraph",
  "domainSchema":null,
  "scope":{"kind":"full"},
  "entities":[
    {"id":"P001","kind":"vertex",
     "attrs":{"type":"Player","name":"Moon"}},
    {"id":"S001","kind":"vertex",
     "attrs":{"type":"Sport","name":"Tennis"}},
    {"id":"S002","kind":"vertex",
     "attrs":{"type":"Sport","name":"Pickleball"}},
    {"id":"L001","kind":"vertex",
     "attrs":{"type":"League","name":"Tennis League A"}},
    {"id":"L002","kind":"vertex",
     "attrs":{"type":"League","name":"Pickleball League B"}},
    {"id":"E001","kind":"edge","src":"P001","dst":"S001",
     "attrs":{"type":"Plays","rating":4}},
    {"id":"E002","kind":"edge","src":"P001","dst":"S002",
     "attrs":{"type":"Plays",
              "rating":{"$agraph":"float64","bits":"400c000000000000"}}},
    {"id":"E003","kind":"edge","src":"E001","dst":"L001",
     "attrs":{"type":"ParticipatesIn","rankingPoint":1200}},
    {"id":"E004","kind":"edge","src":"E002","dst":"L002",
     "attrs":{"type":"ParticipatesIn","rankingPoint":900}}
  ]
}
```

여기서 3.5는 `400c000000000000`으로 정확하게 encode한다. 종목별 관계를 선수의 Attribute에 숨기지 않으며 RankingPoint는 각각의 League 관계에 귀속된다. 한 League의 ranking update는 다른 종목 관계의 Attribute를 자동 변경하지 않는다. 실제 GetRankPoint의 복식, 경기, Rating Engine 및 권한 관련 Domain Schema는 추후 설계한다.

Python/JS에 Decode한 후 E001/E002는 Vertex-like Entity endpoint가 되는 Edge로 접근할 수 있다. MongoDB Layout B 또는 C에서도 동일한 ID와 논리 관계를 보존한다. Client가 L001의 Partial Graph만 요청하면 E003의 끝점 E001, L001 및 E001의 끝점 P001, S001을 재귀 추가할 수 있다. 다른 League와의 관계는 선택되지 않았으면 불필요하게 제공하지 않는다.

<a id="if-15"></a>
## 15. Conformance and Implementation Scope

### 15.1. Required Phase 2 minimum

| Capability | Initial implementation priority |
|---|---|
| UTF-8 JSON parsing with lexical checks | required |
| portable-v1 encode/decode values | required |
| Full Graph untyped, supported structural profiles | required |
| Read-only Full Graph import/export | required |
| Exact error outcomes and round-trip | required |
| Checkpoint explicit-v1 / local-counter-v1 | format defined; authority persistence P5, optional memory test |
| Partial Graph / View | format defined; P4 capability |
| Delta full / scoped / checkpoint | format defined; implementation P4-P6 depending use |
| Schema DSL / typed resolver | reference shape defined; P4 |
| Request History extensions / auth / recovery | P6-P7; not claimed supported by wire 1.0 alone |
| Runtime value codecs (SOCS) | separate survey and extension |

P2 구현에서는 위 initial minimum과 read-only checkpoint 검증/round-trip까지 수행했다. Checkpoint decode는 권위를 생성하지 않으며 writable restore를 P5로 남긴다. 로컬 codec resource limit은 UTF-8 4 MiB 및 container depth 64다.

이는 DP-16에 따라 실제 필요에 맞춰 단계적으로 구현하기 위한 경계이다. Graph 생성과 API mutation이 동일한 논리 검증을 유지하는지 먼저 확인하고 Codec을 연결한다. 지원하지 않는 payload는 묵시적으로 읽어 성공한 것으로 보고하지 않는다.

### 15.2. Test fixture proposals

Round-trip contract는 원본 Byte string의 재출력을 강제하지 않는다.

$$
\operatorname{Decode}_{P}(\operatorname{Encode}_{J}(G))
\equiv G,\qquad
\operatorname{Decode}_{J}(\operatorname{Encode}_{P}(G))
\equiv G.
$$

```mermaid
flowchart TD
    F["Shared logical fixtures + bad wire inputs"] --> P["Python encoder / decoder"]
    F --> J["JavaScript encoder / decoder"]
    P --> C["Cross-language round trip"]
    J --> C
    C --> R["Compare IDs, values, edges, metadata, outcomes"]
    style R fill:#dcfce7,stroke:#65a77b
```

*그림 19. 공통 Fixture로 양방향 round-trip과 Reject semantics를 검증한다. 동일 바이트 출력보다 의미 보존을 우선한다.*

| Fixture | Expected behavior |
|---|---|
| IF-T01 | Full Graph example with out-of-order records accepted; GraphId/revision preserved |
| IF-T02 | unknown envelope field or wrong formatVersion rejected appropriately |
| IF-T03 | same id in vertex and edge list rejected |
| IF-T04 | vertex src/dst forbidden; missing edge endpoint rejected |
| IF-T05 | Edge-to-Edge accepted in initial-general; cyclic Edge dependency rejected |
| IF-T06 | independent Graph ID spaces remain distinct |
| IF-T07 | ID "1" vs non-string 1 rejected; Unicode no implicit normalization |
| IF-T08 | duplicate JSON key and escaped duplicate key rejected, including nested Map |
| IF-T09 | reserved $agraph Map escaped; nested tag-map preserves all user keys |
| IF-T10 | __proto__ Map data preserved; no prototype side effect |
| IF-T11 | Boolean, null, String and missing key remain distinct |
| IF-T12 | 10 and 10.0 normalized; duplicate Edge after normalization rejected |
| IF-T13 | tagged 0.1, 1.5, max finite, subnormal round-trip exact |
| IF-T14 | unsafe raw integer, bare decimal/exponent, invalid hex, NaN/Infinity rejected |
| IF-T15 | DateTime UTC range/boundary/invalid date/precision tests |
| IF-T16 | schema null accepted; unsupported typed reference cannot claim valid authority |
| IF-T17 | checkpoint ledger missing live ID or kind mismatch rejected |
| IF-T18 | retired ID persists through restore; Rollback-only ID not allocated |
| IF-T19 | full import cannot become writable authority automatically |
| IF-T20 | partial graph recursive closure, no implicit neighborhood expansion |
| IF-T21 | scoped coverage and partial view fields unknown, no fake entity creation |
| IF-T22 | Delta wrong graph/base/scope rejected; target state atomic |
| IF-T23 | scoped leaveScope does not retire ID or trigger authority deletion |
| IF-T24 | full Cascade delta missing dependent edge rejected if closure invalid |
| IF-T25 | checkpoint delta records transient committed allocations; ledger-only change retained |
| IF-T26 | old checkpoint cannot silently resume same graph authority; incompatible issuer rejected |
| IF-T27 | capability state needed but omitted cannot be treated as supported restore |
| IF-T28 | mixed list/map/date/float conversion Python–JS in both directions |
| IF-T29 | unsupported runtime type, cyclic Attribute container, resource limit fail safely |
| IF-T30 | known exact Delta replay no double apply; different delta content with same ID rejected |

이 표는 테스트 요구이지 실행 결과가 아니다. Codec과 Runner의 실제 구현 후 각 항목에 PASS/FAIL/N/A/NOT RUN을 기록한다. Canonical Byte 비교는 현재 요구하지 않는다. Metadata나 ID allocator의 state preservation, Schema evaluation 및 실제 MongoDB adapter에 대한 integration test는 Capability 지원 시 추가한다.

<a id="if-16"></a>
## 16. 결정 Register 및 Review Checklist

다음은 모든 IF 항목에 대한 권장 정책이다. 이 표에서는 특정 결정에 대한 사용자 승인이 완료되었다고 표시하지 않는다.

| Decision | Recommendation | Basis |
|---|---|---|
| IF-01 | Unified JSON envelope, semantic canonicalization | DP-33; AC-14 |
| IF-02 | Common Entity Record, src/dst local IDs, strict fields | DP-01/09/18; AC-01/02 |
| IF-03 | Graph-local exact String; qualified input pair; explicit Migration | DP-02/20/32; AC-02/03 |
| IF-04 | Portable Value, reserved $agraph tag and Map escape | DP-14/23/24; AC-10 |
| IF-05 | Bare safe integer; exact non-safe-integral or nonintegral Float64 bit tag | DP-14/23; AC-10 |
| IF-06 | Tagged UTC DateTime; fixed millisecond form | DP-14; AC-10 |
| IF-07 | Required nullable Schema reference, supported definition/registry | DP-25/27; AC-14 |
| IF-08 | Explicit allocation ledger storing all committed ID/kind | DP-11/20/21; AC-03/05 |
| IF-09 | Distinguish full/partial/view; versioned scope; Unknown | DP-12/30/31/37; AC-04/08 |
| IF-10 | Committed delta with exact base, explicit typed changes and scope | DP-29/32/36; AC-06/13 |
| IF-11 | Full exchange distinct from authority checkpoint with issuer and ledger | DP-20/32/35/38; AC-14 |
| IF-12 | Strict parser, candidate validation and atomic publication | DP-34/37; AC-11/15 |

### 16.1. 사용자 검토 시 우선 확인할 설계 선택

1. **Float64의 Wire 형식.** 사람이 읽기 쉬운 decimal 대신 16자리 bit tag를 택했다. 값 자체의 정확성과 두 언어의 일관성을 우선했다. 일반 3.5 등의 값도 tag를 쓰므로 JSON을 직접 읽을 때 다소 불편할 수 있다. UI 디버거는 수치로 표시할 수 있다.
2. **엄격한 bare numeric grammar.** JSON 10.0이라는 wire token은 Reject하되 API에서 입장한 10.0은 encoder가 10으로 정상 정규화한다. 외부 JSON import converter는 분리한다.
3. **Scope 버전 변경 시 새 snapshot.** 복잡한 authorization/scope transition delta는 초기 grammar에서 지원하지 않고 scope version 변경 후 전체 해당 범위를 다시 읽는다.
4. **Checkpoint 발급기.** 초기 explicit-v1 Ledger와 local-counter-v1를 사용한다. 다른 ID 및 Revision 보장 전략의 복원은 extension format이 필요하다.
5. **Schema 및 확장 state.** Schema 자체의 DSL, Request execution metadata, optional History/Audit codec은 후속 사양에 맡긴다. 해당 기능이 없는 것으로 위장해 권위를 복원하지 않는다.
6. **Graph boundary.** 여러 Sport의 공유 선수는 같은 Sports Graph로 모델링하는 것을 권장한다. 독서/다른 취미를 다른 Graph에 둘 수 있으며 cross-graph edge 또는 숨겨진 Attribute reference를 허용하지 않는다.
7. **Strict format evolution.** unknown field를 silently ignore하지 않는다. 새 기능은 명시된 format/capability와 migration으로 도입.
8. **Delta.** confirmed state change set으로 적용하며 mutation request나 replay of user operations와 혼동하지 않는다. 동일 과거 Entity의 명시 복원 change는 후속 기능으로 둔다.

### 16.2. 다음 단계

- 이 문서에 대한 사용자 review 및 feedback 후 IF 정책과 version baseline 확정.
- 공통 Fixture의 실행 문법, expected state/outcome normalization 및 Python/JS Runner 계약 작성.
- SOCS Attribute Runtime Value survey; 필요한 extension/ownership semantics 조사.
- P1 공통 memory-only Core, P2 Portable Codec, P3 SOCS integration 뒤 선택 Capability 및 Persistence 구현.

<a id="if-17"></a>
## 17. 근거 및 범위

- [FORMAL_MODEL.md](https://chatgpt.com/library?file_id=libfile_636c982430b48191a2566654ef22063f&account_id=personal), v1.0.1: 5장 Portable Value, 6.3~6.4 Partial Graph/closure, 9장 Identity/equality, 10.3~10.4 Canonical/Interchange 및 checkpoint, 13~16장 Persistence / Sync / Authorization / Recovery.
- [DESIGN_PRINCIPLES.md](https://chatgpt.com/library?file_id=libfile_e89f885bb7808191afb7b8232750e078&account_id=personal), v1.0.1: 특히 DP-14/20/23/24/30/32~38.
- [API_CONTRACT.md](https://chatgpt.com/library?file_id=libfile_e94b9bbdc7608191872872734323a8f3&account_id=personal), v0.1.0: AC-01~15, 3장 공통 타입, 4장 연산 결과, 11장 오류, 13장 Portable Interchange/Storage.
- [AGRAPH_IMPLEMENTATION_PLAN_kr.md](https://chatgpt.com/library?file_id=libfile_533656266ed8819191c53ab543acd3f2&account_id=personal): 단계별 구현 방향.

이 초안은 기존 세 명세의 논리 원칙을 유지하며, 최근 논의한 논리 Graph scope와 다종목 Sports Graph 모델을 예제로 포함하였다. Wire-level 규칙과 그림을 구체화했으나 기존 코드에 변경을 가하거나 실제 DB Migration을 수행하지 않았다. Schema DSL, Runtime Profile 확장, 분산 Request protocol, 권한 계약의 구현 문법, byte-level signing/canonicalization은 각각 후속 사양의 책임이다.

<a id="if-index"></a>
## 주제 색인 (Index)

| Term | Section |
|---|---|
| Allocation Ledger / Retired ID | [IF-08](#if-8), [IF-11](#if-11) |
| Attribute Values / Map Escape | [IF-04](#if-4) |
| Authorization / Unknown | [IF-09](#if-9), [IF-12](#if-12) |
| Canonical Representation / Envelope | [IF-01](#if-1) |
| Checkpoint / Recovery / Fork | [IF-11](#if-11) |
| Conformance / Fixtures | [15](#if-15) |
| DateTime | [IF-06](#if-6) |
| Delta / EnterScope / LeaveScope | [IF-10](#if-10) |
| Edge-to-Edge / Entity Record | [IF-02](#if-2) |
| Entity Identity / Qualified ID | [IF-03](#if-3) |
| Errors / Validation | [IF-12](#if-12) |
| Float64 / Numeric Equality | [IF-05](#if-5) |
| GetRankPoint / Sports Graph | [14](#if-14) |
| Graph Scope / Partial View | [IF-03](#if-3), [IF-09](#if-9) |
| Ledger / Provisional ID | [IF-08](#if-8) |
| MongoDB Layout B/C | [13](#if-13) |
| Revision / Version | [IF-01](#if-1), [IF-10](#if-10), [IF-11](#if-11) |
| Runtime Profile / Migration | [IF-04](#if-4), [13](#if-13) |
| Schema reference | [IF-07](#if-7) |
| Serialization / Deserialization | [IF-12](#if-12) |
| User review / IF decisions | [16](#if-16) |

