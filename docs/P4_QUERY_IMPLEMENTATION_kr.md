# Phase 4 — P4-06 Partial Graph, Query & Traversal / P4-07 통합 검증

**기준:** 2026-12-29 · phase-4 · P4-05 `5254da0` 이후 구현. 본 문서는 DP-30/31, IF-09, SS-11 및 AC-08/09에 대한 초기 실행 Binding이다. 기존 Formal Model의 규범과 P1/P2/P4-01~05 공통 fixture는 그대로 보존한다.

## 목차

1. [읽기 전용 계층](#sec-observation)
2. [Endpoint Closure 및 Wire](#sec-closure)
3. [Partial View 및 세 값의 의미](#sec-view)
4. [Query와 Traversal](#sec-traversal)
5. [Schema의 부분 검증](#sec-validation)
6. [GetRankPoint 예제](#sec-domain)
7. [API 및 구현 제한](#sec-api)
8. [통합 검증](#sec-gate)

<a id="sec-observation"></a>
## 1. 동일 Entity 모델, 분리된 권위

새 모듈은 Python `python/query.py`, JavaScript `javascript/query.mjs`이다. `capture_query(graph)` / `captureQuery(graph)`는 확정 local AGraph 또는 TransactionalGraph의 단일 Revision을 읽기 전용 QuerySnapshot으로 포착한다. Open Transaction의 후보는 확정 결과로 포착할 수 없다. 기존 AGraph 및 TransactionalGraph의 API와 P2/P4-05 Codec의 외부 계약을 유지한다.

```mermaid
flowchart LR
  G["Committed AGraph / TransactionalGraph<br/>Graph ID + Revision + Schema + Ledger"] -->|"capture (readonly)"| Q["QuerySnapshot<br/>Full Graph"]
  Q -->|"extract_subgraph"| H["Partial Graph<br/>Full records + closure + scope"]
  Q -->|"project_view"| V["Partial View<br/>Explicit observed fields + scope"]
  H -->|agraph-json| J["JavaScript QuerySnapshot"]
  V -->|agraph-json| J
  J -.->|"Explicit request, later server enforcement"| G
```

*그림 1. 권위 있는 Memory와 Client Memory는 같은 Entity 의미를 공유하지만 쓰기 권한, ID Ledger, 전체 정보의 소유권은 동일하지 않다.*

QuerySnapshot의 공개 결과는 detached value이다. 반환된 record, nested attrs, Date, scope 등을 수정해도 Snapshot과 원본은 바뀌지 않는다. Snapshot을 AGraph 권위로 등록하거나 P2 Checkpoint로 승격하지 않는다. `decode_query`는 strict P2 lexical/value gate와 P4-05의 exact schema resolution을 사용한다. 하나의 명시 Revision을 유지하며 여러 Revision의 record를 자동 결합하지 않는다.

<a id="sec-closure"></a>
## 2. Endpoint Closure 및 Wire

선택된 Entity 집합을 $S$라 하고 원본 Entity 집합을 $X$라 할 때 필요한 Closure는

$$
C_0=S,\quad C_{k+1}=C_k\cup s(E\cap C_k)\cup t(E\cap C_k),\quad C^*(S)=\lim_{k\to\infty} C_k.
$$

Worklist와 visited set으로 계산한다. 선택 Edge만 따라가므로 다른 인접 Edge를 추가하지 않는다. 전체 attrs, ID, Kind, src/dst를 원본 그대로 포함한다. Query 결과에 Closure를 적용하는 것은 Reachability를 바꾸는 일이 아니다.

```mermaid
flowchart LR
  D(("D")) --> M["meta: Edge"] --> E["e1: Edge"]
  A(("A")) --> E --> B(("B"))
  A -.-> U["other (not selected)"] -.-> D
  classDef selected fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef required fill:#dcfce7,stroke:#15803d,color:#14532d
  classDef omitted fill:#f1f5f9,stroke:#94a3b8,stroke-dasharray:4 3
  class M selected
  class D,E,A,B required
  class U omitted
```

*그림 2. meta를 선택하면 D, e1, A, B가 필수다. A에 인접한 다른 관계 other는 선택하지 않았으므로 포함되지 않는다. 이 그림의 화살표는 Edge를 중간 상자로 표시한 incidence 관계이다.*

예를 들어 `extract_subgraph(["meta"], scope_id="Q", scope_version="2")`는 A, B, D, e1, meta의 정확한 Record를 반환한다. 두 Vertex만 선택하면 둘 사이 모든 Edge를 포함하지 않는다.

IF-09 `partialGraph`와 `partialView`는 기존 `agraph-json/1.0`의 동일 metadata를 사용한다. `scope = {"kind":"scoped","scopeId":"Q","scopeVersion":"2","coverage":"complete"}`에서 complete는 선정된 scope 전체 열거를 뜻하며, 원본 전체 및 임의의 다른 Query의 completeness를 뜻하지 않는다. 이번 full-authority 기반 extraction/projection은 명시 선택 목록 전체를 열거할 때만 이 값을 발행한다. 외부에서 읽은 incomplete scope도 보존한다. 현재 부분 표현에서 새로운 scope 완전성을 발행하거나 전체 Graph로 확대하는 operation은 SCOPE_INCOMPLETE로 Reject한다.

`partialGraph`는 모든 endpoint와 기본 structural profile, duplicate edge, Edge dependency DAG를 엄격히 검사한다. private untyped Core projection은 검증용으로만 사용하며 외부에 Full Graph로 반환하지 않는다. `partialView`는 별도 shape이며 known endpoint/profile contradictions, known duplicate complete edges, known dependency cycles를 거부한다. 누락 endpoint는 그대로 미관찰 정보이며 임의 placeholder를 만들지 않는다.

Schema ref가 존재하면 exact registry 또는 명시 trusted embedded definition으로 resolve해야 한다. ref/definition conflict는 Reject한다. 부분 Graph/View의 구조와 wire가 적합하더라도 Schema report가 Invalid/Unknown일 수 있으므로 decode 후 명시 `validate_schema()`로 확인한다. 이 결과는 권위 Graph의 valid 인증이 아니다. Typed full는 기존 P4-05와 마찬가지로 전체 Domain 검증을 통과해야 한다. Checkpoint/Delta는 query codec 대상이 아니다.

<a id="sec-view"></a>
## 3. Partial View와 정보 부족

```mermaid
flowchart TB
  A["Full record: P001<br/>names, nativeLanguage, active"] --> P["Partial Graph record<br/>all attributes"]
  A --> V["Partial View record<br/>names only; attrsCompleteness=partial"]
  P --> N["Missing key on complete record → absent"]
  V --> U["Unseen key on projected record → unknown"]
  V --> Y["Observed name → present"]
```

*그림 3. Attribute의 부분 Projection은 정상 Entity Record인 것처럼 보이면 안 된다. 관측된 null도 present 값이다.*

| 관측 대상 | Present | Absent | Unknown |
|---|---|---|---|
| Full Graph ID | 알려진 Entity | 유효 ID가 현재 Full Graph에 없음 | 해당 없음 |
| Partial Graph/View ID | 알려진 Entity | 확정할 수 없음 | 미관찰 ID |
| 완전 Attribute Map | key에 값 존재 (null 포함) | key 없음 | 해당 없음 |
| Partial attrs | 관찰된 key의 값 | 단정 불가 | 미관찰 key |

Lookup은 `{"status":"present","entity":...}`, `{"status":"absent"}`, `{"status":"unknown"}` 중 하나를 반환한다. Attribute 조회 역시 status를 반환한다. Null은 value가 실제 null인 present이다. ID absence는 Never allocated 또는 Retired의 판정이 아니다.

`project_view`는 full snapshot에서 허용할 ID, 전체 top-level Attribute 값 및 필요한 경우 src/dst 필드만 명시적으로 선택하는 trusted-local projection helper다. nested 값의 부분 redaction은 구현하지 않는다. 목록에 없는 Attribute 또는 endpoint를 추가하지 않으며 attrsCompleteness를 항상 partial로 표시하여 원본의 미공개 key 존재 여부를 추론할 근거를 주지 않는다. 단, 호출자에게 주어진 ID를 열거할 권한을 확인하는 기능은 없다. **DP-37 Authorization 구현 전에는 이 API를 불신 네트워크 요청에 그대로 노출하지 않는다.**

<a id="sec-traversal"></a>
## 4. Query와 Traversal

초기 filter는 AC-09의 `kind`, `attrsEq`, `hasAttrs`, `missingAttrs` AND 조합이다. Type은 attrsEq에 포함하고 10/10.0 및 Portable Value 동등성을 P1과 같이 처리한다. 부분 View의 조건 판단은 true/false/unknown을 구별하며 false인 항이 있으면 전체 AND는 false, 그렇지 않고 Unknown 항이 있으면 Unknown이다. `select` 반환은 일치한 Record 배열과 판단하지 못한 관측 ID 배열(unknownIds)이다. 미관찰 ID는 열거하지 않는다. arbitrary predicate code는 지원하지 않는다.

모든 Entity ID 목록은 Unicode scalar order를 적용한다. `adjacency`는 동일 Edge ID 또는 상대 Entity ID를 deduplicate하고 edgeFilter/entityFilter를 별도로 적용한다. `inspect_endpoints`는 도달한 Edge의 원래 src/dst를 명시적으로 읽는 별도 연산이다. View에서는 현재 adjacency/traversal/endpoint inspection을 지원하지 않는다(UNSUPPORTED_FEATURE); 부분 Graph에서는 관찰된 연결만 결과에 포함하며 원본에 대한 completeness는 incomplete이다.

```mermaid
flowchart LR
  D(("D")) -->|"meta"| E["e1 (Entity position)"]
  A(("A")) -->|"e1"| B(("B"))
  E -. "explicit inspectEndpoints" .-> A
  E -. "explicit inspectEndpoints" .-> B
```

*그림 4. D에서 meta 관계를 따라 도달한 e1은 하나의 Entity 위치이다. e1의 실제 Source A/Destination B로 자동 이동하지 않는다.*

각 hop은 direction(out/in/both), edgeFilter, entityFilter를 명시한다. start에는 별도 filter를 강제하지 않고 도착 Entity마다 해당 hop의 filter를 적용한다. mode=exact는 지정된 hop 수로 끝난 Path만, within은 길이 0부터 지정된 모든 prefix를 포함한다. 각 Path가 실제 통과한 Edge ID와 방향을 보존한다.

| Policy | Entity 위치의 반복 | 통과 Edge의 반복 |
|---|---|---|
| walk | 허용 | 허용 |
| trail | 허용 | 금지 |
| simplePath | 금지 | 금지 |

Both 방향의 Self-loop는 adjacency 집합에는 한 번 포함하고, walk에는 out/in 방향의 두 관찰 순회로 구별한다. 별개의 Parallel Edge로 동일한 B에 도달하면 reachedIds에는 B가 한 번이고 paths에는 두 통과 Edge가 각각 남는다. Exact hop에서 동일 위치가 다시 등장할 수 있으므로 전체 visited vertex로 오답을 만들지 않는다. 초기 열거는 hop별 adjacency cache와 명시 path state를 사용한다. 32-hop, 100,000 matching expansion의 local 상한을 초과하면 UNSUPPORTED_FEATURE로 실패하고 결과를 잘라 성공으로 반환하지 않는다. 대규모 reachability/shortest path, ordering/pagination, 집계 DSL 등은 후속 최적화 대상이다.

<a id="sec-validation"></a>
## 5. Schema의 부분 검증

원본의 같은 Revision에서 확인된 count $n_H$는 원본 count $n_G$의 하한이다. 관련 전체 incidence의 증명을 지원하지 않는 이 초기 binding은

$$
n_H\le n_G\le\infty.
$$

$[l,u]$의 cardinality에서는 minStatus = valid iff $n_H\ge l$, maxStatus = invalid iff 유한 $u$와 $n_H>u$이다. finite max의 충족을 부분 정보로 확정하지 않고 max가 null(제한 없음)이면 valid이다. 해당 Type/방향/Edge count 또는 distinct Entity count의 관찰값만 이용하고, projected View에서는 count에 필요한 관계 및 Type이 알려진 만큼만 사용한다.

```mermaid
flowchart TD
  F["SinglesMatch: exactly two distinct Players"] --> A["One known → min unknown / max unknown"]
  F --> B["Two known → min valid / max unknown"]
  F --> C["Three known → max invalid"]
  A --> U["Overall Unknown"]
  B --> U
  C --> I["Overall Invalid"]
```

*그림 5. Complete scope는 해당 cardinality 관계 전체의 completeness 증명이 아니다. 일부로 보이는 수를 전체 count로 단정하지 않는다.*

Full typed snapshot은 valid/invalid를 계산한다. Scoped Schema report는 알려진 Type 오류, 완전 record의 required 누락, 관측 값 제약, 가능한 endpoint Type pair 배제, 관측 최대 count 초과 및 pairMultiplicity 위반이 있으면 invalid이다. 없으면 global 원본 status는 unknown이다. View에서 알 수 없는 Type이나 누락 Attribute는 위반 단정 근거가 아니다. View에 관측된 nested Value는 전체 top-level value로 취급한다. 원본/subset 및 scope 발행자의 신뢰·진위는 아직 인증하지 않는다. 보고서에 schema ref/context, issues 및 cardinalityBounds(known minimum/maximum status)를 함께 제공한다. 별도 incidence-completeness proof는 P5/6의 저장소+조회 계약이 필요할 때 확장한다.

<a id="sec-domain"></a>
## 6. GetRankPoint synthetic demo-2

단식 경기에서는 Player가 PlayedIn Edge로 SinglesMatch에 연결되고 점수는 PlayedIn attrs.scores에 저장한다.

```mermaid
flowchart LR
  P1["P001"] -->|"E010: [6,4,6]"| M["M001 SinglesMatch"]
  P2["P002"] -->|"E011: [3,6,2]"| M
  M -->|"E012 MatchIn"| L["L001"]
```

*그림 6. P001의 단식 경기와 상대 선수 Query: out PlayedIn → in PlayedIn. P001 자신은 결과에서 명시 제외할 수 있다.*

복식은 Player와 Match의 직접 score 관계가 아니라 Team의 PlayedIn에 팀별 score를 유지한다.

```mermaid
flowchart LR
  P1["P001"] -->|"E018"| T1["T001"]
  P2["P002"] -->|"E019"| T1
  P3["P003"] -->|"E020"| T2["T002"]
  P4["P004"] -->|"E021"| T2
  T1 -->|"E022: [6,6]"| M["M002 DoublesMatch"]
  T2 -->|"E023: [4,3]"| M
```

*그림 7. 복식은 4 Players, 2 Team Entities, 1 Match와 6 Edge로 조회 결과를 구성할 수 있다. MatchIn 등 추가 관계는 필요할 때만 선택한다.*

실제 합의된 demo-2 (38 Entity)의 typed Full Graph를 두 runtime의 실제 Transaction에서 commit하여 capture했다. 단식 결과 7 Entity와 복식 core 결과 13 Entity를 정확한 원본 record로 검증한다. 다국어 names와 점수의 배열을 보존한다. Player의 종목별 league 참여 E008도 Plays Edge E001을 끝점으로 갖는 경우 recursive closure로 5개 Entity를 정확히 읽는다. 실제 운영 경기의 score 계산, ranking 업데이트, 경기 업무 규칙 및 SQL migration은 P6 대상이다.

<a id="sec-api"></a>
## 7. API Binding 및 구현 경계

| Python | JavaScript | 의미 |
|---|---|---|
| capture_query(graph) | captureQuery(graph) | 확정 local full snapshot |
| decode_query(text, registry=...) | decodeQuery(text, {registry}) | full/partial graph/view strict read |
| snapshot.to_json() | snapshot.toJSONText() | detached observation wire |
| snapshot.context, .entities | 동일 | snapshot metadata 및 detached records |
| lookup(key), attribute(key,name) | 동일 | Present/Absent/Unknown |
| select(filter) | 동일 | matches + unknownIds |
| adjacency(key,direction,edge_filter=...,entity_filter=...) | adjacency(key,direction,{edgeFilter,entityFilter}) | edgeIds, neighborIds |
| inspect_endpoints(key) | inspectEndpoints(key) | explicit endpoints |
| traverse(start,hops,policy=...,mode=...) | traverse(start,hops,{policy,mode}) | paths + reachedIds + traversedEdgeIds |
| extract_subgraph(keys,scope_id=...,scope_version=...) | extractSubgraph(keys,{scopeId,scopeVersion}) | minimal endpoint closure |
| project_view(fields,scope_id=...,scope_version=...) | projectView(fields,{scopeId,scopeVersion}) | explicit field selection |
| validate_schema() | validateSchema() | exact pinned schema report |

```python
from query import decode_query

q = decode_query(demo_json, registry=registry)
hops = [
    {"direction": "out", "edgeFilter": {"attrsEq": {"type": "PlayedIn"}},
     "entityFilter": {"attrsEq": {"type": "SinglesMatch"}}},
    {"direction": "in", "edgeFilter": {"attrsEq": {"type": "PlayedIn"}}}
]
result = q.traverse("P001", hops)["value"]
opponents = set(result["reachedIds"]) - {"P001"}
partial = q.extract_subgraph(["E010", "E011", "E012"],
                             scope_id="singles", scope_version="1")
assert partial.lookup("P003")["value"]["status"] == "unknown"
```

```javascript
import {decodeQuery} from "./javascript/query.mjs";
const partial = decodeQuery(singlesJson, {registry});
console.assert(partial.lookup("P003").value.status === "unknown");
const report = partial.validateSchema();
console.assert(report.status === "unknown");
```

Read results retain graphId, revision, scope, payloadKind, domainSchema, completeness. Scope complete is not original query complete. A valid foreign qualified ID is CROSS_GRAPH_REFERENCE; nonexistent starts in full/partial are respectively ENTITY_NOT_FOUND/SCOPE_INCOMPLETE. Unsupported view traversal, checkpoints and delta are explicitly rejected. Typed full, untyped full and partial representations are not implicitly convertible to authority. No exported mutators in QuerySnapshot. P1/P2 and typed interchange remain separate APIs (using the existing wire gates internally).

<a id="sec-gate"></a>
## 8. P4-07 통합 검증

```powershell
python -B tests/phase4/run_phase4.py --output phase4-evidence
```

호출자에게는 Python 3.12+와 Node 24가 필요하다. 하나의 script에서 P1, P2, P4-01~03, P4-04, P4-05, P4-06의 실제 runner를 모두 실행한다. 각 gate의 exit code와 보고서, 기대 수량, 실행 전/후 source hash를 확인하며 실패 시 nonzero를 반환한다. 최신 결과는 [RUN-009](TEST_REPORT.md#run-009)와 [P4 통합 검증](../tests/phase4/README.md)을 참고한다. 원래 conformance 기대값을 새 코드에 맞춰 수정하지 않았다.

**현재 구현 경계:** P4 초기 reference scope의 구현 및 적합성 검증이다. 372개 전체 이론/응용 항목, SOCS, MongoDB 레이아웃 B/C, durable restore, protocol Delta 및 synchronization, ACL/인가, history/recovery, 실제 Browser/Windows, 대규모 성능, 도메인 Ranking과 규칙을 검증한 것이 아니다. 다음은 P5 MongoDB Storage Adapter. P3 SOCS 통합은 사용자 결정으로 계속 보류한다.
