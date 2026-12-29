# AGraph — Design Principles

**Version:** 1.0.1  
**Status:** Final theoretical specification; v1.0 mathematical model retained, DP-16 implementation compatibility policy amended in v1.0.1; implementation work and testing remain  
**Date:** 2026-12-27  
**Companion:** [FORMAL_MODEL.md](FORMAL_MODEL.md)

## 목차 (Contents)

- [1. 목적 (Purpose)](#sec-1)
- [2. 합의된 기본 원칙 (Agreed principles)](#sec-2)
- [3. 일관성 검토 완료 (Consistency review completed)](#sec-3)
- [4. Scope of the core model](#sec-4)
- [5. Representation and persistence principles](#sec-5)
- [6. Repository and compatibility policy](#sec-6)
- [7. 합의 사항 및 후속 구현 과제](#sec-7)
- [8. 근거와 범위](#sec-8)
- [Index — 주제 색인](#principles-index)

<a id="sec-1"></a>
## 1. 목적 (Purpose)

AGraph는 정점(Vertex)과 관계(Edge)를 속성(Attributes)을 갖는 공통 Entity로 다루는 범용 데이터 모델이다. 특정 프로그래밍 언어, 데이터베이스 또는 응용 프로그램의 내부 자료구조에 종속되지 않는다.

개발 목표는 다음 세 표현을 하나의 논리적 모델로 연결하는 것이다.

- Client-side JavaScript memory
- Server-side Python memory
- Persistent storage (예: MongoDB, relational DB, file)

같은 데이터가 각 계층에서 서로 다른 물리적 표현을 가질 수 있다. 필요한 것은 메모리 구조의 획일화가 아니라, 그 사이의 명시적 변환 규칙과 논리적 의미의 보존이다.

GetRankPoint는 이 철학의 첫 웹 응용 검증 사례로, SOCS는 시뮬레이션 및 최적화 응용 사례로 활용한다. AGraph는 두 응용 프로젝트의 공통 기반이지만 어느 쪽에도 종속되지 않는다.

<a id="sec-2"></a>
## 2. 합의된 기본 원칙 (Agreed principles)

아래 영문 문장은 v1.0 이론 명세의 규범적 기본 원칙이다. 모든 원칙의 개념 및 의미 계약은 확정했으며, 세부 API, 물리 Schema 또는 구현이 완료되었다는 의미는 아니다. 선택적 Capability의 지원 범위는 DP-34에 따른다.

| ID | Principle | 의미 |
|---|---|---|
| <a id="dp-01"></a>DP-01 | Vertices and edges are entities. | Vertex와 Edge 모두 일급 Entity이다. |
| <a id="dp-02"></a>DP-02 | Every entity has a unique identity within its graph. | 하나의 Graph 안에서 Entity ID는 유일하다. Vertex와 Edge가 같은 ID 공간을 공유한다. |
| <a id="dp-03"></a>DP-03 | Logical entity identity is independent of physical storage representation. | 저장소, Table 또는 Collection 이름의 변경이 논리적 Entity의 정체성을 바꾸어서는 안 된다. |
| <a id="dp-04"></a>DP-04 | Entity identities may be qualified by namespaces. | 여러 데이터 소스를 통합할 때 Namespace와 Local ID 등으로 유일성을 확보할 수 있다. 특정 ID 생성 방법을 강제하지 않는다. |
| <a id="dp-05"></a>DP-05 | Physical representations need not be identical. | DB, Python, JavaScript의 물리적 자료구조는 서로 달라도 된다. |
| <a id="dp-06"></a>DP-06 | Transformations between representations must be explicitly defined. | 각 표현 사이의 변환은 문서화하고 검증할 수 있어야 한다. |
| <a id="dp-07"></a>DP-07 | Lossless transformations preserve logical semantics. | 전체 정보를 손실 없이 변환한다고 약속한 범위에서는 ID, 관계, 속성이 보존되어야 한다. |
| <a id="dp-08"></a>DP-08 | The abstract model is independent of the persistence technology. | MongoDB나 SQL을 교체해도 AGraph의 추상 모델은 유지된다. |
| <a id="dp-09"></a>DP-09 | Every edge has exactly one source entity and one destination entity. Either endpoint may be a vertex or an edge. Both endpoints must belong to the same logical graph as the edge. Cross-graph edges are outside the current Core. | 일반 AGraph에서는 네 가지 끝점 조합을 모두 허용한다. 다중 끝점을 가진 Hyperedge는 현 범위에 포함하지 않는다. 두 끝점은 Edge와 동일 논리 Graph에 속해야 한다. 다른 논리 Graph를 직접 연결하는 Edge는 현재 Core에서 Reject하며 물리 저장 경계로 판단하지 않는다. |
| <a id="dp-10"></a>DP-10 | Adjacency indexes are derived from the graph's source and destination relations. | DP-31에서 확정. FE/BE는 원본 s,t의 파생 표현이며 원본 연결과 일관되어야 한다. 구체적 인덱스 저장 방식은 구현에 맡긴다. |
| <a id="dp-11"></a>DP-11 | Once assigned, an entity's logical ID and structural kind shall remain immutable throughout its lifetime within the same logical graph. | Entity의 논리 ID와 구조적 Kind(Vertex/Edge)는 생성 후 생애주기 동안 변경 불가하다. Type, Attribute 및 Edge 끝점의 조건부 변경과 구별한다. Migration 및 동일 Entity 복원은 최초 Kind를 보존한다. Kind 대체에는 새로운 Entity ID와 명시적 관계 이전이 필요하며 다른 Graph로의 ID Mapping은 별도 Transformation이다. |
| <a id="dp-12"></a>DP-12 | Every normal full or partial AGraph is endpoint-closed. Authorization does not relax this invariant; incomplete authorized views are separate representations. | DP-30에서 확정. 정규 Full/Partial Graph의 모든 Edge 끝점 존재; 해당 조건을 만족하지 못한 View는 별도 표현 또는 오류. 권한에 의해 제한된 View도 이 공리의 예외가 아니다. 권한 없는 끝점은 Closure에 포함하지 않으며 정규 Partial Graph/별도 View를 구별한다. |
| <a id="dp-13"></a>DP-13 | Every successful logical mutation shall preserve all applicable core invariants. All declared domain schema invariants shall be satisfied at transaction commit. Intermediate transaction states may temporarily violate domain schema invariants, but shall not be published as committed graph states. | 성공한 개별 논리 연산은 Core Invariant를 보존한다. 선언된 Domain Schema Invariant는 최종 Commit에서 모두 만족한다. Transaction 내부만 일시적 Domain 위반을 허용하며 후보는 확정 상태로 공개하지 않는다. 단독 Mutation은 두 종류의 조건을 즉시 만족한다. |
| <a id="dp-14"></a>DP-14 | Interoperable values have explicit portable semantics. | Portable Profile과 Runtime Profile(실행 환경 전용 확장)을 구분한다. 기본 Portable 값은 Null, Boolean, 안전한 Integer, 유한 Float64, String, List, Map, UTC 밀리초 DateTime이다. 지원하지 않는 값이나 정밀도 손실은 명시적으로 처리한다. |
| <a id="dp-15"></a>DP-15 | Partial representations explicitly declare their source graph, revision and scope. | DP-30에서 확정. 원본 정체성, Revision 및 조회 범위를 명시하여 전체 및 부분 표현을 구분한다. |
| <a id="dp-16"></a>DP-16 | The normative AGraph model shall guide implementation. Existing Python and JavaScript implementations, APIs, classes, internal data structures and application call sites may be changed or redesigned, including breaking API changes. Backward compatibility and compatibility layers are optional, not constraints on the new core. Data migration shall be explicit and preserve logical identity and intended data semantics under the applicable model. Affected applications and tests may be adapted to the new API, while their algorithmic and domain correctness shall be independently verified through regression tests. Applicable conformance and regression validations must pass before accepting the integrated implementation; normative invariants shall not be weakened. | 이론 명세가 구현을 결정한다. 기존 Python/JavaScript 코드, API, 클래스, 내부 자료구조 및 응용 호출부의 변경과 필요 시 Core 재설계를 허용한다. API 하위 호환 및 호환 계층은 선택 사항이다. 데이터는 명시적 Migration으로 정체성·의미를 보호한다. 기존 SOCS 예제 및 테스트의 API 호출부 수정은 허용하되 시뮬레이션·최적화 등의 계산 정확성을 회귀 검증하며 기대 결과를 임의로 완화하지 않는다. 선언 기능의 Conformance와 적용 가능한 Regression 검증을 통과한 후 통합을 확정한다. 정규 공리는 완화하지 않는다. |
| <a id="dp-17"></a>DP-17 | The abstract model permits self-referential and cyclic edge endpoint dependencies. Implementation of these structures is deferred until a concrete use case requires them. | Self-loop 및 일반 directed cycle은 허용한다. Edge의 자기 참조 및 Edge 간 순환 참조는 추상 모델에서 허용하되 초기 구현에서는 명시적으로 제한한다. |
| <a id="dp-18"></a>DP-18 | Parallel edges are allowed only when their complete attribute maps differ under the declared value equivalence. Edge content (source, destination, attributes) is unique within a graph. | 동일한 Source, Destination, 모든 Attribute를 갖는 두 Edge는 동일한 관계로 간주한다. Entity ID는 Attribute 비교에서 제외하며, 서로 다른 실제 사건은 구별되는 Attribute로 표현한다. |
| <a id="dp-19"></a>DP-19 | Reject mutations that would create duplicate edge content. Edge merging must be explicit. Multiple related entity changes may form one atomic logical operation without relaxing edge content uniqueness at its completion. | Edge의 생성이나 수정으로 중복이 발생하면 기본적으로 Reject한다. Merge는 명시적 별도 연산으로 요청해야 하며 참조와 무결성을 보존한다. Atomic Batch의 전체 후보에서 중복 검사; Core 공리의 예외나 자동 Merge가 아니다. 구체 사용처가 생길 때 구현한다. |
| <a id="dp-20"></a>DP-20 | An assigned entity ID shall never be reused for a new entity within the same logical graph, even after deletion. Lifetime non-reuse is mandatory independently of optional graph state history or audit. An equivalent allocation guarantee is sufficient; full historical entity records need not be retained. | 삭제 또는 병합으로 제거한 Entity의 ID를 같은 논리 Graph의 새로운 Entity에 재사용하지 않는다. 저장소와 메모리 간 지속적인 ID 이력 보존이 필요하다. ID Allocation History 보장은 필수이며 선택적 전체 State History/Audit과 독립적이다. 동등한 비재사용 기법으로 충분하며 전체 과거 Record 영구 보관은 강제하지 않는다. |
| <a id="dp-21"></a>DP-21 | UUID v4 is the default candidate ID generation strategy for new AGraph implementations; the graph controls allocation and enforces lifetime uniqueness. | 새 구현의 기본 ID 후보 생성기는 UUID v4이다. 대체 생성기와 명시적 ID 입력을 허용하되 모두 동일한 Graph 내 할당 규칙을 따른다. 기존 SOCS를 강제 변경하지 않는다. |
| <a id="dp-22"></a>DP-22 | Cascade deletion is the default. Remove exactly the requested entities and all edges that depend on them through source or destination, transitively and atomically. | 삭제 대상 Entity를 Source 또는 Destination으로 참조하는 모든 Edge를 재귀적으로 함께 삭제한다. 삭제되는 Edge의 다른 끝점은 그 이유만으로 삭제하지 않는다. 삭제 집합을 확정한 뒤 원자적으로 처리하며 ID는 재사용하지 않는다. |
| <a id="dp-23"></a>DP-23 | Admitted finite integers and floating-point numbers with the same exact numerical value are equivalent attributes, irrespective of their representation. Logical schema predicates shall preserve this semantic equivalence. | 10과 10.0은 동일한 Attribute 값이다. Boolean, String, Null 등과 숫자는 자동 변환하지 않는다. List는 순서, Map은 key 집합과 값의 재귀적 동등성을 비교하며 근사 허용 오차를 기본 동등성으로 사용하지 않는다. 동일한 논리 값은 동일 Schema/Profile의 Predicate에서 동일하게 판정한다. |
| <a id="dp-24"></a>DP-24 | All logical relationships between entities shall be represented exclusively by edges. Attributes shall not contain logical references to other entities. | Vertex와 Edge를 포함한 모든 Entity 사이의 논리 관계는 Edge의 Source와 Destination으로만 표현한다. Attribute 또는 그 중첩 값의 Entity 참조 타입 및 숨겨진 관계를 금지한다. 독립 값으로 저장한 원본 ID, 물리적인 포인터, 파생 cache는 논리적 참조와 구별한다. |
| <a id="dp-25"></a>DP-25 | Entity typing is optional and a domain type is represented as an attribute. Declared schemas must be satisfied, including attribute and edge endpoint constraints. Logical schema predicates shall be invariant under the semantic equivalence of admitted values and independent of physical representation; representation and codec validation shall be distinguished from logical schema validation. | Entity Type은 Core에서 선택 사항이며 typed profile의 표준 Type Attribute로 나타낸다. 하나의 언어·DB 독립적인 Schema 계약을 Python, JavaScript, 저장 계층에서 검증한다. Schema가 선언되면 위반하는 생성·수정은 Reject한다. Integer 제약은 안전 정수 범위 안의 정수 값을 판정하므로 10과 10.0을 모두 허용한다. Type은 Vertex/Edge 공통이고 기존 SOCS에 강제하지 않는다. |
| <a id="dp-26"></a>DP-26 | Entity types may be changed through an explicit, atomic operation, provided that entity identity and structural kind are preserved and all applicable graph invariants and declared schema constraints remain satisfied. | Type 변경은 명시적이며 원자적인 연산으로 허용한다. ID 및 Kind, 구조적 관계를 보존하고 대상 Entity와 모든 관련 Edge의 Schema 및 전체 무결성을 확인한다. 위반 시 Reject하고 기존 상태 유지; 자동 삭제, 병합 또는 수정 금지. 응용 정책은 추가 제한 가능하며 기존 SOCS에 강제하지 않는다. |
| <a id="dp-27"></a>DP-27 | Published schemas are immutable and may evolve through new versions. A new schema version shall become active only after the graph satisfies its constraints, either directly or through an explicit, atomic migration. Failed validation or migration shall preserve the previous schema and graph state. | 발행된 Schema Version은 불변이며 새 Version 정의와 활성화를 구분한다. 기존 전체 Graph가 목표 제약을 만족하거나 명시적 Migration 결과로 만족한 뒤 원자적으로 활성화한다. 기본 Reject 및 실패 시 기존 Schema/Graph 유지. 자동 삭제·변환 금지. 초기에는 Graph당 하나의 활성 계약을 사용한다. |
| <a id="dp-28"></a>DP-28 | Schemas may define minimum and maximum cardinalities for typed relationships, independently for incoming and outgoing edges. Cardinality constraints shall be satisfied by the final committed graph. | Cardinality는 선택적 Schema 제약(기본 0..*)이다. Vertex/Edge 공통, 방향별 독립 범위; 기본 Edge count 또는 명시적 Distinct Entity count. 최종 Graph에서 검증하고 위반 및 Cascade 충돌 시 전체 Reject. 자동 Entity/Edge 보정 금지; 제약 변경은 DP-27 적용. |
| <a id="dp-29"></a>DP-29 | Multiple graph mutations may form an explicit atomic transaction within a single logical graph. Intermediate candidates shall not be published as committed states. Core invariants hold per logical operation, including an explicitly defined atomic batch; invalid intermediate physical states shall not be exposed as valid graph states; declared domain constraints shall hold at final commit. Failed transactions shall not publish their changes. | 하나의 논리 Graph에 대한 명시적 복합 Transaction, All or Nothing. 구조적 공리는 개별 연산, Schema 및 Cardinality는 최종 검증. 실패 시 해당 변경 미확정; 물리 표현 독립. Atomic Batch는 하나의 논리 연산으로 전체 Core 검증, 단독 또는 외부 Transaction 최종 Schema 검증. 기존 SOCS API를 보호하고 실제 사용처가 생길 때 Batch 구현. |
| <a id="dp-30"></a>DP-30 | Partial graphs shall preserve the selected entities and their complete attributes, and be recursively endpoint-closed without implicit neighborhood expansion. Incomplete views are separate representations; partial validation explicitly distinguishes valid, invalid and unknown. Authorization-filtered attribute projections are partial views. Missing attributes and entities shall not be interpreted as deletions; mutations must be explicit and validated against authoritative state. | Partial Graph는 원본 ID/Kind/관계/전체 Attribute 보존 및 최소 Endpoint Closure; 다른 인접 Edge 자동 로드 금지. 누락 정보는 Partial View, 원본/Revision/scope 명시, Unknown 구분, 권위 있는 Graph에서 최종 Commit. 권한 및 SOCS 계산 정확성 검증(DP-16). 권한 제한 Attribute projection은 Partial View이고 누락 정보를 삭제로 해석하지 않는다. 명시적 변경만 권위 Graph에 검증하여 적용한다. |
| <a id="dp-31"></a>DP-31 | Graph queries are read-only and representation-independent. Selection applies to every entity; adjacency, endpoint inspection, distinct neighbors and traversal semantics are explicit. Path results preserve traversed edge identity; partial results preserve scope and completeness. | 읽기 전용, Vertex/Edge 공통 Selection, Edge/Neighbor와 Endpoint Inspection 구분, 방향·필터·깊이·반복 방문 명시, Walk/Trail/Path 및 Edge ID 보존, Partial Graph Closure·scope·완전성 및 SOCS 계산 정확성 검증(DP-16). |
| <a id="dp-32"></a>DP-32 | Each logical graph has an immutable unique graph identity. Identity, revision, content equality and structural isomorphism are distinct. Independent graph merging requires explicit identity mapping and reconciliation, rejects unresolved conflicts, preserves sources and commits atomically to the target. Logical graph boundaries are independent of physical storage. Qualified identities distinguish independent graphs and do not authorize cross-graph edges. | 같은 논리 Graph의 Graph/Entity ID 보존; 독립 Graph의 local ID 공간 구별, 명시적인 Mapping/Merge, 미해결 충돌 Reject, 대상 Graph 원자성; Snapshot/Fork/동기화 구별, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 논리 Graph는 물리 저장 경계와 독립적이다. Qualified identity는 독립 Graph의 Entity를 구별하며 Cross-Graph Edge나 Attribute 참조 허용을 의미하지 않는다. |
| <a id="dp-33"></a>DP-33 | AGraph defines a language- and storage-independent canonical data representation, initially exchanged as JSON. A unified entity record, explicit value encoding and payload scope, independent format and schema versions, and validation preserve logical semantics; byte-level canonicalization is optional until needed. | 추상 모델/공통 표현/교환 인코딩 구별; 초기 JSON, 공통 entities Record, 안전한 Tagged Encoding, Full/Partial Graph/View/Delta/Checkpoint 구분. Graph/Entity ID·Revision·Schema·값 의미 보존, 무효·비지원 표현 Reject, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 정확한 Wire 필드/Codec 및 후속 인코딩은 별도 사양. |
| <a id="dp-34"></a>DP-34 | All AGraph implementations shall conform to a common, language-independent operational contract. Each supported operation shall have explicitly defined preconditions, postconditions, observable results, and failure semantics. Implementations shall preserve graph invariants through controlled mutations and shall be verified against shared conformance tests for their declared profiles and capabilities. Existing application algorithmic and domain correctness shall be verified through regression testing; API and implementation compatibility are optional under DP-16. | 의미가 동일한 연산 및 오류 계약; 무결성 검증을 우회하는 변경 금지; 선언한 Profile/Capability의 공통 Fixture 및 적합성 검증, 기존 SOCS 회귀 테스트를 별도로 보호. 구체적 메서드, Error Code, Runner, 지원 목록은 후속 사양. |
| <a id="dp-35"></a>DP-35 | AGraph persistence shall be an optional, storage-independent capability provided through explicit storage adapter contracts. Persistent representations shall preserve graph identity, entity identity, relationships, attributes, committed revisions, schema contracts, and lifetime identity guarantees. Persistent mutations shall be committed atomically against an authoritative state. Full checkpoints, incremental changes, and partial retrieval shall have distinct semantics. Memory-only implementations shall remain independent of persistent storage. Vertices and edges may be stored in separate collections or in a unified entity collection, provided all common identity and graph invariants are preserved. A logical graph may span physical collections, tables, partitions or databases only where the adapter preserves the authoritative graph revision, shared identity space, endpoint integrity and atomic logical operations. Co-location of independent graphs does not authorize cross-graph edges. Unsupported layouts or operations must not produce partial commits. Persistent identity allocation guarantees and any supported synchronization request guarantees must survive storage migration, checkpoint restoration and recovery independently of optional graph state history. If those guarantees cannot be established, authoritative writes under the same logical graph identity shall not resume. | 선택적 Persistence와 저장 기술 독립 Adapter, 권위 있는 확정 상태/원자적 변경, 완전 복원 및 ID 이력/Schema/Revision 보장, Incremental/Checkpoint/Partial 구별. B(Vertex/Edge 별도 Collection)와 C(공통 Entity Collection) 모두 허용. 실제 레이아웃과 API/물리 Transaction은 후속 설계. 복수 물리 저장 위치에 단일 논리 Graph를 표현할 수 있으나 Adapter는 권위 있는 Revision, 공통 ID 공간, 끝점 무결성과 원자성을 보장해야 한다. 하나의 DB에 함께 저장된 독립 Graph 간 Edge는 금지한다. 미지원 레이아웃/연산 거부 및 부분 Commit 금지. 물리 이전·Checkpoint·복구 이후 필수 ID 할당 및 동기화 지원 시 Request 보장을 유지한다. 이를 확인할 수 없으면 동일 논리 Graph의 권위 쓰기 재개 금지. |
| <a id="dp-36"></a>DP-36 | Distributed representations of the same logical AGraph shall explicitly identify their graph identity, committed revision, and scope. Mutations shall be validated and atomically committed against an authoritative graph using explicit conflict resolution policies. Synchronization shall preserve graph semantics through revision-aware snapshots and deltas. Repeated requests shall not cause duplicate committed mutations, and unconfirmed or offline changes shall not be treated as authoritative committed states. Authorization context is distinct from committed graph revision and query scope. A change in authorization context requires revalidation, refresh or invalidation even at the same revision. Implementations supporting distributed synchronization shall retain sufficient request execution information or an equivalent guarantee to prevent duplicate commits independently of graph state history. Expired or unverifiable prior requests shall not be silently re-executed as new mutations. | 동일 논리 Graph의 확정 Revision/scope, 권위 원본에서 원자 검증 및 초기 OCC/충돌 Reject, Snapshot/Delta와 scope 진입·이탈 구별, Request ID 중복 확정 방지 및 결과 미확인 처리, Offline pending 분리. SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16), 실제 Protocol/이력 보존/전송 형식은 후속 설계. Graph Revision/조회 scope/권한 Context 구별; 같은 Revision에서 권한 변경 시 이전 권한 표현을 재검증·갱신·무효화하거나 재조회한다. 동기화 지원 시 Request Execution History 또는 동등한 중복 방지 보장은 필수이며 전체 State History와 독립적이다. 만료/결과 미확인 요청을 임의 신규 실행 금지. |
| <a id="dp-37"></a>DP-37 | Authorization shall be an optional, policy-driven capability of AGraph, independent of its structural integrity rules. Vertices and edges shall be treated uniformly as entities for access control. When authorization is enabled, queries and mutations shall respect the caller's authorized scope, and transactions shall be committed only when both authorization and graph integrity requirements are satisfied. Authorization relationships may themselves be represented as an AGraph. Authorization shall not be bypassed by closure, projection, synchronization or mutation. Permission-limited views must not disclose protected existence or attributes, and omitted fields must not cause implicit deletion. Previously disclosed information cannot be assumed fully recoverable from clients. | 선택적 권한 계약; 기본 Deny 및 권위 Server의 모든 보호 경로 검증, Entity/Attribute/Operation 단위 권한, ReBAC 등 선택적 관계 정책, Partial Graph/Closure와 전체 Cascade 효과의 권한 및 원자 Reject, 최신 권한·Revision 검증, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 권한 제한 표현의 보호 정보 누설 금지, Closure/동기화/변경 권한 우회 금지, 최신 권한 검증, 이전 공개 정보 완전 회수 가정 금지. |
| <a id="dp-38"></a>DP-38 | AGraph may support revision history, auditing, and recovery through snapshots, committed deltas, or equivalent representations. Committed history shall not be silently rewritten. Restoration or compensation of an authoritative graph shall be performed through an explicit, validated transaction producing a new revision, while preserving entity identity and lifetime allocation guarantees. Recovery shall reconstruct committed states without duplicating external effects. Existing memory-only snapshot and branching semantics shall remain supported. Graph state history and audit are optional and separate from mandatory lifetime identity allocation guarantees and request execution guarantees required by supported synchronization. Their retention policy shall not invalidate those guarantees. | 선택적 History/Audit/Recovery; 보존 범위 내 Append-only, Full/Delta/Hybrid 허용(초기 GetRankPoint Hybrid 권장), 새 Revision의 명시적 보정/복원, 동일 원래 Entity의 조건부 복원과 신규 ID 할당 구분, 확정 상태 재구성 및 외부 효과 중복 실행 금지. SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 전체 Graph State History/Audit은 선택적이며 DP-20의 필수 ID Allocation History 및 DP-36 지원 시 필수 Request Execution History와 독립적이다. 보존 기간 만료로 해당 보장을 약화하지 않는다. |

### 중요한 구별

- **공통 Entity**라는 것은 Vertex와 Edge를 동일한 자료형으로 구현해야 한다는 의미가 아니다. 둘 다 동일한 식별·참조·속성 규칙의 적용을 받는다는 의미다.
- **고유 ID**는 기본적으로 Graph 내 유일성이다. 모든 독립적인 Graph에서 전역적으로 유일한 ID를 요구하지 않는다. Graph 통합 시 충돌을 방지하는 별도 절차가 필요하다.
- **History, Compensation, Recovery 및 Simulation Branch**는 구별한다. DP-38은 선언된 보존 범위의 확정 이력을 보호하는 선택 기능이다. 업무상 복원/보정은 새 Revision으로 확정하며, 동일 원래 Entity의 명시적 복원은 조건부 허용하되 ID를 다른 신규 Entity에 재사용할 수 없다. 장애 복구는 이미 확정된 상태의 재구성이며 기존 SOCS 가상 분기를 운영 History로 강제하지 않는다.
- **Graph 무결성과 Authorization**은 별개의 조건이다. DP-37은 선택적 권한 계약이며, 활성화 시 권위 환경에서 모든 보호 Operation에 Deny by Default 및 명시 권한을 적용한다. 정규 Partial Graph의 권한/Closure 및 Cascade 전체 효과를 검증한다. 권한 관계를 AGraph로 나타낼 수 있으나 보호된 정책 자체의 무단 변경은 금지한다.
- **Graph 무결성과 분산 동기화 상태**는 별개다. DP-36에서는 권위 있는 모든 확정 상태를 보호하고 Client의 Revision/scope와 Pending 후보를 구별한다. 초기 OCC/Graph 단위 Revision 및 충돌 Reject를 채택하고 동기화 Delta는 base/target을 확인하며 scope 이탈을 원본 삭제로 취급하지 않는다. 동일 Request ID의 성공 변경을 이중 확정하지 않는다.
- **Memory-only Graph와 Persistent Graph**는 같은 추상 모델과 Core를 공유하며 저장은 선택 기능이다. 영속 Mutation은 권위 있는 상태에서 원자 확정하고 메모리는 확정 Revision에 맞춰 동기화한다. DP-35에 따라 별도 Vertex/Edge Collection(B)과 공통 Entity Collection(C)을 모두 허용한다. 한 Player와 여러 Club/League 관계를 두 방식 모두 중복 Player 없이 표현하며 공통 Graph-local ID와 전체 공리를 보존한다. 저장 레이아웃은 workload에 따라 선택한다.
- **API Contract와 Language Binding**은 다르다. DP-34는 지원하는 연산의 전제조건, 사후조건, 관찰 결과 및 실패 의미를 통일하고 메서드 이름·클래스·동기/비동기 실행·DB 물리 구조의 획일화는 요구하지 않는다. 모든 논리 변경은 무결성 검증을 우회할 수 없어야 한다. Conformance Test는 선언된 기능의 계약, Regression Test는 개정 API에 맞게 수정한 기존 응용의 계산 및 도메인 정확성을 확인한다.
- **Canonical Representation과 Interchange Format**은 다르다. 추상 모델과 공통 Record 구조는 언어 독립적이며, JSON은 초기 교환 인코딩이다. 저장 구조와 실제 Byte 순서까지 통일하는 것은 요구하지 않는다. DP-33의 Full Graph와 Checkpoint를 포함한 Payload 계약은 Scope, ID 이력 보장 및 적용 Revision을 구별한다.
- **Graph Identity, Revision, Content Equality 및 Isomorphism**은 구별한다. 같은 논리 Graph의 Graph ID는 불변이고 독립 Graph의 local Entity ID는 중복될 수 있다. Snapshot은 원본 ID/Revision을 기록하며 독립 Clone/Fork는 새 Graph ID를 갖는다. 같은 Graph의 동기화와 독립 Graph Merge를 구별하고 이름이나 Attribute가 같다는 이유만으로 Vertex를 자동 병합하지 않는다 (DP-32).
- **생애주기 ID 유일성**은 현재 존재하는 Entity의 ID 중복 금지보다 강하다. 같은 논리 Graph의 과거에 부여된 ID도 새 Entity에 다시 할당하지 않는다. UUID v4는 새 구현의 기본 생성 전략(DP-21)이며, 무조건 유일성을 보장하는 공리나 필수 ID 형식은 아니다. Generator는 후보를 만들고 AGraph는 할당을 검증한다.
- **Portable Profile과 Runtime Profile**은 물리적 자료구조와 별개의 값 의미에 관한 계약이다. 모든 런타임 객체가 자동으로 영속화될 필요는 없으며 비이식 값은 codec, 명시적 projection 또는 변환 오류로 처리한다.
- **숫자의 표현과 의미**는 별개다. 정수 10과 부동소수점 10.0은 동일한 수치 값이지만 Boolean true 및 String "10"은 숫자가 아니다. 동일한 Edge의 판정도 이 동등성에 따른다.
- **속성과 관계**는 명확히 분리한다. Attribute는 독립적인 값을 나타내고 Edge는 Entity 사이의 관계를 나타낸다. 일반 문자열이나 숫자가 우연히 Entity ID와 같아도 암묵적으로 참조로 해석하지 않는다.
- **Kind, Entity Type, Value Type**은 서로 다르다. Kind는 Vertex/Edge, Entity Type은 도메인 분류, Value Type은 Attribute 값 자료형이다. Type을 Attribute에 두어 DP-18의 전체 Map 비교를 그대로 적용한다. Type이 없는 Core Graph도 허용한다. Schema는 선택적 계약이며 domain-specific 정의 자체는 Core에 고정하지 않는다.
- **Entity Type의 변경과 정체성의 변경은 다르다.** 동일 Entity의 Type은 명시적이고 원자적으로 변경할 수 있지만 ID 및 Kind는 보존한다. 다른 Entity를 같은 ID로 대체하지 않으며 Type 변경으로 Edge를 자동 삭제·수정·병합하지 않는다.
- **Schema 정의와 활성화, Schema 호환성과 현재 Graph의 적합성은 서로 다른 개념이다.** 발행된 계약은 불변이다. 전역적으로 Breaking Change라도 현재 Graph가 새 제약을 모두 만족하면 데이터 변경 없이 활성화할 수 있다.
- **Cardinality와 Edge 중복 금지의 구별:** 여러 유효한 Parallel Edge는 각각 개수에 포함되지만 Distinct Entity count에서는 같은 ID를 한 번 센다. Core에는 Min/Max를 강제하지 않고 선택적 Schema에 선언한다.
- **Core Invariant와 Domain Schema Invariant의 검증 경계(DP-13).** 개별 성공 논리 연산에서 Core 조건 및 적용되는 ID 생애주기 조건을 지킨다. 선언 Domain Schema는 최종 Commit에 만족한다. 내부 물리 갱신과 개별 논리 연산의 경계는 구별한다. 단독 Mutation은 자체가 Commit 단위이다. 전체 모델의 검증 시점과 상태 공간은 [FORMAL_MODEL.md 제8.7.3절](FORMAL_MODEL.md#sec-8-7-3)의 설명 및 그림을 참고한다.
- **확정 Graph와 후보 Graph, Atomicity와 Durability는 구별한다.** DP-13/29의 중간 후보는 Core 공리를 유지하되 일시적 Domain Schema 미충족을 허용한다. 확정 결과는 전부 적용 또는 해당 변경 미반영이다. 영속 복구는 지속성이 필요한 구현의 계약이며 Memory-only SOCS에 강제하지 않는다.
- **Endpoint Closure와 전체 정보의 완전성은 다르다.** 정규 Partial Graph는 Full Graph와 같은 Core 공리를 만족하며 포함 Entity의 전체 Attribute를 보존한다. 원본의 모든 관계를 포함할 필요는 없고 일부 Attribute나 누락 끝점이 있는 View는 정규 AGraph와 구별한다. DP-30의 부분 검증에서 정보 부족은 Unknown이며 전체 검증 성공이나 실패와 다르다.
- **Adjacency, Neighbor 및 Traversal은 구별한다.** DP-31에서 원본 연결로부터 Edge 집합을 유도하고 Entity ID 기준 Neighbor 집합과 Path의 통과 Edge ID를 구별한다. Edge Entity에 도달하여 자신의 끝점을 자동 탐색하지 않는다. 부분 조회의 scope와 완전성을 명시한다.
- **Edge identity와 Edge uniqueness**는 별개다. ID는 Entity를 식별하고, Source/Destination/전체 Attribute 조합의 유일성은 같은 관계의 중복 등록을 방지한다. 이 공리는 Vertex의 Attribute가 같다는 이유로 두 Vertex를 동일하게 간주하는 규칙이 아니다.
- **의미 보존**은 런타임 포인터, 캐시, 인덱스, 객체 생성 순서의 보존을 뜻하지 않는다. 영속 가능한 논리적 정보의 보존을 뜻한다.
- **DB 독립성**은 데이터베이스의 고유 기능을 사용하지 말라는 뜻이 아니다. MongoDB의 인덱스나 SQL의 JOIN은 Adapter 내부에서 활용할 수 있다.

<a id="sec-3"></a>
## 3. 일관성 검토 완료 (Consistency review completed)

DP-01~DP-38의 원칙은 모두 개념적 방향에 대해 합의했다. DP-13은 일관성 Review Issue 1에서 정식 합의로 전환했고 DP-16은 Issue 2에서 신규 규범과 호환 정책의 경계를 다루었으며(v1.0.1에서 기존 코드의 수정·재설계 및 선택적 API 호환으로 개정), DP-23/25는 Issue 3에서 논리 Attribute 동등성과 Schema 검증 일관성을 확정했고, DP-11은 Issue 4에서 Entity ID 및 구조적 Kind의 생애주기 불변성을 확정했고 DP-19/29는 Issue 5에서 Atomic Batch와 Core 검증 경계를 확정했고 DP-09/32/35는 Issue 6에서 동일 논리 Graph 끝점, Cross-Graph Edge 금지, 물리 저장 경계 독립과 Adapter 보장을 확정했고 DP-12/30/36/37은 Issue 7에서 권한 적용 Partial View, 명시적 Mutation, Revision과 Authorization Context 분리를 확정했고 DP-20/35/36/38은 Issue 8에서 세 종류의 이력 계약(필수 ID, 지원 시 필수 Request, 선택적 State History/Audit)을 구별했다. Issue 1~8을 모두 종료하여 v1.0 수학적 모델을 유지하고 DP-16 개정을 포함한 v1.0.1을 기준선으로 확정한다. 개별 API, Profile, 물리 실행 및 호환 정책 등 후속 구현 결정은 제7절에 기록한다.

<a id="sec-4"></a>
## 4. Scope of the core model

| AGraph Core / Specification | Extension / Application |
|---|---|
| Entity, identity, attributes | Player, Match, League, Robot, Simulation State 등 도메인 타입 |
| Directed relations and incidence | 경기의 승패, 대회 참가 자격, DEVS 전이 의미 등 도메인 규칙 |
| Reference integrity / endpoint closure, partial scope contract | 개인정보, 사용자 세션 및 도메인별 권한 정책 |
| Optional authorization contract and enforcement | Authorization Module, RBAC/ABAC/ReBAC 구현, 인증 및 권한 관리 정책 |
| Mandatory identity guarantees; request guarantees when synchronization is supported; optional history, audit and recovery | ID 할당 보장 기법, Request 기록 및 만료 정책, 보존/Checkpoint 정책, 업무 보정 및 재계산, History Graph 또는 로그 등 실제 구현 |
| Graph identity, equality, subgraph and explicit merge semantics | 랭킹 알고리즘, 시뮬레이션, 최적화 |
| Abstract mutation/query/traversal semantics, graph transaction and API contract | DB-specific query optimization, query language syntax, locking, HTTP, WebSocket |
| Portable format, storage adapter and common conformance fixture contracts | MongoDB/PostgreSQL adapters, UI rendering, synchronization transport |
| Optional typing / common schema validation contract | Player/Club/Match, MemberOf 등의 구체적 Domain Schema |

AGraph는 공통 기반 라이브러리이다. 모든 응용 데이터를 무조건 Graph에 넣거나, 모든 응용 로직을 Graph 연산으로 강제하지 않는다.

<a id="sec-5"></a>
## 5. Representation and persistence principles

1. 추상 모델을 먼저 정의하고 각 구현이 이를 만족하도록 한다.
2. DP-33에 따라 언어 독립적인 Canonical Representation을 정의하고 초기 JSON Interchange Format을 사용하되 물리적 DB 구조를 강제로 일치시키지는 않는다.
3. 영속 변환은 지원하는 값의 범위를 명확히 정의한다. 지원하지 않는 값을 조용히 삭제하거나 문자열로 바꾸지 않는다.
4. 완전한 변환, 부분 조회, 변경분 전송의 계약을 구분한다.
5. DB별 저장 구조 및 index, validation, migration은 Adapter가 책임진다.
6. 운영 DB 데이터와 접속 비밀정보를 소스 Repository에 저장하지 않는다. Git으로 관리할 것은 schema, migration, synthetic fixtures, adapter code이다.
7. 서로 다른 원본에서 동일한 실세계 대상을 나타내는 레코드는 자동으로 통합하지 않는다. 식별자 충돌 방지와 Entity reconciliation은 서로 다른 문제이다. 단, 하나의 Graph 내에서 DP-18의 Edge 유일성 조건을 위반하는 데이터는 명시적으로 해결한 뒤 등록해야 한다.
8. DB와 각 메모리 구현은 같은 Attribute 동등성 의미를 사용하여 Edge 중복을 검사한다. Source/Destination만을 유일 키로 삼지 않으며, 중복 해결을 변환 과정의 자동 병합으로 처리하지 않는다.
9. 동일한 논리 Graph의 Migration 및 재시작에서도 논리 ID, 최초 구조적 Kind와 ID 재사용 방지 상태를 보존한다. 복원과 Delta 적용에서 동일 ID의 Kind 변경은 허용하지 않는다. 전체 영속 상태에는 재사용을 막을 수 있는 정보 또는 동등한 보장 기법이 필요하다. 새 구현은 UUID v4를 기본 후보 생성기로 사용한다. 동일 ID의 동시 할당은 원자적으로 방지해야 한다. 구체적인 할당 이력 저장, 동시성 및 복원 방식은 추후 설계한다.

10. Cascade 삭제는 완전한 논리 Graph의 구조적 참조를 기준으로 계산한다. 부분 Client Graph의 로컬 정보만으로 삭제 범위를 확정하지 않는다. 삭제와 관련 index/저장 상태의 갱신은 하나의 논리적 변경으로 성공하거나 실패한다. DP-24에 의해 Attribute 내부의 Entity 참조를 별도로 탐색할 필요가 없다. 응용 도메인 규칙과 물리적 transaction 방식은 별도로 설계한다.

11. 기본 Portable Integer 범위는 $|n|\leq 2^{53}-1$이다. Float는 유한 binary64로 제한하며 DateTime은 UTC 밀리초 단위이다. List와 Map은 유한하고 실제 컨테이너의 순환 참조가 없는 값 구조이다. 저장 변환 후에도 DP-23의 값 동등성이 유지되어야 한다. 범위 밖 Integer 입력은 암묵적으로 Float로 반올림하지 않는다. 논리 Integer 제약은 표현 타입에 관계없이 안전 범위의 정수 값을 수용하며, Number는 허용된 수치 값 전체를 수용한다. 구체적 codec, 키 인코딩, 확장 타입 및 저장 표현은 별도 사양으로 정한다.

12. 외래 키 등 기존 자료의 Entity 간 관계는 명시적으로 Edge로 변환한다. 기존 ID를 이력 또는 데이터 값으로 보존하는 것은 허용하되, 동일한 관계의 독립된 원본으로 사용하지 않는다. 물리적 표현에 포함된 객체 포인터와 파생 정보는 Edge로 표현된 논리적 관계와 일관되어야 한다.

13. Typed profile에서는 Type을 Attribute로 보존하고, 선언한 Domain Schema의 Attribute 및 Edge 끝점 제약을 검증한다. 하나의 언어 독립적인 계약을 공유하고 최종 무결성은 Server와 저장 계층에서 보장한다. 같은 Profile/Schema의 논리적 값 Predicate는 동등한 허용 값에 동일한 판정을 내리며, Codec과 물리 표현의 유효성 검증은 논리 Schema Validation과 별개이다. 정규화 및 변환은 의미를 보존한다. [FORMAL_MODEL.md 제5.4.6절](FORMAL_MODEL.md#sec-5-4-6)에서 세 그림과 C-183~C-187 공통 검증 항목을 정의한다. Domain Schema 버전과 교환 형식 버전은 별개이며 정확한 Schema 문법 및 물리적 Migration 실행 방식은 추후 정의한다. DP-27의 Version 불변성 및 원자 활성화 원칙을 따른다.

14. Type 변경을 영속화할 때는 대상 Entity 및 관련 Edge의 Schema와 전체 Graph 무결성을 확인한 뒤 하나의 논리적 변경으로 commit한다. 부분 Client 검증만으로 최종 승인하지 않으며 실패 시 원래 상태를 유지한다. Type 변경만으로 Cascade 또는 자동 Merge를 실행하지 않는다.

15. 발행된 Domain Schema Version을 직접 수정하지 않는다. 새 계약과 후보 Graph를 검증하고 원자적으로 활성화하며 실패 시 이전 계약 및 Graph/ID 이력 상태를 보존한다. Schema 변경을 이유로 데이터와 Edge를 자동 변경하거나 삭제하지 않는다.

16. 선언된 Cardinality는 최종 권위 있는 전체 Graph에서 검증한다. Minimum 충족을 위한 복합 연산은 하나의 논리 Transaction으로 처리하고 Maximum의 동시 변경을 검증한다. DP-22의 구조적 Cascade 후보가 Cardinality를 위반하면 삭제 전체 Reject; 자동 Entity 또는 관계 보정 금지.

17. 명시적 Graph Transaction은 하나의 논리 Graph에서 전체 원자 확정 또는 해당 변경 미확정을 보장한다. Core 공리는 개별 연산, 선언 Domain Schema/Cardinality는 최종 권위 있는 Graph에서 검증한다. 후보 상태는 외부에 확정된 것으로 공개하지 않는다. 영속 Graph는 확정 저장 결과에 맞춰 Server/Client Memory를 동기화한다. Revision/동시성 제어, 임시 ID 예약, 재시도, 물리적 commit 및 API는 후속 구현 설계 사항이다.

18. DP-30에 따라 정규 Partial Graph는 선택 Entity를 원본 값 그대로 보존하고 재귀적 Endpoint Closure를 만족한다. 누락 끝점·일부 Attribute의 정보는 Partial View로 명시하며 가짜 Entity를 자동 추가하지 않는다. 원본·Revision·scope를 보존하고 조회하지 않은 관계를 삭제나 전체 교체로 취급하지 않는다. 정보 부족은 Unknown, 최종 Commit 검증은 권위 있는 Graph에서 수행한다. 권한 없는 정보는 Closure를 이유로 공개할 수 없다. 부분 조회 및 동기화 API/Metadata는 후속 구현 대상이다.

19. DP-31에 따라 동일한 논리 Graph와 Revision 및 조회 계약에서 표현에 독립적인 읽기 전용 Query 결과를 보존한다. Selection, Adjacency, Neighbor, Traversal, Endpoint Inspection 및 결과 형태를 구분한다. Path는 통과 Edge ID를 보존하며 부분 결과의 완전성과 조회 범위를 표시한다. Query API, 전용 언어, 인덱스/실행 계획의 구체적 구현은 후속 설계한다.

20. DP-32에 따라 동일 논리 Graph의 변환은 Graph ID 및 Entity ID, 확정 Revision을 보존한다. 전체 영속 상태 복제에서는 활성 Schema 계약/Version과 ID 재사용 금지 보장 상태를 보존한다. 독립 Graph Merge는 명시적인 대상 ID Mapping, Reconciliation 및 최종 Schema/무결성 검증을 거쳐 대상에 원자 적용한다. 원본 보존, 미해결 충돌 Reject, DP-19 Edge 중복 금지 및 DP-30 Partial 누락을 삭제로 취급하지 않는 원칙을 따른다.

21. DP-33은 공통 Entity Record, 명시적 Tagged Encoding 및 Map Escape, Format/Schema Version과 Revision 구별을 채택한다. Full/Partial Graph/View, Delta 및 Checkpoint의 의미를 구별하고, 권위 있는 상태 복원에 필요한 활성 Schema와 ID 이력 보장을 보존한다. Deserialize 시 지원되는 Format/Profile과 구조적 무결성 및 적용 Schema를 검증한다. Partial Unknown을 전체 승인으로 간주하지 않으며, 파생 Index를 원본 관계에서 생성한다. 초기에는 의미적 정규화를 요구하고 바이트 정규화 및 정확한 Wire 필드·Codec 문법은 후속 설계한다.

22. DP-34의 지원 연산 계약을 각 구현체 및 저장 Adapter에 연결한다. 오류 유형의 논리 의미를 보존하고 Reject, Partial validation Unknown 및 Commit outcome unknown을 구별한다. 직접/중첩 Attribute 수정이나 mutable alias가 검증을 우회하지 못하게 한다. 동일한 초기 상태 및 제어된 연산열을 공통 Fixture로 실행하여 개별 결과 및 확정 상태를 비교한다. 지원하지 않는 기능은 명시적으로 Reject하고 기존 SOCS 회귀 테스트는 별도로 유지한다.

23. DP-35에 따라 Persistence를 선택 기능으로 제공하고 지원되는 Checkpoint의 저장/복원에서 의미를 보존한다. 영속 DB의 확정 상태를 권위 있는 원본으로 삼고 후보를 원자적으로 Commit한 뒤 메모리를 동기화한다. 일반 변경은 Incremental Commit을 기본으로 하되 모든 허용된 저장 기술에서 원자성 계약을 만족해야 한다. Full Checkpoint, Partial/Full/Lazy Loading을 구별하고 일관된 Revision/scope/권한을 보호한다. B와 C는 모두 허용하고 공통 Entity ID 공간 및 ID 이력, Edge-to-Edge를 포함한 관계 무결성, FE/BE 파생 Index와 의미적 중복 규칙을 적용한다. 실제 GetRankPoint workload 및 Benchmark에 따라 저장 레이아웃을 선택한다. 여러 Club/League에서 공유하는 Player는 하나의 통합 논리 Graph로 표현하는 것이 초기 권고이다.

24. DP-36에 따라 같은 Graph ID의 분산 표현은 확정 Revision 및 권한이 적용된 scope를 명시한다. 권위 있는 신규 Mutation을 초기 단일 Graph Revision의 OCC/충돌 Reject로 원자 확정하며, 확정 Snapshot/Delta의 의미와 base/target/순서/완전성을 검증한다. 권한 및 범위 변경에 따라 재조회하거나 scope의 진입·이탈을 적용하고 원본 삭제로 오인하지 않는다. Request ID와 결과 기록을 확정 변경과 원자적으로 관리하여 중복 요청이 재실행되지 않도록 한다. 결과 미확인을 확정 실패로 간주하지 않고 Offline의 Pending 변경을 권위 있는 확정 상태와 구별한다. 동기화 전송 및 이력 수명은 후속 설계.

25. DP-37에 따라 Authorization을 선택적으로 제공한다. 활성화 시 공통 Entity의 권한과 Graph 무결성을 독립적으로 검증하고 명시적 권한, 확정 Revision 및 원자성 조건을 모두 만족해야 한다. Graph/Type/Entity/Attribute/Operation 정책을 허용하며 권한 관계 자체를 Edge로 모델링할 수 있다. 권위 환경에서 모든 보호 Query/Mutation 및 결과 제공을 강제하고 기본 Deny를 적용한다. 권한 없는 끝점·Attribute를 Closure로 제공하지 않고, 초기 Cascade 삭제 집합 전체의 권한을 검증하여 위반 시 원자 Reject한다. 권한 변경과 확정의 정합성을 보호하고, 정책 문법 및 위임/수명은 후속 구현한다.

26. DP-38에 따라 History/Audit/Recovery를 선택적으로 제공하고 선언된 이력 보존 범위에서 확정 이력은 Append-only 원칙을 따른다. Full Snapshot/Delta/Hybrid 중 동등한 표현을 허용한다. 업무 오류 보정/복원은 권위 있는 현재 상태에서 명시적 검증을 거쳐 새 Revision을 생성한다. 동일 원래 Entity의 명시적 복원은 조건부 허용하고 신규 ID 할당과 구별한다. 복원/이력 정리로 ID 할당 또는 중복 Commit 방지 보장을 약화시키지 않는다. 장애 복구는 실제 확정 상태와 Metadata를 재구성하고 외부 효과의 무단 중복 실행을 금지한다. 기존 SOCS의 Snapshot/Restore 및 가상 분기를 보호한다. 실제 보존 기간/형식/보정 및 복구 진행은 후속 설계.

<a id="sec-6"></a>
## 6. Repository and compatibility policy

기존 `mhhwang2002/agraph`를 공통 Specification과 여러 구현을 함께 관리하는 독립 Repository로 발전시킨다. SOCS와 GetRankPoint는 검증된 버전을 의존성으로 사용한다.

```text
agraph/
  spec/              # Formal model, design principles, API and interchange contracts
  schemas/           # Interchange and domain schema contracts and versions
  javascript/        # Client-side implementation
  python/            # Server-side implementation
  persistence/       # Storage adapters
  tests/fixtures/    # Shared initial states, operations and expected results
  tests/conformance/ # Python, JavaScript and persistence adapter runners
```

기존 Python/JavaScript 구현과 SOCS 호출부를 직접 수정·재설계할 수 있다. 기존 릴리스를 검증 기준으로 확보하고 명시적인 데이터 변환, 공통 적합성 및 도메인 계산 정확성 검증을 수행한다. 기존 릴리스의 계속 지원이나 별도의 병행 구현은 의무가 아니다. 공통 모델 버전, 교환 형식 버전, 구현 패키지 버전은 필요에 따라 독립적으로 관리한다.

### 6.1. One core, application-specific restrictions (agreed direction)

**DP-16 개정(v1.0.1, Issue 2 관련).** 이론 명세가 구현을 결정한다. 기존 Python/JavaScript 코드, API, 클래스, 내부 자료구조 및 응용 호출부의 변경과 필요 시 Core 재설계를 허용한다. API 하위 호환 및 호환 계층은 선택 사항이다. 데이터는 명시적 Migration으로 정체성·의미를 보호한다. 기존 SOCS 예제 및 테스트의 API 호출부 수정은 허용하되 시뮬레이션·최적화 등의 계산 정확성을 회귀 검증하며 기대 결과를 임의로 완화하지 않는다. 선언 기능의 Conformance와 적용 가능한 Regression 검증을 통과한 후 통합을 확정한다. 정규 공리는 완화하지 않는다. 기존 API의 역호환 의무는 철회하며 기존 코드의 변경을 승인한다. Compatibility Layer는 필요할 때만 제공하고 비적합 Legacy 상태에 신규 공리를 완화하지 않는다. 신규 Core 직접 구현 또는 부분/전체 재설계 및 SOCS 호출부·예제·테스트 적응을 허용한다. 예전 문법을 그대로 사용하는 Regression Test를 강제하지 않지만 시뮬레이션·최적화 계산 정확성은 반드시 검증한다. 구체 사례는 [FORMAL_MODEL.md 제3.5절](FORMAL_MODEL.md#sec-3-5)을 참조한다. 아직 코드 및 테스트를 수정하거나 실행하지 않았다.


- General Profile: Vertex와 Edge 모두 끝점이 될 수 있으며 Edge 간 순환 참조도 추상적으로 표현할 수 있다. 모든 정규 AGraph 프로파일에는 DP-18의 Edge 유일성 공리가 적용된다.
- Initial General Profile: 네 종류의 끝점 조합을 지원하되 Edge 간 참조 의존성은 DAG로 제한한다. 일반 directed cycle 및 다른 Edge에 대한 Self-loop는 참조 의존성에 순환이 없으면 허용한다. 순환 참조 지원은 구체적 사용 사례가 생길 때 확장하며, 지원하지 않는 Graph를 조용히 변형하지 않는다.
- Vertex-only Profile: 기존 SOCS의 directed multigraph 끝점 제약을 유지한다. 기존 자료에 완전히 동일한 Edge가 존재하는 경우 새 공리와 충돌할 수 있으므로, 통합 전 확인한다. 기존 구현을 새 공리에 맞춰 변경할 수 있으나 자동 병합은 금지하며 명시적 Migration 및 회귀 검증을 시행한다.
- 장기적으로 하나의 Core를 사용하며, 정규 프로파일은 논리적 제약조건을 나타낸다. Legacy 비적합 상태를 정규 Profile이라고 부르지 않는다. 실제 Python 클래스 구성 및 프로파일 선택 API는 추후 설계한다.
- 기존 SOCS의 메서드 및 클래스, 반환 타입, 예외, 자료구조와 호출부는 새 Core에 맞게 수정하거나 재설계할 수 있다. 호환 인터페이스는 선택 사항이며 시뮬레이션·최적화의 계산 정확성을 회귀 검증한다.
- 기존 Vertex와 Edge ID를 하나의 논리적 ID 공간으로 연결할 때 충돌 없는 대응을 마련한다. 기존 응용의 ID를 조용히 변경하지 않는다. UUID 도입은 기존 ID나 기존 생성기를 일괄 교체하는 작업이 아니다.
- Legacy 코드가 삭제 후 ID를 재사용하거나 Snapshot/Restore를 수행하는 경우 DP-11/DP-20과 호환되는지 기존 회귀 테스트로 검증한다. 기존 동작을 암묵적으로 바꾸지 않으며, 동일 Entity의 복원과 다른 Entity에 대한 ID 재할당은 구별한다. 구체적인 복원/분기 정책은 아직 미확정이다.
- Cascade Deletion을 신규 공통 모델의 기본 정책으로 적용한다. 기존 SOCS의 Vertex/Edge 삭제 API와 호출부는 변경 가능하다. 명시적 Cascade 계약 및 계산 정확성을 회귀 검증하며 무효한 과거 동작은 명세에 맞춰 수정한다.
- 기존 SOCS의 Runtime 전용 Attribute, Infinity 등 및 기존 Edge 비교 동작을 검증한다. Portable Profile의 제한을 기존 메모리 전용 API에 무조건 적용하지 않는다.
- 기존 SOCS에서 Attribute를 Entity 간 참조로 사용한 사례가 있는지 검증한다. 새 논리 모델에서는 DP-24를 적용하며, 기존 구현의 데이터는 의미를 확인한 뒤 명시적 Edge로 변환하거나 호환 계층에서 처리한다. 임의의 문자열을 관계로 해석하거나 기존 호출의 의미를 조용히 변경하지 않는다.
- DP-25의 Type/Schema는 opt-in 도메인 계약이다. 기존 SOCS의 `type` Attribute를 암묵적으로 재해석하거나 Type을 강제하지 않는다.
- DP-26은 typed profile에서 명시적으로 적용하며 Legacy의 일반 type Attribute 변경을 암묵적으로 제한하지 않는다.
- DP-27은 Schema를 명시적으로 도입하는 typed profile에 적용하고 기존 SOCS에 새 Version을 강제하지 않는다.
- DP-28은 Cardinality Schema를 선언한 typed profile에만 적용한다. 기존 untyped SOCS에 최소/최대 관계 수 제약을 강제하지 않는다.
- DP-29는 기존 SOCS 호출에 명시적인 Transaction API나 영속 저장을 강제하지 않는다. 필요한 복합 연산을 도입하며 API/예외/반환 타입 변경을 허용하고 계산 정확성을 검증한다.
- DP-30은 기존 SOCS에서 전체 AGraph를 사용하는 호출에 부분 조회/동기화나 추가 Metadata API를 강제하지 않는다. 필요할 때 공통 Core에 부분 조회를 확장하고 불완전 View는 별도 표현으로 관리한다.
- DP-31은 일반 Entity 탐색 의미를 명시한다. SOCS의 기존 FE/BE, Query 및 Vertex-only 경로 탐색 API와 예제는 필요에 따라 변경하며 경로 및 최적화 계산 정확성을 검증한다.
- DP-32는 기존 SOCS 생성자 및 Memory-only Graph에 새 Graph ID 입력이나 변경을 강제하지 않는다. Snapshot/Restore, Decision Tree/Optimizer 분기 계산의 정확성을 검증하고 필요 시 기존 ID 할당 API를 변경하며 Graph ID/Mapping, 범용 Isomorphism 탐색 및 Three-way Merge 구현은 필요한 사용처에 맞춰 확장한다.
- DP-33은 Canonical Format을 기존 자료구조에 강제로 적용하거나 기존 ID를 일괄 변경하지 않는다. 필요 시 가역적 ID Codec 및 Adapter를 제공하고 JSON Encode/Decode를 기존 Memory-only API와 분리한다.
- DP-34에 따라 선언한 연산/기능의 공통 계약을 동일 Test Fixture 및 구현별 Runner로 검증한다. 지원하지 않는 기능은 명시하고, 실제 실패와 비지원 상태를 구별한다. 기존 SOCS의 API와 직접 변경 인터페이스는 명세에 맞춰 수정 가능하며 계산 정확성 기준과 변경 이유를 검증한다.
- DP-35의 Persistence 및 B/C 레이아웃은 선택 가능한 지원 기능이다. Memory-only SOCS에 새 저장 API를 강제하지 않고 선언한 Storage Adapter의 round-trip/atomicity/recovery/partial query에 대한 Conformance와 기존 회귀 검증을 적용한다.
- DP-36의 네트워크 동기화 및 Request ID 계약은 분산/영속 실행에 필요한 지원 기능으로 정의한다. 기존 SOCS의 Memory-only Graph와 Snapshot/Restore 및 분기 API를 네트워크 Protocol에 의존시키지 않는다.
- DP-37은 선택적 Authorization 계약으로 제공한다. Memory-only SOCS의 기존 Graph/Query/Mutation, Snapshot/Restore 및 분기 실행에는 로그인·권한·네트워크 사용을 강제하지 않는다.
- DP-38은 선택적 History/Audit/Recovery 계약이다. 기존 SOCS 메모리 Snapshot/Restore 및 Optimizer 분기를 운영 DB의 확정 이력으로 강제하거나 암묵적으로 변경하지 않는다. 권위 Graph의 복원과 가상 후보 및 장애 복구 의미를 구별한다.
- 기존 회귀 테스트와 대표 예제의 기준 계산 결과를 확보하고, 새 API에 맞춰 호출부 및 테스트를 수정한다. 기존의 비적합 동작만 명세에 근거해 변경하며 계산 정확성 기대값을 임의 수정하지 않는다. 적용 가능한 신규 Conformance 및 SOCS 도메인 Regression을 통과해야 통합을 확정한다. 아직 실제 코드 변경 및 테스트 실행은 하지 않았다.

<a id="sec-7"></a>
## 7. 합의 사항 및 후속 구현 과제

- [x] DP-09: Vertex와 Edge 모두 끝점이 될 수 있고 각 Edge의 Source/Destination은 각각 하나이다. 동일 논리 Graph 내부 끝점; Cross-Graph Edge Reject.
- [x] DP-16 (v1.0.1 개정): 공통 Core와 신규 규범 준수, 기존 Python/JavaScript/SOCS 코드·API·구조·호출부 변경 및 재설계 허용, 호환 계층 선택, 명시적 Migration, Conformance 및 계산 정확성 Regression 검증 후 통합 확정.
- [x] DP-18: Parallel Edge 허용, Source/Destination/전체 Attribute가 동일한 Edge는 중복 불가.
- [x] DP-19: 중복을 유발하는 변경은 기본 Reject, Merge는 별도의 명시적 연산; Atomic Batch의 전체 후보에서 Core 유일성 검사, 필요 시 구현.
- [ ] 기존 SOCS의 완전히 동일한 Edge 허용 동작과 신규 Edge 유일성 공리의 호환성 검증 및 migration 정책.
- [x] DP-17: Edge의 자기 참조 및 순환 참조는 이론적으로 허용하되, 실제 사용 사례가 생길 때 구현한다. 일반 Self-loop 및 directed cycle은 보존한다.
- [x] DP-11: Entity ID 및 구조적 Kind는 동일 논리 Graph의 생애주기 동안 불변; ChangeKind 금지, 원래 Kind의 Migration/복원 보존, 대체는 신규 ID 및 명시적 관계 이전. 제4.1.1절의 그림 8~10 및 C-188~C-192 참조.
- [x] DP-20: 삭제·병합으로 제거된 Entity의 ID를 새로운 Entity에 재사용하지 않음. 필수 ID Allocation History 보장과 선택적 전체 State History 분리.
- [x] DP-21: UUID v4 기본 후보 생성 전략; AGraph가 생성기와 별도로 ID 할당 및 생애주기 유일성을 검증.
- [ ] Namespace 구조, 할당 이력 저장, 동시성 및 Snapshot/Restore와 Legacy 호환성의 구체적인 구현.
- [x] DP-12/DP-15/DP-30: 정규 Full/Partial Graph의 Endpoint Closure, 원본·Revision·scope 명시; 누락 정보는 별도 View 또는 오류.
- [x] DP-22: Cascade Deletion 기본, 최소 구조적 삭제 집합의 원자적 처리 및 제거 ID 재사용 금지.
- [ ] 명시적 Restrict 지원 범위, 영속 저장의 원자적 삭제 구현과 레거시 호환성.
- [x] DP-24: Entity 간 논리적 관계는 Edge로만 표현한다. Attribute의 논리적 Entity 참조를 허용하지 않는다.
- [ ] 기존 Entity 참조 Attribute가 있을 경우의 호환 및 migration 설계.
- [x] DP-25: Type은 선택적인 Attribute; 선언한 언어 독립적 Schema의 Attribute 및 Edge 끝점 제약 준수; 동등한 값/내용의 논리 Schema 검증 일치, 물리 Codec 검증 분리.
- [x] DP-26: 명시적 원자 Type 변경 허용, ID/Kind/구조 보존, Schema 및 전체 무결성 검증; 위반 Reject 및 기존 상태 유지.
- [x] DP-27: 발행 Schema Version 불변, 새 Version 정의/활성화 분리, 전체 검증 또는 명시적 원자 Migration; 위반 Reject/이전 상태 보존.
- [x] DP-28: Cardinality는 선택적 방향별 Min/Max, Edge 또는 Distinct Entity count; 최종 Graph 위반 시 Reject(삭제 충돌 포함).
- [x] DP-13: Core Invariant의 개별 논리 연산 검증 및 Domain Schema의 최종 Commit 검증; 내부 후보 비공개.
- [x] DP-29: 명시적 단일 Graph Transaction, Atomicity, Core 개별 논리 연산 검증 및 Schema 최종 검증, 후보 비공개, 실패 시 해당 변경 미확정. Atomic Batch는 하나의 논리 연산; 제8.2.1.1절 그림 41~44 및 C-193~C-197 참조.
- [x] DP-30: 최소 재귀 Closure, 전체 Attribute/원본 ID 보존, Partial View 구분 및 Valid/Invalid/Unknown 부분 검증, 권위 있는 Graph에서 Commit. 권한 제한 Attribute는 View; 누락 정보 삭제 해석 금지, 명시적 Mutation만 적용.
- [x] DP-10/DP-31: 읽기 전용 Query, 원본 연결로 유도한 FE/BE, Edge/Neighbor/Endpoint Inspection 분리, 명시적 Traversal 및 Walk/Trail/Path, 표현 독립·부분 완전성 보존.
- [x] DP-32: 불변 Graph ID, Revision/Content/Isomorphism 구별, 같은 논리 Graph의 ID 보존, 명시적 독립 Graph Merge/Mapping과 원본 보존, 미해결 충돌 Reject 및 대상 원자성. 논리 Graph 경계와 물리 저장 경계 독립; qualified identity는 직접 참조가 아님.
- [x] DP-33: 공통 Canonical Record, 초기 JSON, 명시적 값 Encoding·Payload 범위·Version 및 Validation, Checkpoint 복원 보장, 의미 보존 및 호환성.
- [ ] DP-33 구현: 정확한 JSON Wire 필드 문법, Version 호환성, 숫자/문자열/태그/Legacy ID Codec, Schema 식별, Checkpoint/Delta 및 Byte-level 정규화의 세부 사양.
- [ ] DP-32 구현: Graph ID 발급/충돌 검증, ID Mapping 및 Reconciliation API, Snapshot/Fork 복구 정책, Synchronization 및 범용 Isomorphism 탐색은 실제 요구에 따라 후속 설계.
- [ ] Query API/언어 문법, predicate/정렬·페이지 처리, 경로 알고리즘 및 DB Adapter 실행 계획의 구체적 설계.
- [ ] 부분 조회 API 및 scope/완전성 Metadata, 권한·전송·동기화 구현.
- [ ] Transaction API, 임시 예약 ID 처리, Revision/동시성 제어, 확정 결과 조회/재시도와 물리적 Commit 및 동기화 구현.
- [ ] Schema 언어, 미등록 Type 및 기타 전역 제약, Version 식별/Registry 및 물리적 Migration 구현, Type 최초 부여/제거 및 Cardinality 실행/API/동시성 검증 구현.
- [x] DP-14: Portable Profile과 Runtime Profile 구분; 기본 Portable 자료형 8개와 값 범위.
- [x] DP-23: 10과 10.0의 수치적 동등성 및 구조적 값 비교; Portable Integer/Number의 논리 값 제약 및 Schema Predicate 동등성 보존.
- [ ] Canonical codec, 확장 타입, Runtime 전용 값의 동등성 및 구체적인 구현 호환성.
- [x] DP-34: 공통 언어 독립 의미/오류 계약, 검증 우회 금지, Profile/Capability에 따른 공통 Conformance Test 및 SOCS Regression Test 분리; 언어별 API 이름/구조는 자유.
- [ ] DP-34 구현: 상세 연산 Signature, Error Code/우선순위 및 결과 record, Capability 선언, Fixture 문법과 Runner, 관리되는 변경 및 기존 API 호환 정책.
- [x] DP-35: 선택적 저장 기술 독립 Persistence, 권위 있는 상태/원자적 Incremental Commit 및 Checkpoint/부분 Loading/복원 구별; B(별도 Collection)와 C(공통 Entity Collection) 모두 허용, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 지원되는 물리 분할에서 단일 Graph의 권위 있는 Revision 및 원자성/무결성 유지; 미지원 레이아웃/연산 Reject.
- [ ] DP-35 구현: 실제 DB Schema 및 B/C Benchmark, ID 이력/Index/Codec, Adapter API, Query Pushdown, Revision/동시성/원자 저장 및 장애 복원 Protocol.
- [x] DP-36: 동일 Graph의 Revision/scope, 권위 상태 원자 확정과 초기 OCC/Reject, Snapshot/Delta 및 scope 진입·이탈, Request ID 중복 확정 방지와 Offline pending/미확인 결과 분리, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). Revision이 같아도 권한 Context 변경 시 표현 갱신 또는 무효화. Request Execution History 또는 동등한 중복 방지 보장 필수; 만료/미확인 요청 임의 재실행 금지.
- [ ] DP-36 구현: Revision token, Delta/Scope의 Wire 형식 및 권한 변경, Request ID/결과 이력의 보존·만료와 재시도/결과 확인, 물리적 Transaction 및 전송 방식, 지원 시 명시적 Merge 및 Offline Editing.
- [x] DP-37: 선택적 Authorization, 독립 무결성 검사, 기본 Deny 및 권위 환경 강제, 공통 Entity 권한 및 관계 기반 선택 모델, 권한 범위/Closure 및 Cascade 전체 효과 원자 검증, 권한·Revision 정합성, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 최신 권한 Context 검증 및 제한된 View 보호 정보의 비공개; 이전 공개 정보 완전 회수 가정 금지.
- [ ] DP-37 구현: Principal/인증과 정책 평가/강제, UI/Query/Delta/Adapter 우회 차단, 권한 관리/위임 및 정책 Version/캐시 일관성, 공통 C-151~C-162 검증.
- [x] DP-38: 선택적 History/Audit/Recovery, 확정 이력 보존, Full/Delta/Hybrid, 신규 Revision의 명시적 복원·보정, 동일 원래 Entity의 조건부 복원, 복구와 외부 효과 중복 방지, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). State History/Audit은 선택적이며 ID/Request 이력 보장을 약화하지 않음; 그림 116~118, C-208~C-212 참조.
- [ ] DP-38 구현: History 보존 기간/Checkpoint 주기와 Audit 형식·권한, 복원/Compensation·동일 Entity 검증, 확정 Delta Replay 및 장애 복구·외부 효과 조정, 공통 C-163~C-176 검증.

이 체크리스트는 [FORMAL_MODEL.md](FORMAL_MODEL.md)의 Decision register에 연결된다. 체크 해제 항목은 이론 미합의 사항이 아니라 후속 구현·검증 작업이다. DP-09, DP-10, DP-11, DP-12, DP-13, DP-14, DP-15, DP-16, DP-17, DP-18, DP-19, DP-20, DP-21, DP-22, DP-23, DP-24, DP-25, DP-26, DP-27, DP-28, DP-29, DP-30, DP-31, DP-32, DP-33, DP-34, DP-35, DP-36, DP-37 및 DP-38은 합의 사항으로 반영했다. DP-01~DP-08의 기본 원칙도 확정되었다. 모든 이론 검토를 종료했으며 세부 구현 및 검증 작업은 구현 단계에서 수행한다.

<a id="sec-8"></a>
## 8. 근거와 범위

이 문서는 프로젝트 소유자와의 설계 논의 및 해당 GitHub 구현을 기반으로 작성한 **프로젝트 자체의 확정 이론 명세 v1.0.1**이다(수학적 모델 v1.0 유지). 기존 수학 문헌의 정리나 검증된 외부 표준이라고 주장하지 않는다.

- [Original JavaScript AGraph README](https://github.com/mhhwang2002/agraph/blob/master/README.md)
- [Original JavaScript AGraph implementation](https://github.com/mhhwang2002/agraph/blob/master/AGraph.js)
- [SOCS Python AGraph implementation](https://github.com/mhhwang2002/SOCS/blob/main/src/socs/graph/agraph.py)
- [SOCS Attribute dictionary](https://github.com/mhhwang2002/SOCS/blob/main/src/socs/graph/attributes.py)

현재 GetRankPoint의 실제 DB Schema는 분석하지 않았다. 따라서 테니스 모델과 저장 방식은 아직 응용 예시이며 확정 설계가 아니다.

<a id="principles-index"></a>
## Index — 주제 색인

| Term | Principles |
|---|---|
| API Contract / Language Binding | [DP-34](#dp-34) |
| Adjacency / Neighbor | [DP-10](#dp-10), [DP-31](#dp-31) |
| Atomicity / Cascade Deletion | [DP-22](#dp-22), [DP-29](#dp-29) |
| Atomicity / Graph Transaction | [DP-13](#dp-13), [DP-29](#dp-29) |
| Atomic Batch Operation / Edge content uniqueness | [DP-13](#dp-13), [DP-18](#dp-18), [DP-19](#dp-19), [DP-29](#dp-29) |
| Logical Graph boundary / Cross-Graph Edge | [DP-09](#dp-09), [DP-32](#dp-32), [DP-35](#dp-35) |
| Authorization Context / Restricted Partial View | [DP-12](#dp-12), [DP-30](#dp-30), [DP-36](#dp-36), [DP-37](#dp-37) |
| Identity and Request History / Optional State History | [DP-20](#dp-20), [DP-35](#dp-35), [DP-36](#dp-36), [DP-38](#dp-38) |
| Core / Domain Invariant and validation boundary | [DP-13](#dp-13), [DP-29](#dp-29) |
| Backward compatibility / API, behavior, data (optional API compatibility) | [DP-16](#dp-16) |
| Specification-first redesign / Regression | [DP-16](#dp-16), [DP-34](#dp-34) |
| Legacy compatibility / explicit migration / integration gate | [DP-16](#dp-16), [DP-34](#dp-34) |
| Canonical Representation / JSON | [DP-33](#dp-33) |
| Cardinality constraints | [DP-28](#dp-28) |
| Commit / Rollback / Revision | [DP-29](#dp-29) |
| Conformance / Capability / Test Fixture | [DP-34](#dp-34) |
| Controlled mutation / Mutable alias | [DP-34](#dp-34) |
| Error contract / Outcome semantics | [DP-29](#dp-29), [DP-30](#dp-30), [DP-34](#dp-34) |
| Edge uniqueness and explicit merge | [DP-18](#dp-18), [DP-19](#dp-19) |
| Endpoint closure | [DP-12](#dp-12), [DP-30](#dp-30) |
| Entity identity | [DP-01](#dp-01), [DP-02](#dp-02), [DP-11](#dp-11), [DP-20](#dp-20) |
| Entity Kind immutability / Kind versus Type | [DP-11](#dp-11), [DP-26](#dp-26), [DP-38](#dp-38) |
| Explicit relationships | [DP-24](#dp-24) |
| Graph identity / revision / equality | [DP-32](#dp-32) |
| Graph Merge / Reconciliation | [DP-19](#dp-19), [DP-32](#dp-32) |
| Graph Query / Traversal | [DP-31](#dp-31) |
| Persistence / Storage Adapter | [DP-35](#dp-35) |
| Physical layout B/C / Common ID | [DP-01](#dp-01), [DP-20](#dp-20), [DP-35](#dp-35) |
| Full / Partial / Lazy Loading | [DP-30](#dp-30), [DP-35](#dp-35) |
| Authoritative state / Incremental Commit | [DP-29](#dp-29), [DP-35](#dp-35) |
| Multi-club participation / Integrated Graph | [DP-24](#dp-24), [DP-32](#dp-32), [DP-35](#dp-35) |
| Distributed consistency / Revision history | [DP-29](#dp-29), [DP-35](#dp-35), [DP-36](#dp-36) |
| Snapshot / Delta synchronization | [DP-30](#dp-30), [DP-33](#dp-33), [DP-36](#dp-36) |
| Idempotency / Request ID / Retry | [DP-34](#dp-34), [DP-36](#dp-36) |
| Scope entry / exit and authorization | [DP-30](#dp-30), [DP-36](#dp-36), [DP-37](#dp-37) |
| Authorization / Default deny / Enforcement | [DP-37](#dp-37) |
| ReBAC / Permission relationships | [DP-24](#dp-24), [DP-37](#dp-37) |
| Authorized Partial Graph / Closure | [DP-30](#dp-30), [DP-37](#dp-37) |
| Authorized Cascade / Atomic mutation | [DP-22](#dp-22), [DP-29](#dp-29), [DP-37](#dp-37) |
| Offline pending / conditional convergence | [DP-36](#dp-36) |
| History / Audit / Retention | [DP-38](#dp-38) |
| Snapshot / Delta / Hybrid recovery | [DP-35](#dp-35), [DP-36](#dp-36), [DP-38](#dp-38) |
| Compensation / Authoritative restoration | [DP-29](#dp-29), [DP-38](#dp-38) |
| Entity restoration / ID non-reuse | [DP-20](#dp-20), [DP-38](#dp-38) |
| SOCS branching / Crash recovery | [DP-16](#dp-16), [DP-32](#dp-32), [DP-38](#dp-38) |
| Payload / Checkpoint / Delta | [DP-29](#dp-29), [DP-30](#dp-30), [DP-32](#dp-32), [DP-33](#dp-33) |
| Partial Graph / Partial View | [DP-15](#dp-15), [DP-30](#dp-30) |
| Portable value semantics | [DP-14](#dp-14), [DP-23](#dp-23) |
| Portable Integer / Number predicates | [DP-14](#dp-14), [DP-23](#dp-23), [DP-25](#dp-25) |
| Snapshot / Fork / Synchronization | [DP-29](#dp-29), [DP-30](#dp-30), [DP-32](#dp-32) |
| Regression tests | [DP-16](#dp-16), [DP-34](#dp-34) |
| Schema version evolution | [DP-27](#dp-27) |
| Schema validation / Semantic equality and Codec boundary | [DP-23](#dp-23), [DP-25](#dp-25), [DP-33](#dp-33) |
| Tagged Encoding / Deserialization | [DP-23](#dp-23), [DP-33](#dp-33) |
| Type / Schema | [DP-25](#dp-25) |
| Type mutation | [DP-26](#dp-26) |
| Unknown validation | [DP-30](#dp-30) |
| Walk / Trail / Path | [DP-31](#dp-31) |
