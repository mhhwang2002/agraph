# AGraph — Existing Implementation Review & Implementation Plan

**Status:** Implementation proposal for discussion (not a revision of the normative model)  
**Specification:** AGraph v1.0.1 (v1.0 mathematical model, DP-16 amended)  
**Date:** 2026-12-27  
**Scope:** Python (SOCS), JavaScript (agraph), shared contracts and tests, subsequent MongoDB/GetRankPoint integration.

## 1. 결론

기존 두 코드의 좋은 개념을 살리되 API 호환성 자체를 목표로 하지 않는다. **하나의 명세, 두 언어 구현, 하나의 공통 검증 데이터**를 만들고, 기존 SOCS는 별도의 응용 Regression으로 보호한다. 장기적으로 AGraph는 SOCS로부터 독립된 라이브러리가 된다.

JavaScript의 공통 Entity 저장 방식과 명시적 Edge ID는 신규 모델의 좋은 출발점이다. Python의 명확한 Edge 객체, 양방향 adjacency, 필터 기반 조회와 Vertex-only 알고리즘도 가치가 있다. 그러나 두 코드 모두 기존 구조를 그대로 합치는 방식으로는 새 공리(특히 ID 생애주기, Edge 내용 유일성, 제어된 Mutation, Cascade 및 값 동등성)를 만족하지 못한다. 신규 Core를 명세 중심으로 작게 다시 설계하고 기존 알고리즘과 응용 코드에서 검증된 부분을 옮기는 것을 권고한다.

## 2. 검토 근거와 범위

### 2.1. 기준 버전

| 대상 | 확인 기준 |
|---|---|
| AGraph Formal Model | v1.0.1, FORMAL_MODEL.md, 저장 파일 version 33 |
| Design Principles | v1.0.1, DESIGN_PRINCIPLES.md, 저장 파일 version 31 |
| SOCS | main, commit [a7392d1e3b7437c3336d696929bdb447e937d90a](https://github.com/mhhwang2002/SOCS/commit/a7392d1e3b7437c3336d696929bdb447e937d90a) |
| JavaScript | master, commit [d1999c8ccb66894c82d6b4be66196b15ab6ff486](https://github.com/mhhwang2002/agraph/commit/d1999c8ccb66894c82d6b4be66196b15ab6ff486) (package.json v2.1.3) |

SOCS의 refactor/optimizer-architecture 브랜치에서도 agraph.py, attributes.py, test_agraph.py의 blob SHA가 main과 일치하지만 decision_tree.py는 다르다. 이번 호출부 검토는 main을 기준으로 한다. 실제 구현 착수 전에 사용할 SOCS 브랜치를 명시적으로 결정하고 해당 브랜치 전체 Regression을 확보해야 한다.

### 2.2. 읽은 소스

- Python: [agraph.py](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/graph/agraph.py), [attributes.py](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/graph/attributes.py), [pyproject.toml](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/pyproject.toml).
- Python callers: DEVSph.py, DEVSPetriNet.py, decision_tree.py, validators.py, examples/AGVSystem/agv_devs.py (아래 링크 참조).
- Python tests: tests/graph/test_agraph.py (20개 test 함수), tests/tree/test_decision_tree.py (19개), tests/tree/test_decision_tree_validator.py (12개).
- JavaScript: [AGraph.js](https://github.com/mhhwang2002/agraph/blob/d1999c8ccb66894c82d6b4be66196b15ab6ff486/AGraph.js), README.md, package.json, examples/usingAGraph.js, test/testGraph1_BasicAPIs.js, testGraph2_EdgeSource.js, testGraph3_EdgeScripts.js, testGraph4_FileIO.js (4개 파일, 49개 it 선언).
- 검색을 통해 발견된 파일을 직접 읽은 정적 분석이며 전체 Repository의 모든 간접 호출 경로를 분석한 것은 아니다. GetRankPoint Repository 조회는 404를 반환했으므로 실제 SQL Schema, Ranking 알고리즘 및 Migration은 아직 분석하지 않았다.
- 로컬 복사본에서 Python/Node의 작은 직접 재현 실험을 했다. pytest, mocha, chai가 설치되지 않은 환경이라 원래의 전체 테스트를 실행하지 않았다. 이 문서는 Conformance PASS 또는 전체 Regression PASS를 주장하지 않는다. GitHub 코드나 브랜치를 변경하지 않았다.

## 3. 기존 메모리 구조

### 3.1. Python — 현재

```mermaid
flowchart TD
    G[AGraph] --> V["V: vertex key → AttrDict"]
    G --> E["E: src → list of Edge objects"]
    G --> B["BE: dst → list of Edge objects"]
    E --> O["Edge(src, dst, attrs)"]
    B --> O
```

- `Edge`는 dataclass(eq=False)이다. 객체 identity로 Edge를 구별하고 E, BE가 동일 Edge 객체를 참조한다.
- Vertex key는 임의의 hashable Python 값이다. Edge에 Core 차원의 logical ID가 없다.
- add_edge의 src/dst는 V에 등록된 Vertex만 허용한다.
- Edge 필터, out_edges/in_edges, distinct out_vertices/in_vertices, Vertex 삭제 시 직접 incident Edge 삭제가 이미 구현되어 있다. Self-loop도 처리한다.
- AttrDict는 편리한 dict/attribute 접근을 제공하지만 반환 객체의 직접 변경, 중첩 alias 및 Edge src/dst 변경을 막지 않는다. 동일 내용 Edge도 허용한다.
- Graph ID, revision, ID allocation history, schema, 공통 codec, transaction, persistence가 Core에 구현되어 있지 않다.

### 3.2. JavaScript — 현재

```mermaid
flowchart TD
    G[AGraph] --> VE["VE: id → entity object"]
    G --> FE["FE: src id → [edge id]"]
    G --> BE["BE: dst id → [edge id]"]
    VE --> R["Entity attributes + configurable id/src/dst keys"]
```

- Vertex와 Edge가 공통 VE 공간에 들어가고 Edge ID를 명시적으로 부여한다. Edge의 src/dst에 기존 Edge를 지정할 수 있다. testGraph2_EdgeSource.js에 실제 예제가 있다.
- 구조적 Kind를 src/dst 속성 존재 여부로 유추한다. addVtx는 중복 key를 덮어쓰며, addEdge는 동일 ID만 검사하고 동일 내용은 거부하지 않는다.
- 일반 Object key에는 문자열 강제 변환 및 prototype 관련 문제가 있다. addEdge의 attrs 안에 전달된 구조 key와 실제 index가 불일치할 수 있다. 기존 배열에서 `id in array`는 값 membership 검사가 아니다.
- removeEntity는 삭제 옵션이 기본적으로 Cascade가 아니며, 인접 Edge를 직접 제거해도 반대편의 FE/BE 및 재귀 의존 Edge가 정리되지 않는다.
- File IO는 Graph 객체 전체를 JSON.stringify/parse 후 Object.assign 한다. 파생 index 재구축이나 검증이 없고, 함수 등 Runtime 값이 조용히 누락될 수 있다.
- package.json의 entry point는 소문자 agraph.js인데 확인된 파일은 AGraph.js다. 케이스 민감 환경에서 package 로딩을 검증해야 한다. `npm test`가 `mocha || true`라 실패를 성공 종료 코드로 숨긴다.

### 3.3. 명세 대비 핵심 Gap (정적 분석)

| 계약 | Python | JavaScript | 조치 |
|---|---|---|---|
| DP-01/02/09/11: 공통 ID·Kind·끝점 | Edge 논리 ID 없음, Vertex-only | 공통 VE, 4종 끝점 가능성; 구조 필드 변경/덮어쓰기 가능 | 공통 Record, immutable id/kind, 모든 끝점 검증 |
| DP-10/12/17: index/closure/profile | E/BE 공유 객체, Vertex loop 가능 | FE/BE, 기존 Edge 참조 가능; 직접 변경/삭제 후 불일치 | 원본 incidence에서 index 유도, Initial General DAG 검증 |
| DP-18/19/23: 내용 유일성 | 중복 수용, Python == 사용 | 중복 수용, 구조 키 혼재 | 공유 Value Equivalence, semantic duplicate index, 원자 Reject |
| DP-20/21/32: ID·revision | 삭제 후 key 재사용 가능, Edge ID 없음 | 삭제 후 key 재사용 가능, Graph ID 없음 | allocation ledger, UUID v4 후보·충돌 확인, Graph ID/revision |
| DP-22: Cascade | Vertex의 직접 incident Edge 처리 | 선택적 단일 단계 삭제, stale index | Entity 기준 최소 재귀 closure 후 원자 적용 |
| DP-14/24/34: 값과 Mutation | 객체/callback, nested alias | 객체/callback, live reference | Portable/Runtime 분리, controlled mutation, no hidden references |
| DP-31: Query | Vertex-only, 필터/neighbor 있음 | Entity selection/filter/adjacency 있음 | 공통 query 의미 및 읽기 전용 결과, Path Edge ID |
| DP-25~30: Schema/transaction/partial | 미구현 | 미구현 | 독립 capability 단계 |
| DP-03~08/33/35~38: 표현·저장·분산 | 공통 codec 없음 | 단순 파일 I/O | 공통 wire, Adapter, OCC, auth, history 단계 |
| DP-16/34: 검증 | 기존 pytest 테스트 있음 | 기존 Mocha 테스트 있음, 실패 exit masking | shared fixture + 별도 SOCS Regression gate |

### 3.4. 직접 재현한 문제

아래는 로컬 복사본의 실제 실행 결과이다. 새 명세를 구현한 결과가 아니다.

| 실험 | Python | JavaScript |
|---|---|---|
| A→B cost=10 및 cost=10.0 등록 | 둘 다 등록됨 | 둘 다 등록됨 |
| E를 source로 하는 Edge 등록 | KeyError | 정상 등록 |
| 삭제한 Vertex ID 재등록 | 성공 | 성공 |
| A 삭제, e=A→B 및 h=e→C | Vertex incident 삭제는 성공, Edge endpoint 자체 미지원 | h가 살아남고 B의 BE에 삭제된 e/f가 남음 |
| 중첩 Attribute 입력을 외부에서 변경 | Graph 값 10→99 변경됨 | 소스상 shallow copy/live reference |
| 숫자 1에 Boolean true Query | 일치하는 것으로 처리됨 | 별도 공통 의미 비교 계약 없음 |
| 기존 Edge ID로 addVtx | 해당 ID 공간 자체 없음 | Kind가 Vertex로 바뀌고 FE에 이전 Edge ID가 남음 |
| attrs가 Edge의 src를 덮어씀 | 별도 구조 필드지만 직접 mutable | 실제 src=b인데 FE[a]에 등록 |
| 숫자 key 1과 문자열 key "1" | 본 경우에는 원래 Python에서 구분 | VE key 하나로 덮어씀 |
| unknown ID / prototype key | 일반 KeyError 계약 | unknown scalar ID TypeError, toString이 등록된 것처럼 처리됨 |

재현은 라이브러리 기능의 국소 확인이며 모든 입력 경계에 대한 테스트가 아니다.

## 4. SOCS에 대한 영향 분석 — 주요 위험

| 호출부 | 실제 현재 사용 | 변경 방안·Regression 기준 |
|---|---|---|
| [DecisionTree](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/tree/decision_tree.py) | AGraph 상속, V 직접 접근, snapshot·decision 객체를 attrs에 저장, node_id와 attrs.edge_id를 별도 증가시킴, `item is edge` membership | composition 권고, 안정적 Edge ID로 전환. 노드/Edge 번호 충돌 없이 명시 대응, 도메인 번호 보존. add_child 원자성, root/leaf 제약, parent/path/insertion order, decision sequence, format_path, snapshot/restore/optimizer의 동일 계산 결과 검증 |
| [DecisionTreeValidator](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/tree/validators.py) | V/E/BE 직접 순회, Edge object identity 검사 | 공개 read-only 조회 및 진단 API로 전환; 일부 고의적 index 손상 테스트는 내부 전용 fixture로 이동, 정상 API로 무결성 파괴 불가 검증 |
| [DEVSph](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/devs/DEVSph.py) | tau/guard/action/output/match/reschedule callback, PortValue, graph.V, edge.attrs.count += 1, insertion order | runtime 값 정책 및 explicit counter update, phase name ↔ ID mapping; 유효 transition, 동시 enabled 오류, output-before-action, reschedule, event/time trace, 관찰 횟수, DOT 의미 보존 |
| [DEVSPetriNet](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/src/socs/devs/DEVSPetriNet.py) | guard/expression, src/dst place/transition, token binding | callable/표현의 명시적 Runtime 계약, arc 순서·토큰 소비/생성·guard 평가 및 marking Regression |
| [AGVSystem](https://github.com/mhhwang2002/SOCS/blob/a7392d1e3b7437c3336d696929bdb447e937d90a/examples/AGVSystem/agv_devs.py) | Vertex name, in/out_edges()[0], edge.attrs.resource, edge.dst | deterministic order/선택 계약 또는 명시적인 경로 선택, 동일 거리·예약·도착·출발 이벤트·충돌 회피 결과 Regression |
| 기존 JavaScript 테스트 | BasicAPIs와 FileIO가 delete 후 같은 ID를 다시 add, EdgeScripts에서 eval로 attrs 수정 | 삭제·재등록 테스트는 Reject로 변경하고 재구축은 새 Graph 또는 다른 ID; runtime 연산은 명시적 등록된 함수만 허용하고 eval 기반 입력 실행 금지 |

### 4.1. Runtime Profile 설계가 첫 번째 중요 과제

DP-14/23/24는 Runtime을 예외적으로 무제한 객체 저장소로 허용한 것이 아니다. PortValue, SystemSnapshot, Decision, callable, 일부 무한 비용 등 실제 사용 타입을 먼저 분류하고 비교/복사/변경과 관계 의미를 정의한다. 아직 구체 계약은 확정하지 않는다.

- Portable: 순수 값 8종. 임의 객체·함수·Infinity 자동 JSON 변환 금지.
- Runtime: 선언된 타입별 adapter/equality/ownership contract. 콜백 등은 가능한 경우 SOCS의 runtime registry에 등록하고 논리에 의미 있는 안정적 식별값을 사용한다. 단순 메모리 주소 혹은 Entity 자체에 대한 참조로 중복 판정을 우회하지 않는다.
- Snapshot/Decision 등이 값 객체라면 불변 복사 또는 등록된 값 동등성 계약을 마련한다. 다른 Entity에 대한 논리적 관계라면 Edge로 변환한다. 실행환경 내부 포인터나 파생 cache를 논리 Attribute와 혼동하지 않는다.
- Runtime graph를 portable 형태로 교환하려면 명시적으로 지원하는 Codec 또는 별도 projection; 아니면 UNSUPPORTED_FEATURE/INVALID_ATTRIBUTE_VALUE 등 계약에 맞는 오류를 반환한다. 임의 문자열화, Null 대체, silent drop 금지.
- 동일 content Edge의 두 개가 실제로 다른 사건·transition이면 독립된 업무 속성(예: transition code 또는 event occurrence)을 정의한다. ID만 다르게 하여 중복 규칙을 회피하거나 자동 merge하지 않는다.

## 5. 신규 공통 Core 구조 (제안)

```mermaid
flowchart TB
    S["Formal model v1.0.1 + shared API/codec/fixtures"] --> P["Python implementation"]
    S --> J["JavaScript implementation"]
    P --> M["Optional MongoDB Adapter (B / C)"]
    P --> SC["SOCS — runtime, vertex-only as needed"]
    J --> C["GetRankPoint client"]
    P --> SV["GetRankPoint server"]
    M --> SV
```

권고 시작점은 **Initial General structural profile** (Vertex→Vertex, Vertex→Edge, Edge→Vertex, Edge→Edge; Edge 의존 DAG) 및 동일 Core의 Vertex-only 제약이다. 보통 Vertex self-loop, directed cycle은 허용하고 Edge 자신의 참조 및 Edge 간 dependency cycle만 비지원으로 Reject한다. 초기 두 언어 모두 Portable 값을 먼저 구현한다. Python Runtime 확장은 SOCS를 통합하기 전에 명시적으로 정의한다.

### 5.1. 논리 Record

```json
{"id":"P001","kind":"vertex","attrs":{"type":"Player","name":"Moon"}}
{"id":"E001","kind":"edge","src":"P001","dst":"C001","attrs":{"type":"MemberOf"}}
```

위는 §10.3.3의 후보 필드 예시이며 Wire format 확정이 아니다. ID와 Kind는 구조 필드이고 attrs와 분리한다. Type은 선택적 Attribute이고 typed profile에서만 특별한 제약을 적용한다.

| 내부 상태 | 역할 |
|---|---|
| entities: Map<EntityId, immutable EntityRecord> | 유일한 논리 Entity 원본; Python dict, JS Map 등 선택 |
| outgoing / incoming: Map<EntityId, Set<EdgeId>> | src/dst 파생 index; 정렬 또는 삽입 순서 계약이 필요한 API는 명시적으로 제공 |
| edge content index | (src, dst, normalized attributes) 후보 탐색; hash/키 충돌 시 정확한 동등성 재확인; index 자체는 논리 원본 아님 |
| allocation ledger | 활성·삭제·병합 ID의 비재사용 및 원래 Kind 보장; state history와 분리 |
| graph metadata | 불변 Graph ID, committed revision, profile, capability, optional schema |
| mutation engine | 후보 상태 생성·검증 후 원자 확정; index 및 allocation 상태 포함 |

신규 Entity ID는 UUID v4 후보 생성, 명시적 ID 입력도 허용하고 graph allocation이 최종 판단. Legacy numeric/string/object key 및 별도 Edge 번호는 충돌 없는 가역적 대응을 설계한다. Canonical string encoding, namespace escaping, 오류 우선순위 및 exact wire는 아직 후속 API 사양에서 결정한다. 같은 Graph의 재표현·Migration은 Graph ID와 Entity ID/Kind/Revision 및 필요한 이력 보장 유지.

### 5.2. Mutation 설계

```mermaid
flowchart LR
    A[Mutation request] --> V[Validate input + identity]
    V --> C[Build isolated candidate]
    C --> I[Core invariants + indexes]
    I --> D[Domain constraints at commit]
    D -->|valid| P["Publish one revision"]
    D -->|invalid| R["Reject; old committed state"]
    I -->|invalid| R
```

- Add/Update/Reconnect: 두 끝점의 존재, same graph, kind/profile, attrs 타입, 전체 Edge 내용 유일성을 검증한다. ID/Kind 변경 금지. 공개된 record 및 nested container로 검증을 우회하지 못하게 한다.
- Cascade: 요청 Entity 집합에서 FE/BE를 따라 **그 Entity를 참조하는 Edge ID**를 작업 큐에 추가하고 visited로 중복 제거한다. 삭제되는 Edge의 다른 끝점은 자동 삭제하지 않는다. 삭제 집합 확정 후 index, entities, ID ledger를 원자 갱신한다.
- 초기에는 단순하고 검증 가능한 후보/commit 구조를 사용한다. 대용량 Decision Tree에는 매 연산 full copy 비용을 측정하고 변경 집합 기반 commit 또는 copy-on-write 등으로 개선한다. Core/DAG/closure/duplicate 규칙은 유지한다.
- 명시적 Transaction에서 Core는 성공한 개별 논리 연산마다, Domain Schema는 최종 commit에서 만족. Atomic Batch와 Merge는 기능이 구현될 때 명시적으로 지원하며 미지원은 Reject.

### 5.3. API 후보 (이름은 미확정)

```text
Graph(profile, graph_id?)
add_vertex(attrs, id?)
add_edge(src_id, dst_id, attrs, id?)
get_entity(id) -> read-only EntityRecord
has_entity(id)
update_attributes(id, patch)
reconnect_edge(id, src_id, dst_id)       [capability per contract]
remove_entity(id) -> deleted IDs
select(query)
out_edges(id, filter?) / in_edges(id, filter?)
neighbors(id, direction, distinct=true)
inspect_endpoints(edge_id)
validate()
encode() / decode(payload)              [portable codec]
begin_transaction()                    [capability]
```

Python snake_case와 JS camelCase는 달라도 같은 logical operation 결과·오류·상태가 필요하다. instance reference가 아니라 logical ID를 중심으로 계약을 정하고 필수 필드/반환값, mutation scope, order, missing/null 구별, error 및 revision 계약을 API_CONTRACT.md에서 확정한다. 공개 query 결과는 읽기 전용. JS core에는 fs 의존 없음(Node file adapter는 별도).

## 6. Repository 구조

기존 명세 §6의 독립 저장소 방향을 따른다. 신규 저장소를 하나 더 만들기보다는 기존 mhhwang2002/agraph를 확장한다. 아래는 제안이며 이번 분석에서 브랜치/태그는 만들지 않았다.

```text
agraph/
  spec/
    FORMAL_MODEL.md
    DESIGN_PRINCIPLES.md
    API_CONTRACT.md
    INTERCHANGE_FORMAT.md
  schemas/
  python/
    pyproject.toml
    src/agraph/
    tests/
  javascript/
    package.json
    src/
    tests/
  persistence/
    mongodb/
  tests/
    fixtures/
    conformance/
  migration/
    legacy_js/
    socs/
  .github/workflows/
```

- Proposed development branch: `refactor/spec-v1` (agraph). 기존 master 및 main을 기준 SHA로 보존; 별도 SOCS integration branch에서 적응.
- Python distribution 이름과 JS package 이름/exports는 충돌·패키지 소유를 확인 후 정한다. 버전은 theoretical specification, Python/JS package, interchange, domain schema를 구별한다.
- SOCS는 검증된 Python package를 dependency로 소비하고 기존 `socs.graph`의 중복 Core를 단계적으로 제거한다. 필요 시 임시 shim은 가능하나 의무가 아니다.
- GetRankPoint는 Python/JS API와 MongoDB adapter를 이용한다. 웹/Ranking/DB 도메인 규칙을 공통 Core에 넣지 않는다.
- 구현 코드와 주석/docstring은 영어로 작성한다. 논의·계획 문서는 한국어를 기본으로 한다.

## 7. 단계별 구현 계획 및 종료 기준

실행 순서는 제안이다. DP 순서가 아니라 기술적 의존성과 Regression 위험을 기준으로 정렬한다. Phase 번호는 명세의 D/DP 번호와 무관하다.

| 단계 | 주요 구현 | 종료 기준 / 대표 Conformance 시나리오 |
|---|---|---|
| P0 — Baseline & Contract | 전체 Git checkout/테스트 dependency 준비; SOCS 실제 branch 및 대표 실행 입력/결과 고정; API_CONTRACT.md, INTERCHANGE_FORMAT.md 초안, Runtime inventory, shared fixture 문법/runner 및 CI 설계 | 기존 실행의 PASS/FAIL/환경 미실행 구분; source SHA와 기준 결과 확보; C-14/23/28/116~125/180~182를 테스트로 구체화 |
| P1 — Common Entity & Value Core | Python 기준 구현 후 JS 같은 작은 기능 단위로 구현. 공통 Entity ID/Kind, Graph ID/revision, allocation ledger, Portable value equality 및 controlled mutation; 4끝점+초기 DAG, adjacency, duplicate Reject, Cascade, 읽기 전용 기본 Query | 양쪽 동일 Fixture; C-01~06, 11, 15~21, 24~25, 29~32, 35~44, 91~94, 99~101, 117~120, 183~189, 198, 208 중 적용 항목; Atomic Batch, cyclic dependency, explicit merge 등 미지원 표시 |
| P2 — Portable Interchange | full graph 및 checkpoint 구별, ID/정밀도/태그/Map escape, validation 및 순서 독립 decode, 파생 index 재구성, 지원 범위 선언; cross-runtime 비교 runner | Python→JSON→JS→JSON→Python의 ID·Kind·관계·값·Graph/revision/필요 이력 보존, invalid payload Reject. C-07/45/107~115/121~125/190/209 중 적용 항목 |
| P3 — SOCS Integration | Python Runtime contract/adapter, 필요한 local ID mapping, DEVS/PetriNet/DecisionTree/validator/AGV 및 다른 호출부 적응, Memory-only 패키지 독립성; 필요 시 작은 atomic composition | 기존 기준 도메인 결과·결정 경로·event trace·Snapshot/Fork·Optimization 결과 통과. C-14/23/28/41/46/47/59/83/90/98/106/124/150/173/180~182; 새 공리에 반하는 과거 API 기대값은 변경 이유 기록 |
| P4 — Typed Schema & Transaction/Partial Query | DP-25~31의 Schema version, type/reconnect, cardinality, explicit transaction, partial graph/view/closure, traversal, read-only scopes | C-47~98/177~179/183~187 및 관련 경계 테스트. Atomic Batch, explicit Edge merge, Graph merge/isomorphism은 자체 사용처/지원 범위에 따라 후속 구현(C-22/27/102~105/192~197/202). Core 및 domain 검증 경계 독립 유지 |
| P5 — MongoDB Adapter | B: 별도 vertices/edges; C: 공통 entities, logical ID registry, semantic edge uniqueness, atomic changes + graph revision, checkpoints, full/partial loads, read/query adapter | C-08/09/13/26/30/34/76/82/126~137/199~201/209. B/C의 논리 결과 일치; 장애·동시성 시험 및 성능 비교. MongoDB의 실제 배포 구성에서 transaction 가능성과 요구 충족 확인 |
| P6 — GetRankPoint Pilot + Sync | 실제 SQL Schema/자료/Ranking 코드 분석, player/club/league/match 관계 Mapping, authoritative migration and ranking regression, REST 및 Revision-based OCC, scope, Request ID, Snapshot/Delta | C-129/130/138~150/199/210~212 및 기존 경기·랭킹·통계 결과. 동일 선수를 여러 Club/League에 중복 저장하지 않음; 권위 revision, duplicate request, stale update 처리 |
| P7 — Authorization, History, Recovery | DP-37 보호 Query/Mutation/권한 일관성·조회 폐쇄성, DP-38 committed History/Audit/Recovery; GetRankPoint 배포 전에 필수 업무 권한과 복구 gate | C-151~176/203~207/208~212 적용 항목. shared Player에 대한 Club 소유권·scope, cascade 권한, recovery/identity 보장 및 외부 효과 중복 방지 검증 |

**2026-12-29 사용자 결정:** GetRankPoint 개발을 우선한다. P3 SOCS 통합은 별도 후보 브랜치에 보존하고 보류하며, P4는 승인된 P2 branch에서 직접 분기한다. P3는 P4/P5/P6의 필수 선행 조건이 아니다. P3 실제 SOCS 적용 및 Review는 추후 재개 시 진행한다. P4 개발 순서는 P4-01 Entity/Schema(compile/registry), P4-02 Value/Defaults, P4-03 Endpoints/Cardinality(Pair), P4-04 Atomic Transaction/활성 schema, P4-05 ChangeType/Version/Migration, P4-06 Partial/Traversal 및 P4-07 공통 검증으로 작업을 추적한다. 공통 검증은 각 작업에 즉시 적용한다.

**P5 상태 (2026-12-29):** 원격 phase-4 Push 및 phase-5 생성 완료. [초기 Storage Adapter](P5_STORAGE_IMPLEMENTATION_kr.md) P5-01~03 구현/Test Double 검증; P5-04 실제 MongoDB 7.0.50 단일 member replica set에서 43 checks PASS ([RUN-011](TEST_REPORT.md#run-011)); P5-05 성능 비교 [RUN-012](TEST_REPORT.md#run-012) 36 trials 완료. [Query Pushdown RUN-013](P5_QUERY_PUSHDOWN_kr.md) 58 semantic checks, 240 timed calls 및 회귀 PASS. 추가 기능 및 multi-member failover는 별도. P5 운영 인증 전이다.

**P4-07 상태 (2026-12-29):** 초기 reference 구현 및 여섯 gate 통합 검증을 완료했다. [RUN-009](TEST_REPORT.md#run-009) 및 [구현 검토](P4_QUERY_IMPLEMENTATION_kr.md). 다음 P5는 MongoDB Storage Adapter, Layout B/C와 durable authority 복원/동시성 검증이다. P3/SOCS는 보류하며 실제 GetRankPoint 운영 개발·Ranking 및 마이그레이션은 P6에서 진행한다.

P6/P7의 순서는 격리된 개발/검증용 pilot 기준이다. 실제 이용자 데이터 또는 외부 공개 전에 Authorization, 운영 복구 보장 및 보안 검토가 선행되어야 한다. Request ID 보장과 ID allocation history는 각각 선언된 synchronization 및 모든 정상 Core/지속성에서 필수이며 선택적 Audit 완료까지 미뤄선 안 된다. P0에서 212개 scenario 전체를 traceability register로 옮기고 단계별 계획된 capability와 연동한다. 위 표는 대표 연결이지 212개의 완전한 매핑 또는 실행 결과가 아니다.

### 7.1. 공통 Fixture 예 (후속 사양 후보)

```json
{
  "scenario": "C-40",
  "profile": "initial-general",
  "initial": {
    "entities": [
      {"id":"A","kind":"vertex","attrs":{}},
      {"id":"B","kind":"vertex","attrs":{}}
    ]
  },
  "operations": [
    {"op":"addEdge","id":"e1","src":"A","dst":"B","attrs":{"cost":10}},
    {"op":"addEdge","id":"e2","src":"A","dst":"B","attrs":{"cost":10.0},
     "expectedError":"DUPLICATE_EDGE"}
  ],
  "expected": {"edgeIds":["e1"],"vertexIds":["A","B"]}
}
```

Runner는 실제 결과 코드, 전체 Entity record 및 확정 상태/필요한 revision과 ledger 보장, 파생 index 정합성을 비교한다. fixture의 expected 요약 외에도 실패 전후 상태를 비교한다. 실 환경 UUID는 문자열이 똑같을 것을 요구하지 않으며 테스트에서는 명시 ID나 통제된 생성기를 쓴다. 10과 10.0은 논리적으로 같은 값이라는 계약이 중복 검사에 적용된다. JS Number의 물리 타입 제약과 Python 입력의 범위 밖 integer 반올림 거부 등은 wire/representation 경계에서 별도로 검증한다.

테스트 결과는 PASS / FAIL / N/A (명시적 미지원) / NOT RUN으로 구분한다. 명세가 허용한 비지원 기능이라도 요청하면 명시적 오류를 반환해야 한다. CI는 실패 시 실제 nonzero 종료, Python 및 JS 두 Runner와 regression gate를 분리한다.

### 7.2. MongoDB B/C 후보

```mermaid
flowchart TB
    G["Same logical Graph + same entity ID space"] --> B["B: vertices + edges"]
    G --> C["C: entities (kind field)"]
    B --> R["Common ID allocation / revision / semantic uniqueness contracts"]
    C --> R
```

B와 C 모두 허용한다. GetRankPoint는 여러 Club/League의 동일 Player를 하나의 통합 논리 Graph에 유지하는 것이 초기 권고이다. 별도 Collection이 별도 논리 Graph를 뜻하지 않는다. B는 Collection 양쪽의 ID 중복 방지용 공통 registry 또는 동등한 보장이 필요하고, C 또한 삭제된 ID 비재사용 ledger가 필요하다. `(graphId, src)`, `(graphId, dst)` 인덱스 및 Edge 내용 동등성 후보 인덱스 설계; 해시만으로 정확한 비교를 대체하지 않는다. 실제 저장/조회/변경 workload와 대표 크기로 동일 데이터의 latency, 저장량, index 비용, 동시 commit, 오류 복구를 비교한 뒤 기본 배치 선택. 현 단계에서는 B/C 모두의 구현 계약을 계획하되 특정 방식의 성능 우위를 주장하지 않는다.

## 8. DP-01~38 작업 커버리지

| DP | 주 담당 단계 |
|---|---|
| 01, 02, 04, 09, 10, 11, 12, 17 | P1 Entity/ID/index/closure/profile |
| 13, 18, 19, 20, 21, 22, 23, 24 | P1 기본 Core; P3 Runtime; P4/5 확장 연산 및 지속성 |
| 03, 05, 06, 07, 08 | P1/P2 공통 의미; P5 storage independence |
| 14 | P1 Portable, P2 codec, P3 Runtime |
| 15 | P4 partial scope, P5/6 전송 및 조회 |
| 16, 34 | P0 baseline/contract 및 모든 단계의 validation gate, P3 integration |
| 25, 26, 27, 28, 29 | P4 typed schema, type, migration, cardinality, transaction |
| 30, 31 | P1 기본 query, P4 partial/traversal, P5~7 저장/동기화/권한 |
| 32 | P1 Graph ID/revision, P2 표현 동등성, P3 분기, P4 명시 reconciliation/merge |
| 33 | P2 canonical contract 및 P4~6 지원 payload 추가 |
| 35 | P5 optional storage adapter 및 B/C |
| 36 | P6 synchronization + OCC/request guarantee |
| 37, 38 | P7 authorization 및 history/audit/recovery; 운영 전 적용 |

## 9. 지금 결정할 것과 다음 Action

1. **Python/JS를 독립 공통 repository로 정비하고 Python Core를 작은 기준 구현으로 삼되, 매 기능마다 JavaScript를 함께 검증한다.** Python만 완성한 다음 JS를 한 번에 이식하는 방식은 피한다.
2. Core의 새 logical API 및 wire contract v0.x 초안과 shared fixture/runner부터 정의한다. 첫 번째 세트는 Entity ID, kind, 4종 endpoint, 10/10.0 동등성, nested alias 금지, 중복 Reject, transitive Cascade, ID 비재사용이다.
3. SOCS main과 실제 작업 branch를 확정하고 전체 프로젝트의 기존 baseline을 실행/저장한다. runtime 값의 목록·의미·비교 계약이 확정된 후 integration을 시작한다.
4. 저장 레이아웃/분산 기능을 Core의 전제조건으로 만들지 않는다. MongoDB와 GetRankPoint는 앞 단계 검증 이후 붙인다.

**첫 구현 진입 조건:** P0의 source baseline, Core API signature·error 및 profile 범위, Value/ID/Revision policy, 첫 shared fixture를 합의한 뒤 P1 코드 작성을 시작한다.

### 9.1. 남은 위험과 미결 사항

- SOCS Runtime custom value equality, callback ownership, snapshot 복사·동일성 및 가상 branch identity는 구체적 설계가 필요하다. 사용자 브랜치 간 DecisionTree 차이 확인.
- 기존 ID/관계나 동일 내용 Edge를 손실 없이 수용할 수 없는 경우 reject/quarantine 후 사용자와 업무 의미 기반 Migration 결정. 이전 잘못된 동작을 유지하는 normal profile은 만들지 않는다.
- GetRankPoint Repository 접근 및 실제 DB schema 확인 필요. 운영 데이터 migration은 백업 및 별도 검증 환경에서 진행한다.
- 기존 명세 DESIGN_PRINCIPLES.md의 DP-29 한국어 요약에 남은 “기존 SOCS API를 보호하고” 문장은 v1.0.1 DP-16 및 §6.1의 정책과 표현상 어긋난다. 이번 계획에는 개정 DP-16을 적용했으며 명세의 해당 문구는 별도 문서 교정 사항으로 기록한다. 여기서 명세 자체를 변경하지 않았다.
- 전체 테스트와 benchmark는 미실행 상태이다. 이번 분석은 구현 착수 계획이지 완료된 구현·성능 보증이 아니다.
