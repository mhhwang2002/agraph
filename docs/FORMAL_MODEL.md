# AGraph — Formal Model and Theoretical Foundations

**Version:** 1.0.1  
**Status:** Final theoretical specification (v1.0 mathematical model); DP-16 implementation compatibility policy amended in v1.0.1. All 38 principles, 22 decisions and 8 review issues remain agreed. Implementation and validation remain future work.  
**Date:** 2026-12-27  
**Companion:** [DESIGN_PRINCIPLES.md](DESIGN_PRINCIPLES.md)

<!-- TOC-BEGIN -->
## 목차 (Contents)

- [1. 문제 정의 (Motivation)](#sec-1)
- [2. 기본 개념 (Abstract graph)](#sec-2)
- [3. 기존 모델과의 수학적 관계](#sec-3)
  - [3.5. Specification-first implementation, migration and profiles (agreed)](#sec-3-5)
- [4. Entity identity](#sec-4)
  - [4.1. Graph-local identity](#sec-4-1)
    - [4.1.1. Identity and structural kind immutability (agreed DP-11)](#sec-4-1-1)
  - [4.1.4. Graph identity and revision (agreed)](#sec-4-1-4)
    - [4.1.5. Logical Graph boundary and physical storage (agreed DP-09/32/35)](#sec-4-1-5)
  - [4.4. Graph merge and identity reconciliation (agreed)](#sec-4-4)
- [5. Attribute values and portability](#sec-5)
  - [5.2. Explicit relationships: attributes are values (agreed)](#sec-5-2)
  - [5.4. Optional Entity typing and schema validation (agreed)](#sec-5-4)
    - [5.4.6. Semantic equality preservation in schema validation (agreed DP-23/25)](#sec-5-4-6)
- [6. Adjacency, traversal and subgraphs](#sec-6)
  - [6.1. Forward and backward adjacency](#sec-6-1)
  - [6.3. Partial Graph and endpoint closure (agreed)](#sec-6-3)
  - [6.4. Partial Graph, Partial View and validation (agreed)](#sec-6-4)
  - [6.5. Graph Query and Traversal Semantics (agreed)](#sec-6-5)
- [7. Integrity invariants](#sec-7)
- [8. Mutation semantics](#sec-8)
  - [8.2.1.1. Edge uniqueness and Atomic Batch Operations (agreed DP-19/29)](#sec-8-2-1-1)
  - [8.2.2. Controlled Entity Type mutation (agreed)](#sec-8-2-2)
  - [8.3. Entity deletion: cascade (agreed)](#sec-8-3)
  - [8.5. Versioned Schema evolution and migration (agreed)](#sec-8-5)
  - [8.6. Schema-defined Cardinality constraints (agreed)](#sec-8-6)
  - [8.7. Graph Transaction and Atomicity (agreed)](#sec-8-7)
    - [8.7.3. Invariant preservation: Core versus domain constraints (agreed DP-13)](#sec-8-7-3)
- [9. Equality and semantic equivalence (agreed)](#sec-9)
  - [9.1. Identity, revision and ID-preserving content equality](#sec-9-1)
  - [9.2. Structural isomorphism with ID mapping](#sec-9-2)
- [10. Representations and transformations](#sec-10)
  - [10.3. Canonical Graph representation and interchange format (agreed)](#sec-10-3)
  - [10.4.1. Payload kind and persistent checkpoint (agreed)](#sec-10-4-1)
- [11. Example: GetRankPoint](#sec-11)
- [12. AGraph API Contract and Conformance (agreed)](#sec-12)
  - [12.2. Formal operational contract](#sec-12-2)
  - [12.4. Controlled mutation and invariant protection](#sec-12-4)
  - [12.6. Common fixtures and test runners](#sec-12-6)
  - [12.8. Conformance scenario register](#sec-12-8)
- [13. AGraph Persistence and Storage Adapter Architecture (agreed)](#sec-13)
  - [13.3. Authoritative committed state and round-trip preservation](#sec-13-3)
  - [13.4. Physical storage alternatives A, B and C](#sec-13-4)
  - [13.5. GetRankPoint example: one Player, multiple Clubs and Leagues](#sec-13-5)
  - [13.7. Full checkpoint and incremental commit](#sec-13-7)
- [14. AGraph Synchronization and Distributed Consistency (agreed)](#sec-14)
  - [14.3. Concurrent changes and conflict policy](#sec-14-3)
  - [14.4. Revision-aware snapshot and delta synchronization](#sec-14-4)
  - [14.5. Partial Graph synchronization and scope transitions](#sec-14-5)
  - [14.6. Network failure, request identity and idempotent retry](#sec-14-6)
- [15. AGraph Authorization and Access Control (agreed)](#sec-15)
  - [15.2. Authorization scope and decision semantics](#sec-15-2)
  - [15.4. Authorization relationships as an AGraph](#sec-15-4)
  - [15.5. Authorized Partial Graph and traversal](#sec-15-5)
    - [15.5.1. Authorization-aware Partial View and synchronization (agreed DP-12/30/36/37)](#sec-15-5-1)
  - [15.6. Authorization for cascade deletion and atomic mutations](#sec-15-6)
- [16. AGraph History, Audit and Recovery (agreed)](#sec-16)
  - [16.2. History representation: full snapshots, deltas and hybrid checkpoints](#sec-16-2)
  - [16.3. Audit trail and retained history](#sec-16-3)
  - [16.4. Historical reconstruction versus authoritative restoration](#sec-16-4)
  - [16.5. Entity restoration without identity reuse](#sec-16-5)
  - [16.8. Crash recovery and disaster recovery](#sec-16-8)
  - [16.10.1. Identity, request and state history (agreed DP-20/35/36/38)](#sec-16-10-1)
- [17. 확정 설계 결정 (Decision register)](#sec-17)
  - [17.1. Specification consistency review (completed)](#sec-17-1)
- [18. 다음 단계](#sec-18)
- [19. Source basis and limitations](#sec-19)
- [Index — 주제 색인](#topic-index)
<!-- TOC-END -->

<a id="sec-1"></a>
## 1. 문제 정의 (Motivation)

AGraph의 목표는 여러 물리적 자료구조를 동일하게 만드는 것이 아니라, 하나의 논리적 관계 모델을 서로 다른 물리적 자료구조에 표현하고 그 표현 사이에서 정보를 교환할 수 있게 하는 것이다.

이를 위해 다음 세 가지를 분리한다.

1. **Abstract model:** Entity, identity, attributes, directed relationships의 수학적 정의.
2. **Representation:** JavaScript, Python, MongoDB, SQL 등에 대한 구현 표현.
3. **Transformation:** Representation 사이의 정보 보존 규칙.

이 문서는 첫 번째를 정의하고 두 번째와 세 번째가 만족해야 할 조건을 제안한다. 구현 클래스와 데이터베이스 Collection은 이 정의의 결과물이지 출발점이 아니다.

**규범적 상태:** Vertex와 Edge의 공통 Entity 관점, Graph-local identity, storage-independent logical identity, 명확한 변환 및 의미 보존은 합의된 방향이다. 본 최종 이론 명세(v1.0.1; 수학적 모델 v1.0 유지)는 DP-13의 Core Invariant와 Domain Schema Invariant 검증 시점 확정에 이어 DP-16의 구현 재설계 허용과 신규 공리 및 계산 정확성 검증의 경계 및 DP-23/25의 논리적 Attribute 동등성과 Schema 검증 일관성에 이어 DP-11의 ID 및 구조적 Kind 불변성과 DP-19/29의 Atomic Batch Operation 검증 경계 및 DP-09/32/35의 논리 Graph와 물리 저장 경계 구분, DP-12/30/36/37의 권한 적용 Partial View 및 동기화 계약, DP-20/35/36/38의 세 가지 이력 계약 구분을 확정한다. 기존 합의에 따라 Edge의 두 끝점으로 Vertex와 Edge 모두를 허용하고, 각 Edge의 Source와 Destination을 각각 하나로 유지하며, 하나의 범용 Core를 기반으로 기존 Python/JavaScript와 SOCS의 API·구조·호출부 변경 및 재설계를 허용하되 계산 정확성을 회귀 검증한다는 개정 합의를 반영한다. Edge의 자기·순환 참조는 추상 모델에서 허용하되 구체적 사용 사례가 생길 때 구현한다. 또한 Parallel Edge를 허용하지만 동일한 끝점 및 동등한 전체 Attribute를 갖는 Edge는 중복 등록하지 않으며, 중복을 유발하는 변경은 Reject하고 병합은 명시적 연산으로 수행한다. Entity ID는 생성 후 동일한 논리 Graph 내에서 불변이며, 삭제·병합으로 제거된 ID는 새로운 Entity에 재사용하지 않는다. 새 AGraph 구현에서는 UUID v4를 기본 ID 후보 생성 전략으로 채택하고 ID 할당의 유일성 책임을 생성기와 구분한다. Entity 삭제의 기본 정책은 구조적 참조를 따라 재귀적으로 삭제하는 Cascade Deletion이며, 삭제 집합 전체를 원자적으로 처리한다. Attribute 값은 Portable Profile과 Runtime Profile을 구분하며 기본 Portable 자료형 8개를 정의한다. 정수와 Float의 수치 값이 정확히 같으면 표현 타입과 무관하게 동일한 Attribute로 판단한다. Entity 간 논리적 관계는 오직 Edge로 표현하며 Attribute 내부의 논리적 Entity 참조를 금지한다. Entity Type은 선택적 Attribute로 표현하고, 선언한 언어 독립적 Schema의 Attribute 및 Edge 끝점 제약을 준수한다(DP-25). 동일 Entity의 Type은 ID와 Kind를 보존하는 명시적 원자 연산으로 변경할 수 있으며 무결성 또는 Schema 위반 시 Reject한다(DP-26). 발행된 Schema는 불변이고 새 Version을 정의하여 전체 Graph 검증 또는 명시적 원자 Migration 이후에만 활성화한다(DP-27). 관계 Cardinality는 선택적 Schema 제약으로 정의하고 Edge 또는 서로 다른 Entity 수의 Min/Max를 방향별로 검증하며 제약 위반 시 최종 변경 전체를 Reject한다(DP-28). 여러 변경은 하나의 논리 Graph에 대한 명시적 원자 Transaction으로 묶을 수 있으며, 구조적 공리는 개별 연산에서 유지하고 Schema 및 Cardinality는 최종 Commit에서 검증한다(DP-29). 권위 있는 확정 상태를 보호하며 실패 시 해당 Transaction의 변경을 반영하지 않는다. 정규 Partial Graph는 원본 Entity의 완전한 정보와 Endpoint Closure를 보존하며 불완전한 Partial View와 구별한다. 원본·Revision·조회 범위를 명시하고 부분 검증은 Valid/Invalid/Unknown으로 구분한다(DP-30). Query는 읽기 전용으로 정의하고 Selection, Edge/Neighbor 집합, 명시적 방향·반복 정책의 Traversal, Endpoint Inspection 및 Walk/Trail/Path를 구분한다. 부분 결과의 범위·완전성과 표현 간 조회 의미를 보존한다(DP-31). 논리 Graph는 불변의 Graph ID를 가지며, Identity, Revision, Content Equality 및 Structural Isomorphism을 구별한다. 같은 논리 Graph의 변환은 ID를 보존한다. 독립 Graph Merge는 명시적 Mapping과 Reconciliation을 거쳐 미해결 충돌 시 Reject하고 대상 Graph에 원자적으로 적용한다(DP-32). 언어 독립 Canonical Representation과 초기 JSON 형식, 공통 Entity Record, 값 Encoding·Payload 범위·검증·Version 분리 및 의미 보존을 합의한다(DP-33). 공통 API Contract, 검증을 우회하지 않는 Mutation, 논리적 오류 및 결과 의미, 지원 Profile/Capability 선언과 공통 Conformance Test, 기존 SOCS 회귀 검증을 합의한다(DP-34). 선택적 DB 독립 Persistence, 권위 있는 확정 상태, 원자적 Incremental Commit 및 Checkpoint/Loading 구분, 물리적 저장 방법 B(별도 Collection)와 C(공통 Entity Collection)의 동등한 허용을 합의한다(DP-35). 동일 Graph의 분산 표현은 확정 Revision과 scope를 명시하고 권위 있는 Graph에서 초기 OCC/충돌 Reject, Revision 기반 Snapshot/Delta, scope 진입·이탈 구별 및 Request ID에 의한 중복 Commit 방지, Offline 후보 분리를 합의한다(DP-36). Authorization은 선택적 Capability로서 Graph 무결성 및 Revision 검사와 독립적으로 판단하며 기본 Deny, 권위 환경에서의 강제, Entity/Attribute/Operation별 정책, 권한 관계의 선택적 AGraph 표현, 조회/Closure 및 전체 Cascade 영향에 대한 권한 검증과 원자 Reject를 합의한다(DP-37). History/Audit 및 Recovery는 선택적 기능이며 보존 범위의 Append-only 확정 이력, Snapshot/Delta/Hybrid, 신규 Revision의 명시적 보정과 조건부 동일 Entity 복원, 확정 상태의 장애 복구와 외부 효과 중복 방지, SOCS의 가상 분기 보호를 합의한다(DP-38). 이 선택적 History와 별개로 ID Allocation History는 필수이며 DP-36 지원 시 Request Execution History의 중복 Commit 방지 보장도 필수이다(Issue 8). 명시적 Restrict 지원 범위, 구체적인 codec과 확장 타입, 부분 조회 및 동기화 구현, Query API 및 실행 계획, Transaction API 및 물리적 동시성 제어, 임시 ID 예약 처리, ID 할당 이력 관리, 복원 및 Legacy 호환성, 정확한 API Binding/오류 코드 및 Test Fixture 문법, Storage Adapter/물리 Schema와 Loading 정책, 동기화 메시지와 Request 이력 관리·재시도 Protocol, 구체적인 권한 정책 문법/위임 및 권한 Version과 검증 구현, History 보존/Checkpoint 주기와 복원·장애 복구 Protocol 등 세부 구현은 아직 검토 대상이다.

```mermaid
flowchart TB
    G["AGraph - abstract logical model"]
    DB["Persistent storage (MongoDB / SQL)"]
    S["Server memory (Python)"]
    C["Client memory (JavaScript)"]
    G -. represents .-> DB
    G -. represents .-> S
    G -. represents .-> C
    DB <-->|Transformation| S
    S <-->|Transformation| C
    classDef model fill:#dbeafe,stroke:#1d4ed8,color:#172554;
    classDef physical fill:#f1f5f9,stroke:#64748b,color:#0f172a;
    class G model;
    class DB,S,C physical;
```

*그림 1. 하나의 추상 AGraph를 DB, Server 및 Client에서 서로 다른 자료구조로 표현한다. 변환은 논리적 의미를 보존해야 한다.*

<a id="sec-2"></a>
## 2. 기본 개념 (Abstract graph)

<a id="sec-2-1"></a>
### 2.1. Entity space

식별자들의 집합(ID universe)을 $U$라 하자. 하나의 Graph 내의 Entity ID 집합을 $X$라 한다.

$$
X\subseteq U,\qquad |X|<\infty.
$$

Entity ID와 Entity 자체를 구별하고 싶다면 Entity 집합 $\mathcal X$와 식별 함수 $\iota:\mathcal X\to U$를 사용한다.

$$
\forall x,y\in\mathcal X:\quad \iota(x)=\iota(y)\implies x=y.
$$

즉, $\iota$는 단사(injective)이다. 이 문서에서는 간결성을 위해 각 Entity를 그 ID로 나타내어 $X=\iota(\mathcal X)$라 적는다. 이후 $x\in X$는 ID로 식별된 논리적 Entity를 의미한다.

<a id="sec-2-2"></a>
### 2.2. Vertex and Edge

$X$를 두 역할로 분류한다.

$$
X=V\mathbin{\dot\cup}E,\qquad V\cap E=\varnothing.
$$

여기서 $V$는 Vertex ID 집합이고 $E$는 Edge ID 집합이다. 두 역할은 분리되어 있지만, 동일한 Entity ID 공간을 공유한다. 즉 Vertex와 Edge 모두 일급 Entity이며 서로 다른 언어 클래스나 물리적 Table에 저장될 수 있다.

Edge의 두 끝점을 다음 전함수(total function)로 정의한다.

$$
s:E\to X,\qquad t:E\to X.
$$

$s(e)$는 Edge $e$의 Source, $t(e)$는 Destination이다. 따라서 연결은 방향성을 갖는다.

**Agreed (DP-09, D-01).** $s,t$의 공역은 $X=V\cup E$ 전체이다. 각 Edge는 정확히 하나의 Source와 하나의 Destination을 갖는다. 두 끝점에 복수의 Entity를 직접 할당하는 Hyperedge는 현재의 정의 범위에 포함하지 않는다. 응용 프로그램은 별도의 제약조건으로 허용하는 끝점의 종류를 제한할 수 있다.

그 결과 다음 네 종류의 관계를 동일한 규칙으로 표현할 수 있다.

| Source | Destination | 예시 |
|---|---|---|
| Vertex | Vertex | 문서의 저자, 경기의 두 팀 |
| Vertex | Edge | 대회가 특정 경기를 포함 |
| Edge | Vertex | 경기라는 관계가 장소와 연결 |
| Edge | Edge | 관계 사이의 의존성 |

```mermaid
flowchart TB
    subgraph VV["Vertex to Vertex"]
      direction LR
      A((v1)) -->|source| E1[e1] -->|destination| B((v2))
    end
    subgraph VE["Vertex to Edge"]
      direction LR
      C((v3)) -->|source| E2[e2] -->|destination| D[e3]
    end
    subgraph EV["Edge to Vertex"]
      direction LR
      F[e4] -->|source| E5[e5] -->|destination| H((v4))
    end
    subgraph EE["Edge to Edge"]
      direction LR
      J[e6] -->|source| E7[e7] -->|destination| K[e8]
    end
    classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef edge fill:#fef3c7,stroke:#b45309,color:#78350f;
    class A,B,C,H vertex;
    class E1,E2,D,F,E5,J,E7,K edge;
```

*그림 2. 네 가지 끝점 조합의 incidence 표현. 원은 Vertex, 사각형은 Edge이다. 각 행 가운데 Edge의 두 끝점만 나타냈으며 끝점인 다른 Edge 자체의 연결 정보는 생략했다.*

<a id="sec-2-3"></a>
### 2.3. Attribute function

$K$를 Attribute 이름의 집합, $D$를 값의 영역(Value Domain)이라 하자. 하나의 Entity가 보유하는 Attribute는 유한 부분함수로 나타낼 수 있다.

$$
\mathcal M(K,D)=\{m:K\rightharpoonup D\mid |\operatorname{dom}(m)|<\infty\}.
$$

전체 Graph의 Attribute 함수는 다음과 같다.

$$
a:X\to\mathcal M(K,D).
$$

$x$의 이름 $k$에 대한 속성 값은 $a(x)(k)$이다. $k$가 설정되지 않은 상태와 명시적인 null 값은 구분한다.

$$
\begin{aligned}\mathrm{Absent}(x,k)&\iff k\notin\operatorname{dom}(a(x)),\\
\mathrm{Null}(x,k)&\iff k\in\operatorname{dom}(a(x))\land a(x)(k)=\mathrm{null}.\end{aligned}
$$

Vertex뿐 아니라 Edge도 동일한 Attribute 함수의 정의역에 속한다. DP-24에 따라 Attribute는 값만 표현하고 Entity 간의 논리적 관계는 Edge에서만 표현한다(제5.2절). 구조적 ID, Source, Destination은 추상 모델에서 Attribute와 별개의 항목이다. 물리적 document에서는 필요에 따라 같은 Object 안에 둘 수 있지만 사용자 Attribute와 충돌하지 않도록 규칙을 정의해야 한다.

Attribute map의 동등성을 정의할 때는 동일한 Attribute 이름 집합 및 각 대응 값의 의미적 동등성을 요구한다. 값 영역 $D$에 정의된 type-aware equivalence를 $\equiv_D$라 하면,

$$
\begin{aligned}
m_1\equiv_{\mathcal M}m_2\iff{}&
\operatorname{dom}(m_1)=\operatorname{dom}(m_2)\\
&{}\land\ [\forall k\in\operatorname{dom}(m_1):
m_1(k)\equiv_D m_2(k)].
\end{aligned}
$$

비교 대상은 전체 사용자 Attribute이다. Entity ID, Source 및 Destination은 별도의 구조적 필드이므로 Attribute 동등성에서 제외된다. 값 타입별 비교는 제5절 및 D-06의 규칙을 따른다. 특히 DP-23에 따라 정수 10과 Float 10.0은 같은 수치 값으로 판단한다.

<a id="sec-2-4"></a>
### 2.4. Formal definition

이상의 요소를 종합하여 AGraph의 추상 모델을 다음과 같이 제안한다.

> **Definition 1 (AGraph).** An attributed graph is a finite entity set partitioned into vertices and edges, with directed source and destination functions and an attribute map defined over all entities. Distinct edges cannot have identical endpoints and equivalent complete attribute maps. All logical relationships between entities are expressed by edges, never by references in attribute values.

$$
\boxed{G=(X,V,E,s,t,a)}
$$

단, 다음 조건을 만족한다.

$$
\begin{aligned}
&X=V\mathbin{\dot\cup}E,\\
&s,t:E\to X,\\
&a:X\to\mathcal M(K,D),\\
&|X|<\infty,\\
&\forall e_1,e_2\in E:\\
&\quad s(e_1)=s(e_2)\land t(e_1)=t(e_2)\\
&\quad{}\land a(e_1)\equiv_{\mathcal M}a(e_2)\implies e_1=e_2.
\end{aligned}
$$

$X$는 $V\cup E$에서 유도 가능하지만 문서의 논의를 명확히 하기 위해 포함했다. DP-32에 따라 불변 Graph ID를 이 구조적 Tuple과 별개로 결합한다(제4.1.4절). 추가적인 Graph Metadata와 도메인 제약도 구조적 Tuple과 구별한다. DP-25에서 Type을 선택적인 Attribute로 표현하므로 기본 Tuple에 독립적인 Type 함수나 Schema를 추가할 필요가 없다(제5.4절).

<a id="sec-3"></a>
## 3. 기존 모델과의 수학적 관계

<a id="sec-3-1"></a>
### 3.1. Original JavaScript formulation

기존 JavaScript README는 AGraph를 $G=(VE,A)$, $A\subseteq VE\times VE$로 표현한다. 그 표현은 Vertex와 Edge가 공통 집합을 구성한다는 철학을 이미 담고 있다. 구현에는 Entity의 ID를 키로 하는 `VE`와 forward/backward adjacency 구조가 있다.

본 명세의 $X$는 개념적으로 기존 $VE$에 대응한다. 다만 Source와 Destination의 역할, self-loop, Edge의 ID, 병렬 관계를 모호하게 만들지 않기 위해 $s,t$를 별도의 함수로 명시한다.

<a id="sec-3-2"></a>
### 3.2. Incidence representation

새 모델은 다음의 역할이 구분된 incidence 관계로도 표현할 수 있다.

$$
I_s=\{(s(e),e)\mid e\in E\},\qquad
I_t=\{(e,t(e))\mid e\in E\}.
$$

또는 역할 라벨을 포함하여

$$
I_G=\{(s(e),e,\mathrm{source})\mid e\in E\}
\cup\{(e,t(e),\mathrm{target})\mid e\in E\}.
$$

일반적인 경우 별도의 Edge Entity를 중심으로 두 incidence 관계가 형성된다.

```text
       source-incidence       target-incidence
v1 --------------------> e1 --------------------> v2

v3 --------------------> e2 --------------------> e1
```

여기서 e1과 e2는 모두 Edge Entity이다. 두 번째 연결은 다른 Edge를 Destination으로 갖는다. 단순히 라벨 없는 $(x,y)$의 집합만 저장하면 특정 관계의 역할이 모호해질 수 있으므로 역할을 구분한다.

<a id="sec-3-3"></a>
### 3.3. Vertex-only graph as a special case

새 Edge 유일성 공리를 만족하는 directed multigraph는 다음 끝점 제약을 추가한 AGraph로 표현할 수 있다.

$$
s(E)\subseteq V,\qquad t(E)\subseteq V.
$$

현재 SOCS의 Python `agraph.py`는 이 제한을 구현한다. `add_edge(src, dst, attrs)` 호출에서 두 끝점은 등록된 Vertex여야 한다. 또한 현재 Edge의 식별은 메모리 객체에 기반하며 명시적인 영속 ID 필드는 없다.

따라서 현 구조는 적절한 ID 대응을 부여하고 새 Edge 유일성 공리도 만족하면 AGraph의 제한된 형태로 표현할 수 있다. 그러나 임의의 Edge-to-Edge 관계까지 기존 Python 구조로 그대로 역변환할 수 있다고 가정해서는 안 된다. 일반화된 모델에 대한 변환은 구현 확장 또는 명시적인 제한된 호환 프로파일을 필요로 한다.

공통 논리적 ID 공간과 속성 영역에서 전체 AGraph의 집합을 $\mathcal G$라 하고, Vertex-only 조건을 만족하는 Graph 집합을 다음과 같이 둔다.

$$
\mathcal G_V=
\{G\in\mathcal G\mid s(E)\cup t(E)\subseteq V\}
\subseteq\mathcal G.
$$

이는 새 Edge 유일성 공리를 만족하는 Vertex-only Graph가 일반 AGraph의 특수한 형태임을 뜻한다. 모든 기존 SOCS Graph가 자동으로 이 부분집합에 속한다고 가정하지 않는다. 기존 코드가 완전히 동일한 내용의 Edge들을 별개로 저장했다면, 신규 무결성 공리와 충돌할 수 있다. ID 대응 및 API 호환성과 함께 이 경우를 검증해야 한다(제3.5절).

<a id="sec-3-4"></a>
### 3.4. Parallel edges and loops

**Agreed (DP-18, D-03).** 동일한 Source와 Destination을 갖는 서로 다른 Edge를 Parallel Edge라 한다.

$$
e_1\ne e_2,\quad s(e_1)=s(e_2),\quad t(e_1)=t(e_2).
$$

AGraph는 Parallel Edge를 허용한다. 단, 두 Edge의 전체 Attribute map도 동등한 경우에는 동일한 관계로 간주하며 별도의 Edge로 중복 등록할 수 없다.

**Axiom (Edge content uniqueness).** 모든 $e_1,e_2\in E$에 대해,

$$
\boxed{\begin{aligned}
&s(e_1)=s(e_2)\land t(e_1)=t(e_2)\\
&{}\land a(e_1)\equiv_{\mathcal M}a(e_2)\implies e_1=e_2.
\end{aligned}}
$$

따라서 Parallel Edge의 존재는 $a(e_1)\not\equiv_{\mathcal M}a(e_2)$를 필요로 한다. Entity ID 자체는 내용 비교에 포함하지 않는다. ID의 유일성과 Edge 내용의 유일성은 서로 다른 조건이다.

Attribute map의 동등류를 $[a(e)]$라 하자. 그러면 이 공리는 다음 함수가 단사인 것과 동치이다.

$$
\sigma:E\to X\times X\times
(\mathcal M(K,D)/{\equiv_{\mathcal M}}),
$$

$$
\sigma(e)=(s(e),t(e),[a(e)]).
$$

이는 끝점 쌍만을 유일하게 하는 제약이 아니다. 동일한 두 Entity를 연결하는 여러 Edge를 허용하고, 네 가지 끝점 조합에 같은 공리를 적용한다. Vertex의 Attribute 비교에는 이 Edge 전용 공리를 적용하지 않는다.

| Source | Destination | Attribute map | 판단 |
|---|---|---|---|
| 동일 | 동일 | 동등 | 동일 관계; 중복 등록 불가 |
| 동일 | 동일 | 비동등 | 서로 다른 Parallel Edge |
| 동일 | 상이 | 임의 | 서로 다른 관계 |
| 상이 | 동일 | 임의 | 서로 다른 관계 |

예를 들어 두 팀이 서로 다른 날에 치른 경기는 동일한 스코어라도 경기 일시 또는 경기 식별용 도메인 Attribute로 구별할 수 있다. 이처럼 실제로 별개인 관계는 그 차이를 나타내는 Attribute를 가져야 한다.

**Agreed (DP-19, D-03).** 새 Edge 등록 또는 기존 Edge의 Attribute/끝점 변경이 내용 중복을 유발하면 기본적으로 Reject한다. Merge는 명시적인 별도 연산이며, 상세한 변경 의미는 제8.2.1절에서 논의한다. 여러 Entity의 상호 의존적인 변경을 하나의 Atomic Batch Operation으로 정의할 수 있으며 Core 공리를 완화하지 않는다(제8.2.1.1절).

```mermaid
flowchart LR
    subgraph OK["Allowed - different attributes"]
      direction LR
      A((A)) -->|e1: cost 10| B((B))
      A -->|e2: cost 20| B
    end
    subgraph BAD["Rejected - equal complete attributes"]
      direction LR
      C((A)) -->|e1: cost 10| D((B))
      C -.->|new e: cost 10| D
    end
    classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
    classDef invalid fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d;
    class A,B valid;
    class C,D invalid;
```

*그림 3. Parallel Edge의 허용과 거부. 예시에서 cost만 Attribute로 존재한다고 가정한다. 동일한 전체 Attribute의 새 Edge 등록은 ID가 달라도 거부한다.*

**Agreed (DP-17, D-04).** 일반적인 Self-loop 및 directed cycle과 Edge의 자기·순환 참조를 구별한다. 추상 모델은 다음 구조를 모두 허용한다.

| Structure | Mathematical example | Initial implementation |
|---|---|---|
| Vertex Self-loop | $s(e)=t(e)=v$, $v\in V$ | 허용 |
| Directed walk cycle | $s(e_1)=t(e_2)=v_1$, $t(e_1)=s(e_2)=v_2$ | 일반 상태 순환 허용 |
| Self-loop on another Edge | $s(e_2)=t(e_2)=e_1$, $e_1\ne e_2$ | 참조 의존성이 비순환이면 허용 |
| Edge self-reference | $s(e)=e$ 또는 $t(e)=e$ | 구현 보류 |
| Circular edge reference | $t(e_1)=e_2$, $t(e_2)=e_1$, $e_1\ne e_2$ | 구현 보류 |

일반 Directed Cycle은 연결을 따라 출발 Entity로 돌아오는 구조이며, Edge의 참조 의존성 사이클과 동일하지 않다. 기존 SOCS에서 사용하던 Self-loop나 병렬 Edge의 필요한 의미는 정규 Profile과 신규 공리에 맞춰 표현하고 회귀 검증한다. 병렬 Edge의 일반 모델 정책은 DP-18 및 D-03의 내용 유일성 공리에 따른다.

```mermaid
flowchart LR
    subgraph WALK["Ordinary graph cycle - initial support"]
      direction LR
      V1((v1)) -->|e1| V2((v2))
      V2 -->|e2| V1
      V1 -->|e3 self-loop| V1
    end
    subgraph REF["Edge dependency cycle - deferred"]
      direction LR
      E1[e1] -->|references| E2[e2]
      E2 -->|references| E1
      E1 -->|self-reference| E1
    end
    classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef ref fill:#ffedd5,stroke:#c2410c,color:#7c2d12;
    class V1,V2 vertex;
    class E1,E2 ref;
```

*그림 4. 첫 번째 영역은 정점 사이의 directed cycle과 Self-loop이다. 두 번째 영역은 Edge 참조만 추출한 의존 Graph의 cycle 및 자기 참조이다. 전자는 초기 구현에서 지원하지만 후자는 이론적으로 허용하고 실제 사용 사례까지 구현을 보류한다.*

<a id="sec-3-4-1"></a>
### 3.4.1. Edge dependency graph

끝점으로 다른 Edge Entity를 참조하는 구조만 추출하여 별도의 의존 Graph를 정의한다.

$$
H_G=(E,R_G),
$$

$$
R_G=\{(e,f)\in E\times E\mid f=s(e)\lor f=t(e)\}.
$$

Self-reference는 $(e,e)\in R_G$인 경우이다. Circular reference는 $H_G$에 Directed Cycle이 존재하는 경우이며, 여기에는 길이 1인 자기 참조도 포함된다. Vertex-only 모델은 $R_G=\varnothing$이므로 이 제약을 항상 만족한다. 일반적인 Vertex 사이의 상태 순환에는 영향을 주지 않는다.

초기 일반화 구현에서 지원할 상태 집합은 다음과 같이 정의한다.

$$
\mathcal G_{\mathrm{init}}=
\{G\in\mathcal G\mid H_G\text{ is a DAG}\}.
$$

$$
\mathcal G_V\subseteq\mathcal G_{\mathrm{init}}\subseteq\mathcal G.
$$

유한한 의존 Graph가 DAG라는 조건은 다음과 동치이다. 즉, 참조 대상 Edge에 더 작은 순위를 부여하는 순위 함수 $r$가 존재한다.

$$
\exists r:E\to\mathbb N:\quad
\forall(e,f)\in R_G,\ r(f)<r(e).
$$

이는 추상 AGraph 공리의 추가 제약이 아니라 초기 구현의 지원 범위를 나타낸다. 일반 모델에서 순환적 의존성을 허용하되 구체적인 응용 요구가 확인될 때 구현을 확장한다. 초기에는 생성, 끝점 변경 및 전체 Graph import 결과가 이 제약을 위반하면 명시적으로 거부하며, 참조를 누락하거나 다른 관계로 바꾸지 않는다. 구체적인 API와 오류 타입은 후속 구현 설계에서 결정한다.

<a id="sec-3-5"></a>
### 3.5. Specification-first implementation, migration and profiles (agreed)

**DP-16 / D-12 (amended, v1.0.1).** The normative AGraph model shall guide implementation. Existing Python and JavaScript implementations, APIs, classes, internal data structures and application call sites may be changed or redesigned, including breaking API changes. Backward compatibility and compatibility layers are optional, not constraints on the new core. Data migration shall be explicit and preserve logical identity and intended data semantics under the applicable model. Affected applications and tests may be adapted to the new API, while their algorithmic and domain correctness shall be independently verified through regression tests. Applicable conformance and regression validations must pass before accepting the integrated implementation; normative invariants shall not be weakened.

이론 명세가 구현을 결정한다. 기존 Python/JavaScript 코드, API, 클래스, 내부 자료구조 및 응용 호출부의 변경과 필요 시 Core 재설계를 허용한다. API 하위 호환 및 호환 계층은 선택 사항이다. 데이터는 명시적 Migration으로 정체성·의미를 보호한다. 기존 SOCS 예제 및 테스트의 API 호출부 수정은 허용하되 시뮬레이션·최적화 등의 계산 정확성을 회귀 검증하며 기대 결과를 임의로 완화하지 않는다. 선언 기능의 Conformance와 적용 가능한 Regression 검증을 통과한 후 통합을 확정한다. 정규 공리는 완화하지 않는다. 프로젝트 소유자는 기존 사용자가 자신 위주임을 확인하고 하위 호환성 의무를 완화하는 데 동의했다. 이번 개정은 이론 모델을 바꾸지 않고 기존 구현을 정규 명세에 맞출 자유를 부여한다.

| Profile | Endpoint restriction | Purpose |
|---|---|---|
| General (abstract) | $s,t:E\to X$ | 모든 유효한 추상 AGraph |
| Initial General | $s,t:E\to X$; $H_G$ is a DAG | 자기·순환 참조 구현 보류 |
| Vertex-only | $s,t:E\to V$ | 새 공리를 만족하는 Vertex-only graph |

프로파일은 Core의 복제본이 아니라 같은 논리적 모델에 적용되는 제약조건이다. Initial General의 DAG 조건은 DP-17에 따른 임시 구현 제약이며 추상 모델의 표현 능력을 제한하지 않는다. 기존 호출과 클래스는 새 Core에 맞게 수정할 수 있으며 호환 계층을 제공할지는 실제 비용과 필요에 따라 결정한다. 정규 Vertex-only Profile은 기존 Legacy 구현과 동일하다고 가정하지 않으며 일반 모드의 구체적인 선택 방법 및 API는 후속 설계한다. 여기서 General, Initial General 및 새 Vertex-only 모델 모두 DP-18의 Edge 내용 유일성 공리를 만족해야 한다.

DP-25의 Type/Schema는 기존 구조 및 값 Profile과 독립적으로 선택하는 도메인 제약이다. Legacy API에 Type을 강제하지 않는다(제5.4절).

기존 클래스, 메서드, 인자, 반환 타입, 예외 및 `V`, `Edge.src`, `Edge.dst`, `Edge.attrs` 등 직접 접근 인터페이스는 재설계할 수 있다. 예를 들어 일반 Entity 탐색에 맞게 새 API를 설계하고 기존 `out_vertices()` 호출부를 수정할 수 있다. 단 기존 경로 계획이 요구하는 Vertex-only 탐색 의미나 계산 결과를 조용히 훼손하지 않으며, 새 API의 결과 의미를 명시하고 응용 알고리즘을 검증한다.

DecisionTree는 Vertex ID와 Edge 속성의 `edge_id`를 별도의 카운터로 생성하므로, 공통 Entity ID 공간으로 단순 복사하면 충돌할 수 있다. 충돌 없는 명시적 ID 대응을 정의하며 기존 응용의 논리적 정체성과 참조 의미를 보호한다. 기존 Regression Test와 대표 예제의 기준 결과를 확보한다. 구 API와 테스트 호출부는 개정할 수 있으며, 신규 Conformance와 적용 가능한 계산 정확성 회귀 검증을 통과하기 전에는 통합이 완료되었다고 주장하지 않는다. 기존 SOCS 코드의 삭제 후 동일 ID 등록, Snapshot/Restore 또는 분기 동작이 DP-11/DP-20과 충돌하는지 확인한다. 의도적인 변경은 변경 사항 및 Migration 규칙으로 명시하고 원래의 시뮬레이션 및 최적화 의미를 검증한다. 기존 구현의 유지나 두 Core의 병행 개발을 의무화하지 않는다. 실제 구현 검증은 아직 수행하지 않았다.

**DP-16 source review (Issue 2; v1.0.1 policy).** 기존 SOCS 소스의 실제 동작 차이는 재설계와 Migration의 입력 자료로 사용한다. API 표면의 동일성은 필수가 아니며 계산 정확성과 명시적인 데이터 변환을 확인한다. 이전 Review에서 확인한 `main` 브랜치의 `src/socs/graph/agraph.py` (blob SHA `8885aaa2ec79e21fe46347d8790f0cd727e54125`)는 `Edge`를 `@dataclass(eq=False)`로 정의하고 `add_edge`는 각각의 Edge 객체를 만들어 정방향/역방향 adjacency list에 추가한다. 동일 끝점 및 Attribute인지 검사하지 않는다. `remove_edge` 역시 객체 정체성으로 정확히 한 Edge를 제거한다. 다음 표는 해당 소스에 대한 정적 검토이며 실제 SOCS 응용의 중복 사용 빈도나 회귀 테스트 결과를 보고하는 것이 아니다.

| Aspect | Existing SOCS source | New conforming AGraph |
|---|---|---|
| Edge endpoints | Registered Vertex only | Vertex or Edge; Vertex-only Profile available |
| Edge identity | Python object identity | Graph-local logical Entity ID |
| Equal-content edges | Separate Edge objects allowed | Reject duplicate content (DP-18/19) |
| Deleted Vertex key | Current membership check; reinsertion possible | Lifetime ID non-reuse (DP-20) |
| Attribute mutations | Direct access to mutable attributes | Controlled logical mutation (DP-13/34) |
| RemoveVertex | Removes incident edges | Transitive cascade (DP-22); same structural effect in vertex-only case, subject to applicable commit conditions |

예를 들어 이미 Vertex A와 B를 등록했다면 기존 API에서 다음 호출은 각각 다른 Edge 객체를 생성한다.

```python
e1 = graph.add_edge("A", "B", {"cost": 10})
e2 = graph.add_edge("A", "B", {"cost": 10})
```

동일한 전체 Attribute를 가진다고 가정할 때 정규 신규 Core에서는 두 번째 등록을 Reject한다. 기존 `remove_edge(e1)`은 e1만 삭제하고 e2를 남기는 의미를 가지므로 이 두 객체를 조용히 하나로 병합하면 기존 동작을 보존할 수 없다.

```mermaid
flowchart TB
 subgraph L["Existing SOCS — allowed"]
   A1((A)) -->|"E1: cost = 10"| B1((B))
   A1 -->|"E2: cost = 10"| B1
 end
 subgraph N["New conforming AGraph"]
   A2((A)) -->|"E1: cost = 10"| B2((B))
   R["E2 rejected"]
 end
 classDef legacy fill:#dbeafe,stroke:#2563eb,color:#1e40af;
 classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
 class A1,B1,A2,B2 legacy;
 class R reject;
```

*그림 5. 기존 SOCS에서는 동일한 전체 Attribute의 두 Edge가 별도 객체로 존재할 수 있지만 새로운 정규 AGraph에서는 두 번째 Edge를 Reject한다. Legacy 데이터의 실제 사용 사례와 필요한 변환은 별도로 조사하며 자동 병합하지 않는다.*

API·동작·데이터의 호환성을 구별하고 Core 적합성 조건과 함께 이번 개정의 계약을 명시한다.

| Level | v1.0.1 policy |
|---|---|
| API / structure | 기존 호출 형태, 인자, 반환 타입, 예외, 클래스 및 내부 자료구조를 변경 가능. 기존 호출부와 예제 수정 허용 |
| Domain / algorithm correctness | 시뮬레이션 상태·이벤트, 경로 및 최적화 결과 등 의미와 정확성을 회귀 검증. API 표면 동일성은 필수 아님 |
| Data / migration | 명시적인 변환 규칙, 충돌 처리, ID 및 관계 대응 검증. 기존 물리 형식 그대로 지원할 의무는 없음 |
| Core conformance | 기존/신규 구현 또는 완전 재설계 여부와 무관하게 규범적 공리 및 선언한 기능 계약을 만족 |

**API 동일성과 계산 정확성은 구별한다.** 반환형이 바뀌면 테스트와 호출부의 형태를 새 API로 바꿀 수 있다. 그러나 그 이유로 경로 유효성, DEVS 전이, 시뮬레이션 결과 또는 최적화 목적함수의 정확성에 관한 검증을 제거하거나 기대 결과를 임의로 완화하지 않는다. 새 공리 때문에 의도적으로 바뀌는 기존 비적합 동작(예: 동일 내용 Edge 등록)은 명세와 Migration에 근거하여 테스트를 개정하고 이유를 남긴다.

**Agreed migration policy (v1.0.1).** 하나의 공통 Core를 목표로 기존 Python/JavaScript를 직접 수정하거나 필요한 부분을 재작성하고, 필요 시 Core 전체를 재설계할 수 있다. 기존 릴리스나 기준 결과를 검증용 참조로 보존하는 것은 유용하지만 기존 구현의 계속 지원 또는 병행 운영은 필수가 아니다. Compatibility Layer는 유용할 때만 제공한다. 변환 시 충돌을 명시적으로 해결하고, 검증되지 않은 Migration 결과는 정상 확정 상태로 채택하지 않는다. 본질적으로 비적합한 Legacy 상태를 정규 AGraph로 주장하거나 Profile이라는 이름으로 필수 공리를 해제하지 않는다. Memory-only 사용과 선택 Capability의 독립성은 기존 API의 의무적 보존과 무관하게 유지한다.

```mermaid
flowchart TB
 L["Existing Python / JavaScript / SOCS"] --> R["Refactor or redesign<br/>Update callers and examples"]
 L -.-> C["Optional compatibility layer"]
 G["GetRankPoint"] --> A["Common AGraph Core<br/>Formal model & invariants"]
 R --> A
 C -.-> A
 A --> M["Memory-only"]
 A --> P["Optional Storage Adapter"]
```

*그림 6. 신규 Core를 기준으로 기존 구현 및 SOCS 호출부를 직접 수정하거나 재설계한다. 호환 계층은 선택 사항이며 Memory-only와 영속 Adapter는 분리한다.*

서로 다른 Decision을 표현하던 두 관계가 같은 cost만 가진다면 원래 의미에 근거하여 서로 다른 Decision Attribute를 부여하는 명시적 도메인 Migration을 검토할 수 있다.

```python
attrs1 = {"cost": 10, "decision": "RobotA_MoveFirst"}
attrs2 = {"cost": 10, "decision": "RobotB_MoveFirst"}
```

위 값은 가상의 설명이며 SOCS 실제 데이터에 동일 속성이 존재한다고 주장하지 않는다. 실제로 서로 다른 사건/결정을 나타내는 경우에는 해당 의미가 있는 속성 또는 별도 Entity/Edge로 표현한다. 중복을 억지로 허용하기 위해 임의의 UUID를 Attribute에 넣거나 Data Migration으로 기존 데이터를 멋대로 수정하는 것은 권장하지 않는다. 진정한 중복의 병합은 명시적 요청·검증(DP-19) 및 참조 보존을 필요로 한다.

구현 및 통합 절차는 다음과 같다.

1. 현재 SOCS 버전의 API 및 Regression Test와 LogBridge, Decision Tree, Optimizer, Snapshot/Restore 등 대표 예제의 기준 결과를 확보한다.
2. DP-01~DP-38에 맞게 기존 Python/JavaScript 구현을 수정하거나 Core를 재설계한다. SOCS 호출부, 대표 예제 및 테스트의 API 사용 부분을 필요한 만큼 수정한다.
3. 중복 Edge, ID 재사용, Attribute 직접 변경, Runtime-only 값과 참조·분기 등의 실제 사용 사례를 분석한다.
4. ID 및 관계·값 의미를 검증할 명시적 Migration과 필요한 경우 선택적 Compatibility Layer를 설계한다. 미해결 비호환 데이터는 Reject하거나 따로 보존하고 임의 변환하지 않는다.
5. 선언 기능의 Conformance Test와 새 API에 맞게 조정한 SOCS Regression Test/대표 예제를 실행한다. 계산 정확성 기준을 보존하여 두 검증이 통과한 경우에만 통합을 확정한다. 실패 시 오류 원인을 수정하고 다시 검증한다.

```mermaid
flowchart LR
 B["Baseline / reference results"] --> N["Refactor or redesign Core"] --> M["Adapt callers / explicit migration"] --> V{"Conformance + domain regression pass?"}
 V -->|Yes| I["Accept integration"]
 V -->|No| F["Fix and retest"]
 F --> M
```

*그림 7. 신규 명세 중심의 변경 및 이중 검증 관문. 기존 API의 수정 없는 통과가 아니라 공통 계약 적합성 및 시뮬레이션·최적화 정확성을 검증한다. 실제 테스트는 아직 실행하지 않았다.*

<a id="sec-4"></a>
## 4. Entity identity

<a id="sec-4-1"></a>
### 4.1. Graph-local identity

하나의 Graph $G$에서 모든 Entity ID는 유일하다.

$$
\iota_G(x)=\iota_G(y)\iff x=y.
$$

서로 다른 독립 Graph의 Entity ID는 겹칠 수 있다. DP-32는 각 논리 Graph의 불변 Graph ID를 정의하여 $(g,x)$로 Graph 외부에서 Entity를 식별할 수 있게 한다(제4.1.4절). 이 식별은 Graph 간 직접 Edge 또는 Attribute 내 논리 참조를 허용하는 규칙이 아니다 (DP-24).

<a id="sec-4-1-1"></a>
### 4.1.1. Identity and structural kind immutability (agreed DP-11)

**DP-11 / D-02.** Vertex와 Edge의 논리 ID 및 구조적 Kind는 생성 시 부여한 뒤 동일한 논리 Graph 안에서 해당 Entity의 생애주기 동안 변경하지 않는다. Attribute나 Edge의 끝점 변경은 ID 또는 Kind를 변경하는 이유가 되지 않는다.

동일한 Graph의 두 시점 $n,m$에서 같은 논리 Entity $q$가 존재한다고 하자. Entity 집합 $\mathcal X_n$과 ID 집합 $X_n=\iota_n(\mathcal X_n)$의 구별을 사용하면,

$$
\boxed{
\forall q\in\mathcal X_n\cap\mathcal X_m:
\iota_n(q)=\iota_m(q).
}
$$

이는 동일한 Entity의 ID가 시간에 따라 변하지 않는다는 공리이다. ID는 저장소의 위치, Attribute의 내용, 런타임 메모리 주소나 Edge의 연결 상태로부터 자동으로 재계산하지 않는다. 정상적인 Graph 변경 API에 Entity ID를 바꾸는 연산을 두지 않는다.

**Consistency Review Issue 4 (agreed DP-11).** Once assigned, an entity's logical ID and structural kind shall remain immutable throughout its lifetime within the same logical graph.

Vertex와 Edge는 공통 Entity 추상화를 공유하지만 구조적 분류가 교환 가능하다는 뜻은 아니다. Entity ID는 정체성, Entity Kind는 구조적 역할(Vertex/Edge), Entity Type은 선택적 도메인 분류(Player, Club, MemberOf 등)이다. Kind는 ID와 함께 불변으로 하고 Type은 DP-26의 명시적인 조건부 변경을 허용한다.

```mermaid
flowchart TD
  X["Common Entity abstraction"] --- V["Kind: Vertex (immutable)"]
  X --- E["Kind: Edge (immutable)"]
  V --- P["Type: Player"]
  V --- C["Type: Club"]
  E --- M["Type: MemberOf"]
  E --- W["Type: Manages"]
  V -. forbidden change .- E
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
  classDef edge fill:#dcfce7,stroke:#15803d,color:#14532d;
  class V,P,C vertex;
  class E,M,W edge;
```

*그림 8. 공통 Entity 추상화와 불변의 구조적 Kind, 조건부 변경 가능한 도메인 Type의 구분. 분류선은 데이터 Graph 내부의 관계가 아니다. Vertex와 Edge 사이의 Kind 전환은 허용하지 않는다.*

**Why Kind is immutable.** 같은 ID의 Edge를 Vertex로 변경하면 기존 Source/Destination이 정의되지 않게 되고 해당 Edge를 참조하는 다른 관계의 Schema, Adjacency Index, DB의 Collection 배치, History 및 Delta의 해석이 복잡해진다. 이를 기술적으로 구현할 수 있더라도 실제 필요성이 낮으며 기존 Entity를 동일 정체성으로 유지한다는 의미를 약화시킬 수 있다.

```mermaid
flowchart TB
  subgraph R1["Revision 1: valid"]
    direction LR
    A["Vertex A"] --> E["E001: Edge"] --> B["Vertex B"]
  end
  subgraph R2["Revision 2 candidate: rejected"]
    direction LR
    AA["Vertex A"]
    V["E001: Vertex"]
    BB["Vertex B"]
  end
  E -. forbidden ChangeKind .-> V
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class V bad;
```

*그림 9. 같은 ID E001의 Edge를 Vertex로 변경하는 후보. Revision별 상태가 각각 구조적으로 유효하더라도 같은 Entity의 Kind를 바꾸는 상태 전이는 Reject한다.*

일반 Graph에서는 관계에 다른 관계를 연결하기 위해 Edge를 별도의 Vertex로 표현하는 Reification이 필요할 수 있다. AGraph는 Edge 자체가 Entity이며 Edge를 참조하는 다른 Edge도 허용하므로(DP-09), 관계의 Attribute를 추가하거나 다른 관계를 연결하기 위해 Kind를 변경할 필요가 없다. 초기 구현에서 Edge-to-Edge 끝점 지원이 제한된 경우 DP-16/17 및 해당 Profile의 Capability 범위를 따른다.

```mermaid
flowchart LR
  P["Player"] --> M["E001: MemberOf Edge"] --> C["Club"]
  A["Manager"] --> R["E002: Approves Edge"] --> M
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
  classDef edge fill:#dcfce7,stroke:#15803d,color:#14532d;
  class P,C,A vertex;
  class M,R edge;
```

*그림 10. Manager가 Player의 Club 회원 관계 E001을 승인하는 예. Approves Edge의 Destination은 MemberOf Edge이다. E001을 Vertex로 전환할 필요 없이 관계 자체의 속성 및 다른 관계를 표현할 수 있다.*

**Lifetime invariant.** Revision $r$에 존재하는 모든 Entity의 구조적 Kind 함수는 다음과 같다.

$$
\kappa_r:X_r\to\{\mathrm{Vertex},\mathrm{Edge}\},
\qquad
\kappa_r(x)=
\begin{cases}
\mathrm{Vertex}& x\in V_r,\\
\mathrm{Edge}& x\in E_r.
\end{cases}
$$

동일한 논리 Graph의 임의의 두 확정 Revision $r_1,r_2$에 대해,

$$
\boxed{\forall x\in X_{r_1}\cap X_{r_2}:\quad
\kappa_{r_1}(x)=\kappa_{r_2}(x).}
$$

이는 단일 상태의 $V\cap E=\varnothing$ 조건(I-01)과 구별되는 생애주기 및 전이 Invariant(I-08)이다. 순차로 연속된 Revision뿐 아니라 삭제와 조건부 동일 Entity 복원 사이에도 적용된다. 제4.1.2절의 전체 할당 이력 집합 $A_r$에 대해 최초 할당 Kind를 논리적으로 $h_r:A_r\to\{\mathrm{Vertex},\mathrm{Edge}\}$로 대응시킬 수 있다.

$$
h_r|_{X_r}=\kappa_r,\qquad
h_{r' }|_{A_r}=h_r.
$$

여기서 $r'$는 $r$의 다음 확정 Revision이다. 이는 이력의 의미를 정의하는 것이며 반드시 전체 Kind 이력을 물리 Record로 저장하도록 강제하지 않는다. 동일 Entity 복원 등을 지원하는 범위에서는 보호된 증거 또는 동등한 검증 방법으로 원래 Kind를 확인해야 한다. 새 Entity의 이전 ID 재사용은 DP-20에 의해 여전히 금지된다.

| Entity field | Mutation policy |
|---|---|
| Entity ID | Immutable (DP-11) |
| Kind (Vertex / Edge) | Immutable (DP-11) |
| Domain Type | Explicit conditional ChangeType (DP-26) |
| Other Attributes | 조건부 변경; 값 및 Core/Schema 제약 유지 |
| Edge Source / Destination | 조건부 ReconnectEdge; 해당 Edge의 ID 및 Kind 유지 |

정규 Mutation API에 ChangeKind 연산을 두지 않는다. Kind 불변성은 Core 생애주기 조건이므로 Transaction 내부의 논리 연산에서도 완화하지 않는다(DP-13/29). 저장 위치 또는 Runtime Class를 바꾸는 표현 변환은 논리 Kind 변경이 아니다. Migration, Canonical Record/Checkpoint, Delta 동기화와 복원은 같은 논리 Graph의 원래 ID와 Kind를 보존한다. 오직 독립 Graph로의 명시적인 ID Mapping이나 별도의 모델 변환과 새로운 Entity의 생성은 동일 ID의 Kind 변경과 구별된다.

도메인 모델에서 Vertex를 Edge로 또는 그 반대로 실제 대체해야 한다면 새로운 Entity에 새로운 ID를 발급하고 관련 관계를 명시적으로 이전한 후 기존 Entity를 제거한다. 자동 연결 이전 또는 자동 동일 Entity 병합을 허용하는 규칙이 아니다. 변경 전체는 기존 Core, Schema, 권한 및 원자성 조건을 만족하고 삭제는 남아 있는 구조적 참조에 DP-22의 Cascade Deletion을 적용한다. DP-38의 동일 Entity 복원은 신규 Entity 생성과 다르며 원래 Kind로만 조건부 복원한다. 기존 SOCS에 대한 실제 호환성 확인과 구체적인 물리 실행은 후속 설계에서 결정한다.

<a id="sec-4-1-2"></a>
### 4.1.2. Lifetime uniqueness and non-reuse (agreed)

**DP-20 / D-02.** 하나의 논리 Graph에서 이미 Entity에 부여했던 ID는 그 Entity가 삭제되거나 명시적 병합으로 제거된 이후에도 다른 새로운 Entity에 다시 부여하지 않는다. 현재 활성 Entity 집합의 일시적 유일성보다 강한 생애주기 제약이다.

$n$번째 성공한 변경 시점까지 해당 Graph의 Entity에 실제로 부여된 ID의 집합을 $A_n$이라 하자. 현재 존재하는 Entity의 ID 집합 $X_n$은 다음 조건을 만족한다.

$$
X_n\subseteq A_n\subseteq U.
$$

다음 변경에서 새 Entity에 부여하는 ID 집합을 $N_n$이라 하면, 각각의 신규 할당은 같은 batch 내의 다른 신규 할당과도 중복되지 않아야 한다.

$$
\boxed{
N_n\cap A_n=\varnothing,\qquad
A_{n+1}=A_n\cup N_n.
}
$$

삭제된 ID의 집합을 $T_n=A_n\setminus X_n$이라 하자. Entity를 삭제해도 이미 부여된 ID를 $A_n$에서 제거할 수 없다. 즉, 새 Entity 등록의 기준은 단순히 현재 Graph에 ID가 없는 것이 아니라 **이전에 부여된 ID가 아닌 것**이다.

| Operation | Logical ID policy |
|---|---|
| AddVertex / AddEdge | 미할당 ID만 새 Entity에 부여 |
| Attribute / endpoint change | 기존 ID 유지 |
| RemoveEntity / MergeEdge | 제거된 ID를 새 Entity에 재할당 금지 |
| Storage migration | 논리 ID, Kind와 재사용 금지 상태 보존 |
| Explicit restoration (DP-38) | 동일한 원래 Entity 및 원래 Kind 확인 후 조건부 복원; 신규 할당 아님, 실제 필요 시 구현 |
| Merge independent graphs | 원본 Graph의 ID 유지; 대상 Graph로 별도 Mapping |

UUID, namespace-qualified ID 또는 충돌 없는 증가 번호 등은 가능한 ID 생성 방식이다. 선택한 생성 및 할당 방식은 기존 할당과의 중복을 방지해야 한다. 구체적인 기본 생성 전략은 제4.1.3절에서 정의한다.

$A_n$은 시간에 따른 성질을 명시하는 논리적 집합이며, 모든 구현이 반드시 Tombstone record를 하나씩 저장해야 한다는 의미는 아니다. ID 할당 이력, 영속적인 단조 카운터 또는 그에 준하는 보장 기법 중 무엇을 채택할지는 후속 설계에서 결정한다. DP-38의 선택적 전체 State History와 독립된 필수 보장이다(제16.10.1절). 실패한 Transaction에서만 임시 예약된 ID 처리는 별도 검토한다. DP-38에 따라 동일한 원래 Entity임을 보호된 이력에서 확인한 명시적 복원을 추상적으로 조건부 허용하되 신규 ID 할당으로 취급하지 않는다(제16.5절). 실제 사용처가 생길 때 복원 연산을 구현하며, Snapshot/Restore·분기 및 ID 이력의 구체 호환 구현은 DP-32/38에 따른다. 과거의 다른 신규 Entity에 대한 재할당은 허용하지 않는다.

<a id="sec-4-1-3"></a>
### 4.1.3. ID generator and allocation (agreed direction)

**DP-21 / D-02.** UUID v4는 새 AGraph 구현의 기본 ID 후보 생성 전략이다. Python과 JavaScript의 UUID 생성기를 사용할 수 있다. 추상 모델은 UUID 형식에 종속되지 않으며 기존 SOCS ID와 지정 ID, namespace-qualified ID, 다른 생성 전략도 동일한 할당 규칙을 만족하면 사용할 수 있다.

ID Generator를 후보 ID를 생성하는 연산 $\gamma$로 보자. UUID v4에는 122개의 무작위 비트가 있으므로 가능한 후보 공간의 크기는 $2^{122}$이다. 균등하고 독립적인 생성의 경우 $k$회의 생성에서 하나 이상의 충돌이 발생할 확률은 다음과 같다 ($k\leq 2^{122}$).

$$
P_{\mathrm{collision}}(k)=
1-\prod_{j=0}^{k-1}\left(1-\frac{j}{2^{122}}\right)
\approx\frac{k(k-1)}{2\cdot 2^{122}}
$$

근사는 충돌 확률이 충분히 작을 때에만 적용한다. 따라서 UUID는 충돌 가능성을 아주 작게 할 뿐, 수학적인 유일성을 보장하지 않는다.

ID 후보 $i$를 실제 Entity에 할당하는 책임은 AGraph에 있다. 단일 신규 Entity 할당에서 다음 조건을 만족해야 한다.

$$
i\notin A_n,\qquad A_{n+1}=A_n\cup\{i\}.
$$

- 자동 생성 ID가 충돌하면 새 후보를 생성할 수 있으며, 안전하게 할당할 수 없으면 연산을 실패시킨다. 명시적으로 지정한 새 ID가 충돌하면 거부하며 다른 ID로 조용히 바꾸지 않는다.
- Vertex와 Edge는 동일한 할당 공간을 사용한다. 두 Client 또는 Server가 동시에 생성한 후보도 실제 할당 시 중복을 원자적으로 방지해야 한다.
- Partial Client Graph의 로컬 검사만으로 전체 Graph의 유일성을 보장할 수 없다. 영속 Graph에서의 최종 확정은 전체 할당 이력을 검증할 수 있는 권한 있는 할당 주체가 담당한다.
- DB, Server 및 Client 사이의 변환은 이미 할당된 ID를 그대로 보존한다. 기존 Entity를 읽거나 변환할 때 새로운 UUID를 생성하지 않는다.

UUID v4 채택은 새 구현의 기본값에 관한 결정이며, 기존 SOCS의 ID 생성 방식이나 기존 Entity ID를 변경하라는 지시가 아니다. 구체적인 생성기 인터페이스, 재시도 정책, 할당 이력 저장 방식 및 동시성 프로토콜은 후속 설계에서 정한다.

```mermaid
flowchart TB
    GEN["UUID v4 generator"] --> C["Candidate ID"]
    ALT["Explicit ID / alternative generator"] --> C
    C --> CHECK{"Never allocated in this Graph?"}
    CHECK -->|Yes, atomic allocation| ADD["Register Entity; preserve ID"]
    CHECK -->|No| FAIL["Retry automatic candidate / reject specified ID"]
    ADD --> DEL["Delete Entity"]
    DEL --> KEEP["Keep allocation history"]
    classDef ok fill:#dcfce7,stroke:#15803d,color:#14532d;
    classDef bad fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d;
    class ADD,KEEP ok;
    class FAIL bad;
```

*그림 11. ID 생성과 실제 할당의 책임 분리. UUID는 기본 후보 생성 방법이며 할당 여부는 AGraph가 검증한다. 삭제 이후에도 과거 할당 이력을 보존한다.*

<a id="sec-4-1-4"></a>
### 4.1.4. Graph identity and revision (agreed)

**DP-32 / D-09.** 각 논리 AGraph는 불변의 고유 Graph ID를 갖는다. Graph ID는 논리 Graph 자체의 정체성을 나타내며 Entity ID 및 물리적 저장 위치와는 별개이다. Graph ID 공간을 $U_G$라고 하면 $g\in U_G$이다. 제2.4절의 구조적 Tuple $G=(X,V,E,s,t,a)$에 논리 정체성을 결합한 표현을 다음과 같이 정의한다.

$$
\widehat G=(g,G)=(g,X,V,E,s,t,a).
$$

$X=V\cup E$이므로 $X$를 생략하여 $(g,V,E,s,t,a)$로 써도 된다. 이후 기존 구조적 정의와 증명에서는 $G$를 그대로 사용한다. Graph ID 자체는 Vertex/Edge 또는 Entity Attribute가 아니라 Graph 수준의 Metadata이다. UUID v4는 새 구현의 기본 Graph ID 후보 생성 방식으로 사용할 수 있으며, 충돌이 발생하면 서로 다른 Graph를 같은 Graph라고 간주하지 않는다. 실제 발급·충돌 검증 및 Legacy 호환 API는 후속 설계한다.

```mermaid
flowchart TB
    G["Logical AGraph: Graph ID = g1"]
    D["Database: MongoDB<br/>Graph ID = g1"]
    S["Server: Python Memory<br/>Graph ID = g1"]
    C["Client: JavaScript Memory<br/>Graph ID = g1"]
    G --> D
    G --> S
    G --> C
    classDef logical fill:#f1f5f9,stroke:#64748b,color:#334155;
    classDef db fill:#dcfce7,stroke:#15803d,color:#166534;
    classDef srv fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef cli fill:#fef3c7,stroke:#b45309,color:#78350f;
    class G logical;
    class D db;
    class S srv;
    class C cli;
```

*그림 12. 하나의 논리 AGraph의 DB, Python Server 및 JavaScript Client 표현은 동일한 Graph ID g1을 공유한다. 물리적 구조와 조회 범위 및 Revision은 달라질 수 있다.*

동일한 논리 Graph의 시간에 따른 확정 상태를 $G_g^{(r)}$로 표기한다. $r$은 해당 Graph의 확정 Revision 식별자이다. 아래 정수 Revision은 설명용이며 실제 형식이나 증가 방식은 확정하지 않는다.

$$
G_g^{(0)},\ G_g^{(1)},\ G_g^{(2)},\ldots
$$

```mermaid
flowchart LR
    R1["G001 / Revision 1<br/>A → B"] --> R2["G001 / Revision 2<br/>A → B; A → C"] --> R3["G001 / Revision 3<br/>A → B; A → C; B → C"]
    classDef state fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    class R1,R2,R3 state;
```

*그림 13. Graph ID G001은 유지된다. Revision 1에는 A→B, Revision 2에는 A→C, Revision 3에는 B→C 관계가 순서대로 추가되어 각각의 확정 상태를 이룬다.*

| Concept | Meaning | Policy |
|---|---|---|
| Graph ID | 논리 Graph의 정체성 | 불변; 물리 표현 간 동일 |
| Entity ID | Graph 내 Entity의 정체성 | 불변, 재사용 금지 (DP-11/20) |
| Revision | 해당 Graph의 확정 상태 식별 | 확정 변경에 따라 달라질 수 있음 |
| Attribute / topology | 현재 값 및 연결 구조 | 기존 무결성 및 변경 계약에 따라 변경 |

서로 독립적인 Graph는 같은 local Entity ID를 사용할 수 있다. Graph 외부에서 Entity를 식별할 때는 qualified identity $(g,x)$를 사용할 수 있다. $(g_1,x_1)=(g_2,x_2)$는 $g_1=g_2$이고 $x_1=x_2$일 때만 성립한다. 예를 들어 G001의 P001은 GetRankPoint의 Player, G002의 P001은 도서관리의 Member, G003의 P001은 SOCS 모델 Entity일 수 있다. 이 쌍은 식별·교환 및 Mapping을 위한 것이며, 다른 Graph Entity로의 직접 Edge 지원이나 Attribute 내부 논리 참조를 새로 허용하지 않는다 (DP-09/24).

Storage Migration, 재시작, serialization/deserialization 및 동일 논리 Graph의 복제 표현은 Graph ID와 Entity ID를 보존한다. Snapshot은 원본 Graph의 ID·Revision을 기록한 특정 상태이며, 독립적으로 발전할 Clone/Fork는 새로운 논리 Graph ID를 갖는다. 새 Graph는 원본 local ID를 유지할 수 있으나 독립 ID 공간이다. DP-38에 따라 권위 있는 운영 Graph의 복원은 현재 상태에서 신규 Revision의 명시적 보정 Transaction으로 처리하고 장애 복구·과거 조회·가상 분기는 구별한다. 기존 Snapshot/Restore 및 Optimizer 분기 호환 구현과 ID 이력 관리는 실제 사용처를 기준으로 후속 검토한다(DP-16/20/38; 제16절).

<a id="sec-4-1-5"></a>
#### 4.1.5. Logical Graph boundary and physical storage (agreed DP-09/32/35)

**Issue 6 — 합의.** Graph의 경계는 DB, Table, Collection, Server 또는 물리적 Partition의 경계가 아니라 논리 Graph ID로 결정된다. 서로 관계를 맺으며 하나의 무결성 및 권위 있는 상태로 관리할 대상은 하나의 논리 Graph에 포함할 수 있다. 독립 Graph는 별개의 논리 Entity 공간을 형성한다.

$$
s_g,t_g:E_g\longrightarrow X_g,\qquad X_g=V_g\cup E_g.
$$

모든 Edge의 Source와 Destination은 해당 Edge가 속한 동일 논리 Graph의 Entity이어야 한다. 두 개의 독립 Graph $g_1\ne g_2$에 대해 각 local ID가 같더라도 qualified identity는 다르다.

$$
(g_1,x)\ne(g_2,x).
$$

실세계에서 동일한 선수를 표현하는 별개의 Entity 역시 자동으로 동일시하지 않는다.

```mermaid
flowchart LR
  subgraph A["Graph A: gA"]
    PA["John / P001"] -->|Participates| LA["League A"]
  end
  subgraph B["Graph B: gB"]
    PB["John / P025"] -->|Participates| LB["League B"]
  end
```

*그림 14. Club별 독립 Graph: 실세계에서는 같은 John이어도 두 Graph의 Entity 정체성은 독립적이다. 동일 인물 여부는 명시적으로 확인해야 한다.*

**Cross-Graph Edge.** 서로 다른 논리 Graph에 속한 Entity를 직접 잇는 Edge를 뜻한다. 현 AGraph Core는 이러한 Edge를 허용하지 않는다. 예컨대 $g_A$에 등록한 Edge의 Destination을 $g_B$의 Entity로 지정하면 같은 local ID가 존재하더라도 이를 대체 끝점으로 해석하지 말고 Reject해야 한다. 실제 필요가 생기면 별도의 명시적인 이론 및 구현 확장으로 재검토한다. Graph 외부에서의 qualified identity는 식별과 Mapping에 사용할 수 있지만 DP-24의 Attribute 내 Entity 참조 금지를 우회할 수 없다.

```mermaid
flowchart LR
  subgraph A["Graph gA"]
    P["Player / P001"]
  end
  subgraph B["Graph gB"]
    L["League / L001"]
  end
  P -. "Cross-Graph Edge: Reject" .-> L
  subgraph C["One logical Graph g"]
    P2["Player / P001"] -->|"Participates: Allowed"| L2["League / L001"]
  end
```

*그림 15. 다른 논리 Graph 간 직접 Edge는 Reject한다. 두 Entity가 같은 논리 Graph에 포함되고 다른 제약도 충족하면 직접 Edge를 등록할 수 있다. 물리 저장 위치는 이 판단의 기준이 아니다.*

**GetRankPoint 적용.** 여러 Club의 League에서 활동하는 John을 통합 관리하는 경우에는 하나의 GetRankPoint Graph에 Player, Club, League 및 관계를 정의하는 것을 권장한다. 예시의 MemberOf는 설명용 관계명이며 실제 Domain Schema의 확정이 아니다. 클럽별 조회 범위나 권한은 Graph ID를 새로 만들지 않고 Partial Graph 또는 권한 적용 View로 구별할 수 있다(DP-30/37).

```mermaid
flowchart LR
  subgraph G["GetRankPoint: Graph g"]
    P["John / P001"]
    C1["Club A / C001"]
    C2["Club B / C002"]
    P -->|"E001: MemberOf"| C1
    P -->|"E002: MemberOf"| C2
  end
```

*그림 16. 하나의 Player Entity P001과 두 개의 독립 MemberOf Edge. 같은 선수의 Attribute는 한 곳에서 관리한다. 실제 League 참여를 표현하는 확장 예시는 제13.5절에 있다.*

독립 Graph를 통합해야 한다면 DP-32의 명시적 Merge와 ID Mapping 및 identity reconciliation 절차를 따른다. 원본 Graph를 직접 수정하거나 단순히 이름·local ID가 동일하다는 이유로 Entity를 병합하지 않는다. 대상 Graph에 등록되는 모든 관계는 대상 Graph의 끝점으로 사상되며 미해결 충돌이 있으면 Reject한다. Partial Graph의 원본 Graph ID는 그대로 유지되며 권한 경계도 논리 Graph의 경계와 독립적으로 적용한다.

**물리적 저장 방식과 원자성.** 하나의 논리 Graph는 여러 물리 Collection, Table, Partition, 또는 DB에 표현될 수 있다. 반대로 하나의 물리 DB는 서로 독립적인 여러 논리 Graph를 보관할 수 있다. DP-35의 B/C 레이아웃 모두 그대로 허용하며 다음 그림은 선택 가능한 물리 분할을 설명한다. 특정 MongoDB Schema를 강제하지 않는다.

```mermaid
flowchart TB
  G["Logical Graph g: one identity space and committed revision"]
  A["Storage Adapter: invariant and atomic commit"]
  G --> A
  A --> P["Players collection"]
  A --> C["Clubs / Leagues collection"]
  A --> E["Edges collection"]
```

*그림 17. 논리 Graph 하나를 여러 물리 Collection으로 분할한 예시. Adapter가 단일 논리 Graph의 ID 공간, 끝점 해석, 무결성 및 원자적 확정을 보장한다.*

같은 논리 Graph의 Entity가 서로 다른 물리 위치에 저장되더라도 해당 Graph ID 및 local ID가 보존되고 끝점이 일관되게 해석되어야 한다. 승인되는 논리 상태의 변환 결과는 동일해야 한다. 물리적으로 분할된 레이아웃에서 변경을 수행하는 Adapter는 단일 Graph의 권위 있는 Revision과 DP-13/29의 검증 및 원자성을 보장해야 한다. 이를 만족하지 못하는 레이아웃 또는 연산은 지원하지 않거나 Reject하며 부분 Commit을 정규 확정 상태로 공개하지 않는다. 복수의 독립 Graph를 아우르는 Transaction 지원을 이 원칙에서 추론하지 않는다.

| Case | Core policy |
|---|---|
| 같은 Graph, 같은 물리 Collection | 다른 제약 충족 시 Edge 허용 |
| 같은 Graph, 다른 Collection/DB | Adapter가 필수 보장을 충족하면 Edge 허용 |
| 다른 Graph, 같은 물리 DB | Cross-Graph Edge Reject |
| 다른 Graph, 다른 물리 DB | Cross-Graph Edge Reject |
| 독립 Graph의 통합 | 명시적 Merge/Mapping; 대상 Graph 원자성 |

이 구분은 Graph-local Identity, Cascade Deletion 및 단일 Graph Transaction의 범위를 보존하는 데 유용하다. 기존 SOCS의 Vertex-only Profile 및 Memory-only 동작을 변경하도록 요구하지 않는다.

<a id="sec-4-2"></a>
### 4.2. Namespace-qualified identity

여러 소스에서 추출한 Record ID를 그대로 합치면 충돌할 수 있다. 예를 들면 Player table의 ID 101과 Match table의 ID 101은 동일 Entity를 의미하지 않는다.

선택적 방법으로 다음을 정의한다.

$$
\operatorname{ID}(x)=(n,\ell)\in N\times L,
$$

여기서 $n$은 Logical Namespace, $\ell$은 Local ID이다.

$$
(n_1,\ell_1)=(n_2,\ell_2)\iff n_1=n_2\land\ell_1=\ell_2.
$$

예시:

| Namespace | Local ID |
|---|---|
| getrankpoint.player | 101 |
| getrankpoint.match | 101 |
| membership.player | 101 |

Namespace는 물리적 Table 이름일 필요가 없다. ID는 저장 위치와 독립적으로 유지할 수 있는 논리적 키이며, UUID 등의 다른 전략도 허용할 수 있다. 문자열로 인코딩한다면 구분자 escaping, 정규화, 수치 key와 문자열 key의 구별 등으로 충돌을 방지해야 한다. Canonical Format에서는 구조적인 tuple 또는 충돌이 없는 문자열 인코딩 중 하나를 정할 수 있다.

<a id="sec-4-3"></a>
### 4.3. Physical locator and provenance

기존 Relational DB에서 가져온 데이터의 물리적 위치를 나타내기 위해 별도의 Locator 집합 $P$를 도입한다.

$$
p=(d,b,c,k)\in P,
$$

- $d$: source system/instance ID
- $b$: database ID
- $c$: schema-qualified table 또는 collection ID
- $k$: primary key (복합 primary key를 포함할 수 있음)

예를 들면 $(\mathrm{legacy},\mathrm{Tennis},\mathrm{public.Player},101)$이다. 데이터베이스 이름이 서로 다른 서버에서 중복될 수 있기 때문에 source system을 포함하였다.

논리적 Entity와 물리적 Record 사이의 대응을 다음 관계로 표현할 수 있다.

$$
\Pi\subseteq X\times P.
$$

하나의 Entity가 여러 원본에 대응하거나 한 레코드에서 여러 Entity가 파생될 수 있으므로 기본적으로 이를 함수로 강제할 이유는 없다. 단순한 1:1 migration의 경우에는 더 강한 제약을 적용할 수 있다.

**Storage migration invariant:** Entity의 저장 위치가 $p_{old}$에서 $p_{new}$로 바뀌더라도 동일한 논리적 Entity $x$를 유지한다.

$$
x_{old}=x_{new},\qquad p_{old}\ne p_{new}.
$$

DB+Table+Record ID는 기존 DB 수입 시 유용한 provenance locator 또는 초기 ID 생성 재료이지만, 모든 Entity의 영속 ID를 반드시 그 값에 묶을 필요는 없다. 논리 ID로 부여한 Namespace는 물리적 Table이나 Collection 이름이 변경되어도 자동으로 변경하지 않는다.

동일 논리 Graph의 전체 영속 상태를 Migration할 때는 현재 활성 ID뿐 아니라 DP-20을 유지하는 데 필요한 할당 이력 또는 동등한 생성 상태도 보존한다. Storage Migration 자체는 논리 ID를 새로 발급하는 연산이 아니다.

<a id="sec-4-4"></a>
### 4.4. Graph merge and identity reconciliation (agreed)

**DP-32 / D-09.** 서로 독립적인 Graph를 통합하는 Graph Merge는 명시적인 ID Mapping 및 필요한 Reconciliation을 포함한다. 서로 다른 원본의 Entity ID 또는 Attribute가 우연히 같다고 동일한 Entity로 자동 간주하지 않는다. 일반 ID 보존 변환은 Merge가 아니며, 동일 논리 Graph의 서로 다른 Revision을 동기화하는 문제와도 구분한다.

<a id="sec-4-4-1"></a>
#### 4.4.1. Independent graph merge and ID mapping

원본 Graph $G_1,G_2$와 대상 Graph $G_3$의 Entity ID 집합을 $X_1,X_2,X_3$라 하자. 통합 대상이 새로운 Graph이면 새로운 $g_3$를 부여한다. 기존 Graph로 통합한다면 대상 Graph ID와 기존 Entity ID를 그대로 보존한다. 원본은 읽기 대상으로 유지하고 대상에 대한 명시적인 Mapping을 정의한다.

$$
h_1:X_1\to X_3,\qquad h_2:X_2\to X_3.
$$

의도적인 동일 Entity 판정이 없는 기본 경우 각 Mapping은 단사이고 서로 다른 원본에서 온 Entity를 구분한다.

$$
h_1(X_1)\cap h_2(X_2)=\varnothing.
$$

대상 Graph 내 기존 Entity를 별개로 보존하는 경우에도 새로 할당되는 모든 ID는 기존 활성 및 과거 할당 ID와 충돌하지 않아야 한다(DP-20). 충돌 없는 원본 ID는 가능한 한 유지하고, 충돌 시 명시적 Mapping을 정의한다. 서로 다른 원본의 Entity를 같게 처리하는 것은 명시적 Reconciliation에 한한다.

```mermaid
flowchart TB
    subgraph G1["Original G1"]
      P1["P001 Moon"]
      P2["P002 John"]
    end
    subgraph G2["Original G2"]
      P3["P001 David"]
      P4["P002 Steve"]
    end
    subgraph G3["Merged G3"]
      Q1["P001 Moon"]
      Q2["P002 John"]
      Q3["P003 David"]
      Q4["P004 Steve"]
    end
    P1 --> Q1
    P2 --> Q2
    P3 --> Q3
    P4 --> Q4
    classDef first fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef second fill:#dcfce7,stroke:#15803d,color:#166534;
    class P1,P2,Q1,Q2 first;
    class P3,P4,Q3,Q4 second;
```

*그림 18. 독립적인 두 Tennis Club Graph에서 동일한 P001, P002가 서로 다른 선수를 식별한다. 새로운 대상 G3에서 ID Mapping을 통해 네 Entity를 보존한다. 원본 G1, G2의 ID는 변경하지 않는다.*

Edge와 Vertex의 구조적 Kind를 보존하고 각각의 Edge Source/Destination에도 동일한 Mapping을 적용한다. 모든 $i\in\{1,2\}$ 및 $e\in E_i$에 대하여,

$$
\begin{aligned}
s_3(h_i(e))&=h_i(s_i(e)),\\
t_3(h_i(e))&=h_i(t_i(e)).
\end{aligned}
$$

이는 Edge를 끝점으로 갖는 Edge에도 적용한다. 명시적 Reconciliation이 없다면 속성 Map의 동등성도 보존한다. DP-24에 의해 Attribute의 일반 문자열, 숫자, 원본 Record ID 등의 값은 Entity ID Mapping을 이유로 자동 변경하지 않는다. Mapping은 원본 내부 Entity의 ID 수정 연산이 아니라 대상 ID 공간으로의 Transformation이다.

<a id="sec-4-4-2"></a>
#### 4.4.2. Explicit reconciliation and atomic merge

독립적으로 수집된 데이터에서 실제 동일한 선수가 서로 다른 ID로 등록될 수 있다. 응용 또는 사용자가 도메인 근거를 바탕으로 동일한 Entity임을 명시적으로 판정했다면 같은 대상 ID에 매핑할 수 있다. 예를 들어 $h_1(P001)=h_2(P087)$이다. 이 Mapping은 의도적으로 이미지를 겹치게 하는 경우이며 일반 ID 보존 복제나 동형성과는 다르다.

```mermaid
flowchart TB
    A["G1: P001 Moon"] --> R["Explicit reconciliation"]
    B["G2: P087 Moon"] --> R
    R --> C["Merged: P001 Moon"]
    classDef first fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef second fill:#dcfce7,stroke:#15803d,color:#166534;
    classDef review fill:#fef3c7,stroke:#b45309,color:#78350f;
    class A,C first;
    class B second;
    class R review;
```

*그림 19. 두 원본 선수의 실제 동일성이 명시적으로 확인된 경우에 한하여 같은 대상 Entity P001로 대응시킨다. 이름이나 Attribute 일치는 자동 병합의 근거가 아니다.*

| Situation | Default policy |
|---|---|
| 별개 Vertex의 전체 Attribute 일치 | 서로 다른 Entity 유지 |
| 독립 Graph의 local ID 충돌 | 명시적 Mapping; 미해결 시 Reject |
| 같은 Entity로 명시 판정하였으나 속성 충돌 | 명시적 해결 값 필요; 미해결 시 Reject |
| Mapping 후 Edge 내용 중복 | DP-18/19에 따라 Reject; 명시적 Merge만 허용 |
| Kind, Schema 또는 Cardinality 위반 | Reject; 명시적 유효 변환 또는 Migration 필요 |

예를 들어 두 Vertex를 하나로 합치면 그 Vertex를 끝점으로 하는 관계들을 다시 매핑해야 한다. 동일한 끝점과 전체 Attribute를 가진 Edge가 새로 생길 수 있고, 그 Edge를 참조하는 다른 Edge도 영향을 받는다. 해당 충돌을 조용히 제거하거나 자동 전파 병합하여 해결하지 않는다. 기존 대상 Graph의 존속 ID는 유지하며 제거된 ID를 새 Entity에 재할당하지 않는다. 선택한 최종 관계 및 속성의 처리 방식은 명시해야 한다 (DP-19/20).

Graph Merge는 대상 Graph 하나에 대한 명시적 Atomic Transaction으로 처리한다 (DP-29). 원본 Graph의 선택된 확정 상태를 기준으로 ID Mapping, Edge 끝점 및 전체 Attribute를 매핑하고, 필요한 충돌 해결안을 명시한 후 최종 후보가 Core 공리, ID 생애주기, 지원 Profile, 적용되는 Schema 및 Cardinality를 만족하는지 검증한다. Schema가 다르면 명시적 호환 계약이나 Migration이 필요하며 원본이나 대상 계약을 암묵적으로 바꾸지 않는다. 미해결 충돌 또는 검증 실패 시 대상 Graph의 확정 상태 및 ID 이력에 해당 변경을 반영하지 않는다. 대상이 새 Graph인 경우 유효한 결과만 공개한다. 원본을 삭제하거나 원본의 상태를 수정하는 연산은 포함하지 않는다. 여러 독립 Graph/DB의 분산 원자성은 자동으로 보장되지 않는다. 구체적 API, Mapping 저장, 도메인 동일성 판정 및 충돌 보고 방식은 후속 설계한다.

<a id="sec-4-4-3"></a>
#### 4.4.3. Synchronization of revisions of the same graph

동일한 Graph ID에서 서로 다른 Revision의 변경을 조정하는 문제는 독립 Graph의 Merge와 구별한다. 예를 들어 Revision 100에서 Rating이 1500인 P001을 두 Client가 각각 1520, 1530으로 변경할 수 있다.

```mermaid
flowchart TB
    BASE["G1 / Revision 100<br/>P001 rating = 1500"] --> A["Client A<br/>rating = 1520"]
    BASE --> B["Client B<br/>rating = 1530"]
    A --> C["Conflict: 1520 or 1530?<br/>Reject unresolved changes"]
    B --> C
    classDef base fill:#f1f5f9,stroke:#64748b,color:#334155;
    classDef client fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef conflict fill:#fef3c7,stroke:#b45309,color:#78350f;
    class BASE base;
    class A,B client;
    class C conflict;
```

*그림 20. 동일 Revision의 Rating을 두 Client가 다르게 변경한 사례. 초기에는 권위 있는 상태에 대해 Revision 충돌을 검증하고 미해결 변경을 Reject한다. 자동 평균 또는 최종 수정값 선택은 기본 정책이 아니다.*

공통 원본 상태를 이용하는 Three-way Merge는 개념적으로 다음과 같다.

$$
G_{\mathrm{merged}}=\operatorname{Merge}(G_{\mathrm{base}},G_A,G_B).
$$

이는 향후 실제 요구가 생겼을 때 설계할 동기화 방법이다. DP-36에서 초기 Revision 기반 검증 및 충돌 시 Reject를 기본 정책으로 합의했다(제14절). 부분 Client Graph에 존재하지 않는 Entity 또는 Attribute가 원본에서 삭제되었다고 해석하지 않는다 (DP-30). 권위 있는 확정 상태와 명시적 변경분, 적용되는 조회 범위 및 권한을 확인한 뒤 Atomic Commit을 수행한다. 기존 SOCS의 Snapshot/Restore, Decision Tree 및 Optimizer 분기 동작을 암묵적으로 변경하지 않는다 (DP-16).

<a id="sec-5"></a>
## 5. Attribute values and portability

<a id="sec-5-1"></a>
### 5.1. Abstract domain and profiles (agreed direction)

**DP-14 / D-06.** Value Domain $D$의 개념은 특정 프로그래밍 언어의 전체 객체 집합이 아니다. AGraph는 값의 이식 가능성에 따라 기본 Portable Profile과 실행 환경에서의 Runtime Profile을 구분한다.

기본 Portable 값은 Python, JavaScript, MongoDB 간 변환 시 의미를 보존할 수 있는 공통 계약이다. 각 실행 환경 $r$의 Runtime Profile은 구현에서 지원하는 별도 타입을 더 포함할 수 있다. 논리적 값 의미를 기준으로

$$
D_p\subseteq D_{r},\qquad r\in\{\mathrm{Python},\mathrm{JavaScript},\ldots\}.
$$

물리적인 언어 객체의 동일성을 요구하는 수식은 아니다. 런타임 전용 값 전체가 다른 실행 환경이나 영속 저장소로 변환될 수 있다고 주장하지 않는다.

```mermaid
flowchart TB
    subgraph Runtime["Runtime Profile (implementation-specific)"]
        P["Portable Profile: Null, Boolean, Integer, Float64, String, List, Map, DateTime"]
        R["Runtime-only extensions: Functions, custom objects, Infinity"]
    end
    C["Lossless conversion across Python, JavaScript and MongoDB"]
    P -->|preserve value semantics| C
    R -.->|requires explicit codec| C
    classDef portable fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef runtime fill:#f1f5f9,stroke:#64748b,color:#0f172a;
    classDef conversion fill:#dcfce7,stroke:#15803d,color:#14532d;
    class P portable;
    class R runtime;
    class C conversion;
```

*그림 21. Portable Profile과 Runtime Profile의 구분. 기본 Portable 값은 언어와 저장소 간의 공통 의미 계약이며 Runtime 전용 값은 명시적 codec 없이는 손실 없는 변환을 보장하지 않는다.*

<a id="sec-5-1-1"></a>
### 5.1.1. Basic portable value domain

초기 Portable Profile은 다음 여덟 종류의 값으로 구성한다.

$$
\boxed{\begin{aligned}
D_p::={} &\mathrm{Null}\mid\mathrm{Bool}\mid\mathrm{Int}\mid\mathrm{Float64}\\
&\mid\mathrm{String}\mid\mathrm{DateTime}\\
&\mid\operatorname{List}(D_p)\\
&\mid\operatorname{Map}(\mathrm{String},D_p).
\end{aligned}}
$$

| Logical value | Python candidate | JavaScript candidate | MongoDB BSON candidate |
|---|---|---|---|
| Null | None | null | Null |
| Boolean | bool | boolean | Boolean |
| Integer | int | Number (safe integer) | Int32 / Int64 |
| Float64 | float | Number | Double |
| String | str | string | String |
| List | list | Array | Array |
| Map | dict | Object / Map | Document |
| DateTime | datetime | Date | Date |

이 표는 논리적 타입의 대응 관계를 나타낸다. Driver가 제공하는 모든 물리적 타입을 자동으로 허용하거나, Integer/Float의 저장 표현 차이를 논리적 동등성 판단에 사용한다는 의미는 아니다.

List는 순서가 있는 유한 수열이고 Map은 중복되지 않는 문자열 key를 갖는 유한 부분함수이다. 각 요소는 다시 Portable 값이 될 수 있다. Portable 값은 유한한 구조적 값 트리이며 컨테이너의 물리적인 순환 참조와 객체 주소의 동일성을 보존하지 않는다. Entity 사이의 관계 순환은 Attribute 컨테이너의 순환 참조와 별개이다.

예: GetRankPoint의 Player Attribute. 별도의 Entity를 참조하지 않는 값의 집합을 구조적으로 저장할 수 있다.

```json
{
  "name": "Player A",
  "ranking": 1250,
  "matchResults": [true, false, true],
  "statistics": {"wins": 21, "losses": 8}
}
```

<a id="sec-5-1-2"></a>
### 5.1.2. Integer and finite floating-point values

Python은 임의 정밀도 정수를 지원하지만 JavaScript Number는 IEEE 754 binary64이며 안전한 정수 범위가 더 작다. MongoDB BSON은 Int32, Int64 및 Double 등을 지원한다. 따라서 기본 Portable Integer의 범위를 다음과 같이 정한다.

$$
D_{\mathrm{int}}=\{n\in\mathbb Z: |n|\leq 2^{53}-1\}.
$$

정수의 입력, 조회 및 변환에서 최대 안전 정수보다 큰 Integer를 조용히 Float로 변환하거나 반올림하지 않는다. 더 큰 정확한 정수가 필요하면 BigInteger/Int64 등 별도 확장 타입과 codec을 사용한다. JavaScript Number는 Integer와 Float의 런타임 타입이 분리되지 않으므로, 안전 정수 범위를 벗어난 값이 정확한 정수인지 Float64인지의 구분이 의미 있는 경우 명시적인 타입 정보나 도메인 검증이 필요하다.

기본 Portable Float64는 IEEE 754 binary64의 유한 수치 값으로 제한한다.

$$
D_{\mathrm{float}}=\{v\in\mathbb R:
v\text{ is a finite binary64 value}\}.
$$

여기서 Float64는 안전 정수 범위를 넘어서는 크기의 유한 값도 표현할 수 있다. 다만 안전 정수 범위 밖의 정수 입력을 Float64로 암묵적으로 받아들이는 것은 허용하지 않는다. JavaScript Number 표현 이전에 발생한 정밀도 손실은 이후 codec만으로 복구할 수 없으므로 입력 경계에서 정확한 정수 의미를 검증해야 한다.

NaN, Infinity, -Infinity는 기본 Portable 범위에서 제외한다. Runtime Profile에서는 응용이 필요한 경우 지원할 수 있다. 예를 들어 SOCS 경로계획에서는 충돌 Edge의 비용을 $c(e)=\infty$로 표현하는 것이 유용하다. 명시적 확장 타입과 codec이 정의되면 이 값도 교환할 수 있으나 일반 JSON에서 자동 변환하거나 Null로 대체해서는 안 된다.

<a id="sec-5-1-3"></a>
### 5.1.3. DateTime and lossless conversion

BSON Date 및 JavaScript Date의 시간 정밀도는 밀리초이다. Python datetime은 더 높은 정밀도를 지원하므로 기본 Portable DateTime은 UTC의 밀리초 단위 시점으로 정의한다. 세 환경의 공통 표현 가능 범위를 만족해야 한다.

$$
\operatorname{DateTime}(t),\qquad t\in\mathbb Z
$$

여기서 $t$는 Unix epoch 이후 경과한 밀리초이며, DateTime이라는 논리 타입은 같은 정수 값 자체와는 구별한다. 시간대가 지정되지 않은 모호한 시간 입력은 거부한다. 초과 정밀도를 조용히 절삭하거나 반올림하지 않으며, 원래의 시간대 또는 달력 날짜가 의미 있는 경우는 별도 Attribute나 Domain Type으로 표현한다.

JSON은 그 자체만으로 DateTime과 일반 String을 구별하지 않는다. 필요한 경우 tagged representation을 사용한다. 예를 들면,

```json
{
  "$agraph": "datetime",
  "value": "2026-12-26T15:00:00.000Z"
}
```

위 형식은 DP-33의 Tagged Encoding 후보이다(제10.3.5절). 태그가 일반 사용자 Map과 충돌하지 않도록 하는 정확한 Encoding 문법, BSON의 field 제한, Unicode 및 key의 처리와 세부 날짜 범위는 별도 Data Types / Canonical Format Specification에서 정한다. 소스와 목적지의 값이 제5.1.4절의 동등성을 유지하는 경우에만 손실 없는 변환으로 간주한다.

<a id="sec-5-1-4"></a>
### 5.1.4. Semantic equality of attribute values (agreed)

**DP-23 / D-06.** Integer와 Float64가 정확히 같은 수치를 나타내면, 런타임 타입 또는 저장 타입과 무관하게 동일한 Attribute 값으로 판단한다. 즉 10과 10.0은 동일하다. Boolean은 숫자와 별개의 논리 타입이며 문자열과 숫자, Null과 Attribute의 부재도 구별한다.

정수와 유한 Float64의 표현을 타입으로 구분한 분리합집합 $D_N=D_{\mathrm{int}}\mathbin{\dot\cup}D_{\mathrm{float}}$로 두자. 표현한 정확한 수치로 대응하는 함수를 $\nu:D_N\to\mathbb R$라고 하면,

$$
\boxed{x\equiv_D y\iff \nu(x)=\nu(y),\qquad x,y\in D_N.}
$$

따라서 IEEE 754의 양의 0과 음의 0도 기본 Portable 값으로서는 동일한 수치이다. 이 규칙은 Float의 근사 계산과 논리적 값 동등성을 혼동하지 않는다. 예를 들어 binary64 계산 결과 $0.1+0.2$가 $0.3$과 정확히 다른 값이라면 동등하다고 판정하지 않는다. 근사 오차를 동등성 기준으로 사용하면 추이성을 보장할 수 없기 때문이다. 수치적 허용 오차는 필요한 응용의 별도 비교 연산으로 정의한다.

비수치 Portable 값은 다음과 같이 재귀적으로 비교한다.

- Null은 Null과 동일하다. 없는 key는 Null 값과 동일하지 않다.
- Boolean은 같은 Boolean 값과만 동일하다. Python에서 true와 1을 동일하게 비교할 수 있더라도 AGraph에 그 규칙을 적용하지 않는다.
- String은 같은 문자열 값과 동일하다. 문자열의 암묵적 숫자 또는 날짜 변환을 하지 않는다. 정확한 Unicode 표현과 정규화 계약은 후속 codec에서 정한다.
- DateTime은 같은 UTC 밀리초 시점을 나타내는 DateTime과 동일하며, 일반 String이나 숫자와는 동일하지 않다.
- List는 길이와 위치별 값이 모두 동등해야 한다. Map은 key 집합이 같고 각 key의 값이 동등해야 하며 key 나열 순서는 의미에 포함되지 않는다.

두 List $L=(l_1,\ldots,l_m)$와 $L'=(l'_1,\ldots,l'_n)$의 동등성은

$$
L\equiv_D L'\iff
m=n\land\bigwedge_{i=1}^{m}(l_i\equiv_D l_i').
$$

두 Map $M,M'$의 동등성은

$$
M\equiv_D M'\iff
\operatorname{dom}(M)=\operatorname{dom}(M')
\land
\forall k\in\operatorname{dom}(M):M(k)\equiv_D M'(k).
$$

| Attribute A | Attribute B | Equivalent? |
|---|---|---|
| 10 | 10.0 | Yes |
| 1 | true | No |
| 10 | "10" | No |
| null | key absent | No |
| [1, 2] | [2, 1] | No |
| [10, null] | [10.0, null] | Yes |
| {"a":1,"b":2} | {"b":2,"a":1} | Yes |
| DateTime of a UTC instant | String with same timestamp text | No |

비수치 값과 숫자 간에 암묵적 타입 변환을 하지 않는다. 유한하고 순환하지 않는 List 및 Map을 포함하여, 이 규칙에서 정의한 기본 Portable 동등성은 반사성, 대칭성, 추이성을 만족한다. 따라서 DP-18의 Edge 내용 유일성 판단에 사용할 수 있다.

**Example (Parallel Edge).** 동일 Source와 Destination을 가진 두 Edge의 속성이 각각 `{"cost": 10}`과 `{"cost": 10.0}`뿐이라면 두 속성 Map은 동등하다. 새 Edge의 ID가 다르더라도 중복 등록은 Reject한다(DP-18, DP-19, DP-23). Float가 Integer로 물리적으로 변환되거나 그 반대가 되더라도 같은 정확한 수치를 유지한다면 논리적 의미 및 중복 판정은 유지된다.

구체적인 canonical numeric encoding과 hashing/indexing은 구현 설계 대상이지만, 같은 동등류에 속하는 값은 일관된 fingerprint 또는 실제 비교에 의해 같은 값으로 처리해야 한다. 저장소의 기본 비교 규칙이나 언어의 equality 연산자를 검증 없이 그대로 사용하는 것은 이 계약을 만족한다는 보장이 아니다. Issue 3에서 모든 선언된 논리 Schema Predicate가 허용된 값의 동등성에 대해 불변이어야 한다는 원칙을 추가로 확정했다(DP-23/25, 제5.4.6절).

<a id="sec-5-1-5"></a>
### 5.1.5. Extensible portable types

기본 Portable Profile이 모든 Value Type을 포괄할 필요는 없다. Decimal, BigInteger, Binary, Set, 날짜 전용 Date, 도메인 전용 Custom Type, 비유한 Float 값 등은 실제 사용처가 생겼을 때 별도 지원 범위와 동등성 및 변환 규칙을 정의한다. 특히 Decimal과 Float의 교차 동등성은 이번에 확정한 Integer/Float 규칙만으로 자동 결정되지 않는다. 확장 타입으로도 논리적 EntityRef를 허용하지 않는다(DP-24).

관련 구현 문서: [Python built-in types](https://docs.python.org/3/library/stdtypes.html), [JavaScript safe integer](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Number/isSafeInteger), [JavaScript Date](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Date), [MongoDB BSON types](https://www.mongodb.com/docs/manual/reference/bson-types/), [MongoDB Extended JSON](https://www.mongodb.com/docs/manual/reference/mongodb-extended-json/), [PyMongo dates and times](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/data-formats/dates-and-times/).

<a id="sec-5-2"></a>
### 5.2. Explicit relationships: attributes are values (agreed)

**DP-24 / D-07.** 모든 Entity 사이의 논리적 관계는 오직 Edge로 표현한다. Vertex와 Edge의 Attribute는 해당 Entity에 관한 값을 표현하며, 다른 Entity에 대한 논리적 참조를 저장하지 않는다. 이 원칙은 기본 Portable Profile뿐 아니라 확장 Runtime Profile의 논리 모델에도 적용한다.

| Model element | Role |
|---|---|
| Entity ID | Entity의 유일한 정체성 |
| Attribute | Entity 자체 또는 관계의 독립적인 속성 값 |
| Edge | 한 Source Entity와 한 Destination Entity 사이의 명시적 방향 관계 |

<a id="sec-5-2-1"></a>
### 5.2.1. Attribute 참조의 금지

제2.3절의 값 영역 $D$에서 논리적 Entity reference 타입은 제외한다. 설명을 위해 가상의 참조 생성자를 $\operatorname{Ref}(x)$로 표시하면,

$$
\boxed{\forall x\in X:\quad \operatorname{Ref}(x)\notin D.}
$$

List, Map 및 사용자 정의 값 안에도 논리적 Entity 참조가 포함되어서는 안 된다. Vertex와 Edge의 구조적 연결은 오직 두 끝점 함수에 의해 정의되며,

$$
s,t:E\to X.
$$

두 Entity $x,y$의 방향 관계를 표현하는 모든 Edge의 집합은

$$
\operatorname{Rel}_G(x,y)=
\{e\in E:s(e)=x\land t(e)=y\}.
$$

관계가 여러 종류이면 각 Edge의 Attribute로 관계 종류, 날짜, 비용 등 정보를 표현할 수 있다. 이러한 값은 Edge가 이미 나타내는 관계에 관한 속성이며 다른 Entity를 참조하는 별도 관계가 아니다. Edge 자체가 Entity이므로 관계와 다른 관계 사이의 관계도 같은 원칙으로 표현할 수 있다.

<a id="sec-5-2-2"></a>
### 5.2.2. Example: Player and Club

GetRankPoint의 가상 예에서 선수 Moon이 Club C001의 회원이라고 하자. Player의 Attribute에 `clubId: "C001"`을 유일한 회원 관계의 원본으로 저장하지 않는다. 대신 Player와 Club 사이에 MemberOf Edge를 생성한다. 가입일이나 회원 자격은 그 Edge 자신의 Attribute로 저장할 수 있다.

```mermaid
flowchart TB
    subgraph Bad["Not allowed: Attribute as the authoritative relationship"]
        direction LR
        P1["Player: name Moon, clubId C001 (as a link)"] -.->|hidden reference| C1["Club: ID C001"]
    end
    subgraph Good["Allowed: Explicit Edge"]
        direction LR
        P2["Player: name Moon"] -->|source| E["Edge: MemberOf; attrs: type, joinedAt"]
        E -->|destination| C2["Club: ID C001"]
    end
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
    classDef entity fill:#dbeafe,stroke:#2563eb,color:#172554;
    classDef edge fill:#dcfce7,stroke:#15803d,color:#14532d;
    class P1 bad;
    class P2,C1,C2 entity;
    class E edge;
```

*그림 22. DP-24의 명시적 관계 원칙. 위쪽은 clubId를 회원 관계의 원본으로 사용하는 금지된 표현이다. 아래쪽은 Player와 Club 사이에 MemberOf Edge를 두어 관계를 명시한 표현이다. 관계 자체의 속성은 Edge에 저장한다.*

$$
s(e)=p,\qquad t(e)=c,\qquad
a(e)=\{\mathrm{type}\mapsto\mathrm{MemberOf}\}.
$$

$p$는 Player Entity, $c$는 Club Entity, $e$는 MemberOf Edge이다. 관계 정보의 독립된 원본을 Attribute와 Edge에 중복 저장하지 않으므로, 회원 관계 변경은 명시적 Edge 연산으로 처리한다.

<a id="sec-5-2-3"></a>
### 5.2.3. 값과 물리적 참조의 구별

- 문자 그대로의 원본 ID나 외부 레코드 ID, 감사 이력 등 데이터 값은 허용한다. 일반 문자열 `"P001"`이나 숫자가 어떤 Entity ID와 같더라도 자동으로 Graph 참조로 해석하지 않는다. 값이 다른 Entity의 논리적 관계를 나타내는 것이 목적이라면 Edge를 사용해야 한다.
- 물리적 표현에서 Edge의 끝점에 대응하는 객체 포인터, index, DB의 참조 필드 및 파생 projection을 효율성을 위해 사용할 수 있다. 이는 새 논리적 관계나 권위 있는 Attribute 참조가 아니라 기존 Edge의 물리적 표현이어야 한다.
- 혼동을 막기 위해 새 API의 도메인 선언, codec 및 migration은 어떤 필드가 데이터 값이며 어떤 필드가 관계인지 명시해야 한다. 단순히 값이 Entity ID와 일치하는지 검사하는 것만으로는 관계 의미를 판단할 수 없다. 명시적인 논리적 참조 Attribute는 정규 Graph 생성/수정 시 거부하고 Edge로 표현하도록 한다.
- Relational DB 등의 기존 foreign key가 나타내는 관계는 명시적인 변환 규칙에 따라 Edge로 매핑한다. 원래 레코드의 출처 ID를 단순 값으로 보존하는 것은 가능하다. 기존 SOCS에서 참조 의미를 가진 Attribute가 발견되면 호환 및 변환 정책을 승인하고 회귀 테스트로 검증한다. 기존 응용의 참조를 자동으로 삭제하거나 변형하지 않는다.

<a id="sec-5-2-4"></a>
### 5.2.4. Consequences

DP-22의 Cascade Deletion은 제8.3절에서 정의한 Source/Destination 기반의 Edge 의존 관계만으로 계산할 수 있다. 위 예에서 Club을 삭제하면 MemberOf Edge도 삭제되지만 Player는 그 관계가 사라졌다는 이유만으로 삭제되지 않는다. 별도의 동등한 문자열이나 원본 ID 데이터 값은 참조가 아니므로 삭제 전파를 유발하지 않는다.

Entity ID mapping에서도 구조적 Edge 끝점만 매핑하고 일반 Attribute 값은 보존한다(제4.4절과 제9.2절). 따라서 DB와 Server/Client 메모리 사이의 구조적 관계, 인덱스, 삭제 및 이식 규칙을 하나의 모델에서 일관되게 관리할 수 있다.

<a id="sec-5-3"></a>
### 5.3. Runtime-only objects

SOCS에서 함수, 전이 객체, 시뮬레이션 snapshot, 임의의 Python object 등을 Attribute로 저장할 수 있더라도 임의 객체를 JavaScript나 MongoDB에서 의미까지 그대로 재현할 수 있다고 보장할 수는 없다.

이를 위해 다음 중 하나가 필요하다.

- 해당 런타임 객체에 대한 명시적인 domain-specific codec
- portable 값으로의 명시적 projection
- 변환 불가 오류

임의의 값을 조용히 삭제하거나 문자열로 바꾸는 방식은 손실 없는 변환으로 간주하지 않는다. Runtime 전용 값이 Edge의 Attribute로 사용되는 경우에는 해당 profile이 의미적 동등성의 정의와 비교 가능성을 명시해야 한다. 함수, 순환 객체, NaN 등에서 기본 Portable 동등성을 자동으로 확장하거나 Python 객체 비교를 그대로 적용하지 않는다. DP-24는 Runtime Profile의 논리적 값에도 적용된다. 내부 포인터나 캐시는 구현 표현으로 허용하지만 Attribute에 별도의 Entity 관계 의미를 숨기지 않는다. 기존 SOCS의 Runtime 전용 값 처리와 비교 동작, Entity 참조 사용 여부는 회귀 테스트로 확인하며, 기존 API를 조용히 변경하지 않는다.

<a id="sec-5-4"></a>
### 5.4. Optional Entity typing and schema validation (agreed)

**DP-25 / D-13.** Entity Type은 AGraph Core의 필수 구조적 요소가 아니라 선택적인 도메인 분류이다. Typed AGraph에서는 Type을 표준화된 `type` Attribute로 표현한다. Vertex와 Edge에 동일한 원칙을 적용한다. Schema 역시 선택적이지만, 선언한 Schema는 준수해야 한다. Schema는 Attribute의 값 제약과 Edge 끝점 제약을 정의할 수 있으며 언어 및 DB의 물리적 표현과 독립적이다.

<a id="sec-5-4-1"></a>
#### 5.4.1. Three distinct notions of type

| 개념 | 의미 | 예시 |
|---|---|---|
| Entity Kind | Graph 내 구조적 역할 | Vertex, Edge |
| Entity Type | 응용 도메인에서의 의미 | Player, Club, Match, MemberOf |
| Value Type | Attribute 값의 자료형 (제5.1절) | Number, String, Boolean, DateTime |

```mermaid
flowchart TD
  X["Entity"] --- V["Vertex"]
  X --- E["Edge"]
  V --- P["Player"]
  V --- C["Club"]
  E --- M["MemberOf"]
  E --- L["PlayedIn"]
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
  classDef edge fill:#dcfce7,stroke:#15803d,color:#14532d;
  class V,P,C vertex;
  class E,M,L edge;
```

*그림 23. Entity Kind와 도메인 Entity Type의 구분. Vertex/Edge는 AGraph의 구조적 분류이고 Player, Club, MemberOf, PlayedIn은 응용 Type의 예이다. 화살표는 개념적 분류이지 데이터 Graph 내부의 Edge가 아니다.*

<a id="sec-5-4-2"></a>
#### 5.4.2. Type as an Attribute

$D_{\mathrm{str}}$를 Portable String 값의 집합이라 하고, $T\subseteq D_{\mathrm{str}}$를 응용이 정의하는 도메인 Type 이름 집합이라 하자. Typed profile에서 $k_\tau=\texttt{type}\in K$를 Type 이름을 담는 표준 Attribute key로 사용한다. Type 함수는 별도의 독립 저장 요소가 아니라 다음과 같이 Attribute로부터 유도한다.

$$
\begin{aligned}
\tau &: X\rightharpoonup T,\\
\tau(x)&=a(x)(k_\tau)\quad\text{if } k_\tau\in\operatorname{dom}(a(x)).
\end{aligned}
$$

Typed profile에서 Type이 존재한다면 유효한 Type 이름이어야 한다. Type Attribute가 없는 Entity도 Core에서는 유효하다. Type이 필수인 응용에서는 $\operatorname{dom}(\tau)=X$를 별도 제약으로 선언할 수 있다. 초기 typed profile은 Entity당 하나의 Type 이름을 사용하고 상속과 다중 Type은 구체적 필요가 생길 때 검토한다. Type 이름은 Schema가 해석하는 값이지 다른 Graph Entity의 ID 참조가 아니다(DP-24). 기존 SOCS에서 `type`을 다른 의미로 이용하던 Attribute는 typed profile을 명시적으로 적용하기 전에는 재해석하지 않는다.

따라서 AGraph의 기본 정의 $G=(X,V,E,s,t,a)$는 변경되지 않는다. Type은 Entity ID와 구별되며, DP-11은 ID와 구조적 Kind의 불변성에 관한 것이다. DP-26에 따라 Type은 명시적 원자 연산으로 변경할 수 있다. ID와 Kind, 기존 관계를 보존하고 새 Schema 및 관련 Edge와 중복 등 모든 무결성을 검증한다. 응용 Schema는 Type 변경을 제한할 수 있다(제8.2.2절).

예를 들어 다음은 같은 Graph 내의 가상 Player와 MemberOf Edge의 교환 표현이다. C001은 별도로 존재하는 Club Vertex라고 가정한다.

```json
{
  "id": "P001", "kind": "vertex",
  "attrs": {"type": "Player", "name": "Moon", "rating": 1500}
}
```

```json
{
  "id": "E001", "kind": "edge",
  "source": "P001", "destination": "C001",
  "attrs": {"type": "MemberOf", "joinedAt": "2025-01-01"}
}
```

이 예에서 joinedAt은 날짜 문자열이다. DateTime으로 선언할 경우 제5.1절의 DateTime 의미와 codec을 사용한다. `kind`, ID 및 끝점은 구조적 필드인 반면 `attrs.type`은 사용자 Attribute이다.

```mermaid
flowchart LR
  P["Player: Moon"] -->|source| M["Edge: MemberOf"]
  M -->|destination| C["Club: C001"]
  P -->|source| W["Edge: Manages"]
  W -->|destination| C
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
  classDef member fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef manager fill:#fef3c7,stroke:#b45309,color:#78350f;
  class P,C vertex;
  class M member;
  class W manager;
```

*그림 24. Type Attribute만 다른 두 Parallel Edge. Source 및 Destination이 동일하더라도 MemberOf와 Manages의 전체 Attribute Map은 다르므로 DP-18에 따라 함께 존재할 수 있다.*

Type은 전체 Attribute Map 비교에 참여한다. 같은 끝점에서 Type을 제외한 나머지 속성이 같아도 Type이 다르면 다른 Edge 내용이다. 같은 Type과 동등한 전체 Attribute 및 끝점을 갖는 Edge의 중복 등록이나 수정은 기존 DP-18/DP-19에 따라 Reject하며, 명시적 Merge는 별도 연산이다. Type이 없다고 두 Entity가 동일해지는 것은 아니다.

<a id="sec-5-4-3"></a>
#### 5.4.3. Entity Schema as a predicate

Entity Type은 '무엇인가'를 나타내고 Schema는 '어떤 조건을 만족해야 하는가'를 정의한다. 하나의 도메인 Type $u\in T$에 대해 Attribute Schema를 검증 함수로 나타낼 수 있다.

$$
S_u:\mathcal M(K,D)\to\{\mathrm{True},\mathrm{False}\}.
$$

예를 들어 Player의 Attribute Schema는 다음과 같은 조건을 선언할 수 있다. 아래의 항목과 범위는 예시이며 실제 GetRankPoint Schema가 아니다.

| Attribute | Value Type | Required | Constraint |
|---|---|---|---|
| type | String | Yes | Player |
| name | String | Yes | Non-empty |
| rating | Number | Yes | Domain-defined range |
| birthDate | DateTime | No | Portable DateTime |
| active | Boolean | No | Boolean |

$R_u\subseteq K$를 필수 key 집합, $P_{u,k}:D\to\{\mathrm{True},\mathrm{False}\}$를 값 제약이라고 하면 기본적인 Schema의 수학적 표현은 다음과 같다.

$$
\begin{aligned}
S_u(m)\iff{}&R_u\subseteq\operatorname{dom}(m)\\
&\land\bigwedge_{k\in\operatorname{dom}(m)\cap K_u}P_{u,k}(m(k)),
\end{aligned}
$$

여기서 $K_u\subseteq K$는 선언된 key 집합이며 $R_u\subseteq K_u$이다. 추가 Attribute 허용 여부, null 허용 여부 및 다른 선택적 제약은 Schema가 명시한다. 필수 Attribute가 누락된 상태와 null은 구별한다. 값 판단은 Python/JavaScript의 런타임 클래스보다 Portable Profile의 의미에 기반해야 한다. 수치적 동등성은 DP-23을 따른다. 예를 들어 Number 제약과 Portable Integer 제약에서 10과 10.0은 동일한 수치 값으로 같은 판정을 받는다. 물리 표현/Codec 검증은 논리 Schema 검증과 구별한다(제5.4.6절). 더 세밀한 값 제약 및 Schema 언어의 정확한 어휘는 후속 사양에서 확정한다.

<a id="sec-5-4-4"></a>
#### 5.4.4. Edge endpoint schemas

Edge Schema는 자신의 Attribute뿐 아니라 Source와 Destination Entity의 Kind 또는 Type에 대한 제약도 정의할 수 있다. $K_X=\{\mathrm{Vertex},\mathrm{Edge}\}$라 하고 $\kappa:X\to K_X$를 구조적 Kind 함수라 하자. Type이 없는 경우를 $\bot\notin T$로 표기한다. 다음은 Kind와 Type을 함께 사용하는 끝점 분류이다.

$$
q(x)=(\kappa(x),\widehat\tau(x)),\qquad
\widehat\tau(x)=
\begin{cases}
\tau(x)&x\in\operatorname{dom}(\tau),\\
\bot&\text{otherwise}.
\end{cases}
$$

$Q=K_X\times(T\cup\{\bot\})$라 하자. Edge Type $u$에 대해 허용되는 끝점 조합을 $L_u\subseteq Q\times Q$로 선언할 수 있다. 별도의 끝점 제약이 없다면 $L_u=Q\times Q$로 생각할 수 있다.

$$
\operatorname{EdgeSchemaValid}_u(e)\iff
S_u(a(e))\land (q(s(e)),q(t(e)))\in L_u.
$$

| Edge Type | Source Type | Destination Type |
|---|---|---|
| MemberOf | Player | Club |
| PlayedIn | Player | Match |
| BelongsTo | Match | League |
| Manages | Player | Club |

```mermaid
flowchart TB
  subgraph OK["VALID"]
    direction LR
    P["Player"] --> M["MemberOf"] --> C["Club"]
  end
  subgraph BAD["INVALID"]
    direction LR
    G["Match"] --> N["MemberOf"] --> D["Club"]
  end
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class P,M,C good;
  class G,N,D bad;
```

*그림 25. Edge Type의 끝점 Schema 검증. MemberOf의 Source는 Player, Destination은 Club으로 선언하였다. Match를 Source로 한 MemberOf는 제약 위반이다.*

이 예의 끝점은 모두 Vertex이지만, DP-09의 일반 모델에서는 두 끝점 모두 Entity이다. 따라서 Edge Type을 Source 또는 Destination의 Type으로 지정하는 Schema도 표현할 수 있어야 한다. Schema는 새로운 다중 끝점 관계를 도입하지 않으며 기존 끝점·순환 참조 profile 제약을 완화하지 않는다.

<a id="sec-5-4-5"></a>
#### 5.4.5. Optional schema, validation, and cross-platform consistency

Schema가 없는 Core Graph의 validity는 기존 공리를 따른다. 특정 Schema 계약 $\Sigma$를 선언한 Graph에서는 계약이 적용되는 Entity가 해당 제약을 모두 만족해야 한다. $\Phi_\Sigma(G)$를 해당 계약의 검증 predicate라 하면,

$$
\operatorname{Valid}_\Sigma(G)
\iff \operatorname{Valid}_{\mathrm{core}}(G)\land\Phi_\Sigma(G).
$$

$\Phi_\Sigma$는 Type 및 Kind 조건, Attribute Schema, Edge 끝점 조건 등을 조합한다. 적용 대상, Type 필수 여부, 추가 Attribute 허용 여부와 미등록 Type 처리 방식은 명시적 계약에서 정한다. Schema가 있는 경우 이를 위반하는 생성 또는 수정은 기본적으로 Reject한다. 허용된 Type 변경은 해당 Entity 및 이를 끝점으로 갖는 모든 관련 Edge의 Schema를 검증해야 하며 기존 중복 Edge 제약도 유지한다. DP-26은 Type 변경을 명시적이며 원자적인 별도 연산으로 허용한다. 구체적 응용 Schema가 추가 제한을 정의할 수 있으며 관련 Edge를 자동 삭제·병합·변경하지 않는다(제8.2.2절). DP-28에 따라 관계 Cardinality는 선택적 Schema 제약이며 최종 Graph의 방향·Type·Count mode별 관계 수를 검증한다. Cascade 후보가 Cardinality를 위반하면 삭제 전체를 Reject한다(제8.6절). DP-29에 따라 명시적 Transaction의 Domain Schema 검증은 최종 후보 상태에 적용한다. 단독 연산은 자체가 Commit 단위이다. 기타 전역 제약은 후속 논의 대상이다. 부분 Client Graph의 검증에 필요한 자료가 부족하면 Unknown으로 표시하고 Valid/Invalid로 단정하지 않는다(DP-30, 제6.4절). 원본 변경의 최종 검증은 Server의 권위 있는 Graph에서 수행한다.

```mermaid
flowchart TD
  S["Common Schema<br/>Language-independent definition"]
  S --> J["JavaScript<br/>Client AGraph<br/>Validation"]
  S --> P["Python<br/>Server AGraph<br/>Validation"]
  S --> B["MongoDB<br/>Persistence<br/>Validation"]
  classDef schema fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;
  class S schema;
```

*그림 26. 하나의 언어 독립적 Schema 계약을 JavaScript Client, Python Server 및 MongoDB 저장 계층의 검증에 적용한다. 각 구현의 물리적 구조와 검증 기술은 다를 수 있다.*

Schema의 논리적 원본은 하나이며 구현별 validator는 동일한 의미를 구현한다. Client 검증은 사용자 오류를 조기에 발견할 수 있지만 최종 무결성은 Server와 저장 계층이 책임진다. Domain Schema 버전과 Canonical interchange format 버전은 구별한다. Type은 Attribute이므로 기존 손실 없는 변환의 보존 대상이다. Schema까지 포함하는 완전한 typed representation은 어떤 Schema 계약 및 버전을 적용했는지 명시하고 호환 가능한 검증 의미를 보존해야 한다. DP-27에 따라 발행된 Domain Schema Version의 정의는 불변이고 새 계약 활성화는 검증 또는 명시적 원자 Migration을 통해 수행한다(제8.5절). 초기 typed profile에는 하나의 활성 계약 Version을 적용한다. Schema 파일 문법, Registry, Version 식별 형식, Migration 실행 방식과 DB별 validation 분담은 후속 설계 대상이다.

DP-16에 따라 기존 SOCS에 Type 또는 Schema를 강제하지 않는다. 기존 `type` Attribute와 충돌 가능성을 먼저 확인하고 opt-in typed profile 및 명시적 migration으로 대응한다. AGraph는 공통 validator 계약을 제공할 수 있지만 Player, Match, Robot 등 도메인 Schema 자체를 Core에 고정하지 않는다.

<a id="sec-5-4-6"></a>
#### 5.4.6. Semantic equality preservation in schema validation (agreed DP-23/25)

**Consistency Review Issue 3 (agreed).** Logical schema predicates shall be invariant under the semantic equivalence of admitted attribute values. Schema validation shall be independent of physical data representation. Representation and codec validation shall be distinguished from logical schema validation.

DP-23에서 Integer와 Float64가 정확히 같은 수치를 나타내면 동일한 Attribute 값이라 정의하였다. 예를 들어 Player의 `rating`에 Integer (minimum 0) 제약을 선언했다고 하자. Python의 `isinstance(value, int)` 같은 물리 타입 검사만을 Schema 판단으로 사용하면 1500과 1500.0을 서로 다르게 취급하지만, JavaScript에서는 둘 다 Number이다. 이는 DP-23 및 DP-25의 언어 독립 계약에 위배된다.

```mermaid
flowchart TD
  S["Schema: rating is Integer"] --> A["Python int: 1500"]
  S --> B["Python float: 1500.0"]
  S --> C["JavaScript Number: 1500"]
  A --> X["Accept"]
  B --> Y["Reject"]
  C --> Z["Accept"]
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class X,Z good;
  class Y bad;
```

*그림 27. 물리적 Runtime Type에 의존할 경우의 잘못된 Schema 검증 예. 정확히 같은 수치 1500을 다른 의미로 취급하므로 표현별 판정이 일치하지 않는다.*

**Physical representation versus logical value.** Python int/float, JavaScript Number, MongoDB BSON Int32/Int64/Double은 물리적 표현의 사례이다. 입력 및 codec의 유효성 검증을 통과한 값은 공통 논리적 값 의미로 해석하고 그 의미를 Schema Predicate와 Equality Comparison에 사용한다. 반드시 하나의 공통 물리 타입으로 바꾸라는 뜻이 아니다. 정규화가 있다면 의미를 보존해야 한다.

```mermaid
flowchart TD
  P["Python int / float"] --> C["Representation validation / Decode"]
  J["JavaScript Number"] --> C
  M["MongoDB Int32 / Int64 / Double"] --> C
  C -->|admitted value| L["AGraph logical value: 1500"]
  C -->|unsupported or lossy input| R["Reject"]
  L --> S["Logical schema validation"]
  L --> E["Semantic equality comparison"]
  classDef logical fill:#dbeafe,stroke:#2563eb,color:#172554;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class L logical;
  class S,E good;
  class R bad;
```

*그림 28. 표현/Codec 검증과 논리적 Schema 검증을 분리한다. 허용된 값의 의미는 Python, JavaScript 및 DB에서 동일한 값 비교와 Schema 검증에 사용한다.*

**Portable Integer predicate.** 제5.1.4절의 수치 영역 $D_N$ 및 정확한 수치 대응 $\nu$를 사용한다. Portable Profile에서 Integer 제약은 Runtime 클래스가 아니라 허용된 수치 값이 안전한 범위의 정수인지를 판단한다.

$$
\boxed{P_{\mathrm{Integer}}(x)\iff
x\in D_N\land \nu(x)\in\mathbb Z\land
|\nu(x)|\leq 2^{53}-1.}
$$

여기서 $\nu(x)$는 $x\in D_N$일 때에만 평가한다. Number는 기본 Portable의 허용된 유한 수치 영역 $D_N$에 속하는지를 판단한다. Integer와 Number는 배타적인 타입 분류가 아니라 논리적 값 제약이다. Integer는 Number의 부분집합이다. Boolean은 $D_N$에 속하지 않는다.

| Value | Integer | Number |
|---|---|---|
| 10 | Accept | Accept |
| 10.0 | Accept | Accept |
| 10.5 | Reject | Accept |
| -3.0 | Accept | Accept |
| "10" (String) | Reject | Reject |
| true (Boolean) | Reject | Reject |
| null | Reject | Reject |
| $2^{53}-1$ (admitted Integer) | Accept | Accept |
| $2^{53}$ (explicit finite Float64) | Reject | Accept |
| NaN / Infinity | Not admitted | Not admitted |

범위를 벗어나는 정확한 Integer 입력을 암묵적으로 Float64로 반올림하는 것은 허용하지 않는다. 예를 들어 Python의 정확한 정수 9007199254740993을 JavaScript Number로 조용히 변환해서는 안 된다. 의도된 Float64로 손실 없이 표현되는 큰 유한 수치는 Number로 허용할 수 있으나 Portable Integer는 아니다. 허용 여부와 정확한 값 보존은 논리 값 판단 전에 표현/codec 경계에서 검증한다. IEEE 754 연산의 근사 결과를 자동으로 정수화하거나 허용 오차를 적용하여 동일시하지 않는다. 구체적인 codec 및 Schema 어휘는 후속 사양의 대상이다.

**Semantic Equality Preservation in Schema Validation.** 동일한 Profile 및 Schema에서 선언된 논리적 값 제약 $P:D_p\to\{\mathrm{True},\mathrm{False}\}$는 다음 조건을 만족한다.

$$
\boxed{\forall x,y\in D_p:\quad
x\equiv_D y\implies P(x)=P(y).}
$$

즉 Predicate는 동등류 $D_p/{\equiv_D}$ 위에서 정의할 수 있어야 한다. 이는 숫자뿐 아니라 List, Map, DateTime 등 허용된 모든 논리 값에 적용된다. Runtime Profile의 값 제약에도 그 Profile이 명시한 의미적 동등성 관계에 대해 같은 원칙을 적용한다. 예를 들어 `{"name":"John","rating":1500}`과 `{"rating":1500.0,"name":"John"}`은 동등한 Attribute Map이므로 동일한 Attribute Schema $S_u$에 대해 같은 판정을 얻는다. Boolean과 수치, 문자열과 수치, Null과 누락은 여전히 구별한다.

같은 Profile과 동일한 완전한 Schema 계약 및 Version을 적용하는 완전한 Graph 내용 검증의 경우(제9.1절의 ID-preserving Content Equality),

$$
G_1\equiv_C G_2\implies
\Phi_\Sigma(G_1)=\Phi_\Sigma(G_2).
$$

이 식은 순수한 논리적 Schema 유효성에 대한 명제이다. 서로 다른 Schema/Version/Profile, 권한, Revision 충돌, ID 할당 이력 및 불완전한 Partial View의 검증 결과까지 같다고 주장하는 것은 아니다. 부분 검증의 Unknown 및 최종 Commit의 권위 있는 Graph 검증은 DP-13/29/30을 따른다.

**Parallel Edge and rejection semantics.** 동일 끝점 및 같은 나머지 속성을 가진 두 Edge의 cost가 각각 10 및 10.0이라면 두 값은 Integer Schema를 모두 만족하고, DP-18/19/23에 따라 두 번째 Edge의 추가는 중복 위반으로 Reject된다. 개별 Schema 불합격을 이유로 중복이 아닌 것처럼 처리해서는 안 된다. 구체적 오류 코드와 다중 위반의 우선순위는 후속 API Contract 사양에서 결정한다.

```mermaid
flowchart LR
  A["A"] --> E1["Existing Edge e1: cost = 10"]
  E1 --> B["B"]
  A -.-> E2["Proposed Edge e2: cost = 10.0"]
  E2 -.-> B
  E1 --> V["Integer schema: both valid"]
  E2 --> V
  V --> R["Duplicate content: reject e2"]
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class E1,V good;
  class E2,R bad;
```

*그림 29. 동일 Source/Destination과 같은 Attribute 의미를 가진 Parallel Edge 후보의 검증. 두 Edge의 cost는 모두 Integer Schema를 만족하나 새 후보는 Edge 내용 유일성을 위반하므로 Reject된다.*

Python, JavaScript, Canonical Codec 및 DB Adapter는 같은 논리적 Attribute 값과 동일한 Schema에 대해 동일한 결과를 제공해야 한다. DB의 물리 타입 제한이나 Runtime 클래스 검사를 그대로 논리 Schema로 간주하지 않는다. 표현 검증이 필요한 경우 해당 경계의 제약으로 분리하며, DB 단독 기능으로 공통 의미를 구현하기 어려우면 Adapter에서 검증을 보완한다. C-183~C-187로 공통 Conformance 시나리오를 추가한다.

<a id="sec-6"></a>
## 6. Adjacency, traversal and subgraphs

<a id="sec-6-1"></a>
### 6.1. Forward and backward adjacency

각 Entity $x\in X$에 대해

$$
F_G(x)=\{e\in E\mid s(e)=x\},
$$

$$
B_G(x)=\{e\in E\mid t(e)=x\}.
$$

이 함수들은 원본 $s,t$로부터 유일하게 유도된다. 따라서 `FE`, `BE`는 구현의 파생 인덱스이다(DP-10, DP-31에서 확정). Edge 조회와 Distinct Neighbor 조회를 구분하는 상세 의미는 제6.5절에서 정의한다.

동일한 Source와 Destination 사이에 존재하는 Edge의 집합과 그 개수(multiplicity)를 다음과 같이 정의할 수 있다.

$$
E_G(x,y)=\{e\in E\mid s(e)=x\land t(e)=y\},
\qquad m_G(x,y)=|E_G(x,y)|.
$$

끝점이 동일해도 서로 다른 유효한 Attribute를 가진 Edge는 각각 조회되어야 한다.

Degree를 다음과 같이 정의할 수 있다.

$$
\deg^+(x)=|F_G(x)|,\qquad \deg^-(x)=|B_G(x)|.
$$

Self-loop는 같은 Entity의 in-degree와 out-degree에 각각 한 번 포함된다. 병렬 Edge는 ID가 다르므로 각각 계산된다.

<a id="sec-6-2"></a>
### 6.2. Directed walk

길이 $m$의 directed walk를 다음과 같이 정의한다.

$$
W=(x_0,e_1,x_1,\ldots,e_m,x_m)
$$

단, $x_i\in X$, $e_j\in E$이고 모든 $j=1,\ldots,m$에 대해

$$
s(e_j)=x_{j-1},\qquad t(e_j)=x_j.
$$

이 정의에서 walk의 위치 $x_i$는 Edge Entity일 수도 있다. 그러나 Edge Entity에 도달했다고 해서 그 Edge 자신의 Source/Destination으로 자동 이동하는 것은 아니다. 탐색 규칙에 따라 endpoint inspection/incidence traversal 또는 directed walk를 명시적으로 선택한다(DP-31, 제6.5절).

따라서 기존 SOCS에서 사용되는 Vertex-to-Vertex 경로와 AGraph의 전체 Entity 탐색을 같은 API로 연결할 수 있지만, 경로의 허용 타입과 비용 함수는 도메인별로 정한다.

<a id="sec-6-3"></a>
### 6.3. Partial Graph and endpoint closure (agreed)

**DP-30 / D-08 (including DP-12 and DP-15).** 하나의 논리 Graph의 확정 상태에서 필요한 Entity 집합만 선택하여 Partial Graph를 구성할 수 있다. Full Graph와 Partial Graph 모두 정규 AGraph의 구조적 공리, 특히 Endpoint Closure를 만족해야 한다. 선택 Edge의 Source/Destination을 재귀적으로 포함하고 그 Entity에 인접한 다른 Edge를 자동으로 포함하지 않는다. 포함된 Entity의 ID, Kind, 관계 및 전체 Attribute를 원본 그대로 보존한다. 원본 Graph의 정체성, Revision 및 조회 범위를 명시하며 부분 정보에 의한 Domain Schema 검증은 전체 확정 상태의 검증과 구별한다.

<a id="sec-6-3-1"></a>
#### 6.3.1. Selection and closed subgraph

GetRankPoint의 가상 예에서 10,000 Player, 100,000 Match, 200 Club, 250,000 PlayedIn Edge가 저장되어 있다고 하자. 특정 Player의 최근 10개 경기를 조회하는 데 전체 Database를 Client Memory로 옮길 필요는 없다. 이 수치는 설명을 위한 예시이며 실제 서비스의 데이터 규모를 주장하는 것이 아니다.

```mermaid
flowchart TB
  subgraph G["Database — Entire Graph"]
    direction LR
    subgraph Q["Selected and required endpoints"]
      A["Player A"] --> E["PlayedIn"] --> M["Match M"]
    end
    B["Player B"] --> E2["PlayedIn"] --> M2["Match N"]
    C["Club C"]
  end
  Q -->|Extract closed subgraph| H["Client — Partial Graph"]
  classDef sel fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef other fill:#f1f5f9,stroke:#94a3b8,color:#334155;
  class A,E,M,H sel;
  class B,E2,M2,C other;
```

*그림 30. Client가 전체 Database에서 조회의 목적에 맞는 부분을 선택한다. 선택한 Edge의 필요한 끝점을 포함하면 정규 AGraph와 동일한 구조를 유지할 수 있다.*

전체 Graph를 $G=(X,V,E,s,t,a)$라 하고 Entity 선택 집합을 $Y\subseteq X$라 하자.

$$
E_Y=E\cap Y,\qquad V_Y=V\cap Y.
$$

모든 포함 Edge의 끝점이 $Y$에 속하는 조건을 Endpoint Closure라고 부른다.

$$
\boxed{\forall e\in E_Y:\ s(e)\in Y\land t(e)\in Y.}
$$

이 조건을 만족하면 정규 부분 Graph는 다음과 같이 원본의 구성 요소를 제한한 것이다.

$$
G|_Y=(Y,V_Y,E_Y,s|_{E_Y},t|_{E_Y},a|_Y).
$$

여기서 $a|_Y$는 포함 Entity의 **전체 Attribute Map**을 그대로 보존한다. 새 ID 또는 새로운 Kind를 부여하거나 Edge의 끝점을 바꾸지 않는다. 단순히 조회하지 않은 Entity가 원본에서 삭제되었다는 의미가 아니다. 포함된 구조만 기준으로 한 자체 adjacency index는 일관되어야 한다.

```mermaid
flowchart TB
  subgraph A["Closed Graph — valid as AGraph"]
    direction LR
    X(("A")) --> E["e1"] --> Y(("B"))
  end
  subgraph B["Non-closed result — not a valid AGraph"]
    direction LR
    X2(("A")) --> E2["e1"] -.-> Missing["Missing endpoint"]
  end
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b,stroke-dasharray:4 3;
  class E good;
  class Missing bad;
```

*그림 31. Closed Graph에는 모든 포함 Edge의 Source와 Destination이 존재한다. 끝점이 누락된 결과는 정규 AGraph가 아니라 명시적 Partial View 또는 오류로 처리한다.*

<a id="sec-6-3-2"></a>
#### 6.3.2. Recursive closure and minimum fixed point

초기 선택 $S\subseteq X$에 필요한 구조적 끝점을 재귀적으로 추가한다.

$$
C_0=S,\qquad
C_{i+1}=C_i\cup s(E\cap C_i)\cup t(E\cap C_i).
$$

$C_i\subseteq C_{i+1}\subseteq X$이고 $X$가 유한하므로 이 증가 수열은 유한 번 만에 안정화된다.

$$
C^*(S)=C_k,\qquad C_k=C_{k+1}.
$$

**Proposition 1 (Minimum endpoint closure).** $S$를 포함하는 임의의 endpoint-closed 집합 $Y$에 대하여 $C^*(S)\subseteq Y$이다.

**Proof.** $C_0=S\subseteq Y$이다. $C_i\subseteq Y$이면 $Y$가 닫혀 있으므로 $C_i$에 속하는 모든 Edge의 두 끝점도 $Y$에 속한다. 따라서 $C_{i+1}\subseteq Y$이다. 귀납법과 유한 고정점 성질에 의해 $C^*(S)$는 가장 작은 endpoint-closed superset이다.

```mermaid
flowchart TB
  C(("C")) --> E2["e2: selected"] --> E1["e1: required"]
  A(("A")) --> E1 --> B(("B"))
  subgraph Steps["Closure calculation"]
    direction LR
    S0["{e2}"] --> S1["{e2, C, e1}"] --> S2["{e2, C, e1, A, B}"]
  end
  classDef sel fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef required fill:#dcfce7,stroke:#15803d,color:#14532d;
  class E2,S0 sel;
  class E1,S2 required;
```

*그림 32. Edge e2의 두 끝점은 Vertex C와 Edge e1이다. e2를 선택하면 e1과 C가 필요하며 다시 e1의 끝점 A, B가 필요하다. 재귀적 Closure 계산이 고정점에서 종료한다.*

구현은 방문한 Entity ID를 기록하여 같은 ID를 반복 추가하지 않는다. Self-loop나 Edge 순환 참조에서도 수학적 Closure는 종료한다. 다만 DP-17의 순환 참조 지원 구현 보류 원칙은 그대로 유지한다.

<a id="sec-6-3-3"></a>
#### 6.3.3. Closure operator properties

최소 endpoint-closed superset의 정의로부터 다음 세 성질이 성립한다.

| Property | Formal statement |
|---|---|
| Extensivity (확장성) | $S\subseteq C^*(S)$ |
| Monotonicity (단조성) | $S_1\subseteq S_2\Rightarrow C^*(S_1)\subseteq C^*(S_2)$ |
| Idempotence (멱등성) | $C^*(C^*(S))=C^*(S)$ |

확장성은 $C_0=S$에서 시작하여 Entity만 추가하므로 성립한다. 단조성은 $C^*(S_2)$가 $S_1$을 포함하는 닫힌 집합이고 최소성에 의해 성립한다. 멱등성은 이미 닫힌 집합에 Closure를 적용할 때 더 이상 추가할 끝점이 없다는 것으로부터 성립한다.

<a id="sec-6-3-4"></a>
#### 6.3.4. Closure versus traversal

Closure는 선택된 Edge에서 Source와 Destination Entity를 따라가지만, 어떤 Entity를 선택했다는 이유만으로 그 Entity를 끝점으로 갖는 다른 관계들을 추가하지 않는다. 예를 들어 Player A와 Club C의 MemberOf Edge를 선택하면 A와 C를 포함하되, Player A의 이전 모든 경기들을 자동으로 조회하지 않는다.

```mermaid
flowchart TB
  subgraph H["Endpoint-closed result"]
    direction LR
    P["Player A"] --> E["MemberOf"] --> C["Club C"]
  end
  P -. "PlayedIn (not selected)" .-> M1["Match 1"]
  P -. "PlayedIn (not selected)" .-> M2["Match 2"]
  P -. "PlayedIn (not selected)" .-> M3["Match 3"]
  classDef selected fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef omitted fill:#f1f5f9,stroke:#94a3b8,color:#334155,stroke-dasharray:4 3;
  class P,E,C selected;
  class M1,M2,M3 omitted;
```

*그림 33. MemberOf와 두 끝점만 포함해도 Endpoint Closure는 성립한다. Player A에 연결된 다른 Match 및 PlayedIn Edge는 조회 조건에 포함되지 않았다면 자동으로 로드하지 않는다.*

| Operation | Purpose |
|---|---|
| Endpoint Closure | 선택된 Edge의 필수 구조적 끝점 포함 |
| Graph Traversal / query expansion | 조회 조건에 맞는 추가 Entity/Edge 선택 |

따라서 DP-30의 Partial Graph는 두 끝점이 모두 선택되었다고 해서 그 사이의 모든 Edge를 반드시 포함하는 induced subgraph를 뜻하지 않는다. Edge 선택과 탐색 범위는 명시적인 조회 정책이다. 실제 조회는 필요한 선택 집합 $S$를 결정하고 $G|_{C^*(S)}$를 구성할 수 있다.

<a id="sec-6-4"></a>
### 6.4. Partial Graph, Partial View and validation (agreed)

<a id="sec-6-4-1"></a>
#### 6.4.1. Domain constraints and incomplete knowledge

정규 Partial Graph는 구조적으로 유효하지만 원본 Graph의 모든 Domain Schema 제약을 독립적으로 증명할 수 있는 것은 아니다. 같은 원본 및 동일 확정 Revision에서 추출한 부분 Graph $H=G|_Y$에 대하여, 포함 Entity $x\in Y$의 관계 수는 일반적으로 다음 하한 관계를 갖는다.

$$
\deg_H(x)\leq \deg_G(x).
$$

제8.6절의 Type 및 방향 필터를 동일하게 적용한 Edge count와 Distinct Entity count에도 같은 관계가 성립한다. Client에서 아직 확정되지 않은 변경을 적용한 후보 또는 서로 다른 Revision의 데이터를 비교할 때에는 이 부등식을 자동으로 적용하지 않는다.

```mermaid
flowchart TB
  G["Full Graph: Player A — 100 matches"]
  H["Partial Graph: Player A — 10 loaded matches"]
  G -->|Recent 10 matches| H
  H --> Q["Observed count is 10; full degree need not be 10"]
  classDef full fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef part fill:#dcfce7,stroke:#15803d,color:#14532d;
  class G full;
  class H part;
```

*그림 34. 전체 Graph에서 Player A의 실제 경기 수가 100이고 최근 10개만 로드했다면 Partial Graph의 관계 수는 10이다. 이는 나머지 90개가 삭제되었거나 존재하지 않는다는 뜻이 아니다.*

예를 들어 SinglesMatch의 Incoming PlayedIn Distinct Entity Cardinality가 2..2이고 Client는 한 명의 참가자만 가져왔다고 하자. 이 경우 Partial Graph는 Endpoint Closure를 만족할 수 있으나 전체 Graph의 Cardinality 위반을 단정할 수 없다. 따라서 부분 정보에 대한 검증 결과를 세 가지로 구분한다.

| Result | Meaning |
|---|---|
| Valid | 해당 제약의 만족을 보유한 정보와 확정된 완전성 범위로 증명 가능 |
| Invalid | 해당 제약의 위반을 보유한 정보와 확정된 완전성 범위로 증명 가능 |
| Unknown | 정보가 부족하여 만족 또는 위반을 증명할 수 없음 |

이를 구체화하기 위해, 동일 원본 Revision에서 확인한 count를 $n_H$라 하고, 신뢰할 수 있는 조회 범위로부터 도출한 전체 count의 상한을 $b_H$라 하자. 관련 관계가 모두 로드되었다면 $b_H=n_H$이고, 상한 정보가 없으면 $b_H=\infty$이다. 상한과 하한은 단지 조회 증거에서 도출하며 검증할 제약이 이미 성립한다고 가정하지 않는다.

$$
n_H\leq n_G\leq b_H.
$$

Cardinality의 허용 범위가 $[l,u]$일 때 다음은 보수적인 판정의 예이다. 실제 개수 범위와 허용 범위를 비음이 아닌 정수 범위로 해석한다.

$$
\operatorname{Check}_{[l,u]}(H)=
\begin{cases}
\mathrm{Valid}, & [n_H,b_H]\subseteq[l,u],\\
\mathrm{Invalid}, & [n_H,b_H]\cap[l,u]=\varnothing,\\
\mathrm{Unknown}, & \text{otherwise}.
\end{cases}
$$

가령 SinglesMatch가 2..2일 때 한 명만 로드되고 완전성 정보가 없다면 Unknown이다. 두 명이 로드되었더라도 전체 관계를 로드했다는 증거가 없다면 최대 제약의 만족은 확정할 수 없다. 같은 Revision에서 세 명의 서로 다른 참가 관계가 확인된다면 최대 제약을 위반하므로 Invalid이다. 관련 관계의 완전성이 확인되고 정확히 두 명이면 Valid이다. 이 판정은 예시적 구현 규칙이지 모든 가능한 Domain Schema의 검사 알고리즘을 확정한 것이 아니다.

Unknown은 Invalid나 Valid로 간주하지 않는다. 부분 Graph에서 확인할 수 있는 개별 Attribute나 구조적 공리에 대해서는 직접 검증할 수 있다. DP-29에 따라 원본 Graph 변경의 최종 검증과 Commit은 권위 있는 전체 Graph 상태에서 이루어진다. 제약에 대해 부분 검사가 Valid인 경우에도 모든 제약이나 최신 Revision의 Commit 성공을 보장하지 않는다.

<a id="sec-6-4-2"></a>
#### 6.4.2. Distinguish Partial Graph and Partial View

| Property | Full Graph | Partial Graph | Partial View |
|---|---|---|---|
| 원본의 전체 Entity 포함 | Yes | Not required | Not required |
| Endpoint Closure | Required | Required | Not guaranteed |
| 포함 Entity의 전체 Attribute Map | Yes | Yes | Not guaranteed |
| 전체 Domain Schema 검증 | Available in principle | Limited | Limited |
| 정규 AGraph 구조 | Yes | Yes | Separate representation |

Attribute projection이 이름만 반환하는 경우 생략된 Attribute를 원본에 존재하지 않는 key 또는 Null로 해석해서는 안 된다. 누락된 Source/Destination이나 일부 Attribute만 있는 Entity 정보를 정상 AGraph에 가짜 Entity, placeholder 또는 임의의 기본값으로 등록하지 않는다. 이러한 표현은 별도의 Partial View 데이터이며(제15.5.1절의 권한 Context 및 명시적 Mutation 계약 참조), 필요한 정보를 권한에 따라 추가 조회하거나 별개 오류로 처리할 수 있다. 원본의 canonical Entity로 hydrate하려면 전체 값 및 Endpoint Closure가 확보되어야 한다.

부분 조회를 $P_q(G)=\operatorname{project}(G,q)$라 하자. $q$에는 선택 Entity/관계/Attribute 및 조회 범위 등이 포함된다. 이 Projection은 일반적으로 비단사 함수이며,

$$
P_q(G_1)=P_q(G_2)\centernot\implies G_1=G_2.
$$

따라서 partial payload를 전체 Graph의 손실 없는 표현 또는 전체 DB replacement로 취급할 수 없다. Full Graph와 Partial Graph의 구조는 동일하되 원본과의 관계 및 완전성 범위는 명확히 구별한다.

<a id="sec-6-4-3"></a>
#### 6.4.3. Origin identity, revision and scope

Partial Graph에는 원본 Graph의 식별 정보, 조회한 원본의 확정 Revision 및 선택 범위(scope)를 명시한다. 예를 들어 GetRankPoint 논리 Graph의 예시 ID가 G001이고 Revision이 1024인 경우 다음과 같이 표현할 수 있다.

```json
{
  "graphId": "G001",
  "revision": "1024",
  "payloadKind": "partialGraph",
  "endpointClosed": true,
  "scope": {
    "player": "P001",
    "recentMatches": 10
  }
}
```

이 JSON은 DP-33의 예시 Envelope에서 일부 Metadata만 나타내며 필드의 정확한 문법과 Revision 구현은 확정하지 않는다. 필요한 경우 Entity/Edge Type/방향별 조회의 완전성 여부, 활성 Schema Version 등의 정보를 명시한다. 같은 ID가 다른 원본 또는 다른 Revision에서 관찰되었다고 해서 같은 확정 상태로 해석하지 않는다. DP-32에 따라 Graph ID는 불변의 논리 정체성을 나타낸다. 원본 ID 및 Revision과 scope를 함께 확인하며, 구체적 발급/충돌 검증 및 동기화 프로토콜은 후속 설계한다.

Closure 과정에서 반환 권한이 없는 끝점이나 전체 Attribute가 발견되면 권한을 우회하여 정보나 ID를 노출해서는 안 된다. DP-37에 따라 권한 없는 끝점 또는 전체 Attribute가 필요한 Entity와 그 의존 Edge를 제외하여 명시적인 권한 범위의 닫힌 Partial Graph로 제한하거나, 요청 계약에 따라 Reject 또는 제한된 Partial View로 반환한다(제15.5절). 필요한 조회의 일부를 묵시적으로 누락하면서 완전한 결과라고 주장하지 않는다.

<a id="sec-6-4-4"></a>
#### 6.4.4. Relationship to cascade deletion and transactions

Endpoint Closure와 DP-22의 Cascade Deletion은 서로 반대 방향의 incidence 의존성을 탐색한다. Closure는 선택 Edge가 참조하는 끝점 Entity를 추가하는 반면, Cascade Deletion은 삭제되는 Entity를 Source/Destination으로 참조하는 Edge들을 삭제 집합에 재귀적으로 추가한다. 두 연산은 목적과 탐색 방향이 서로 다르며 주변의 다른 Entity 전체를 자동으로 추가하거나 삭제하지 않는다.

```mermaid
flowchart TB
  subgraph F["Endpoint Closure: follow selected edge's endpoints"]
    direction LR
    S(("Source")) <-- E["Edge e"] --> D(("Destination"))
  end
  subgraph R["Cascade Deletion: find dependent edges"]
    direction LR
    E1["e1"] <-- X(("Entity x")) --> E2["e2"]
    X --> E3["e3"]
  end
  classDef include fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef remove fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class E,S,D include;
  class E1,E2,E3,X remove;
```

*그림 35. Endpoint Closure와 Cascade Deletion의 탐색 방향 비교. 녹색은 선택 Edge에서 필수 끝점으로 탐색하고, 빨간색은 삭제 Entity에서 그 Entity를 참조하는 Edge를 찾는다. 그림의 화살표는 탐색 방향이며 실제 데이터 Edge의 방향을 뜻하지 않는다.*

원본과의 부분 표현을 변경할 때에는 다음 원칙을 적용한다.

- Client의 미로드 Entity/Edge가 실제로 삭제된 것으로 해석되어서는 안 된다. 로컬에서 보이는 관계만으로 원본 ID의 미사용 여부나 Cascade 삭제 집합을 확정하지 않는다.
- 명시적인 변경 요청과 원본 Revision을 사용하고 원본 Graph의 권위 있는 처리 주체가 DP-22, DP-25~DP-29의 무결성을 검증하여 Commit한다. 부분 조회의 형식을 전체 교체 연산으로 사용하지 않는다.
- Full Graph와 Partial Graph에 하나의 정규 AGraph Core를 유지하고, 누락 정보가 있는 Partial View의 별도 표시는 응용/변환 계층에서 담당한다. 부분 조회와 동기화 구현은 필요에 따라 확장하며 필요한 기존 SOCS API 변경은 DP-16에 따라 명시적 호출부 수정과 회귀 검증으로 처리한다.


<a id="sec-6-5"></a>
### 6.5. Graph Query and Traversal Semantics (agreed)

**DP-31 / D-17 (including DP-10).** Query는 주어진 AGraph 상태를 변경하지 않는 읽기 전용 연산이다. Vertex와 Edge 모두에 공통 Selection을 적용하며 원본 Source/Destination으로부터 Forward/Backward Adjacency를 유도한다. Edge 집합과 Distinct Entity 집합을 구분하고 다른 Edge를 끝점으로 만날 때 그 Edge 자체의 Source/Destination으로 자동 이동하지 않는다. Traversal의 방향, 관계 및 Entity 필터, 깊이와 반복 방문 정책을 명시할 수 있어야 한다. 동일 Entity ID는 Entity 집합에서 한 번만 등장하되 Walk/Trail/Path는 실제 통과 Edge의 정체성을 보존한다. Query 결과는 저장 표현에 독립적이며 DP-30의 Closure와 범위/완전성 규칙을 준수하고 DP-16의 계산 정확성 회귀 검증을 적용한다. 독자적 Query Language, 세부 API 및 실행 계획의 설계는 필요할 때 수행한다.

<a id="sec-6-5-1"></a>
#### 6.5.1. Read-only query and result types

$\mathcal G$를 원본 Graph 상태 공간, $\mathcal Q$를 명시적인 조회 조건의 집합, $\mathcal R$을 반환 결과 공간으로 두면 Query의 성공한 경우의 논리적 의미는 다음과 같다.

$$
Q:\mathcal G\times\mathcal Q\to\mathcal R.
$$

지원하지 않는 조건, 잘못된 입력 및 실행 실패가 있는 구현은 오류를 반환할 수 있다. 위 함수는 지원하는 성공 가능한 조회의 의미를 나타내며 모든 표현식과 실시간 실행의 성공이나 종료를 보장하는 것은 아니다. Query는 Entity, Attribute, 관계, Schema와 ID 할당 이력을 변경하지 않는다. 인덱스와 cache 같은 파생 물리 정보의 갱신은 원본의 논리 변경과 구별한다. 일관된 원본 Revision을 기준으로 한 결과와 미확정 Transaction 내부의 조회 결과도 DP-29에 따라 구분한다.

| Example query | Result type |
|---|---|
| 특정 ID의 Player 조회 | Entity 또는 없음 (정보 부족과 구별) |
| 모든 Player 조회 | Entity ID 집합 및 해당 Entity |
| 경기 수 조회 | Integer / 집계 값 |
| 경로 탐색 | Walk, Trail, Path 또는 이들의 집합 |
| 특정 시즌의 경기 정보 | Closed Partial Graph |
| 선수 이름과 랭킹 조회 | Partial View 또는 projection 결과 |

$\mathcal R$은 서로 다른 결과 타입을 포함한다. Entity ID 목록이나 scalar 집계, 경로 자체는 정규 AGraph 반환이 아니다. 원본의 표현을 그대로 유지할 필요가 있는 Graph 결과에는 DP-30을 적용한다.

<a id="sec-6-5-2"></a>
#### 6.5.2. Selection and filtering

선택 predicate $p:X\to\{\mathrm{True},\mathrm{False}\}$는 그 원본 상태에서 판단 가능한 조건을 뜻한다. 선택 대상 $Y\subseteq X$에 대해 다음과 같이 집합을 정의한다.

$$
\sigma_p(Y)=\{x\in Y\mid p(x)=\mathrm{True}\}.
$$

Kind, 도메인 Type(DP-25), Attribute 값(DP-23) 등에 대한 predicate를 조합할 수 있다. Type이 선택적 Attribute라는 원칙을 유지한다. 예를 들어 GetRankPoint의 가상 조회에서 rankingPoint가 1500 이상인 Player Vertex를 찾는다면,

$$
\begin{aligned}
S=\{x\in V\mid &\ \operatorname{Type}(x)=\mathrm{Player}\\
 &\land\ a(x)[\mathrm{rankingPoint}]\geq1500\}.
\end{aligned}
$$

위 예에서 비교를 만족하려면 해당 Type 및 비교 가능한 수치 값이 확인되어야 한다. 미존재 Attribute와 Null, 조회 권한 또는 projection으로 인해 보이지 않는 값은 서로 동일하지 않으며, 동등성은 제5절의 값 의미 계약을 따른다. 구체적인 predicate 문법 및 비교 연산의 실패/Unknown 처리 표현은 추후 설계한다. 부분 정보만 가진 조회에서 판단할 수 없는 조건은 거짓이나 참으로 단정하지 않는다(DP-30).

Selection은 Vertex와 Edge에 동일한 Entity 관점으로 적용하며, 집합의 합집합·교집합·차집합과 조건 조합으로 다양한 조회를 나타낼 수 있다. Entity 집합 자체에는 기본적으로 순서가 없으므로 순서에 의존하는 조회 결과가 필요하면 정렬 기준을 명시하는 것을 후속 API 설계에서 고려한다.

<a id="sec-6-5-3"></a>
#### 6.5.3. Adjacency and neighbors

제6.1절의 Forward 및 Backward Edge 집합을 이용하여 상대 Entity를 조회하는 연산을 정의한다.

$$
N_G^+(x)=\{t(e)\mid e\in F_G(x)\},\qquad
N_G^-(x)=\{s(e)\mid e\in B_G(x)\}.
$$

```mermaid
flowchart LR
  A(("A")) -->|e1| X(("X"))
  B(("B")) -->|e2| X
  X -->|e3| C(("C"))
  X -->|e4| D(("D"))
  classDef current fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class X current;
```

*그림 36. Entity X의 Backward Edge 집합은 e1, e2이고 Forward Edge 집합은 e3, e4이다. 해당 상대 Entity 집합은 각각 A, B와 C, D이다.*

Forward/Backward Index는 제6.1절의 $s,t$로부터 유일하게 유도되는 파생 표현이다(DP-10 확정). 구현은 그 인덱스를 저장하거나 질의 시 계산할 수 있으나 원본 구조와 불일치하게 관리해서는 안 된다.

DP-18에 따라 서로 다른 유효한 전체 Attribute를 갖는 Parallel Edge는 각각의 Edge ID를 보존하여 반환한다. Neighbor 집합은 Endpoint Entity ID 기준으로 중복을 제거한다.

```mermaid
flowchart LR
  A["Player A"] -->|e1: MemberOf| C["Club C"]
  A -->|e2: Manages| C
  classDef entity fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class A,C entity;
```

*그림 37. Player A에서 Club C로 향하는 서로 다른 두 관계가 존재한다. Forward Edge count = 2, distinct Forward Neighbor count = 1이다.*

| Query | Example result |
|---|---|
| Forward Edges from A | $\{e_1,e_2\}$ |
| Forward Neighbors of A | $\{C\}$ |
| Edge Count | 2 |
| Distinct Neighbor Count | 1 |

DP-28의 방향별 두 Count Mode와 일치한다. Both 방향에서 Edge 집합은 $F_G(x)\cup B_G(x)$이며 Self-loop를 동일 Edge ID의 집합 원소로 한 번만 포함한다. In-degree와 Out-degree로 분리한 경우에는 제6.1절과 같이 각각 한 번 포함한다. 두 방향을 혼합하여 Walk를 열거할 때는 실제 통과 방향도 명시할 수 있다.

특정 Edge Type $r$에 대한 필터된 adjacency는 제8.6절의 Type별 집합을 따라 $F_G^r(x)$, $B_G^r(x)$로 표현하고 상대 Entity 집합은 각각의 끝점을 추출한다.

<a id="sec-6-5-4"></a>
#### 6.5.4. Directed traversal versus endpoint inspection

Edge가 일반 Entity와 동일한 ID 공간에 속하므로 Traversal의 도달 대상도 Edge가 될 수 있다. 그러나 도달한 Edge Entity가 원본 Graph에서 자신이 연결하는 끝점과 연결 관계는 서로 다른 개념이다.

```mermaid
flowchart TB
  C(("C")) --> E2["e2"] --> E1["e1"]
  A(("A")) --> E1 --> B(("B"))
  classDef current fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef selected fill:#fef3c7,stroke:#b45309,color:#78350f;
  class E1 current;
  class E2 selected;
```

*그림 38. C에서 Edge e2를 통하여 Edge Entity e1에 도달한다. e1의 Source는 A이고 Destination은 B이다. e1 자체의 끝점에 접근하는 것은 별도로 요청하는 Endpoint Inspection이다.*

그림의 Edge들 이외에 다른 관계가 없다고 가정하면,

$$
N_G^+(C)=\{e_1\},\quad s(e_1)=A,\quad
t(e_1)=B,\quad N_G^+(e_1)=\varnothing.
$$

| Operation | Example result |
|---|---|
| ForwardNeighbors(C) | $\{e_1\}$ |
| Source(e1) | A |
| Destination(e1) | B |
| ForwardNeighbors(e1) | Empty set |

즉, C에서 e1에 도달했다고 자동으로 B에 도달하는 것은 아니다. Edge 자체의 구조적 참조를 따라가는 Endpoint Inspection 또는 incidence 탐색과 Directed Traversal을 명시적으로 구분한다. DP-30의 Endpoint Closure는 선택된 Edge가 유효한 구조를 이루도록 끝점을 포함하는 연산이며, 이를 실제 Directed Traversal 결과에 무조건 추가하여 Reachability를 변경하지 않는다. Vertex-only 경로 탐색의 도메인 의미와 계산 정확성은 유지하되 API는 변경할 수 있다(DP-16).

<a id="sec-6-5-5"></a>
#### 6.5.5. Multi-hop reachability and traversal conditions

한 Entity $x$에서 정확히 $k$번의 Forward Edge를 거쳐 도달할 수 있는 Entity 집합을 다음과 같이 정의한다.

$$
R_0(x)=\{x\},\qquad
R_{k+1}(x)=\bigcup_{y\in R_k(x)}N_G^+(y).
$$

최대 $k$ hop 안에 도달할 수 있는 집합은

$$
R_{\leq k}(x)=\bigcup_{i=0}^k R_i(x).
$$

```mermaid
flowchart LR
  A(("A")) --> B(("B")) --> D(("D")) --> F(("F"))
  A --> C(("C")) --> E(("E")) --> F
  classDef depth0 fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef depth1 fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef depth2 fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef depth3 fill:#ede9fe,stroke:#7c3aed,color:#5b21b6;
  class A depth0;
  class B,C depth1;
  class D,E depth2;
  class F depth3;
```

*그림 39. A를 시작점으로 길이 0, 1, 2, 3의 Forward Reachability를 계산하면 각각 A, B와 C, D와 E, F에 도달한다. 서로 다른 경로로 F에 도달해도 Entity 집합에는 F를 한 번 포함한다.*

위 점화식은 반복 방문을 허용하는 Walk에 기반한 길이별 도달성의 한 예이다. 일반 Query에는 Forward, Backward, Both 방향 선택, Edge Type, Entity/Edge Attribute 조건, 최대 깊이와 종료 및 반복 방문 정책을 명시할 수 있도록 한다. 방향과 필터는 hop마다 달라질 수 있다. 단순 도달성에서 방문 ID를 기록하면 유한 Graph의 탐색을 종료할 수 있지만, 정확한 hop 수·경로 조건·비용 등 상태에 의존하는 조회에서는 Entity ID만으로 탐색 상태를 합치면 결과가 달라질 수 있다. 이 경우 필요한 탐색 상태 및 종료 조건을 함께 추적한다.

<a id="sec-6-5-6"></a>
#### 6.5.6. Composite query example: GetRankPoint opponents

가상의 GetRankPoint 단식 경기 모델에서 Player A와 Player B가 두 번, A와 C가 한 번 경기를 했다고 하자. 모든 PlayedIn Edge는 Player를 Source, Match를 Destination으로 한다.

```mermaid
flowchart LR
  A["Player A"] -->|PlayedIn| M1["Match 1"]
  A -->|PlayedIn| M2["Match 2"]
  A -->|PlayedIn| M3["Match 3"]
  B["Player B"] -->|PlayedIn| M1
  B -->|PlayedIn| M2
  C["Player C"] -->|PlayedIn| M3
  classDef match fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef player fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class M1,M2,M3 match;
  class A,B,C player;
```

*그림 40. Player A가 Match 1, 2, 3에 참가했다. Match 1과 2에는 B가, Match 3에는 C가 참가했다. 각 화살표는 독립된 PlayedIn Edge이다.*

먼저 A의 Forward PlayedIn Neighbor를 구해서 경기 집합을 얻는다. 다음으로 각 Match의 Backward PlayedIn Neighbor를 합치고 A 자기 자신을 제외한다.

$$
M(A)=N_{G,\mathrm{PlayedIn}}^+(A),
$$

$$
\operatorname{Opponents}(A)=
\left(\bigcup_{m\in M(A)}
 N_{G,\mathrm{PlayedIn}}^-(m)\right)\setminus\{A\}.
$$

필요하다면 두 선수의 공통 Match ID를 집합 교집합으로 구하여 경기 횟수를 집계한다.

$$
\operatorname{MatchCount}(A,B)=|M(A)\cap M(B)|.
$$

| Query | Example result |
|---|---|
| Matches of A | Match 1, 2, 3 |
| Distinct opponents of A | B, C |
| Match count against B | 2 |
| Match count against C | 1 |

위 예는 완전한 단식 참가 관계를 전제로 하며, 실제 GetRankPoint DB Schema 확정안이 아니다. 실제 복식 또는 Team 참가 모델에 대해서는 다른 선수와 상대 팀의 의미를 명시적인 Type 및 Query 조건으로 정의한다. 관계형 DB의 Join과 유사한 목적을 여기서는 Selection, Adjacency, 방향의 전환, 집합 조합 및 Aggregation으로 표현하였다.

<a id="sec-6-5-7"></a>
#### 6.5.7. Walk, Trail and Path

제6.2절의 Directed Walk $W=(x_0,e_1,x_1,\ldots,e_m,x_m)$에서 각 $x_i$는 Entity이고 $e_j$는 실제 통과한 Edge이다. 반복 방문 제약을 명시하여 세 가지 의미를 구별한다.

| Traversal result | Repeated entity positions | Repeated traversed edges |
|---|---|---|
| Walk | Allowed | Allowed |
| Trail | Allowed | Forbidden |
| Simple Path | Forbidden | Forbidden |

여기서 Entity 반복은 Walk에서 위치를 나타내는 $x_i$의 ID 반복을 뜻한다. Edge Entity도 $x_i$가 될 수 있다. Trail은 통과 Edge 목록 $e_j$에서 동일 ID를 반복하지 않으며 Simple Path는 위치 Entity ID의 반복을 금지한다. 일반 경로의 조회에서는 Edge ID(필요한 경우 방향)까지 보존한다.

예컨대 동일 A, B 사이의 서로 다른 유효한 Parallel Edge $e_1,e_2$에 대해

$$
W_1=(A,e_1,B),\quad W_2=(A,e_2,B),
\qquad e_1\ne e_2\Rightarrow W_1\ne W_2.
$$

도달 Entity 집합은 둘 다 $\{B\}$로 동일하지만 Walk 또는 Path는 서로 다르다. Cycle과 Self-loop가 있는 유한 Graph에서도 무제한 Walk 열거 결과는 무한할 수 있다. 유한 결과를 반환하는 경우 최대 깊이, 반복 방문 제한 또는 명시적인 유한 종료 조건 등으로 범위를 정한다. 유한 Edge 집합을 갖는 Trail의 길이는 $|E|$ 이하이고, 서로 다른 위치 Entity ID를 갖는 Simple Path 길이는 $|X|-1$ 이하이다($X\ne\varnothing$인 시작 Graph). 도달성 계산과 모든 Walk 열거는 다른 Query이다.

BFS, DFS, A*, Dijkstra 및 도메인별 최적화는 정의된 Query 의미를 실현하는 알고리즘이며 Query 자체의 공리가 아니다. 비용 또는 heuristic, 최단 경로 선택 및 동률 처리에 필요한 조건은 도메인 및 지원 알고리즘에 맞게 별도 정의한다. 기존 SOCS의 경로 계획 API는 변경 가능하며 계산 정확성 및 경로 유효성을 회귀 검증한다.

<a id="sec-6-5-8"></a>
#### 6.5.8. Partial queries, completeness and representation independence

DP-30에 따라 동일 Revision의 원본 Graph $G$에서 추출한 부분 Graph $H$라도 같은 조회의 결과는 일반적으로 일치하지 않는다.

$$
Q(H,q)\ne Q(G,q)\quad\text{in general}.
$$

동일 원본 및 Revision에서 조회 범위가 한정된 단순 양의 Selection 또는 Traversal에 대해서는 관찰 결과가 원본 결과의 부분집합일 수 있지만, 임의의 집계, 부정 조건, 정렬, 최적화 등에 동일한 성질을 무조건 주장하지 않는다.

| Query | Limit of partial information |
|---|---|
| 경기 수 | 관찰 수는 실제보다 적을 수 있음 |
| 관계가 없는 선수 | 아직 로드되지 않은 관계가 있을 수 있음 |
| 최고 랭킹 선수 | 미로드 선수 중 더 높은 랭킹이 있을 수 있음 |
| 최단 경로 | 미로드 Edge를 이용한 더 짧은 경로가 있을 수 있음 |

따라서 결과에 필요한 원본 Graph의 정체성, Revision, 조회 scope 및 해당 조회와 관련된 완전성 정보를 명시한다. 부분 결과가 전체에 대해 완전한지는 조회의 의미와 확인된 범위에 의존한다. 정보 부족을 실제 빈 결과 또는 존재하지 않는 관계라고 단정하지 않는다. Entity 목록이나 Path 결과를 Partial Graph로 반환할 때에는 선택된 Entity와 Edge ID를 토대로 최소 Endpoint Closure를 적용하고 전체 Attribute를 보존한다. 추가 허용 범위 및 권한에 관한 DP-30의 규칙도 그대로 적용한다.

논리적인 Query의 의미는 Python, JavaScript, MongoDB 또는 기타 저장·메모리 표현에 독립적이어야 한다. 대응하는 완전한 표현이 같은 논리 Graph와 Revision을 나타내고 동일한 Query 계약을 지원한다면 동일한 논리적 결과를 제공해야 한다. 물리적 Index, 실행 순서 또는 DB-specific Query 최적화는 이 계약을 위반하지 않는 범위에서 자유롭다. 부분 표현을 이용한 Query는 완전한 원본 Query와 구분하며 범위와 완전성을 보존한다. 제10절의 변환 의미를 Query 결과에도 적용한다.

초기 구현은 수학적 의미를 가진 Selection, Adjacency, Traversal, Filtering, Projection 및 집계 연산을 조합할 수 있게 하는 것이 목표이다. 새로운 전용 Query Language의 문법, 연산 이름, 실행 계획, 정렬·페이지 처리 및 기존 API와의 adapter는 실제 사용 사례에 따라 후속 설계한다.


<a id="sec-7"></a>
## 7. Integrity invariants

정규 AGraph의 기본 무결성 조건은 다음과 같다. Full Graph와 구조적으로 유효한 Partial Graph는 Core 공리를 공유한다. 원본 Graph의 도메인 제약 및 시간적 조건은 필요한 전체 상태를 기준으로 검증하며, 정보 부족 상태의 부분 검사를 전체 검증과 구별한다. I-07~I-10은 DP-18, DP-11, DP-20, DP-24에서 합의한 공리이고 I-11은 DP-25의 선택적 Schema 계약에 대한 조건이며 I-12는 DP-26의 Type 변경 상태 전이 조건이고 I-13은 DP-27의 Schema 활성화 상태 전이 조건이고 I-14는 DP-28의 선언된 Cardinality 검증 조건이고 I-15는 DP-13/29의 Invariant 보존 경계 및 원자적 Transaction 조건이고 I-16은 DP-30의 부분 Graph와 조회 범위 조건이고 I-17은 DP-31의 읽기 전용 조회 및 탐색 의미 조건이며, 그 밖의 세부 구현 정책은 Decision register의 상태를 따른다.

| ID | Invariant | 의미 |
|---|---|---|
| I-01 | $V\cap E=\varnothing$ and $X=V\cup E$ | 모든 Entity는 정확히 하나의 구조적 역할을 갖는다. |
| I-02 | $\iota$ is injective within $G$ | Vertex와 Edge 사이를 포함하여 ID가 중복되지 않는다. |
| I-03 | $\forall e\in E:s(e),t(e)\in X$ | 정규 Full/Partial Graph의 모든 Edge 끝점은 그 Edge와 같은 논리 Graph에 존재한다(DP-09/32/35). |
| I-04 | $\forall x\in X:a(x)\in\mathcal M(K,D)$ | 속성이 정의한 값 영역과 형식을 따른다. |
| I-05 | $F,B$ agree with $s,t$ | 파생 adjacency index가 실제 연결 관계와 일치한다. |
| I-06 | A declared domain predicate $\Phi(G)$ holds | 도메인 규칙이 정의되었다면 이를 만족한다. |
| I-07 | $\sigma$ is injective on $E$ | 동일 끝점 및 동등한 전체 Attribute의 Edge 중복 금지 (DP-18). |
| I-08 | Identity and structural kind immutability | 동일 논리 Graph의 Entity ID 및 Kind는 생애주기 동안 불변; 상태 전이, Migration 및 동일 Entity 복원에 적용 (DP-11). |
| I-09 | $X_n\subseteq A_n$; $N_n\cap A_n=\varnothing$ | 활성 ID는 할당된 ID이며, 새 Entity의 과거 ID 재사용 금지 (DP-20). |
| I-10 | Explicit relationships (DP-24) | Attribute 및 중첩 값에 논리적 Entity 참조 없음; 모든 관계는 Edge로 표현. |
| I-11 | Declared schema conformance (DP-25) | Typed profile의 Type은 Attribute로 표현하고, Schema가 선언되면 해당 Attribute 및 끝점 제약을 준수한다. |
| I-12 | Controlled type mutation (DP-26) | Type 변경 시 ID, Kind와 구조 보존; 선언된 제약 만족; 원자 commit 또는 기존 상태 유지. |
| I-13 | Versioned schema evolution (DP-27) | 발행된 Schema Version 불변; 새 계약의 전체 무결성 검증 후 원자적 활성화; 실패 시 이전 Schema/Graph 상태 보존. |
| I-14 | Schema-defined cardinality (DP-28) | 선언한 방향별 Edge 또는 Distinct Entity count 범위를 최종 Graph에서 모두 만족; 위반 시 전체 변경 Reject. |
| I-15 | Invariant preservation and atomic transaction (DP-13/29) | 성공한 개별 논리 연산(Atomic Batch는 하나의 연산)에서 Core 공리 유지, 선언 Domain Schema 최종 검증; 후보 비공개, 전체 확정 또는 해당 변경 미확정. |
| I-16 | Endpoint-closed partial graph (DP-30) | 원본 ID/Kind/관계/전체 Attribute 및 Closure 보존; 원본·Revision·scope 명시; 불완전 View 구분, Unknown을 전체 승인으로 간주 금지. |
| I-17 | Query semantic preservation (DP-31) | 원본 논리 상태 변경 금지; Edge/Neighbor와 실제 통과 Edge를 구분, 명시적 Traversal 조건, 조회 범위·완전성과 표현 간 의미 보존. |
| I-18 | Graph identity and explicit merge (DP-32) | Graph ID 불변 및 같은 논리 표현에서 보존; 독립 ID 공간 Mapping, 미해결 충돌 Reject, 원본 보존, 대상 Graph 원자 commit. |
| I-19 | Canonical interchange preservation (DP-33) | 공통 Entity Record와 지원 Codec, 원본 ID/Revision·Schema·값 의미·scope 보존; payload 종류 구분, 무효 표현 Reject 및 부분 검증의 Unknown 구분. |
| I-20 | Operational conformance (DP-34) | 선언한 지원 범위의 연산 전제조건/결과/실패 의미, 검증을 우회하지 않는 Mutation 및 공통 Test 계약. 단일 Graph 상태만이 아닌 실행 및 구현의 관찰 가능한 성질. |
| I-21 | Persistence round-trip and commit (DP-35) | 지원되는 영속 상태의 저장/복원, 공통 ID/Schema/Revision/할당 이력 보존; 원자적 확정, Checkpoint/Delta/Partial 구별; 저장 B/C 물리 분리 여부와 무관한 모델 공리. |
| I-22 | Synchronization and distributed consistency (DP-36) | 권위 있는 확정 이력의 무결성, Graph/Revision/scope 명시, 충돌 Reject 및 원자적 Delta 적용, scope 이탈과 삭제 구분, 동일 요청 중복 확정 금지 및 미확정 후보 분리. |
| I-23 | Authorization (DP-37; optional capability) | 활성화 시 권위 환경에서 명시적 권한과 기본 Deny를 적용하고 조회 범위/Closure 및 실제 변경 효과를 검증한다. 권한 부족 시 원자 Reject, 권한과 Core 무결성 구분 및 SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). |
| I-24 | History, audit and recovery (DP-38; optional capability) | 보존 범위 내 확정 이력 보호; 복원 및 보정은 새 Revision, 동일 원래 Entity의 조건부 복원과 신규 ID 할당 구분, 실제 확정 상태 재구성 및 외부 효과 중복 방지; 기존 SOCS 가상 분기 보호. |

**DP-13 (agreed).** Graph 자체의 구조·값 조건과 특정 응용의 도메인 조건을 구분한다. 개별 논리 연산에서 적용되는 Core 조건과 ID 생애주기 등의 전이 조건을 보존하고, 선언 Domain Schema는 최종 Commit에서 만족해야 한다. 중간 후보는 확정 Graph로 공개하지 않는다(제8.7.3절). 이 표에는 단일 상태의 공리, 생애주기·연산 전이 계약, 표현·선택 Capability 계약도 함께 포함하며 모두를 단일 상태의 predicate로 취급하지 않는다. I-11은 Schema가 선언된 경우에만 적용되며 Schema를 필수 Core 요소로 만들지 않는다. I-06, I-09, I-11~I-15의 전체 원본 및 시간적 무결성 검증은 정보가 부족한 부분 Graph만으로 확정할 수 없다. 제6.4절의 부분 검증 규칙을 적용한다. I-23 및 I-24는 선택적 Authorization 및 History/Audit/Recovery의 실행 계약이며 Graph의 구조 자체를 바꾸는 공리가 아니다. I-10은 DP-24에 따른 정규 AGraph의 공리이며, Legacy 표현의 검증 및 전환 방법은 별도 호환 정책에 따른다.

예를 들어 랭킹 계산에서 Match의 참가 팀이 존재하고 승리 팀이 참가 팀 중 하나여야 한다는 조건은 GetRankPoint의 $\Phi_{GRP}(G)$이다. AGraph Core가 테니스 규칙을 내장할 필요는 없다.

<a id="sec-8"></a>
## 8. Mutation semantics

<a id="sec-8-1"></a>
### 8.1. Graph changes as state transitions

AGraph에 대한 변경 연산을 다음의 부분함수로 볼 수 있다.

$$
\delta:\mathcal G\times O\rightharpoonup\mathcal G
$$

여기서 $\mathcal G$는 유효한 논리적 Graph 상태의 집합이고 $O$는 변경 명령의 집합이다. 명령의 전제조건을 만족하면 새 논리적 Graph를 반환하고, 위반하면 실패한다. 물리적 구현은 mutable object를 사용할 수 있지만 외부 의미는 이 상태 전이로 정의할 수 있다.

여기서 $\delta$는 외부에 확정된 상태 사이의 연산이다. 단독 변경 연산은 그 자체가 Commit 단위이며 무결성을 유지해야 한다.

$$
\operatorname{Valid}(G)\land\delta(G,o)\downarrow
\implies\operatorname{Valid}(\delta(G,o)).
$$

여기서 $\downarrow$는 해당 연산이 정의되어 성공한다는 의미다. Schema 계약이 적용되는 확정 생성 또는 수정은 $\operatorname{Valid}_\Sigma$도 만족해야 하며 위반 시 Reject한다(DP-25). 명시적 Transaction의 내부 후보 전이 $\tau$는 제8.7절에 정의하며, 기본 Core 무결성과 개별 연산의 공리를 유지하면서 도메인 Schema의 최종 검증을 허용한다(DP-29). Type 변경 및 연관 Edge Schema의 검증은 DP-26 및 제8.2.2절을 따르고 Schema 자체의 Version 변경과 활성화는 DP-27 및 제8.5절을 따른다.

ID 불변성과 재사용 금지는 단일 Snapshot만으로 검증할 수 없는 시간적 조건이다. 제4.1.2절의 할당 이력을 사용하는 경우, 상태 전이의 정의역을 $(G_n,A_n)$으로 확장한 형태로 생각할 수 있다. 이때 새 상태는 $(G_{n+1},A_{n+1})$이며, DP-11 및 DP-20의 조건을 모두 만족해야 한다. 이 확장은 Snapshot으로서의 AGraph 기본 Tuple 정의를 대체하지 않는다.

<a id="sec-8-2"></a>
### 8.2. Elementary operations (candidate)

| Operation | Preconditions | Abstract effect |
|---|---|---|
| AddVertex(id, attrs) | $id\notin A_n$ | 새 ID를 부여하고 $V$에 Entity를 추가한다. |
| AddEdge(id, src, dst, attrs) | $id\notin A_n$; $src,dst\in X$; 내용 중복 없음 | 새 ID를 부여하고 $E$를 갱신한다. |
| SetAttribute(id, key, value) | $id\in X$; 값이 유효함 | $a(id)$의 해당 key를 갱신한다. Typed profile의 Type 변경은 ChangeType으로 처리한다. |
| RemoveAttribute(id, key) | $id\in X$ | 속성의 해당 key를 제거한다. Typed profile의 Type key는 선언된 정책을 따른다. |
| ChangeType(id, type, patch) | $id\in X$; 응용 정책 및 최종 무결성 만족 | 명시적으로 Type과 요청된 Attribute를 원자적으로 변경한다. ID, Kind, 관계 및 다른 Entity는 보존한다. |
| ReconnectEdge(id, src, dst) | $id\in E$; 끝점 존재 | ID를 유지한 채 $s,t$를 갱신한다. |
| RemoveEntity(id, policy) | $id\in X$; 삭제 정책 충족 | 기본 Cascade로 최소 구조적 삭제 집합을 원자적으로 제거하며 ID 이력은 유지한다. |
| MergeEdge (explicit) | 명시적 병합 요청; 무결성 만족 | 존속 ID 유지; 제거된 ID는 재사용하지 않는다. |
| ActivateSchema(version, migration) | 발행된 Schema; 전체 후보 Graph 유효 | 검증 또는 명시적 Migration 후 새 Schema와 Graph 상태를 원자적으로 활성화한다. |

위 이름들은 API 설계 후보이다. JavaScript의 camelCase와 Python의 snake_case처럼 구현 언어별 이름을 달리해도 추상 연산의 의미는 같을 수 있다.

일반 AddEdge의 precondition은 이미 존재하는 Entity만 끝점으로 연결한다. 자신을 끝점으로 갖는 새 Edge 또는 서로 순환 참조하는 새 Edge들을 생성할 수 있도록 하려면 ID를 먼저 예약하거나 여러 Entity를 하나의 batch로 등록하고 commit 시 최종 Graph의 무결성을 검사하는 연산이 필요하다. DP-17에 따라 이러한 생성 연산의 순환 참조 지원은 구체적 사용 사례가 생길 때까지 보류한다. 향후 지원 시 ID 선예약 또는 원자적 batch 처리 방식과 변환의 참조 보존을 함께 검증한다. 초기 지원 범위에서는 일반 AddEdge뿐 아니라 ReconnectEdge나 import 후에도 Edge 의존 Graph가 DAG여야 한다.

<a id="sec-8-2-1"></a>
### 8.2.1. Edge content collisions and explicit merge

**Agreed (DP-19).** 모든 정상 변경은 Edge 내용 유일성(I-07)을 유지한다. 현재 유효한 Graph의 Edge $e$에서 변경 후의 끝점과 Attribute를 $s',t',a'$라 하면, 다른 Edge와 충돌하는 조건은 다음과 같다.

$$
\exists f\in E\setminus\{e\}:
s'=s(f)\land t'=t(f)
\land a'\equiv_{\mathcal M}a(f).
$$

이 조건이 참이면 기본 정책은 Reject이며, 실패한 변경으로 기존 Graph 상태 또는 ID 및 참조를 변경해서는 안 된다. AddEdge, SetAttribute, RemoveAttribute, ChangeType, ReconnectEdge 및 여러 변경의 최종 commit에도 동일한 유일성 검사가 필요하다.

예를 들어 같은 끝점을 갖는 두 Edge의 cost가 각각 10과 20이면 서로 다른 Parallel Edge일 수 있다. 나머지 Attribute가 모두 동일할 때 두 번째 cost를 10으로 바꾸는 일반 갱신은 거부한다.

**Explicit merge.** 두 Edge의 통합은 일반 수정이나 등록의 부수효과가 아니며, 별도의 명시적 연산으로 요청한다. 존속 Entity ID, 병합 후 Attribute, 기존 Edge를 참조하는 관계의 처리, 병합으로 인해 발생할 수 있는 추가 내용 충돌을 정의하고 최종 Graph의 무결성을 검사해야 한다. 원치 않는 참조 변경 및 추가 자동 병합은 허용하지 않는다. 존속하는 Entity의 ID는 그대로 유지하며 제거된 Entity의 ID는 새로운 Entity에 재사용하지 않는다. 정확한 API, 충돌 해결 방법 및 transaction 절차는 추후 설계한다. ID-preserving transformation 자체는 Merge가 아니다.

<a id="sec-8-2-1-1"></a>
#### 8.2.1.1. Edge uniqueness and Atomic Batch Operations (agreed DP-19/29)

**Consistency Review Issue 5 (agreed).** Multiple entity modifications may be defined as a single atomic logical operation. All applicable core invariants shall hold at the completion of that operation. Invalid intermediate physical states shall not be exposed as valid graph states. Edge content uniqueness remains a Core Invariant. Default rejection and explicit Merge remain unchanged. General implementation of an Atomic Batch Operation is deferred until a concrete use case requires it.

동일 Source와 Destination을 갖는 두 Parallel Edge E1, E2의 전체 Attribute 중 cost만 다르다고 가정한다. 두 Edge의 cost가 각각 10, 20이면 서로 다른 Signature를 가지므로 유효하다.

```mermaid
flowchart LR
  A((A)) -->|E1: cost 10| B((B))
  A -->|E2: cost 20| B
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#172554;
  class A,B vertex;
```

*그림 41. 동일 끝점을 갖되 cost가 10 및 20인 두 유효한 Parallel Edge. 나머지 Attribute는 모두 동등하다고 가정한다.*

두 cost를 20 및 10으로 교환하고자 할 때 시작 및 최종 Graph는 Core Invariant를 만족하지만, 일반적인 두 개의 SetAttribute를 순차 실행하면 첫 번째 연산 완료 시 중복이 발생한다. 두 순서 모두 같은 문제를 갖는다.

```python
# Illustrative API, not an implemented interface.
with graph.transaction():
    graph.set_attribute("E1", "cost", 20)  # Rejected.
    graph.set_attribute("E2", "cost", 10)
```

```mermaid
flowchart TD
  G["Initial: E1=10, E2=20; valid"] --> C["Step 1 candidate: E1=20, E2=20; duplicate"]
  C --> R["Reject; initial state preserved"]
  C -. unreachable in sequential execution .-> T["Intended final: E1=20, E2=10; valid"]
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class G,T good;
  class C,R bad;
```

*그림 42. 순차 갱신의 충돌. 첫 번째 독립 SetAttribute가 Reject되므로 의도한 최종 상태에는 도달하지 못한다. 역순도 동일하며 Transaction 내부에서도 Core 공리를 완화하지 않는다.*

**Atomic Batch Operation.** 여러 관련 Entity의 변경을 미리 명시한 하나의 논리적 Mutation으로 정의하면 문제가 해결된다. 다음 이름과 인수 구조는 설명용 후보이며 실제 API Binding은 결정하지 않았다.

```python
graph.update_entities_atomically({
    "E1": {"cost": 20},
    "E2": {"cost": 10}
})
```

```mermaid
flowchart TD
  G["Initial G: E1=10, E2=20; valid"]
  B["One atomic logical operation: E1.cost=20 and E2.cost=10"]
  X["Validate complete candidate G'"]
  R["G': E1=20, E2=10; valid"]
  F["Reject; preserve G"]
  G --> B --> X
  X -->|Core-valid| R
  X -->|violation| F
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef batch fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class G,R good;
  class B,X batch;
  class F bad;
```

*그림 43. Atomic Batch Operation은 두 변경을 하나의 논리적 전이로 처리한다. 전체 후보의 Core Invariant를 검증하고 위반이면 모든 변경을 Reject한다. 단독 성공 시 Domain Schema와 확정 절차도 만족해야 한다.*

제3.4절의 Edge Signature를 Graph별로 표기하면 $\sigma_G(e)=(s(e),t(e),[a(e)])$이며 Attribute 동등류는 DP-23의 의미를 사용한다. Core-valid 입력 $G$와 명시적인 Batch $B$에 대해 후보를 $G'=B(G)$로 표시한다. Edge 내용 유일성은 다음과 같다.

$$
\forall e,f\in E':\quad
e\ne f\implies \sigma_{G'}(e)\ne\sigma_{G'}(f).
$$

이는 변경 대상끼리만 비교하는 규칙이 아니다. 변경하지 않은 Edge를 포함한 전체 후보 $G'$에 적용한다. 성공한 하나의 논리 연산의 필요조건은

$$
\boxed{\operatorname{CoreValid}(G')=\mathrm{True}.}
$$

이며, DP-11/20의 ID와 Kind 생애주기 및 적용 가능한 Profile, 권한과 동시성 전제도 만족한다. Attribute 교환은 기존 Entity ID, Kind, 끝점 및 기타 Attribute를 보존한다. 일반화된 Batch라도 개별 연산의 의미적 전제, 명시적 Merge/Type 변경/Cascade와 같은 기존 규칙을 우회하지 않는다. 지원하지 않는 Batch를 정상 연산이라 주장하지 않는다.

물리적 실행 중 여러 Record와 Index를 수정할 수 있으나 중간 물리 상태를 정규 AGraph 상태로 관찰 가능하게 하지 않는다. Batch의 성공/실패는 하나의 논리적 결과이며, 실패 시 부분 효과는 남기지 않는다. 단독 Batch는 하나의 Commit 단위로 Core 및 Domain Schema 모두 만족해야 한다. 더 큰 명시적 Transaction에 포함된 Batch는 성공 완료 시 Core를 만족하고 전체 Transaction은 최종 Commit 시 선언된 Domain Schema를 검증한다(DP-13/29).

| Property | Transaction | Atomic Batch Operation |
|---|---|---|
| Logical unit | 복수 논리 연산 | 하나의 복합 논리 연산 |
| Core validation | 각 논리 연산 완료 시 | Batch 완료 시 |
| Domain Schema | 최종 Commit | 단독 실행 시 Commit; Transaction 내 최종 Commit |
| Intermediate physical state | 정규/확정 상태로 공개 금지 | 정규/확정 상태로 공개 금지 |
| Failure | 해당 Transaction 미확정 | Batch 효과 전체 미적용; 외부 Transaction은 DP-29 적용 |

```mermaid
flowchart TD
  subgraph T["Explicit Transaction"]
    O1["Operation 1: AddVertex; Core valid"]
    subgraph B["Operation 2: one atomic batch"]
      E1["E1.cost = 20"]
      E2["E2.cost = 10"]
      E1 --> V["One Core validation boundary"]
      E2 --> V
    end
    O3["Operation 3: ReconnectEdge; Core valid"]
    O1 --> B
    B --> O3
    O3 --> C["Final Schema validation and Commit"]
  end
  classDef batch fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  class E1,E2,V batch;
  class C good;
```

*그림 44. Transaction 안에 Atomic Batch Operation을 포함하는 구조. 내부 편집 둘은 독립적인 정규 논리 연산이 아니며 Batch 전체에 하나의 Core 검증 경계를 적용한다. 최종 Schema 검증 및 Commit은 전체 Transaction의 경계이다.*

Batch는 Core Invariant를 일시적으로 완화하는 Transaction 옵션이 아니다. 일반 SetAttribute 두 개를 자동으로 합치거나 임의의 충돌을 임시 Attribute, 삭제/재생성 또는 자동 Merge로 회피하지 않는다. 초기 구현에 범용 Batch Engine을 강제하지 않고 구체적인 응용 사례가 필요할 때 Capability, API, 공통 Conformance Test, Python/JavaScript 및 Storage Adapter의 원자적 물리 실행을 설계한다. 특히 MongoDB Unique Index 등의 중간 물리 갱신 제약은 별도 구현 설계 대상이며 해당 저장 기술이 필요한 원자성을 자동으로 보장한다고 가정하지 않는다.

<a id="sec-8-2-2"></a>
### 8.2.2. Controlled Entity Type mutation (agreed)

**DP-26 / D-14.** Entity Type은 원칙적으로 변경할 수 있다. 단, typed profile에서는 일반 Attribute 변경이 아니라 명시적인 Type 변경 연산을 사용하고, Entity의 ID와 구조적 Kind를 보존하며, 기존 Graph 공리와 선언된 Schema를 만족해야 한다. 변경은 원자적이며 제약 위반 시 Reject한다. 응용 Schema는 Type 변경을 추가로 제한하거나 금지할 수 있다. Type 변경의 부수효과로 관련 Edge를 자동으로 삭제, 병합 또는 변경하지 않는다.

<a id="sec-8-2-2-1"></a>
#### 8.2.2.1. Identity and classification

| Entity 요소 | 의미 | 변경 정책 |
|---|---|---|
| Entity ID | 존재의 정체성 | 동일 Graph 내 불변 (DP-11) |
| Entity Kind | Vertex / Edge의 구조적 역할 | 생애주기 불변 (DP-11); Type 변경 및 기타 정상 Mutation으로 변경 불가 |
| Entity Type | 도메인 분류 | 명시적이며 조건부로 변경 가능 |
| Other Attributes | 존재의 속성 | 합의된 값 의미 및 제약조건에 따라 변경 |

Type이 바뀌어도 동일한 실세계 대상이나 사건을 나타낼 경우 그 Entity의 정체성은 그대로 유지된다. 다른 실세계 대상을 기존 ID로 대체하는 것은 정당한 Type 변경이 아니다. 새로운 Entity는 새로운 ID를 할당받아야 한다(DP-11, DP-20). 또한 Pending, Completed 등 동일 대상의 진행 상태는 특별한 이유가 없다면 Type보다 일반 status Attribute로 표현하는 것을 권장한다.

예를 들어 GetRankPoint에서 이미 열린 경기가 PracticeMatch로 잘못 등록되었고 실제로는 RankedMatch였다고 하자. 동일한 경기를 정정하는 것이므로 Entity ID와 연결 관계를 유지하면서 Type을 변경할 수 있다. 두 Type 이름은 가상의 도메인 분류이며 실제 GetRankPoint Schema를 확정한 것이 아니다. 새로운 Type에 맞는 Schema 및 순위 계산에 관한 응용 규칙은 별도로 만족해야 한다.

```mermaid
flowchart LR
  B["Before<br/>ID: M001<br/>Type: PracticeMatch<br/>Score: 6-4"]
  A["After<br/>ID: M001<br/>Type: RankedMatch<br/>Score: 6-4"]
  B -->|Explicit ChangeType| A
  classDef old fill:#f1f5f9,stroke:#64748b,color:#334155;
  classDef updated fill:#dcfce7,stroke:#15803d,color:#14532d;
  class B old;
  class A updated;
```

*그림 45. 동일 경기의 Type 정정. PracticeMatch에서 RankedMatch로 바꾸더라도 Entity ID M001, 점수 및 기존 Edge는 보존된다. 변경 후 모든 Schema 조건이 만족된다고 가정한 예이다.*

<a id="sec-8-2-2-2"></a>
#### 8.2.2.2. Formal semantics

$\tau(x)=u$인 Entity $x\in X$의 Type을 $v\in T$로 변경하는 연산을 부분함수로 표현하자. $P$는 필요한 경우 명시적으로 요청한 일반 Attribute 변경 집합이다. $P=\varnothing$이면 Type만 변경한다.

$$
G'=\operatorname{ChangeType}(G,x,v,P).
$$

변경 후보 $G'=(X',V',E',s',t',a')$는 구조적으로 기존 Graph와 동일하다.

$$
\begin{aligned}
X'&=X,\quad V'=V,\quad E'=E,\\
s'&=s,\quad t'=t,\quad A_{n+1}=A_n,\\
a'(y)&=a(y)\qquad (y\in X,\ y\ne x),\\
a'(x)(k_\tau)&=v.
\end{aligned}
$$

여기서 $A_n$은 제4.1.2절의 ID 할당 이력이다. $a'(x)$는 기존 Attribute에 명시적으로 요청한 변경 $P$와 새 Type을 적용한 최종 map이다. Type 외에 요청하지 않은 Attribute는 유지한다. 기존 Entity를 삭제 후 재생성하는 연산이 아니며, ID를 새로 할당하지 않는다. Type 변경을 통해 Vertex를 Edge로 또는 Edge를 Vertex로 전환할 수 없다.

응용 정책이 이 변경을 허용하고 $G'$가 아래의 조건을 만족하는 경우에만 commit한다.

$$
\boxed{\operatorname{Valid}_{\Sigma}(G')=\mathrm{True}}
$$

여기서 $\Sigma$는 선언된 Schema 계약이고 Schema가 없으면 Core 공리 및 적용 중인 typed profile 조건을 검증한다. DP-25에 의한 선택적 Type의 최초 부여 및 제거의 세부 허용 정책은 별도로 명시하여야 하며, 이 절은 기존 Type에서 다른 Type으로의 재분류를 확정한다.

<a id="sec-8-2-2-3"></a>
#### 8.2.2.3. Related Edge validation

Entity $x$를 Source 또는 Destination으로 참조하는 Edge의 집합을 다음과 같이 정의한다. 제3.2절의 incidence 관계 $I_G$와 혼동하지 않도록 여기서는 $\operatorname{Inc}_G(x)$로 표기한다.

$$
\operatorname{Inc}_G(x)=
\{e\in E\mid s(e)=x\lor t(e)=x\}.
$$

$x$가 Vertex인 경우뿐 아니라 Edge인 경우에도 적용한다. 구조적 관계는 변경하지 않으므로 후보 Graph에서도 이 집합은 동일하다. Type 변경은 해당 Entity의 새 Attribute/Kind Schema와 모든 관련 Edge의 Source/Destination Schema를 검증해야 한다. $x\in E$라면 변경되는 Edge 자체의 끝점 Schema도 확인한다. 단, 이 집합에 대한 국소 검증만으로 전체 도메인의 전역 제약을 만족한다고 단정하지 않으며 최종 Graph의 validity를 보장한다.

```mermaid
flowchart TB
  subgraph BEFORE["VALID: before ChangeType"]
    direction LR
    P["Player"] --> E["MemberOf"] --> C["Club"]
  end
  subgraph AFTER["INVALID: candidate after ChangeType"]
    direction LR
    Q["Club (same entity ID)"] --> F["MemberOf (unchanged)"] --> D["Club"]
  end
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class P,E,C good;
  class Q,F,D bad;
```

*그림 46. Type 변경에 따른 기존 Edge Schema 위반. Player를 Club으로 바꾸면 MemberOf의 Source Type 제약에 어긋나는 후보 상태가 된다. 이 변경은 Reject하고 변경 전 상태를 유지한다. Edge를 자동 삭제하거나 수정하여 제약을 회피하지 않는다.*

변경의 예로 같은 Source와 Destination 사이에 E001(MemberOf)와 E002(Manages)가 존재하며 나머지 Attribute가 동등하다고 하자. E002의 Type을 MemberOf로 바꾸면 내용 중복이 된다. 이 경우 제8.2.1절과 DP-18/DP-19에 따라 아래 조건을 검사하고, 충돌이 발생하면 Reject한다.

$$
\exists f\in E\setminus\{x\}:
s(f)=s(x)\land t(f)=t(x)
\land a(f)\equiv_{\mathcal M}a'(x)
\qquad(x\in E).
$$

자동 Merge는 허용하지 않는다. 명시적 Merge는 별도 연산이며, Type 변경 자체는 DP-22의 Cascade Deletion을 시작하지 않는다.

<a id="sec-8-2-2-4"></a>
#### 8.2.2.4. Explicit operation and atomicity

Typed profile에서 Type은 Attribute로 표현하지만, 표준 Type key에 대한 단순 갱신으로 위 검사와 응용 정책을 우회할 수 없어야 한다. 다음의 API 이름은 구현 예시이다.

```python
graph.set_attribute(entity_id, "name", "Moon")
graph.change_type(entity_id, "RankedMatch")
```

새 Type에서 필수로 요구되는 Attribute가 있거나 기존 Attribute 제약이 달라지는 경우 필요한 추가 수정은 명시적으로 요청하여 Type 변경과 하나의 원자적 연산으로 검증할 수 있다. 제약 위반, 관련 Edge 검증 실패, DP-18 중복, 응용 정책상 금지 또는 commit 실패 시 기존 Type, 모든 Attribute, ID, 관계 및 논리적 상태가 보존되어야 한다. 성공 시에도 요청하지 않은 다른 Entity 및 Edge는 변경하지 않는다.

부분 Client Graph만 가지고 관련 Edge 전체를 확인할 수는 없으므로 최종적인 판단은 권위 있는 Server 및 저장 계층의 Graph에 근거해야 한다. 검증과 commit 사이 동시 변경은 최신 일관된 상태에서 재검증하거나 충돌로 실패시킨다. DP-29의 명시적 복합 Transaction에서 관련 Domain Schema는 최종 확정 후보에 대해 검증한다. 단독 Type 변경은 그 자체가 Commit 단위이다. 물리적 transaction, revision 및 API의 상세 설계는 후속 검토 대상이지만 Type 변경의 원자적 외부 의미는 합의 사항이다.

새 typed profile을 선택하지 않으면 일반 type Attribute의 논리 의미를 암묵적으로 변경하지 않는다. DP-16에 따라 API와 호출부를 재설계할 수 있으며 필요한 명시적 Migration 및 회귀 검증을 시행한다.


<a id="sec-8-3"></a>
### 8.3. Entity deletion: cascade (agreed)

**DP-22 / D-05.** Cascade Deletion을 AGraph의 기본 Entity 삭제 정책으로 한다. Vertex 또는 Edge를 삭제하면 그것을 Source나 Destination으로 참조하는 모든 Edge도 함께 삭제한다. 참조하는 Edge도 Entity이므로 이 규칙을 새로운 삭제 대상마다 재귀적으로 적용한다.

중요한 것은 삭제가 **참조하는 Edge 방향으로만 전파**된다는 점이다. 삭제되는 Edge의 Source나 Destination Entity는 해당 Edge의 삭제만을 이유로 삭제하지 않는다. 일반적 Graph의 연결된 모든 정점을 제거하는 연산과는 다르다.

<a id="sec-8-3-1"></a>
### 8.3.1. Minimum cascade closure

제6.1절의 Forward/Backward adjacency를 이용하면 Entity $x$를 직접 참조하는 구조적 Edge 집합은

$$
I_G(x)=F_G(x)\cup B_G(x)
=\{e\in E\mid s(e)=x\lor t(e)=x\}.
$$

초기 삭제 대상 집합을 $S\subseteq X$라 하자. $R_0=S$에서 출발하여 다음과 같이 삭제 집합을 확장한다.

$$
\boxed{R_{i+1}=R_i\cup\bigcup_{x\in R_i} I_G(x).}
$$

동일한 규칙을 끝점 함수로 표현하면

$$
R_{i+1}=R_i\cup
\{e\in E\mid s(e)\in R_i\lor t(e)\in R_i\}.
$$

$X$는 유한하므로 증가 수열 $R_i$에는 고정점 $R^*(S)$가 존재하며, $R_{i+1}=R_i$일 때 반복을 종료한다. 이때 새 Entity 집합과 Graph는

$$
X'=X\setminus R^*(S),\qquad
G'=G|_{X'}.
$$

남아 있는 모든 Edge는 그 Source와 Destination도 남아 있으므로 $G'$는 endpoint-closed이다. 삭제로 새 ID를 할당하지 않으므로 생애주기 할당 이력은 $A_{n+1}=A_n$이다. 삭제된 ID는 현재 활성 집합 $X'$에서는 제거되지만 과거 할당 이력에서는 제거되지 않는다.

**Proposition 2 (Minimum cascade).** $S$를 포함하는 삭제 집합 $R\subseteq X$에 대해 남은 Graph가 endpoint-closed라면 $R^*(S)\subseteq R$이다.

**Proof.** $R_0=S\subseteq R$이다. $R_i\subseteq R$이면 $R_i$의 Entity를 끝점으로 갖는 Edge는 제거 대상에 포함되어야 남은 Graph가 닫혀 있다. 따라서 $R_{i+1}\subseteq R$이다. 귀납법 및 고정점의 존재에 의해 결론이 성립한다. 반대로 고정점에는 삭제 대상 Entity를 참조하는 모든 Edge가 포함되어 있으므로 그 여집합은 endpoint-closed이다. 따라서 $R^*(S)$는 구조적 참조 무결성을 보존하는 유일한 최소 삭제 집합이다.

예를 들어 $s(e_1)=A$, $t(e_1)=B$, $s(e_2)=C$, $t(e_2)=e_1$, $s(e_3)=D$, $t(e_3)=e_2$라 하자. $A$를 삭제하면 순서대로 $e_1,e_2,e_3$가 삭제 집합에 포함되지만 Vertex $B,C,D$는 남는다.

```mermaid
flowchart LR
    A((A)) -->|source| E1[e1] -->|destination| B((B))
    C((C)) -->|source| E2[e2] -->|destination| E1
    D((D)) -->|source| E3[e3] -->|destination| E2
    classDef removed fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d;
    classDef retained fill:#dcfce7,stroke:#15803d,color:#14532d;
    class A,E1,E2,E3 removed;
    class B,C,D retained;
```

*그림 47. Cascade Deletion. A를 삭제하면 빨간색 A, e1, e2, e3이 삭제된다. 초록색 B, C, D는 보존된다. 각 Edge의 두 구조적 끝점을 incidence 화살표로 표시했다.*

<a id="sec-8-3-2"></a>
### 8.3.2. Reference traversal algorithm (implementation candidate)

Forward/Backward index가 있다면 전체 Graph를 반복해서 스캔하지 않고 삭제 대상 Entity를 시작점으로 참조하는 Edge를 탐색할 수 있다. 다음 Python 형식의 pseudocode는 실제 API의 확정이 아니라 동일한 추상 결과를 계산하는 알고리즘 예시이다.

```python
def collect_cascade(graph, initial_ids):
    removal = set(initial_ids)
    pending = list(removal)
    while pending:
        x = pending.pop()
        incident = graph.forward_edges(x) | graph.backward_edges(x)
        for edge_id in incident:
            if edge_id not in removal:
                removal.add(edge_id)
                pending.append(edge_id)
    return removal
```

각 조회는 Source 또는 Destination이 $x$인 Edge ID의 집합을 반환한다. 각 ID는 최대 한 번 탐색하므로 Self-loop 및 순환 참조에 대해서도 반복은 종료한다. 인덱스를 이용할 경우 탐색 시간은 방문한 Entity 수와 인접 참조 조회 결과 수에 비례한다. 여기에는 영속 저장소에서의 실제 삭제 비용은 포함하지 않는다. DP-17에 따라 Edge 간 순환 참조 자체의 구현은 여전히 실제 사용 사례가 생길 때까지 보류한다.

<a id="sec-8-3-3"></a>
### 8.3.3. Atomicity, scope and compatibility

- 삭제 대상 집합을 변경 전에 완전히 계산하고, 삭제 대상 전체와 관계 인덱스의 변경을 하나의 논리적 commit으로 처리한다. 중간 실패 시 삭제 전 상태가 유지되어야 한다.
- DP-37의 Authorization을 활성화한 경우 초기 정책은 권위 있는 전체 Cascade 삭제 집합에 대한 권한을 검증하고 위반 시 전체 Transaction을 Reject한다(제15.6절). 부분 Client Graph에서만 조회한 참조는 누락된 Edge가 없음을 보장하지 못한다. 영속 Graph의 권한 있는 처리 주체가 전체 구조적 의존 관계를 검증해야 하며, 동시 변경에 의해 삭제 집합이 달라지는 경우 최신 상태에서 재검증하거나 충돌로 실패해야 한다.
- Cascade의 범위는 Source/Destination이라는 구조적 참조이다. DP-24에 의해 Attribute 내부의 논리적 Entity 참조는 금지되므로 Attribute를 검색하여 삭제 의존성을 추출하지 않는다. DP-28의 Cardinality 제약 위반 시 삭제 후보 전체를 Reject하고 구조적 Cascade 집합을 자동으로 확대하지 않는다(제8.6.6절). 명시적 복합 Transaction의 후보 상태 및 최종 검증 규칙은 DP-29(제8.7절)를 따르며, 구체적 DB Transaction 방식은 별도 결정 대상으로 남긴다.
- Restrict는 의존 Edge가 존재할 때 삭제를 거부하는 대안이며, 선택적 지원 여부 및 API는 확정하지 않았다. 기본 삭제 동작은 Cascade이다.
- 기존 SOCS의 삭제 전파 범위와 예외 동작은 회귀 테스트로 확인한다. 삭제 API의 변경은 허용하며 신규 Cascade 계약에 맞춰 호출부를 수정하고 도메인 계산 결과를 검증한다.

<a id="sec-8-4"></a>
### 8.4. Atomic batch and revision

여러 변경을 하나의 논리적 batch로 묶을 수 있다. DP-29에 따라 Transaction의 정식 후보 전이, Atomicity, 검증 시점 및 동시성 제어 방향은 제8.7절에서 정의한다.

DP-22의 Cascade 삭제, DP-26의 Type 변경, DP-27의 Schema 활성화/Migration 및 DP-28의 Cardinality를 공통 Transaction 계약에 연결한다. 초기 계약의 범위는 하나의 논리 Graph이며, 분산된 여러 DB의 물리적 원자성은 별도의 보장 프로토콜 없이는 자동으로 성립하지 않는다.

Client 변경 요청에는 출발한 Graph Revision을 첨부하는 방법을 고려한다. ID 할당 이력의 영속성, 임시 ID 예약 및 동시성 제어의 구체적 방식은 여전히 후속 설계 대상이다 (제4.1.2절, 제8.7.5절).

<a id="sec-8-5"></a>
### 8.5. Versioned Schema evolution and migration (agreed)

**DP-27 / D-15.** 발행된 Domain Schema Version은 불변이며 변경이 필요할 때 새로운 Version을 정의한다. 새로운 Schema를 정의하는 것과 실제 Graph에 활성화하는 것은 별개의 연산이다. 새로운 계약은 현재 Graph가 모든 제약을 직접 만족하거나 명시적인 Migration 결과로 만족하는 경우에만 활성화할 수 있다. Migration과 Schema 활성화는 하나의 논리적 원자 변경으로 commit하며 검증 또는 commit에 실패하면 기존 Schema와 Graph 상태가 유지된다. Schema 변경을 이유로 Entity 또는 Edge를 자동 삭제하거나 Attribute를 암묵적으로 변경하지 않는다.

<a id="sec-8-5-1"></a>
#### 8.5.1. Schema version and activation

응용 프로그램의 Schema는 Entity Type, Attribute 및 Edge 끝점과 관련된 제약의 논리적 계약이다(DP-25). version identifier $v$로 식별하는 발행된 계약을 $\Sigma_v$라 하자. Schema의 정의는 해당 Version에서 고정되며, 제약 추가, 제거 또는 변경은 별도의 Version $w$를 정의하여 표현한다. 기존 Version은 변경 이력, Migration 및 과거 표현의 해석을 위해 보존한다. Domain Schema Version은 Canonical interchange format version, Graph revision, Entity ID와 구별한다.

초기 Typed AGraph에서는 하나의 논리 Graph에 하나의 활성 Domain Schema 계약 Version을 적용한다. 이 계약은 여러 Entity Type 및 Edge Type의 정의를 함께 포함할 수 있다. Entity마다 서로 다른 Version을 활성 상태로 병존시키는 모델은 초기 범위에 포함하지 않는다. Schema가 없는 Core Graph도 기존 DP-25에 따라 허용되며 변경된 Schema를 암묵적으로 강제하지 않는다. 따라서 기본 Graph 정의 $G=(X,V,E,s,t,a)$는 그대로 유지한다. Schema를 사용하는 응용 상태를 $(G,\Sigma_v,A_n)$으로 나타낼 수 있으며 $A_n$은 ID 할당 이력을 나타낸다.

예를 들어 가상의 GetRankPoint에서 Player에 birthDate를 필수 Attribute로 추가하는 경우 다음과 같이 새 Schema Version을 정의할 수 있다.

```mermaid
flowchart LR
  A["Player Schema v1<br/>name: String (required)<br/>rating: Number (required)"]
  B["Player Schema v2<br/>name: String (required)<br/>rating: Number (required)<br/>birthDate: DateTime (required)"]
  A -->|Define new version| B
  classDef previous fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef candidate fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A previous;
  class B candidate;
```

*그림 48. Player Schema의 새 Version 정의. v1에는 없는 필수 birthDate가 v2에 추가된다. 기존에 생년 정보가 없는 Player는 v2의 검증을 통과하지 못하지만 활성화 전까지 v1의 제약을 만족하는 Entity로 유지된다. 이 그림은 가상의 도메인 예이며 실제 GetRankPoint 요구사항을 확정하는 것은 아니다.*

<a id="sec-8-5-2"></a>
#### 8.5.2. Compatibility of Schema Versions

| Schema 변경 | 기존 Entity / Edge에 미치는 영향 |
|---|---|
| 선택적 Attribute 추가 | 일반적으로 기존 값이 없으면 유효성 유지; 동일 key의 기존 값도 새 제약을 만족해야 함 |
| 필수 Attribute 추가 | 해당 값이 없거나 유효하지 않으면 위반 |
| 필수 Attribute를 선택적으로 변경 | 나머지 제약이 같다면 기존 유효성 유지 |
| 허용 값 범위 확대 | 나머지 제약이 같다면 기존 유효성 유지 |
| 허용 값 범위 축소 | 일부 기존 값이 위반할 수 있음 |
| Value Type 변경 | 기존 값 변환이 필요할 수 있음 |
| Edge 끝점 Type 제약 변경 | 기존 Edge가 위반할 수 있음 |
| 기존 Attribute 사용 금지 | 해당 Attribute를 갖는 Entity가 위반 |

동일한 Core 공리 및 구현 Profile 아래에서 Schema $\Sigma$를 만족하는 모든 Graph의 집합을 다음과 같이 정의한다.

$$
\mathcal G_{\Sigma}
=
\{G\mid\operatorname{Valid}_{\Sigma}(G)=\mathrm{True}\}.
$$

새 계약 $\Sigma_w$가 이전 계약 $\Sigma_v$를 만족하는 모든 Graph에 대해 유효성을 보존한다면 검증 관점에서 호환되는 변경이다.

$$
\boxed{\mathcal G_{\Sigma_v}\subseteq
\mathcal G_{\Sigma_w}}
$$

```mermaid
flowchart TD
  subgraph NEW["Valid graphs: Schema v2"]
    subgraph OLD["Valid graphs: Schema v1"]
      A["All existing valid states"]
    end
    B["Additional permitted states"]
  end
  classDef old fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef new fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class A old;
  class B new;
```

*그림 49. Compatible Change: 이전 Schema의 유효 Graph 집합이 새로운 Schema의 유효 Graph 집합에 포함된다. 이는 검증 의미의 호환성을 나타내며 API 또는 업무 규칙의 전체 하위 호환성을 자동으로 보장한다는 뜻은 아니다.*

반면, 새로운 계약에서 유효하지 않은 기존 유효 Graph가 하나라도 존재하면 검증 관점에서 Breaking Change이다.

$$
\mathcal G_{\Sigma_v}\setminus\mathcal G_{\Sigma_w}
\ne\varnothing.
$$

```mermaid
flowchart LR
  A["v1 only<br/>Invalid under v2"]
  B["v1 and v2<br/>Valid under both"]
  C["v2 only<br/>Not valid under v1"]
  A --- B --- C
  classDef rejected fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  classDef common fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef new fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class A rejected;
  class B common;
  class C new;
```

*그림 50. Breaking Change의 한 예: 두 Schema 유효 Graph 집합이 일부 겹친다. 겹치는 영역은 양쪽에서 유효하고 이전 Schema에만 속하는 영역은 v2에서 유효하지 않다. Breaking Change에 항상 겹침이나 v2에만 속하는 영역이 필요한 것은 아니다.*

이론적 포함 관계와 실제 저장된 Graph의 적합성은 서로 다른 질문이다. 전역적으로 Breaking Change라도 현재 Graph $G$가 교집합에 속한다면,

$$
G\in \mathcal G_{\Sigma_v}\cap\mathcal G_{\Sigma_w},
$$

데이터 변경 없이 새 Schema를 활성화할 수 있다. 그러므로 모든 Schema 변경이 Migration을 필요로 하는 것은 아니다. 유효 Graph 집합의 포함 여부를 일반적인 Schema 언어에서 판정하는 알고리즘은 후속 설계 문제이며 전체 현재 Graph에 대한 검증이 활성화 판단의 기준이다.

<a id="sec-8-5-3"></a>
#### 8.5.3. Reject by default and explicit migration

새 Schema를 정의하더라도 활성화 전에는 기존 계약으로 Graph를 검증한다. 후보 Schema가 위반하는 Entity와 Edge를 식별할 수 있도록 검증 결과를 제공하고, 기본 정책은 새 Schema 활성화의 Reject이다. 기존 Entity/Edge의 자동 삭제, Attribute의 암묵적 삭제·변환, 임의 기본값 삽입, 관계 자동 변경 및 ID 변경을 허용하지 않는다. 새로운 필수 Attribute의 값이 실제로 알려져 있지 않다면 임의 값을 만들어 검증을 통과시켜서는 안 된다.

데이터 변경이 필요하면 이전 Version에서 새 Version으로의 명시적인 Migration을 부분함수로 정의할 수 있다.

$$
M_{v\rightarrow w}:\mathcal G_{\Sigma_v}
\rightharpoonup\mathcal G_{\Sigma_w}.
$$

Migration이 적용되는 Graph $G_1$의 후보 결과를 다음과 같이 표현하자.

$$
G_2=M_{v\rightarrow w}(G_1).
$$

이 연산은 정의된 경우 목표 Schema 및 공통 Core의 무결성을 만족하는 결과를 생성하여야 한다.

$$
\boxed{\operatorname{Valid}_{\Sigma_w}(G_2)=\mathrm{True}}
$$

예를 들어 실제로 확인된 생년 정보를 명시적으로 제공하여 Player Attribute를 보완할 수 있다. 명시적인 규칙과 요청에 기반한 값 변환 또는 Attribute 변경은 허용되지만 기존 Entity의 정체성과 ID, ID 재사용 금지 이력은 존중해야 한다. Type 변경이 필요한 경우 DP-26의 명시적 연산 및 관련 Schema/Edge 검증을 따르며, Edge 내용 충돌은 DP-18/DP-19에 따라 Reject 또는 별도의 명시적 Merge로 처리한다. 관계의 삭제·생성 등 변경이 필요한 경우에도 해당 연산의 기존 규칙과 명시적 사용자 의도를 따른다. Schema 위반을 해결하기 위해 임의로 삭제, 병합 또는 Cascade를 시작하는 것은 허용하지 않는다.

<a id="sec-8-5-4"></a>
#### 8.5.4. Atomic Schema activation and validation scope

기존 계약이 유효한 상태 $(G_1,\Sigma_v,A_n)$에서 새 계약을 적용할 때 최종 후보는 $(G_2,\Sigma_w,A_{n+1})$이다. 데이터가 이미 호환되면 $G_2=G_1$이며 ID 할당 이력도 유지된다. 명시적인 Migration이 필요한 경우 해당 연산의 후보 상태는 외부에 노출하지 않고 목표 계약과 기존 Core 공리를 함께 검증한다.

$$
(G_1,\Sigma_v,A_n)
\xrightarrow{\operatorname{ActivateSchema}(w,M)}
(G_2,\Sigma_w,A_{n+1}).
$$

여기서 $M$은 필요할 때 지정하는 Migration이며 직접 활성화하는 경우에는 Graph에 대한 항등 변환이다. 이 상태 전이는 다음 조건을 만족할 때만 commit할 수 있다.

- 목표 Version이 발행되어 있고 그 정의가 불변일 것.
- $G_2$에 속하는 Entity, Edge와 선언한 전역 제약이 목표 Schema를 만족할 것.
- Migration이 ID 불변성 및 ID 할당 이력, Edge 중복 금지, 명시적 관계와 기타 합의된 무결성을 유지할 것.
- 검증 대상 상태와 실제 commit 대상 상태가 일치하도록 일관된 Graph 및 Schema revision을 확인할 것.

검증 또는 활성화/Migration commit 실패 시 기존 계약 및 기존 논리 Graph 상태와 ID 이력이 그대로 유지된다. 이전 Version으로 되돌아가는 작업도 성공한 commit 이후에는 독립적인 새 활성화 검증을 거쳐야 하며, 무조건 과거 Schema만 다시 적용하여 데이터를 유효하지 않게 만들어서는 안 된다.

```mermaid
flowchart TD
  A["Define Schema v2"] --> B["Validate current graph against v2"]
  B --> D{"Candidate graph valid?"}
  D -->|Yes| C["Atomic commit: activate v2"]
  D -->|No| R["Reject activation: keep v1 and graph"]
  R --> M["Explicit migration or revised candidate Schema"]
  M --> V["Validate isolated candidate against target version"]
  V --> D
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class C valid;
  class R reject;
```

*그림 51. Schema 활성화 절차. 기존 Graph가 후보 계약을 만족하면 새 Version을 원자적으로 활성화한다. 위반이 발견되면 활성화는 Reject되고 기존 Schema와 Graph는 보존된다. 명시적 Migration 또는 다른 후보 Schema를 정의한 뒤 재검증한다.*

초기 Schema 활성화 정책은 하나의 논리 Graph 전체를 기준으로 한다. 부분 Client Graph에서 보이는 Entity만 검증해서 활성화를 확정할 수 없다. Client, Server, 저장 계층은 동일한 활성 Schema 계약을 공유하며 이전 Version을 전제로 한 동시 변경은 최신 상태에서 재검증하거나 명시적으로 실패시켜야 한다. 큰 Graph의 Migration을 수행할 때 모든 데이터를 한 시점에 메모리에 올려야 한다는 의미는 아니다. 물리적인 분할 처리, staging, transaction, revision 및 동시성 제어, Schema 언어/Registry 형식과 구체적 호환성 검증 방법은 별도 설계 대상으로 남긴다. 외부 관찰 관점에서 성공한 활성화는 하나의 일관된 논리 상태 전이여야 한다.

DP-16에 따라 Schema를 사용하지 않는 기존 SOCS에 새로운 Schema Version을 강제하지 않는다. typed profile 도입과 기존 자료의 Schema 적용은 명시적 호환성 확인 및 Migration을 통해 수행한다.


<a id="sec-8-6"></a>
### 8.6. Schema-defined Cardinality constraints (agreed)

**DP-28 / D-16.** Cardinality는 AGraph Core의 필수 구조적 제약이 아니라 선택적 응용 Schema 제약이다. Schema는 특정 Entity Type과 관계 Edge Type에 대해 Incoming 및 Outgoing 관계의 최소·최대 개수를 독립적으로 정의할 수 있다. 기본 계산 대상은 Edge의 수이며, 서로 다른 상대 Entity의 수를 계산하도록 명시적으로 선언할 수도 있다. Vertex와 Edge가 모두 Entity이므로 양쪽에 동일한 규칙을 적용한다. 제약은 최종 commit되는 전체 Graph에서 만족되어야 하고 위반 시 변경 전체를 Reject한다. Cardinality가 선언되지 않은 경우 기본값은 $0..*$이다.

<a id="sec-8-6-1"></a>
#### 8.6.1. Cardinality bounds and direction

Cardinality 구간을 $l..u$로 표기한다. 여기서 $l\in\mathbb N_0$, $u\in\mathbb N_0\cup\{\infty\}$이고 $l\le u$이다. $*$는 상한이 없음을 의미한다.

| Cardinality | 의미 |
|---|---|
| 0..1 | 없거나 하나 |
| 1..1 | 정확히 하나 |
| 0..* | 제한 없음 |
| 1..* | 하나 이상 |
| 2..2 | 정확히 둘 |
| m..n | 최소 m개, 최대 n개 |

방향성 있는 Edge는 Source 측 Outgoing 제약과 Destination 측 Incoming 제약을 서로 독립적으로 선언할 수 있다. 예를 들어 한 Player의 Club 소속을 최대 하나로 제한하고 Club의 Player 수를 제한하지 않는 가상의 도메인 정책을 생각하자.

```mermaid
flowchart LR
  P1["Player 1"] -->|MemberOf| C["Club"]
  P2["Player 2"] -->|MemberOf| C
  P3["Player 3"] -->|MemberOf| C
  O["Player outgoing: 0..1"] -.-> P1
  I["Club incoming: 0..*"] -.-> C
  classDef ent fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef rule fill:#dcfce7,stroke:#15803d,color:#14532d;
  class P1,P2,P3,C ent;
  class O,I rule;
```

*그림 52. MemberOf 관계의 방향별 Cardinality. 각 Player에서 Outgoing MemberOf는 최대 하나, Club에 들어오는 Incoming MemberOf는 제한 없음으로 선언한다. 실제 GetRankPoint의 Club 소속 정책을 확정하는 예는 아니다.*

<a id="sec-8-6-2"></a>
#### 8.6.2. Typed Edge cardinality

제6.1절에서 정의한 Forward/Backward Edge 집합 $F_G(x)$ 및 $B_G(x)$를 사용한다. Edge Type $r\in T$에 대해 다음과 같이 필터링한다. Type이 없는 Edge는 해당 Type 조건에 포함되지 않는다.

$$
\begin{aligned}
F_G^r(x)&=\{e\in F_G(x)\mid \tau(e)=r\},\\
B_G^r(x)&=\{e\in B_G(x)\mid \tau(e)=r\}.
\end{aligned}
$$

Entity Type $a$에 속하는 각각의 Entity $x$에 대해 Outgoing 및 Incoming Edge 개수를 다음의 독립적인 범위로 제한할 수 있다.

$$
\begin{aligned}
l_{\mathrm{out}}&\le |F_G^r(x)|\le u_{\mathrm{out}},\\
l_{\mathrm{in}}&\le |B_G^r(x)|\le u_{\mathrm{in}}.
\end{aligned}
$$

각 방향의 제약은 필요한 경우에만 선언한다. 적용 대상은 Schema에서 Entity Type과 필요한 Kind 조건으로 선택하며, 제약이 선언되지 않은 방향은 $0..*$이다. Edge Type은 DP-25에 따른 Attribute 기반의 논리 Type이다. 즉, Cardinality는 Entity Type이나 Edge 자체의 정의를 바꾸거나 Core에 새로운 구조를 추가하는 것이 아니라 선언된 관계 집합을 검증한다.

Self-loop는 제6.1절과 일관되게 Outgoing과 Incoming 양쪽에서 각각 한 번 계산한다. 유효한 Parallel Edge는 서로 다른 ID를 가지므로 Edge Cardinality에서는 각각 하나로 계산한다. Edge 전부가 동일 속성인 중복 Edge에 대한 DP-18/DP-19의 규칙은 그대로 적용한다.

<a id="sec-8-6-3"></a>
#### 8.6.3. Edge count versus distinct Entity count

하나의 Source와 Destination 사이에 서로 다른 Attribute를 가진 여러 Parallel Edge가 있을 수 있으므로 Edge의 수와 연결된 서로 다른 Entity의 수는 구분해야 한다. 동일 Type의 Edge로 연결된 서로 다른 상대 Entity의 집합을 다음과 같이 정의한다.

$$
\begin{aligned}
N_G^{+,r}(x)&=\{t(e)\mid e\in F_G^r(x)\},\\
N_G^{-,r}(x)&=\{s(e)\mid e\in B_G^r(x)\}.
\end{aligned}
$$

Distinct Entity Cardinality는 각각 $|N_G^{+,r}(x)|$ 및 $|N_G^{-,r}(x)|$에 대한 범위 제약이다. 상대 Entity는 Scoped Entity ID의 집합으로 계산하므로 여러 Edge가 같은 상대 Entity를 가리켜도 한 번만 센다. Self-loop의 상대 Entity는 자기 자신이고 해당 방향의 집합에서 한 번만 계산된다.

```mermaid
flowchart LR
  P["Player A"] --> E1["PlayedIn: E001"] --> M["Match M"]
  P --> E2["PlayedIn: E002"] --> M
  classDef ent fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef rel fill:#dcfce7,stroke:#15803d,color:#14532d;
  class P,M ent;
  class E1,E2 rel;
```

*그림 53. Parallel Edge가 두 개 있지만 Player A와 Match M은 각 방향에 대해 서로 다른 상대 Entity가 하나이다. 두 Edge는 ID가 다르고 DP-18에 따라 그 전체 Attribute가 서로 다르다고 가정한다. Edge count = 2, distinct Entity count = 1.*

| Count mode | Outgoing | Incoming |
|---|---|---|
| Edge (default) | $\lvert F_G^r(x)\rvert$ | $\lvert B_G^r(x)\rvert$ |
| Distinct Entity (explicit) | $\lvert N_G^{+,r}(x)\rvert$ | $\lvert N_G^{-,r}(x)\rvert$ |

선택적으로 특정 관계에 대해 동일한 Source/Destination 쌍의 Edge multiplicity를 제한할 수도 있다. 예를 들어 동일한 Player와 Match 사이에 PlayedIn Edge를 최대 하나만 허용하고자 하면, 적용 대상 쌍 $(x,y)$에 대하여

$$
|\{e\in E_G(x,y)\mid\tau(e)=r\}|\le 1
$$

을 별도로 선언할 수 있다. 이는 Domain Schema의 관계별 제약이며 Core의 Parallel Edge 허용을 취소하지 않는다. 구체적 Schema 표현 언어, 조건부 선택 및 쌍별 제약의 API는 후속 설계 대상이다.

<a id="sec-8-6-4"></a>
#### 8.6.4. Formal Schema predicate and application example

하나의 Cardinality 규칙을 적용 대상 Entity Type $a$, 방향 $d\in\{+,-\}$, Edge Type $r$, 계산 방식 $c\in\{\mathrm{Edge},\mathrm{DistinctEntity}\}$ 및 범위 $[l,u]$의 조합으로 표현할 수 있다.

$$
q=(a,d,r,c,l,u).
$$

위에서 정의한 해당 count를 $C_{G,d,r,c}(x)$라 하면 한 규칙의 만족 조건은 다음과 같다.

$$
\operatorname{CardValid}_q(G)
\iff
\forall x\in X:\tau(x)=a
\Rightarrow l\le C_{G,d,r,c}(x)\le u.
$$

여기서 필요시 Schema가 정하는 Kind 조건을 추가한다. Type이 없는 Entity는 Type으로 선택하는 규칙의 적용 대상이 아니며 기본 Core 제약을 따른다. Schema $\Sigma$가 선언한 Cardinality 규칙의 집합 $Q_\Sigma$에 대해,

$$
\Phi^{\mathrm{card}}_\Sigma(G)=
\bigwedge_{q\in Q_\Sigma}\operatorname{CardValid}_q(G).
$$

따라서 이 predicate는 제5.4절의 Domain Schema 검증 predicate $\Phi_\Sigma$의 구성 요소이다. 제약이 없으면 공집합에 대한 논리곱은 참이다. 같은 Entity에 여러 규칙이 선언되면 모든 규칙을 만족해야 한다.

가상의 GetRankPoint Schema에서는 SinglesMatch에 정확히 두 명, DoublesMatch에 정확히 네 명의 참가 선수가 필요하다고 가정할 수 있다. 개별 PlayedIn Edge의 Source/Destination Type 조건(DP-25)은 계속 독립적으로 만족해야 한다.

| Entity Type | Edge Type | Direction | Count mode | Cardinality |
|---|---|---|---|---|
| SinglesMatch | PlayedIn | Incoming | Distinct Entity | 2..2 |
| DoublesMatch | PlayedIn | Incoming | Distinct Entity | 4..4 |
| Player | PlayedIn | Outgoing | Edge | 0..* |

```mermaid
flowchart LR
  A["Player A"] -->|PlayedIn| M["SinglesMatch M<br/>2 distinct players"]
  B["Player B"] -->|PlayedIn| M
  classDef ent fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A,B ent;
  class M valid;
```

*그림 54. SinglesMatch의 Incoming PlayedIn Distinct Entity Cardinality가 2..2인 경우. 서로 다른 두 Player가 연결되므로 유효하다. 같은 Player의 Parallel Edge 두 개만으로는 두 명의 참가 선수 조건을 만족하지 않는다.*

<a id="sec-8-6-5"></a>
#### 8.6.5. Minimum cardinality and atomic commit

최소 Cardinality가 1 이상이라면 관계가 없는 해당 Entity를 독립적으로 먼저 Commit할 수 없을 수 있다. 예를 들어 SinglesMatch M을 생성한 뒤 Player A 및 B와 PlayedIn 관계를 생성해야 정확히 두 명의 참가 조건을 만족한다. 따라서 필요한 여러 연산을 하나의 명시적 Atomic Operation 또는 Transaction으로 묶고 중간 후보 상태를 외부의 유효한 확정 상태로 노출하지 않는다.

```mermaid
flowchart TD
  subgraph TX["One atomic transaction"]
    A["1. Create SinglesMatch M"] --> B["2. Create PlayedIn from Player A to M"]
    B --> C["3. Create PlayedIn from Player B to M"]
    C --> D{"4. Validate final graph"}
  end
  D -->|Valid| E["Commit: M has two distinct players"]
  D -->|Invalid| F["Reject entire transaction"]
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class E valid;
  class F reject;
```

*그림 55. Minimum Cardinality를 만족하기 위한 한 번의 원자 Transaction. 경기와 두 참가 Edge를 하나의 후보 Graph에 구성하고 최종 검증이 성공한 경우에만 Commit한다.*

Cardinality는 최종 Graph의 유효성 제약이다. 다만 Transaction의 다른 구조적 및 ID 할당 관련 공리는 계속 준수해야 한다. 제8.7절(DP-29)의 명시적 Transaction 후보와 최종 Commit 규칙을 따른다. 최소 제약을 이유로 존재하지 않는 가상의 Entity나 Edge를 자동 생성하지 않는다. Maximum Cardinality도 최종 상태에서 검증하고, 예를 들어 단일 Player의 마지막 소속 가능한 Club 관계를 동시에 두 Client가 추가하려는 경우에는 최종 일관된 상태에서 재검증하거나 충돌을 Reject해야 한다.

<a id="sec-8-6-6"></a>
#### 8.6.6. Cascade deletion, rejection, and Schema evolution

DP-22의 구조적 Cascade Deletion은 기존 정의에 따라 Source 또는 Destination으로 삭제 대상 Entity를 참조하는 모든 Edge의 최소 폐쇄 삭제 집합을 산출한다. Cardinality 제약은 이 집합을 자동으로 확대하지 않는다. 삭제 후보 Graph의 남아 있는 Entity들이 해당 Cardinality를 만족하는지 검증한다.

예를 들어 Player A와 Player B가 SinglesMatch M에 참가 중인 상태에서 Player A를 삭제하면 관련 PlayedIn Edge도 구조적 Cascade의 대상이다. 그러나 M은 Player A를 끝점으로 직접 참조하는 Edge가 아니라 별도의 살아 있는 경기 Entity이므로 M을 자동 삭제하지 않는다. M에 Player B만 남으면 선언한 $2..2$ 조건을 위반한다.

```mermaid
flowchart LR
  A["Player A (candidate deleted)"] -.->|PlayedIn deleted| M["SinglesMatch M<br/>1 player remains"]
  B["Player B"] -->|PlayedIn retained| M
  classDef removed fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  classDef ent fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class A,M removed;
  class B ent;
```

*그림 56. Cascade Deletion의 후보 상태가 Minimum Cardinality를 위반하는 경우. Player A의 삭제와 관련 PlayedIn Edge 제거를 적용하면 M에 한 명만 남으므로 삭제 연산 전체를 Reject한다. 실제 저장 상태에서는 기존 Player A와 Edge도 보존된다.*

제8.3절의 구조적 삭제 집합을 $R^*(S)$라 하면 다음 후보 Graph를 검증한다.

$$
G'=G|_{X\setminus R^*(S)}.
$$

$$
\boxed{\operatorname{Valid}_\Sigma(G')=\mathrm{True}}
$$

위 조건을 만족하면 삭제를 원자적으로 commit하고, 만족하지 않으면 전체 삭제를 Reject하여 기존 상태를 유지한다. Schema 위반을 피하기 위한 자동 Entity 삭제, 자동 Edge 생성·변경·Merge는 허용하지 않는다. 사용자가 M도 삭제하도록 명시적으로 요청하거나 유효한 관계를 명시적으로 변경하는 등 합당한 복합 연산을 요청한 경우에는 해당 연산들의 최종 Graph를 검증하여 원자적으로 처리할 수 있다. 이 규칙은 아직 검토 중인 일반적인 Restrict 옵션을 Core 기본 삭제 정책으로 바꾸는 것이 아니다.

Entity Type 변경(DP-26), 관계 등록·삭제·끝점 변경·Merge 등 Cardinality에 영향을 줄 수 있는 모든 연산은 선언된 제약을 최종 상태에서 검증한다. 범위 또는 count mode 변경은 발행 Schema를 직접 수정하지 않으며 DP-27에 따라 새 Schema Version을 정의하고 전체 검증 또는 명시적 원자 Migration 뒤 활성화한다. 기존 Graph가 새 Cardinality를 이미 만족하면 Migration은 필요하지 않다.

완전한 검증은 권위 있는 Server 및 저장 계층의 일관된 전체 Graph 상태에 대해 수행한다. 부분 Client Graph만으로 관계의 전체 개수를 확정하지 않는다. DP-16에 따라 기존 untyped SOCS 모델에 새로운 Minimum 또는 Maximum Cardinality를 강제하지 않으며, Schema를 명시적으로 선언한 경우에만 이 제약이 적용된다.


<a id="sec-8-7"></a>
### 8.7. Graph Transaction and Atomicity (agreed)

**DP-13/29 / D-11.** 하나의 논리적 AGraph에 대한 여러 변경 연산은 명시적인 Transaction으로 묶을 수 있다. Transaction은 All or Nothing의 의미를 갖는다. 중간 후보 상태를 외부에 확정된 Graph로 공개하지 않으며, 기본 구조적 무결성은 개별 연산에서 유지하고 적용되는 Domain Schema 및 Cardinality는 최종 Commit에서 검증한다. 검증 또는 확정된 commit 실패 시 전체 변경을 Reject하고 기존 확정 상태를 보존한다. 논리적 계약은 언어 및 물리적 저장소에 독립적이며, 초기 범위는 하나의 논리 Graph이다. 기존 SOCS API도 필요에 따라 명시적 Transaction을 사용하도록 수정할 수 있다(DP-16).

<a id="sec-8-7-1"></a>
#### 8.7.1. Logical state and transaction candidate

Transaction을 순서가 있는 유한 명령열 $T=(o_1,\ldots,o_n)$으로 정의한다. 시작 Graph $G_0$는 유효한 확정 상태이다. 제8.1절의 확정 상태 전이 $\delta$와 구별하여, 후보 상태 전이 $\tau$를 정의한다. $\mathcal G_c$는 기본 Core 공리를 만족하는 후보 Graph의 공간이다.

$$
\tau:\mathcal G_c\times O\rightharpoonup\mathcal G_c,
\qquad G_i=\tau(G_{i-1},o_i).
$$

$G_1,\ldots,G_n$은 Transaction 내부의 후보 상태이다. 각각의 정의된 연산은 기본 구조적 공리와 ID 생애주기 공리를 유지해야 한다. 단, 선언된 응용 Schema의 유효성은 최종 후보에 대해 검증할 수 있다. 유효한 확정 상태의 공간 $\mathcal G$는 적용 Schema가 주어졌을 때 $\mathcal G_c$의 부분집합이다. $\tau$는 임시 Schema 미충족을 허용하지만, 구조적으로 무효인 Graph의 생성을 허용한다는 뜻은 아니다.

```mermaid
flowchart LR
  G0["G0: Initial committed graph"] -->|o1| G1["G1"]
  subgraph T["Transaction candidate states"]
    G1 -->|o2| G2["G2"]
    G2 -->|...| GN["Gn: Final candidate"]
  end
  GN --> V{"Validate and commit"}
  V -->|Success| C["New committed graph"]
  V -->|Reject| G0
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef candidate fill:#f1f5f9,stroke:#64748b,color:#334155;
  class G0,C valid;
  class G1,G2,GN candidate;
```

*그림 57. Transaction의 상태 전이. 내부 후보 Graph는 외부에 확정 상태로 노출하지 않는다. 최종 검증 및 Commit이 성공하면 전체 변경을 확정하고 Reject하면 초기 확정 Graph를 유지한다.*

<a id="sec-8-7-2"></a>
#### 8.7.2. Atomicity, commit and rollback

확정 상태를 $S=(G,\Sigma_v,A,r)$로 나타낼 수 있다. 여기서 $\Sigma_v$는 활성 Schema(없을 수도 있음), $A$는 실제 할당 이력, $r$은 확정 상태를 식별하는 선택적 Revision이다. 이 확장은 기본 AGraph Tuple을 변경하지 않는다.

명령열의 모든 연산이 성공하고, 최종 후보 $S^*$가 모든 해당 공리와 선언한 Schema를 만족하며, 확정 과정에 충돌이나 실패가 없다면 전체 후보를 Commit한다. 그렇지 않아 Reject가 확정된 경우 해당 Transaction의 변경을 전혀 확정하지 않는다. 다른 Transaction의 변경이 없는 경우의 의미는 다음과 같다.

$$
\operatorname{Commit}(S,T)=
\begin{cases}
S^*, & \text{if successful},\\
S, & \text{if rejected}.
\end{cases}
$$

동시 실행에서는 Reject가 다른 Transaction의 이미 확정된 변경까지 되돌리는 것이 아니다. 해당 Transaction의 변경만 전혀 반영하지 않는다. Commit의 확정된 성공/실패와 통신 단절로 결과를 아직 모르는 상태는 구별한다. 결과가 미확인인 경우 성공 또는 Rollback을 임의로 보고하지 않는다. 결과 조회, 재시도 및 중복 실행 방지 프로토콜은 후속 구현 사항이다.

Rollback은 외부 논리 상태에 대한 계약이다. 구현은 staged copy, 변경 Journal, undo log 또는 저장소 자체의 Transaction 등으로 충족할 수 있으며 전체 Graph의 복사를 요구하지 않는다. 이미 확정된 ID의 재사용 금지 이력은 삭제되지 않는다. 실패한 후보에서만 예약된 ID의 처리와 생성기의 내부 상태는 제4.1.2절 및 D-02/D-11의 별도 결정으로 남긴다.

<a id="sec-8-7-3"></a>
#### 8.7.3. Invariant preservation: Core versus domain constraints (agreed DP-13)

**DP-13 (Invariant Preservation).** Every successful logical mutation shall preserve all applicable core invariants. All declared domain schema invariants shall be satisfied at transaction commit. Intermediate transaction states may temporarily violate domain schema invariants, but shall not be published as committed graph states.

AGraph에서 Invariant는 해당 검증 경계에서 반드시 성립해야 하는 조건이다. 유효한 확정 상태에 성공한 Mutation을 적용한 새 확정 상태는 적용되는 모든 Invariant를 만족한다. 다만 구조와 값의 유효성을 표현하는 Core Invariant 및 응용 계약인 Domain Schema Invariant의 검증 시점을 구분한다. 예를 들어 ID 불변성과 ID 재사용 금지는 현재 Snapshot만의 성질이 아니라 이전 상태와 이력에 대한 전이 조건이다. Authorization, Revision 및 선택 Capability에 따른 추가 확정 조건 역시 별도로 검증하며 DP-13이 이를 완화하지 않는다.

```mermaid
flowchart TB
 A["AGraph invariants"]
 A --> C["Core Invariant<br/>Unique ID; endpoint closure;<br/>edge uniqueness; valid values<br/>Each logical operation"]
 A --> D["Domain Schema Invariant<br/>Required attributes; endpoint types;<br/>cardinality<br/>Final commit"]
 classDef core fill:#dbeafe,stroke:#2563eb,color:#1e40af;
 classDef domain fill:#dcfce7,stroke:#15803d,color:#166534;
 class C core;
 class D domain;
```

*그림 58. Core Invariant와 Domain Schema Invariant의 구분. Core는 개별 논리 연산 경계에서, 선언된 Domain Schema는 최종 Commit에서 검증한다. 시간적 조건과 선택 기능 계약은 적용 범위에 맞게 별도 검증한다.*

Core Invariant의 예로 Endpoint Closure가 있다. Source 또는 Destination이 존재하지 않는 Edge는 Schema가 없더라도 정규 AGraph의 구조적 공리를 위반한다.

```mermaid
flowchart LR
 subgraph A["Valid"]
   A1((A)) -->|E1| B1((B))
 end
 subgraph B["Invalid — missing endpoint"]
   A2((A)) -.->|E1| B2["? (missing)"]
 end
 classDef good fill:#dbeafe,stroke:#2563eb,color:#1e40af;
 classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
 class A1,B1,A2 good;
 class B2 bad;
```

*그림 59. 존재하는 Entity만을 끝점으로 갖는 유효한 Edge와 존재하지 않는 끝점을 참조하는 무효인 Edge의 비교. 물음표는 설명용이며 실제 placeholder Entity가 아니다. 개별 정규 논리 연산 완료 시 Core 위반을 허용하지 않는다.*

개별 논리 연산은 Python 명령문 한 줄이나 물리적인 DB 쓰기 한 번을 뜻하지 않는다. 구현은 내부적으로 여러 자료구조를 변경할 수 있으며 그 과도 상태를 정규 AGraph 또는 확정 Graph로 노출하지 않는다. 단독 Mutation은 자체가 Commit 단위이므로 두 종류의 조건을 모두 만족해야 한다. 명시적 복합 Transaction의 중간 후보는 도메인 제약을 일시적으로 위반할 수 있다. 그 범위를 넘어 Core 공리를 일시 완화하지 않는다. DP-19/29의 Atomic Batch Operation은 여러 Entity 갱신을 하나의 논리 연산으로 정의한다. Batch 완료 시 모든 Core Invariant를 만족해야 하며 독립 논리 연산의 Core 위반을 허용하지 않는다(제8.2.1.1절). 구체 사용처가 생기면 상세 API 및 구현을 설계한다.

| Constraint | Validation boundary |
|---|---|
| ID uniqueness, ID/Kind immutability and lifetime non-reuse | 개별 연산 및 원자적 최종 할당 |
| Kind partition and existing Source/Destination | 개별 연산 |
| Attribute basic value domain / explicit relationships | 개별 연산 |
| Duplicate edge content (DP-18/19) | 개별 논리 연산(지원되는 Batch는 전체 완료 시); 기본 Reject, 명시적 Merge |
| Declared domain Attribute and endpoint Schema | 최종 Commit; 필요하면 조기 검증 |
| Cardinality and other declared domain predicates | 최종 Commit |

후보 Graph의 최소 구조적 유효성을 $\operatorname{CoreValid}$로 표시하면 각 성공한 후보 전이는 다음을 만족한다. ID의 시간적 조건은 Graph와 할당 상태를 함께 사용하여 추가 검증한다.

$$
\operatorname{CoreValid}(G_{i-1})
\land \tau(G_{i-1},o_i)\downarrow
\implies \operatorname{CoreValid}(G_i).
$$

최종 확정 후보는 다음 조건을 모두 만족해야 한다.

$$
\operatorname{Valid}_{\Sigma_v}(G_n)
=\operatorname{CoreValid}(G_n)\land\Phi_{\Sigma_v}(G_n).
$$

여기서 CoreValid는 제7절의 구조·값 공리를 묶어 표시한 것이며 제5.4절의 Schema 검증 의미를 세분한 표현이다. Schema가 없다면 도메인 predicate는 참으로 간주한다. 단독 변경 연산은 그 자체가 Commit 단위이므로 종전과 같이 즉시 전체 무결성을 만족해야 한다. 명시적 Transaction에서는 일시적인 도메인 부적합을 허용하지만 최종 상태의 검증을 생략하지 않는다. DP-26의 명시적 Type 변경 및 DP-27의 Schema 활성화/명시적 Migration, DP-22의 Cascade 삭제, DP-19의 명시적 Merge 규칙을 우회하지 않는다. 새로운 Schema 활성화의 경우 최종 후보를 목표 계약에 대해 검증한다.

가상의 GetRankPoint Schema에서 SinglesMatch에 서로 다른 Player 두 명이 필요하다고 하자. $|N^-_{G,\mathrm{PlayedIn}}(m)|=2$라는 조건 때문에 Match 생성 직후와 첫 번째 참가자 연결 직후에는 확정할 수 없다. 두 번째 참가 관계까지 생성한 후 모든 제약을 통과하면 한 번에 Commit한다.

```mermaid
flowchart TB
  subgraph A["1. Create match — 0/2"]
    A1["Player A"]
    A2["Player B"]
    AM["SinglesMatch M: candidate"]
  end
  subgraph B["2. Connect Player A — 1/2"]
    B1["Player A"] -->|PlayedIn| BM["SinglesMatch M: candidate"]
    B2["Player B"]
  end
  subgraph C["3. Connect Player B — 2/2"]
    C1["Player A"] -->|PlayedIn| CM["SinglesMatch M: valid"]
    C2["Player B"] -->|PlayedIn| CM
  end
  A --> B --> C
  classDef candidate fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  class AM,BM candidate;
  class CM valid;
```

*그림 60. SinglesMatch 생성과 두 PlayedIn Edge 연결. 첫 두 단계는 구조적으로 유효한 후보이지만 최소 Cardinality를 만족하지 않는다. 세 번째 단계가 전체 Schema를 만족하는 경우 Commit할 수 있다.*

**State space interpretation.** Core의 상태 predicate를 $I_C(G)$, 선언된 Domain Schema의 predicate를 $\Phi_\Sigma(G)$라고 하면, 각 Graph 상태 공간을 다음과 같이 구분할 수 있다.

$$
\mathcal G_C=\{G\mid I_C(G)=\mathrm{True}\},\qquad
\mathcal G_\Sigma=\{G\in\mathcal G_C\mid\Phi_\Sigma(G)=\mathrm{True}\}.
$$

$$
\boxed{\mathcal G_\Sigma\subseteq\mathcal G_C.}
$$

이는 동일한 적용 Core/Profile 및 고정된 Schema 계약에 대한 구조·값 상태 공간의 표현이다. Schema Migration 시 시작과 최종 상태에는 각각 이전 및 목표 Schema를 적용한다. ID 할당 이력과 불변성처럼 시간에 따른 조건은 별도로 상태 $(G,A)$의 전이에서 보존한다.

성공하는 Transaction의 후보 상태열 $G_0\to G_1\to\cdots\to G_n$에 대해서는 다음 조건을 만족한다.

$$
\forall i\in\{0,\ldots,n\}:G_i\in\mathcal G_C,
\qquad G_0,G_n\in\mathcal G_\Sigma.
$$

```mermaid
flowchart LR
 subgraph CORE["Core-valid Graph space"]
    subgraph DOMAIN["Schema-valid Graph space"]
      G0["G0: committed"]
      GN["Gn: final candidate"]
    end
    G1["G1: candidate"]
    G2["G2: candidate"]
    G0 --> G1 --> G2 --> GN
 end
 classDef core fill:#dbeafe,stroke:#2563eb,color:#1e40af;
 classDef domain fill:#dcfce7,stroke:#15803d,color:#166534;
 class G1,G2 core;
 class G0,GN domain;
```

*그림 61. Schema-valid Graph 공간은 Core-valid Graph 공간의 부분집합이다. 성공하는 Transaction은 Core 공간 안에서 이동하고, 고정 Schema에서 시작 및 최종 상태는 Schema-valid 공간에 속한다. 중간 후보는 확정 상태가 아니며 최종 검증·Commit 실패 시 해당 변경은 확정되지 않는다.*

예시적인 Python API는 다음과 같다. 이는 확정된 인터페이스가 아니다.

```python
with graph.transaction():
    match = graph.add_vertex(type="SinglesMatch")
    graph.add_edge(john, match, type="PlayedIn")
    graph.add_edge(david, match, type="PlayedIn")
```

기존 DP-17의 Edge 순환 참조는 이론적으로 허용하되 실제 사용 사례까지 구현을 보류한다. 장래 순환 참조를 생성할 때에는 완전한 끝점 구조를 한 원자적 복합 연산으로 구성하는 방법을 별도로 설계하며, 개별 AddEdge가 누락된 끝점을 허용하도록 변경하지 않는다.

<a id="sec-8-7-4"></a>
#### 8.7.4. ACID and scope

| Property | AGraph interpretation |
|---|---|
| Atomicity | 전체 변경 확정 또는 해당 Transaction의 변경 전혀 미확정 |
| Consistency | 확정 상태가 적용되는 모든 합의 공리 및 Schema를 만족 |
| Isolation | 미확정 변경을 다른 작업에 확정 상태로 보이지 않게 하며 동시 변경 충돌로 제약을 우회하지 않음 |
| Durability | 영속 Graph의 성공이 확정된 변경은 지원되는 장애/복구 계약에 따라 보존 |

Atomicity와 일관된 확정 상태는 논리적 요구사항이다. Isolation의 구현 수준과 실제 DB isolation/locking protocol은 별도로 설계한다. Durability는 영속 저장을 지원하는 구현의 요구사항이며 Memory-only AGraph에는 장애 후 영속 복원을 강제하지 않는다. 외부 서비스의 부수 효과 또는 여러 독립 논리 Graph에 걸친 분산 원자성은 초기 Transaction 범위에 포함하지 않는다. 여러 Collection 또는 Table에 걸친 하나의 Graph라면 Adapter가 그 범위의 원자적 의미를 보장해야 하며, 여러 독립 DB에 분산된 경우 이를 자동으로 보장할 수 없다.

<a id="sec-8-7-5"></a>
#### 8.7.5. Concurrent transactions and graph revision

예를 들어 한 Player가 최대 하나의 Club에 소속될 수 있다고 가정한다. 두 Client가 동일한 확정 Graph에서 각각 다른 MemberOf Edge를 추가하면 각 후보가 독립적으로는 유효하더라도 둘 다 확정하면 Max Cardinality를 위반한다. 권위 있는 최종 상태에서 검증과 Commit이 하나의 일관된 결정으로 이루어져야 한다.

```mermaid
flowchart TD
  A["Client A: Join Club A"] --> V["Authoritative graph: validate and commit"]
  B["Client B: Join Club B"] --> V
  V -->|A commits first| CA["Commit A: membership A"]
  V -->|B conflicts| RB["Reject B: max cardinality / conflict"]
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class CA valid;
  class RB reject;
```

*그림 62. Client A가 먼저 Commit하는 동시성 충돌 예시. 이 예의 최대 하나 소속 제약 아래 두 요청을 모두 확정할 수 없다. B를 Reject해도 A의 확정 변경은 유지한다.*

DP-36에 따라 초기 Optimistic Concurrency Control을 기본 정책으로 채택한다(제14.3절). Transaction이 출발한 확정 Revision $r_{\mathrm{base}}$을 함께 전달한다.

$$
T_r=(r_{\mathrm{base}},o_1,\ldots,o_n).
$$

권위 있는 신규 Mutation의 Commit에서 $r_{\mathrm{base}}=r_{\mathrm{current}}$를 원자적으로 확인한다. 불일치하면 기본 Reject하며, 동일 요청의 재시도는 제14.6절에서 확정 결과 확인으로 구별한다. 명시적인 최신 상태 기반 재검증/충돌 해결 방식은 후속 설계 사항이다. Revision을 비교한 뒤 별도 보호 없이 나중에 쓰는 방식은 충분한 동시성 제어가 아니다. 실제 Revision 형식, Lock/Isolation, 충돌 처리 및 ID 원자 할당 방식은 아직 확정하지 않는다.

<a id="sec-8-7-6"></a>
#### 8.7.6. DB, Server memory and Client memory

세 표현이 공유하는 논리적 Transaction의 의미와 물리적 실행 순서는 구분한다. Web Application의 영속 Graph에서는 DB를 권위 있는 확정 상태로 삼을 수 있다. Server가 Transaction 요청을 검증하고 저장 계층의 원자적 commit을 조정하며 성공 후 각 Memory 표현을 갱신하거나 재동기화한다. Client의 로컬 후보는 권위 있는 확정 상태가 아니다. 부분 Client Graph의 유효성만으로 전체 Graph의 Commit을 승인할 수 없다.

```mermaid
flowchart TD
  C["Client AGraph — JavaScript"]
  S["Server AGraph — Python"]
  D["Persistent AGraph — MongoDB"]
  C -->|Transaction request| S
  S -->|Validate and coordinate commit| D
  D -->|Commit result / revision| S
  S -->|Confirmed changes / synchronize| C
  classDef storage fill:#dcfce7,stroke:#15803d,color:#14532d;
  class D storage;
```

*그림 63. DB, Server, Client의 논리적 Transaction 공유. 영속 Graph의 실제 Commit 성공을 권위 있는 결과로 삼고 Memory 표현은 확정 결과에 맞추어 동기화한다. 세 물리적 표현을 한 순간에 동시에 변경해야 한다는 의미는 아니다.*

서로 다른 완전한 표현이 동일한 확정 Revision 및 Schema를 나타내는 경우 제10절의 의미 보존 조건도 만족해야 한다. 동기화 지연, 부분 조회, 네트워크 실패가 발생할 수 있으므로 각 Memory의 revision 및 scope를 구분한다. 전송 및 재동기화는 DP-36, History 및 장애 복구는 DP-38의 의미 계약을 따른다. 구체적 Protocol은 후속 구현 설계에서 정의한다.

<a id="sec-8-7-7"></a>
#### 8.7.7. Compatibility and candidate API

DP-16에 따라 기존 SOCS의 개별 연산 API와 예제를 새 Transaction 계약에 맞게 수정할 수 있다. 필요한 경우 context manager나 callback 등 새 인터페이스를 도입하고 계산 정확성을 회귀 검증한다. 다음은 인터페이스 개념을 설명하기 위한 예시이지 확정된 API나 구현 코드가 아니다.

```python
with graph.transaction():
    graph.addVertex(match)
    graph.addEdge(playedInA)
    graph.addEdge(playedInB)
```

```javascript
graph.transaction(tx => {
    tx.addVertex(match);
    tx.addEdge(playedInA);
    tx.addEdge(playedInB);
});
```

기존 API와 신규 명시적 Transaction의 이름 및 실행 방식은 검토 대상이다. 구현 시 단독 연산/복합 연산의 실패, 미확정 상태의 격리, 동일 Revision의 충돌, ID 이력 보존 및 기존 SOCS 전체 Regression Test를 검증해야 한다.


<a id="sec-9"></a>
## 9. Equality and semantic equivalence (agreed)

**DP-32 / D-09.** Graph identity, Revision equality, ID-preserving content equality 및 attribute-preserving structural isomorphism을 서로 다른 개념으로 정의한다. 독립 Graph의 local ID 우연한 일치는 논리적 동일성을 증명하지 않는다.

<a id="sec-9-1"></a>
### 9.1. Identity, revision and ID-preserving content equality

#### Identity equality and revision equality

두 Graph 표현의 원본 Graph ID가 $g_1,g_2$이면 Identity Equality는 다음과 같다.

$$
G_1\equiv_I G_2\iff g_1=g_2.
$$

동일한 Graph의 같은 확정 Revision을 식별하는 조건은 다음과 같다.

$$
G_1\equiv_R G_2\iff g_1=g_2\land r_1=r_2.
$$

이 비교는 원본의 정체성 및 Revision 식별을 위한 것이다. 같은 Graph의 서로 다른 Revision은 Identity Equal일 수 있으나 Revision Equal은 아니다. 동일 Revision이라도 Partial Graph의 조회 범위가 달라 포함 Entity가 다를 수 있다. 같은 원본 및 Revision과 같은 범위에서 확정 내용이 충돌한다면 표현의 불일치나 손상을 의심할 수 있다. Graph ID와 Revision이 같다는 사실을 데이터 자체의 검증을 생략하는 근거로 사용하지 않는다.

#### Content equality

동일한 logical ID 공간과 Attribute 값 의미를 사용하는 두 Graph $G_1,G_2$의 내용 동등성을 다음과 같이 정의한다. 기존의 $\equiv$는 여기서 $\equiv_C$의 약칭으로 유지한다.

$$
\begin{aligned}
G_1\equiv_C G_2\iff{}&X_1=X_2\land V_1=V_2\land E_1=E_2\\
&\land\ [\forall e\in E_1:\ s_1(e)=s_2(e)\land t_1(e)=t_2(e)]\\
&\land\ [\forall x\in X_1:\ a_1(x)\equiv_{\mathcal M} a_2(x)].
\end{aligned}
$$

$\equiv_{\mathcal M}$은 제2.3절 및 제5.1.4절의 Attribute Map 동등성이다. 동일 key 집합과 각 대응 값의 의미적 동등성을 요구하며 Portable Profile의 Map key 순서는 무시하고 List 순서와 값의 의미적 타입을 보존한다. Integer/Float64는 정확한 수치가 같으면 동일하다(DP-23). 값 동등성이 반사적, 대칭적, 추이적이면 동일 ID 공간의 $\equiv_C$도 동등 관계이다. 이 비교는 Graph ID, Revision 비교와 별개이지만 서로 독립적인 local ID 공간에서는 명시적으로 정한 공통 ID 대응 없이 실제 Entity가 같다고 결론 내리지 않는다.

```mermaid
flowchart LR
    subgraph P["Python AGraph"]
      A((A)) -->|"e1, cost=10"| B((B))
    end
    subgraph J["JavaScript AGraph"]
      X((A)) -->|"e1, cost=10.0"| Y((B))
    end
    P --- Q["Content equal"] --- J
    classDef node fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef equal fill:#dcfce7,stroke:#15803d,color:#166534;
    class A,B,X,Y node;
    class Q equal;
```

*그림 64. 같은 논리 ID 공간에 있는 Python과 JavaScript AGraph의 Edge e1의 cost가 각각 10과 10.0이면 DP-23에 따라 두 Graph의 내용은 동등하다. 다른 구조 및 Attribute도 동일하다고 가정한다.*

이 등가성에는 Memory Address, Index, Runtime cache, DB 문서의 저장 순서가 포함되지 않는다. Graph ID, Revision, Schema와 할당 이력은 단순 구조·값 동등성과 별도로 비교해야 하는 Metadata 및 생애주기 정보이다. 전체 영속 상태의 손실 없는 복제에는 Graph ID·확정 Revision과 활성 Domain Schema 계약/Version 및 ID 재사용 금지 보장 상태를 보존해야 한다. 부분 결과의 동등성만으로 원본 전체가 같다고 판단하지 않는다 (DP-30).

<a id="sec-9-2"></a>
### 9.2. Structural isomorphism with ID mapping

서로 다른 Graph의 ID 공간 사이에서는 별도의 Mapping을 통해 구조적으로 동일함을 정의할 수 있다. 이는 한 Graph에서 이미 생성된 Entity의 ID를 수정하는 연산이 아니다. 전단사 함수

$$
f:X_1\to X_2
$$

가 다음 조건을 만족하면 구조적 isomorphism의 후보가 된다.

$$
\begin{aligned}
f(V_1)&=V_2,\quad f(E_1)=E_2,\\
f(s_1(e))&=s_2(f(e)),\\
f(t_1(e))&=t_2(f(e)).
\end{aligned}
$$

위 끝점 등식은 모든 $e\in E_1$에 적용한다. DP-24에 따라 Attribute에는 논리적 Entity 참조가 없다. 따라서 Attribute를 보존하는 구조적 isomorphism은 다음 조건을 더 만족해야 한다.

$$
\forall x\in X_1:\qquad a_2(f(x))\equiv_{\mathcal M}a_1(x).
$$

이러한 Mapping $f$가 존재할 때 $G_1\cong G_2$라고 쓴다. 숫자와 문자열 등의 일반 Attribute를 관계 Reference인 것처럼 바꾸지는 않는다. 데이터 자체를 수정하는 Reconciliation과 순수 구조적 Isomorphism은 다르다.

```mermaid
flowchart LR
    subgraph G1["Graph G1"]
      A((A)) -->|e1| B((B))
      A -->|e2| C((C))
    end
    subgraph G2["Graph G2"]
      X((X)) -->|f1| Y((Y))
      X -->|f2| Z((Z))
    end
    classDef node fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    class A,B,C,X,Y,Z node;
```

*그림 65. Vertex의 A↔X, B↔Y, C↔Z와 Edge의 e1↔f1, e2↔f2라는 전단사 대응이 연결 구조를 보존한다. 대응 Entity의 전체 Attribute도 동등하면 두 Graph는 Attribute를 보존하는 구조적 동형 관계이다.*

동일 논리 Graph의 DB round-trip에서는 Structural Isomorphism보다 강한 ID-preserving Content Equality와 Graph ID 보존을 요구한다. UUID를 매번 새로 생성해서 구조적으로 동형인 Graph를 만드는 것은 같은 논리 Graph의 영속적 Entity 동일성을 깨뜨릴 수 있다. 범용 Isomorphism 탐색 알고리즘의 구현은 실제 사용처가 생길 때 수행한다. SOCS Decision Tree 등의 비교에 사용할 때도 기존 알고리즘을 강제 변경하지 않는다.

<a id="sec-9-3"></a>
### 9.3. Comparison and operation contracts

| Equality | Question |
|---|---|
| Identity Equality | 같은 논리 Graph인가? |
| Revision Equality | 같은 Graph의 같은 확정 Revision인가? |
| Content Equality | 대응 ID, 구조 및 전체 Attribute가 동등한가? |
| Structural Isomorphism | 별도 ID 전단사로 구조와 전체 Attribute를 보존할 수 있는가? |

각 개념은 다른 목적을 위한 계약이다. 같은 Graph의 다른 Revision이 동일한 내용으로 돌아오는 경우도 가능하다. 상태 식별에 사용한 Revision을 내용 Hash로 강제하지 않는다. 다음 연산에서도 Graph identity와 Entity identity의 처리 의미를 명시적으로 구별한다.

| Operation | Graph ID | Entity ID |
|---|---|---|
| Serialize / Deserialize | 동일 논리 Graph의 ID 유지 | 유지 |
| DB Migration | 유지 | 유지 |
| Snapshot | 원본 ID와 Revision 기록 | 유지 |
| Partial Graph Extraction | 원본 ID와 Revision 기록 | 포함 Entity ID 유지 |
| Independent Clone / Fork | 새로운 Graph ID | 보존 가능, 독립 ID 공간 |
| Merge into New Graph | 새로운 Graph ID | 명시적 대상 Mapping |
| Merge into Existing Graph | 대상 Graph ID 유지 | 기존 존속 ID 유지, 신규 Mapping |
| Synchronization | 동일 논리 Graph ID 유지 | 유지, 명시적 변경·할당 |

Snapshot의 복구와 적용된 Revision의 처리, Fork 이후의 ID 이력 및 충돌 관리, Graph ID 생성/할당 API와 범용 동형성·Three-way Merge 알고리즘은 구현 검토 대상으로 남긴다. 기존 SOCS 호출부는 새 계약에 맞게 수정할 수 있으며 Snapshot/Fork 및 분기 계산의 정확성을 회귀 검증한다(DP-16).

<a id="sec-10"></a>
## 10. Representations and transformations

<a id="sec-10-1"></a>
### 10.1. Representation semantics

논리적 Graph의 집합을 $\mathcal G$라 하고, 구현 $i$의 물리적 표현 공간을 $\mathcal R_i$라 하자.

$$
\mathcal R_D,\quad\mathcal R_S,\quad\mathcal R_C
$$

각각 DB, Server memory, Client memory를 나타낸다.

각 구현의 semantic interpretation 또는 decoder를 다음과 같이 정의한다.

$$
\mu_i:\mathcal R_i\rightharpoonup\mathcal G.
$$

유효한 표현에서만 함수가 정의될 수 있다. 데이터 손상 또는 지원하지 않는 타입 등으로 유효하지 않은 표현은 검증 오류로 처리한다.

논리적 Graph를 물리적 자료구조로 표현하는 encoder를

$$
\rho_i:\mathcal G_i\to\mathcal R_i,\qquad
\mathcal G_i\subseteq\mathcal G
$$

로 둔다. $\mathcal G_i$는 해당 구현에서 손실 없이 지원 가능한 Graph의 집합이다.

정확성 조건은 다음과 같다.

$$
\forall G\in\mathcal G_i:\quad
\mu_i(\rho_i(G))\equiv G.
$$

DP-32에 따라 위 구조·값의 동등성뿐 아니라 같은 논리 Graph의 완전한 표현에는 Graph ID, 확정 Revision, 활성 Schema 계약 및 생애주기 보장 상태도 보존한다. 여기의 $G$는 구조적 내용을 나타내며 Metadata 계약은 제4.1.4절 및 제9.1절을 따른다.

반대 합성에서 $\rho_i(\mu_i(r))=r$을 물리적 객체로서 요구하지 않는다. 인덱스나 메모리 주소 등은 달라질 수 있기 때문이다.

<a id="sec-10-2"></a>
### 10.2. Transformations between representations

두 구현 $i,j$의 공통 지원 범위에서 다음 변환을 정의한다.

$$
T_{ij}(r)=\rho_j(\mu_i(r)).
$$

변환은 $\mu_i(r)\in\mathcal G_j$이고 모든 관련 codec이 유효할 때 정의된다.

유효한 변환의 commutativity condition은

$$
\boxed{\mu_j(T_{ij}(r))\equiv\mu_i(r)}.
$$

즉 $i$의 물리적 표현을 바로 해석한 결과와 $j$로 변환한 뒤 해석한 결과가 동일하다.

Round-trip에는 다음 조건을 적용한다.

$$
\mu_i(T_{ji}(T_{ij}(r)))\equiv\mu_i(r).
$$

지원 범위가 겹치는 세 Representation 사이에서, 독립된 변환 경로는 논리적 의미에서 같아야 한다.

$$
\mu_k(T_{jk}(T_{ij}(r)))\equiv\mu_k(T_{ik}(r)).
$$

마지막 식은 모든 합성 경로가 정의되는 범위에서 성립한다.

**Proposition 3 (Semantic round-trip).** 각 encoder/decoder 쌍이 정확성 조건을 만족하고 변환 경로 전체가 공통 지원 범위에 있으면 위 의미적 round-trip 조건이 성립한다.

**Proof.** 정확성 조건에 의해 $\mu_j(T_{ij}(r))\equiv\mu_i(r)$이다. 역방향의 같은 조건으로 $\mu_i(T_{ji}(T_{ij}(r)))\equiv\mu_j(T_{ij}(r))$이다. $\equiv$의 추이성으로 결론이 성립한다. 여러 단계를 거치는 변환도 동일한 논리로 증명할 수 있다. 검사되지 않은 임의의 런타임 객체나 누락된 data projection의 복원을 보장하는 식은 아니다.

<a id="sec-10-3"></a>
### 10.3. Canonical Graph representation and interchange format (agreed)

**DP-33 / D-10.** AGraph는 구현 언어·저장 기술과 독립적인 하나의 Canonical Representation을 정의한다. 초기 교환 형식은 JSON으로 하되 추상 모델, 공통 논리 데이터 구조, 실제 교환 인코딩을 서로 구별한다. 모든 물리적 구현의 메모리나 DB 구조를 JSON과 일치시키는 것은 요구하지 않는다.

<a id="sec-10-3-1"></a>
#### 10.3.1. Direct vs. canonical transformation

물리적 표현 공간 $\mathcal R_i$ 사이의 모든 단방향 직접 변환을 별도로 구현하면 $n$개의 서로 다른 표현에 대해 필요한 변환의 개수는 다음과 같다.

$$
N_{\mathrm{direct}}(n)=n(n-1).
$$

```mermaid
flowchart TB
    P["Python Memory"] <--> J["JavaScript Memory"]
    P <--> M["MongoDB Storage"]
    J <--> M
    classDef py fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef js fill:#fef3c7,stroke:#b45309,color:#78350f;
    classDef db fill:#dcfce7,stroke:#15803d,color:#166534;
    class P py;
    class J js;
    class M db;
```

*그림 66. 세 물리적 표현을 직접 변환하는 방식. 모든 구현 쌍에 양방향 변환이 필요하면 총 6개의 단방향 변환을 구현한다.*

언어 독립적인 Canonical Representation 공간을 $\mathcal C$라 하고, 각 표현에 대해 Encoder와 Decoder를 정의한다.

$$
\mathcal R_i\xrightarrow{\operatorname{enc}_i}\mathcal C
\xrightarrow{\operatorname{dec}_j}\mathcal R_j.
$$

$$
T_{ij}=\operatorname{dec}_j\circ\operatorname{enc}_i.
$$

모든 구현이 공통 계약에서 지원하는 값을 양방향으로 변환할 수 있다면 필요한 구현별 변환 개수는 다음과 같다.

$$
N_{\mathrm{canonical}}(n)=2n.
$$

```mermaid
flowchart TB
    P["Python Memory"] <--> C["Canonical AGraph: common contract"]
    J["JavaScript Memory"] <--> C
    M["MongoDB Storage"] <--> C
    classDef common fill:#f1f5f9,stroke:#64748b,color:#334155;
    classDef py fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef js fill:#fef3c7,stroke:#b45309,color:#78350f;
    classDef db fill:#dcfce7,stroke:#15803d,color:#166534;
    class C common;
    class P py;
    class J js;
    class M db;
```

*그림 67. 공통 Canonical Representation 중심의 변환. 각 물리적 표현에 Encoder와 Decoder를 하나씩 정의하면 다른 구현과의 교환에 공통 계약을 사용할 수 있다.*

```mermaid
xychart-beta
    title "Number of directional transformations"
    x-axis "Representations" [3, 4, 5, 6, 7, 8]
    y-axis "Transformations" 0 --> 60
    line [6, 12, 20, 30, 42, 56]
    line [6, 8, 10, 12, 14, 16]
```

*그림 68. 구현 수 증가에 따른 변환 수 비교. 첫 번째 곡선은 직접 변환 n(n-1), 두 번째 직선은 Canonical 변환 2n이다. n=3에서는 동일한 6개이고 n>3에서 Canonical 방식이 더 적다.*

이 식은 모든 구현 쌍 사이의 완전한 양방향 교환을 비교하는 개념적 비용 모델이다. 실제 구현은 지원 값의 범위, 검증, 공유 Codec 및 직접 최적화 경로 등에 따라 개발 비용이 달라질 수 있다. 새 표현을 추가할 때 기존 모든 Adapter를 직접 수정해야 하는 의존성을 줄이는 것이 목적이다. 내부 최적화 경로에서 실제 JSON 문자열을 생성하지 않고 직접 hydrate하는 방식도 같은 의미 보존 계약을 만족하면 허용한다.

<a id="sec-10-3-2"></a>
#### 10.3.2. Three representation layers

| Layer | Contract | Example |
|---|---|---|
| Abstract model | 수학적 구조와 무결성 | $G=(X,V,E,s,t,a)$ 및 Graph identity |
| Canonical Representation | 언어 독립 공통 논리 Record와 Metadata | Entity Record, Graph Metadata, Payload Scope |
| Interchange Format | 실제 데이터 교환 인코딩 | 초기 JSON; 추후 Binary 등 |

```mermaid
flowchart TB
    G["Abstract AGraph Model"] <--> C["Canonical Representation: graph metadata, entities, relations, attributes"]
    C <--> J["JSON: initial interchange format"]
    C <-.-> B["Binary: future"]
    C <-.-> O["Other formats: future"]
    classDef model fill:#f1f5f9,stroke:#64748b,color:#334155;
    classDef canon fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef actual fill:#dcfce7,stroke:#15803d,color:#166534;
    class G,B,O model;
    class C canon;
    class J actual;
```

*그림 69. 추상 수학 모델, 공통 Canonical Representation, 실제 Interchange Format을 구별한다. 초기에는 JSON을 사용하며 다른 포맷을 추가하더라도 추상 모델을 변경하지 않는다.*

초기 JSON 교환 계약은 공통 Portable Profile 및 명확한 Version을 가져야 한다. 물리적 DB와 Memory의 캐시, 객체 포인터, 파생 Index 및 실제 저장 순서는 Canonical Representation의 논리적 원본에 포함하지 않는다 (DP-05/06/07/10). 의미 보존은 제10.1~10.2절의 변환 조건과 DP-32의 Graph Identity·Revision 보존 계약을 모두 따른다.

<a id="sec-10-3-3"></a>
#### 10.3.3. Unified canonical Entity Record

Vertex와 Edge는 공통 Entity Record의 변형으로 나타낸다. 논리적으로 Vertex Record는 $(x,\mathrm{vertex},a(x))$, Edge Record는 $(e,\mathrm{edge},s(e),t(e),a(e))$이다. 각 Entity ID가 공통 ID 공간에서 유일해야 한다. JSON의 후보 필드 및 형식은 다음과 같다. 아래 필드명, ID 문자열 및 Version 표기는 설계 설명을 위한 예시이고 배포 가능한 Wire Format 사양의 확정은 아니다.

Vertex:

```json
{"id":"P001","kind":"vertex",
 "attrs":{"type":"Player","name":"Moon","rating":1500}}
```

Edge:

```json
{"id":"E001","kind":"edge","src":"P001","dst":"C001",
 "attrs":{"type":"MemberOf"}}
```

| Field | Vertex | Edge |
|---|---|---|
| id | Required | Required |
| kind | vertex | edge |
| attrs | Required (empty Map allowed) | Required (empty Map allowed) |
| src | Absent | Required |
| dst | Absent | Required |

`kind`는 구조적 Kind를 나타내며, `attrs.type`은 선택적 Domain Type이다(DP-25). Edge의 끝점은 Vertex 또는 Edge ID를 동일한 방식으로 표현한다(DP-09). 신규 구현의 기본 Canonical ID 표현은 문자열로 할 수 있다. 기존 SOCS의 숫자 ID를 일괄 변경하지 않으며, 숫자 `1`과 문자열 `"1"`을 구분하는 원본에서는 가역적이고 충돌 없는 ID Codec으로 차이를 보존한다. 끝점, Entity ID 및 ID 이력 모두 동일한 대응 규칙을 적용한다. 정확한 ID Encoding의 문법 및 Legacy 호환 API는 후속 설계 사항이다.

```mermaid
flowchart TB
    L["League L001"] -->|"E002: IncludesMatch"| M["Match Edge E001: 6-4, 6-3"]
    A((Team A T001)) --> M --> B((Team B T002))
    classDef vertex fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef edge fill:#dcfce7,stroke:#15803d,color:#166534;
    class L,A,B vertex;
    class M edge;
```

*그림 70. Team A와 Team B를 잇는 Match Edge E001이 IncludesMatch Edge E002의 Destination이다. 일반 Entity Record와 src/dst ID만으로 Edge-to-Edge 구조를 표현한다. Match 방향은 참가 팀의 배치이고 승패를 암시하지 않는다.*

```json
{"id":"E001","kind":"edge","src":"T001","dst":"T002",
 "attrs":{"type":"Match","score":"6-4, 6-3"}}
```

```json
{"id":"E002","kind":"edge","src":"L001","dst":"E001",
 "attrs":{"type":"IncludesMatch"}}
```

```mermaid
flowchart LR
    subgraph A["A: Separate records"]
      V["vertices: []"]
      E["edges: []"]
    end
    subgraph B["B: Unified records (agreed)"]
      X["entities: []"]
      X --> K1["kind: vertex"]
      X --> K2["kind: edge"]
    end
    classDef selected fill:#dcfce7,stroke:#15803d,color:#166534;
    class X,K1,K2 selected;
```

*그림 71. Vertex/Edge를 별도 목록으로 표현하는 방법 A와 공통 entities 목록으로 표현하는 방법 B. Canonical Representation은 B를 채택하며 각 구현의 파생 자료구조는 자유롭게 선택할 수 있다.*

Vertex와 Edge는 모두 `entities`라는 한 목록으로 표현한다. 목록의 물리적 순서는 Entity의 논리적 식별 및 구조에 영향을 주지 않는다. 단, Attribute List의 순서는 값의 의미에 속하므로 보존해야 한다 (DP-23). 각 Runtime은 성능을 위해 Vertex와 Edge를 별도의 Collection이나 Map으로 관리할 수 있다.

<a id="sec-10-3-4"></a>
#### 10.3.4. Graph envelope and version distinctions

아래는 가상의 GetRankPoint Full Graph를 나타내는 전체 JSON Envelope 예시이다. 필드명, Version 값 및 Schema 식별 방식은 설명용 후보이며 구체적 Wire Format Specification에서 검증 가능한 형태로 확정한다.

```json
{
  "format": "agraph-json",
  "formatVersion": "1.0",
  "valueProfile": "portable-v1",
  "graphId": "G001",
  "revision": "1024",
  "payloadKind": "fullGraph",
  "domainSchema": {"id": "GetRankPoint", "version": "1.0"},
  "entities": [
    {"id":"P001","kind":"vertex",
     "attrs":{"type":"Player","name":"Moon","rating":1500}},
    {"id":"C001","kind":"vertex",
     "attrs":{"type":"Club","name":"Tennis Club"}},
    {"id":"E001","kind":"edge","src":"P001","dst":"C001",
     "attrs":{"type":"MemberOf"}}
  ]
}
```

| Field | Meaning |
|---|---|
| format / formatVersion | 교환 형식의 종류 및 해석 계약 Version |
| valueProfile | 지원 Attribute 값 영역과 Codec 계약 |
| graphId | 불변의 논리 Graph ID (DP-32) |
| revision | 해당 Graph의 확정 상태 식별 |
| payloadKind | 전체, 부분, View, 변경분, Checkpoint의 구분 |
| domainSchema | 선택적 활성 Domain Schema 식별 및 Version |
| entities | Full/Partial Graph의 공통 Entity Record 목록 |

Graph Revision, Domain Schema Version 및 Interchange Format Version은 별개의 개념이다. Graph가 내용 변경 없이 다른 교환 형식으로 표현되어도 논리 Graph ID와 원본 Revision은 유지해야 한다. 선언된 Schema가 없는 Graph도 허용하며, Schema가 존재할 때는 그 불변 계약 및 활성 Version의 의미를 확인할 수 있어야 한다 (DP-25/27). 단순 Version 문자열만으로 검증 계약 전체를 복원할 수 없는 경우 해당 계약 정의 또는 권위 있는 Registry를 통해 해석해야 한다. 지원하지 않는 Format/Profile/Schema로는 유효하고 손실 없는 복원을 주장하지 않으며, 명시적 Format 변환과 Domain Schema Migration을 구별한다. 교환 중 자동 Schema Migration은 허용하지 않는다.

<a id="sec-10-3-5"></a>
#### 10.3.5. Portable value encoding and tagged representation

JSON 기본 자료형이 직접 표현할 수 있는 값은 자연스러운 표현을 우선 사용한다. 제5.1절의 Portable Profile 및 DP-23 값 동등성을 보존하기 위해 정확하게 대응하지 않는 논리적 자료형은 필요한 경우 명시적인 Tagged Encoding을 사용한다.

| Logical type | JSON encoding candidate |
|---|---|
| Null | `null` |
| Boolean | `true`, `false` |
| Integer | 안전한 범위의 숫자 (예: `1500`) |
| Float64 | 유한 binary64의 손실 없는 숫자 인코딩 또는 명시적 태그 |
| String | JSON 문자열 (예: `"Moon"`) |
| List | 배열; 원소 순서 보존 |
| Map | JSON 객체; key 및 재귀적 값 의미 보존 |
| DateTime | UTC 밀리초 시점의 명시적 태그 |

일반 String `"2026-12-26T15:00:00.000Z"`와 동일 시점을 나타내는 DateTime은 서로 다른 논리적 타입이다. 예를 들어 DateTime의 Tagged Encoding 후보는 다음과 같다.

```json
{"$agraph":"datetime","value":"2026-12-26T15:00:00.000Z"}
```

날짜처럼 보이는 문자열을 자동으로 DateTime으로 해석하지 않는다. UTC 밀리초 및 세 환경의 공통 표현 가능 범위, 시간대 명확성 및 초과 정밀도 처리 계약은 제5.1.3절을 따른다.

사용자 Map이 예약 key `$agraph`를 갖는다면 Tagged Encoding과 충돌할 수 있다. 특별히 사용자의 Map 자체를 구분하는 Escape 표현을 후보로 정의할 수 있다. 모든 Map에 대해 태그와 겹치지 않는 인코딩/디코딩 규칙을 명시한다.

```mermaid
flowchart TB
    A["User Map with reserved key $agraph: datetime"] --> B["Ambiguity: ordinary user data or type tag?"]
    B --> C["Escaped tag: map; entries: key/value pairs"]
    C --> D["Decode as ordinary Map, preserving all keys and values"]
    classDef warning fill:#fef3c7,stroke:#b45309,color:#78350f;
    classDef valid fill:#dcfce7,stroke:#15803d,color:#166534;
    class B warning;
    class C,D valid;
```

*그림 72. 예약 태그를 사용하는 일반 사용자 Map과 특별한 논리 자료형의 충돌을 명시적 Map Escape 표현으로 구별한다. 사용자 key와 값은 모두 보존해야 한다.*

다음 두 JSON 예는 첫 번째 일반 사용자 Map의 의미를 보존하도록 두 번째와 같은 Escape 표현을 사용할 수 있음을 설명한다. 첫 번째가 태그 문법을 가진 Wire Value로 전송되면 모호하므로, 해당 사용자 Map은 두 번째 형식으로 인코딩한다.

```json
{"$agraph":"datetime","value":"some user data"}
```

```json
{"$agraph":"map","entries":[
  ["$agraph","datetime"],["value","some user data"]
]}
```

Escape의 구체적 문법, 예약 문자열, 중첩 Map 및 duplicate key 처리, Unicode/문자열 인코딩 및 숫자 토큰의 엄격한 해석은 Codec Specification에서 정의한다. Null, Boolean, String, DateTime, List와 Map은 DP-23의 동등성 및 DP-24의 논리적 Entity Reference 금지 원칙을 유지한다. 알 수 없는 tag나 모호한 해석으로 의미 손실이 발생할 경우 Reject한다.

Integer와 Float64가 정확히 같은 수치인 경우는 논리적으로 동등하다(예: $10\equiv_D 10.0$). 따라서 `10.0`을 `10`으로 의미 보존 정규화할 수 있다. 안전한 Integer 범위는 $|n|\leq 2^{53}-1$이다. 범위 밖 Integer를 Float64로 암묵적으로 반올림하지 않는다. 큰 유한 Float64의 경우에는 명시적 태그와 손실 없는 binary64 Codec을 사용할 수 있다. 예를 들면,

```json
{"$agraph":"float64","value":"1e20"}
```

이 예에서는 Float64 태그가 값의 의도된 논리 영역을 표시하고 문자열은 원래 binary64 값을 정확하게 재구성할 수 있어야 한다. 일반 JSON 숫자로 인코딩한 Float64도 round-trip에서 원래 유한 binary64 수치를 보존해야 하며, 원본의 정확한 Integer인지 Float64인지를 파서의 반올림된 결과만으로 추정하지 않는다. 정확한 숫자 문법, round-trip Codec 및 검증 전략은 후속 Specification에서 결정한다. NaN, Infinity, 순환 Attribute 컨테이너 및 지원하지 않는 Runtime 타입을 기본 JSON Null 또는 String으로 암묵 변환하지 않는다 (DP-14/23). 확장 타입은 명시적 Codec 및 의미 계약이 있을 때만 추가한다.

<a id="sec-10-3-6"></a>
#### 10.3.6. Serialization, validation and deserialization

정규 Graph payload의 Deserialize 과정은 구조 및 값 검증을 거쳐야 한다. Entity Record의 전송 순서는 Graph의 의미가 아니다. Edge가 끝점보다 먼저 등장할 수 있으며 모든 ID를 먼저 파악한 뒤 논리적인 관계를 복원하고 검증할 수 있어야 한다. Edge-to-Edge도 같은 원칙을 적용한다.

```mermaid
flowchart TB
    A["JSON payload"] --> B["Format version / metadata / value profile"]
    B --> C["Entity ID, kind, attribute decoding"]
    C --> D["Endpoint closure / edge content uniqueness"]
    D --> E["Applicable schema / cardinality / supported profile"]
    E --> F{"Validation succeeded?"}
    F -->|Yes| G["Rebuild indexes; publish valid graph"]
    F -->|No| H["Reject; no incomplete graph published"]
    classDef valid fill:#dcfce7,stroke:#15803d,color:#166534;
    classDef invalid fill:#fee2e2,stroke:#dc2626,color:#991b1b;
    class G valid;
    class H invalid;
```

*그림 73. JSON으로부터 정상 AGraph를 복원하는 개념적 단계. 모든 지원 계약 및 무결성 조건을 검증한 뒤 파생 Index를 생성하고 유효 Graph를 공개한다. 검증에 실패하면 불완전한 값을 정상 Graph로 공개하지 않는다.*

검사 대상에는 지원 Format Version 및 Value Profile, 해석 가능한 Schema 계약, Graph ID/Revision/scope의 의미, ID 중복 및 재사용 제약(적용할 때), Kind/필수 끝점, 구조적 Closure, Edge 내용 유일성, Attribute 값 유효성이 포함된다. 초기 구현의 Edge 의존 DAG 제약은 DP-17에 따라 검증한다. 정규 Full Graph는 적용되는 Schema와 Cardinality를 검증하고, Partial Graph는 DP-30의 Valid/Invalid/Unknown 규칙을 따른다. Unknown은 전체 Graph를 무효라고 판정하는 것도 전체 승인하는 것도 아니다. Partial View는 정규 AGraph로 다루지 않는다. 권위 있는 Graph에 대한 Delta나 복원 적용에는 DP-29 Transaction 및 DP-32 Revision/ID 계약을 적용한다.

Forward/Backward Index는 Source/Destination으로부터 다시 생성하고 전송된 파생 표현을 독립적인 관계 원본으로 신뢰하지 않는다 (DP-10/31). 지원하지 않는 Version/Profile, 잘못된 Record 또는 무결성 위반의 복원은 기본 Reject이다. 기존 Graph에 적용하는 작업은 실패 시 확정 상태에 해당 변경을 미반영한다. 기존 SOCS의 Memory-only API에는 JSON 변환을 강제하지 않는다 (DP-16).

<a id="sec-10-3-7"></a>
#### 10.3.7. Semantic versus byte-level canonicalization

Canonical은 우선적으로 공통 논리 의미 계약을 나타낸다. 예컨대 다음 두 JSON Map의 key 순서 차이는 DP-23에 의하면 값의 동등성을 바꾸지 않는다.

```json
{"wins":10,"losses":2}
```

```json
{"losses":2,"wins":10}
```

Semantic Canonicalization은 대응 Entity의 구조 및 전체 Attribute 값과 해당 Scope/Metadata의 논리적 보존을 요구한다. Byte-level Canonical Serialization은 그보다 구체적인 Byte 단위 정규 인코딩 계약을 뜻한다. 초기에는 Byte-for-Byte 일치를 강제하지 않는다. Graph Hash, Fingerprint, signature 등 실제 요구가 생기면 Entity 및 Map key의 순서, 숫자 문자열, Unicode 표현 및 기타 인코딩 규칙을 별도 정의한다. Attribute List의 의미적 순서는 어떤 표현에서도 보존한다. 새로운 인코딩이 추상 모델의 동등성이나 Edge 내용 중복 기준을 바꾸어서는 안 된다.

<a id="sec-10-4"></a>
### 10.4. Full transformation, projection, delta

세 유형을 구분한다.

| 유형 | 수학적 의미 | 요구 조건 |
|---|---|---|
| Full transformation | $T_{ij}$ | 공통 지원 범위의 논리적 의미 보존 |
| Partial transformation | $\rho_j^{partial}\circ P_q\circ\mu_i$ | 선택된 정보와 그 scope를 보존 |
| Incremental transformation | 변경 명령 또는 상태 차이 $\Delta$ | 지정된 base revision에 정확히 적용 |

$\rho_j^{partial}$은 DP-30(제6.3~6.4절)에 따라 endpoint-closed Partial Graph 또는 명시적으로 구분되는 Partial View의 선택 정보와 범위를 표현하는 encoder이다. Partial Graph에는 원본 Graph의 정체성, Revision, scope 및 포함 Entity의 전체 정보를 보존한다. 누락된 끝점/Attribute를 정상 AGraph로 복원하거나, 부분 payload를 완전한 원본의 대체로 해석하지 않는다. 변경 연산 $o$가 양쪽 구현에서 지원될 경우 다음 의미적 계약을 테스트할 수 있다.

$$
T_{ij}(\delta_i(r,o))\approx_j\delta_j(T_{ij}(r),o),
$$

여기서 $r_1\approx_j r_2$는 $\mu_j(r_1)\equiv\mu_j(r_2)$를 의미한다. 동시 변경, 재전송, 순서 역전 또는 Revision 충돌을 처리하는 규칙은 후속 synchronization protocol의 역할이다. DP-32에 따라 같은 논리 Graph ID의 동기화와 독립 Graph의 ID Mapping/Merge를 구별한다(제4.4절). DP-31(제6.5절)에 따라 동일 Graph와 Revision, 조회 조건을 지원하는 완전한 표현 사이에서는 논리적 Query 결과의 값과 Entity/Edge/Path 의미가 일치해야 한다. 부분 표현에 대한 Query는 그 scope 및 결과 완전성 정보를 보존한다.

<a id="sec-10-4-1"></a>
#### 10.4.1. Payload kind and persistent checkpoint (agreed)

DP-33에 따라 교환 Envelope의 `payloadKind`는 Full Graph, Partial Graph, Partial View, Delta 및 Checkpoint를 명확하게 구분한다. Full/Partial/Incremental Transformation의 구분 위에 실제 전송 목적과 상태 복원의 계약을 명시적으로 정의한 것이다.

| Payload | Semantic contract |
|---|---|
| Full Graph | 특정 원본 Graph의 확정 Revision에 속한 전체 활성 Entity 및 관계/Attribute |
| Partial Graph | 원본·Revision·scope 및 포함 Entity의 전체 정보, Endpoint Closure 보존 |
| Partial View | 일부 Attribute 및 누락 관계 등을 명시하는 불완전 조회 정보; 정규 Graph와 구별 |
| Delta | 지정 원본 Graph 및 base Revision에 적용할 추가·수정·삭제 등 명시적 변경분 |
| Checkpoint | 전체 영속 상태 복원에 필요한 Graph ID, Revision, 활성 Graph 및 Schema/ID 이력 보장 상태 |

```mermaid
flowchart TB
    A["Graph interchange payload"] --> F["Full Graph: all active entities"]
    A --> P["Partial Graph: endpoint closed"]
    A --> V["Partial View: incomplete data"]
    A --> D["Delta: explicit changes + base revision"]
    A --> C["Checkpoint: full graph + schema + ID history + revision"]
    classDef full fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef part fill:#dcfce7,stroke:#15803d,color:#166534;
    classDef incomplete fill:#f1f5f9,stroke:#64748b,color:#334155;
    classDef delta fill:#fef3c7,stroke:#b45309,color:#78350f;
    classDef check fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;
    class F full;
    class P part;
    class V incomplete;
    class D delta;
    class C check;
```

*그림 74. Full Graph, 부분 Graph, View, Delta 및 Checkpoint의 교환 목적. 활성 Graph 정보만 가진 Full Graph와 ID 재사용 금지·Schema·Revision의 복원 정보를 포함한 Checkpoint를 구별한다.*

Checkpoint의 추상적인 구성 성분을 다음과 같이 나타낼 수 있다.

$$
K=(g,r,G,\Sigma,A),
$$

여기서 $g$는 Graph ID, $r$은 확정 Revision, $G$는 전체 활성 Graph 내용, $\Sigma$는 활성 Schema 계약 및 Version(없을 수도 있음), $A$는 DP-20의 과거 ID 할당 집합 또는 동일한 보장을 제공하는 상태이다. Schema 정의는 명시적으로 해석 가능해야 한다. 실제 Checkpoint가 ID 이력을 반드시 개별 Tombstone으로 직렬화해야 한다는 뜻은 아니다. 지원하는 생성기 및 할당 전략에 대해 이후 신규 ID의 재사용 금지를 보장해야 한다. 전체 활성 Entity 집합 $X\subseteq A$만 저장한 Full Graph를 그 자체로 과거 ID 이력을 보존하는 완전한 Checkpoint로 해석해서는 안 된다.

Partial Graph와 Partial View에는 원본 Graph ID, Revision, scope 및 조회 완전성 의미가 필요하다. 부분 payload의 누락을 삭제로 처리하지 않는다. Delta에도 적용할 원본 및 base Revision과 명시적 변경 연산이 필요하다 (DP-29/30/32). DP-38에서는 선언 지원 범위의 History 재구성 및 장애 복구에 필요한 Checkpoint와 확정 Delta의 의미를 정의한다(제16절). 변경분의 문법, 충돌, 재전송, Checkpoint 복원 및 동시성 제어 방식은 후속 Protocol에서 정의한다.

<a id="sec-11"></a>
## 11. Example: GetRankPoint

다음은 실제 GetRankPoint 데이터가 아니라 일반화된 구조의 동작을 설명하기 위한 가상 예시이다. 복식까지 자연스럽게 확장할 수 있도록 경기의 두 끝점을 Player 대신 Team Entity로 표현해 보자.

$$
V=\{p_A,p_B,u_A,u_B,l\},
$$

여기서 $p_A,p_B$는 Player, $u_A,u_B$는 Team, $l$은 League이다.

$$
E=\{j_A,j_B,m_1,m_2,c\}.
$$

관계는 다음과 같다.

| Entity | Source | Destination | type |
|---|---|---|---|
| $j_A$ | $p_A$ | $u_A$ | TeamMembership |
| $j_B$ | $p_B$ | $u_B$ | TeamMembership |
| $m_1$ | $u_A$ | $u_B$ | Match |
| $m_2$ | $u_A$ | $u_B$ | Match |
| $c$ | $l$ | $m_1$ | IncludesMatch |

$m_1,m_2$는 동일 팀끼리 치른 서로 다른 경기(서로 다른 score 또는 다른 경기 Attribute를 갖는 병렬 Edge)이다. $c$는 League라는 Vertex와 Match라는 Edge를 연결한다. 이 모델에서 $\deg^-(m_1)=1$이고 $\deg^+(u_A)=2$이다. League에서 $m_1$에 도달한 후 팀으로 이동하려면 추가적인 incidence 탐색 규칙을 적용할 필요가 있다.

여기서 Edge의 방향 $u_A\to u_B$는 설명상의 참가 팀 배치 순서를 의미하며 승패를 뜻하지 않는다. 승자나 score는 Attribute로 관리하고, 도메인 규칙에서 일관성을 검증할 수 있다.

<a id="sec-11-1"></a>
### 11.1. Candidate canonical fragment

다음 JSON은 DP-33의 Canonical Representation을 보여 주는 예시로, 위 Graph 전체가 아닌 endpoint-closed Partial Graph이다. `formatVersion`, `payloadKind`, `scope` 등의 필드 이름 및 정확한 문법은 아직 후속 사양 대상이다. 원본의 모든 Entity를 포함하는 Full Graph 또는 Checkpoint로 해석해서는 안 된다.

```json
{
  "format": "agraph-json",
  "formatVersion": "1.0",
  "valueProfile": "portable-v1",
  "graphId": "G001",
  "revision": "1024",
  "payloadKind": "partialGraph",
  "domainSchema": null,
  "scope": {"selection": "league:L and selected matches"},
  "entities": [
    {"id": "team:A", "kind": "vertex", "attrs": {"type": "Team"}},
    {"id": "team:B", "kind": "vertex", "attrs": {"type": "Team"}},
    {"id": "league:L", "kind": "vertex", "attrs": {"type": "League"}},
    {
      "id": "match:M1", "kind": "edge",
      "src": "team:A", "dst": "team:B",
      "attrs": {"type": "Match", "score": "6-4, 6-3"}
    },
    {
      "id": "match:M2", "kind": "edge",
      "src": "team:A", "dst": "team:B",
      "attrs": {"type": "Match", "score": "4-6, 6-4, 7-5"}
    },
    {
      "id": "relation:C1", "kind": "edge",
      "src": "league:L", "dst": "match:M1",
      "attrs": {"type": "IncludesMatch"}
    }
  ]
}
```

여기서 `team:`, `match:` 등의 이름은 logical namespace의 일례이다. 실제 데이터와 개인정보는 포함하지 않았다.

<a id="sec-11-2"></a>
### 11.2. MongoDB and memory mapping illustration

MongoDB에서는 각 Entity를 한 document로 저장하는 전략을 우선 검토할 수 있다. DP-35에 따라 단일 `entities` Collection에서 Vertex와 Edge를 함께 관리하는 방법 C 및 `vertices`/`edges` Collection에 분리 저장하는 방법 B를 모두 허용한다. 각 Entity document와 Graph-local 공통 Identity는 두 경우 동등하게 유지한다. 상세 비교는 제13.4절을 참조한다.

| Logical element | JavaScript memory candidate | Python memory candidate | MongoDB document candidate |
|---|---|---|---|
| Entity identity | Map key | dict key | _id or compound unique key |
| Entity kind | kind | kind / class | kind |
| Attributes | object / Map | dict / AttrDict | embedded document |
| Source and destination | logical IDs | logical IDs | src, dst |
| Forward/backward adjacency | derived maps | derived indexes | query indexes |

이 표는 목표 아키텍처의 후보이며 현재 Python 구현이 모든 필드를 갖고 있다는 뜻은 아니다. Source와 Destination 쌍만으로 Unique 제약을 적용해서는 안 된다. DP-18의 내용 유일성은 전체 Attribute의 의미적 동등성에 맞게 검증해야 하며, DB/메모리별 구체적 검사와 인덱스 전략은 추후 설계한다. MongoDB에서는 Graph 범위, ID 충돌 방지, 여러 Graph의 저장, 샤딩, 인덱스, partial retrieval, consistency를 고려하여 실제 Adapter를 설계한다.

```mermaid
flowchart TB
    subgraph M["graphs Collection"]
      G1["G001: revision 1024"]
      G2["G002: revision 2018"]
    end
    subgraph E["entities Collection"]
      P1["G001 / P001 / vertex"]
      C1["G001 / C001 / vertex"]
      E1["G001 / E001 / edge"]
      P2["G002 / P001 / vertex"]
    end
    G1 -. scope .-> P1
    G1 -. scope .-> C1
    G1 -. scope .-> E1
    G2 -. scope .-> P2
    classDef first fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef second fill:#dcfce7,stroke:#15803d,color:#166534;
    class G1,P1,C1,E1 first;
    class G2,P2 second;
```

*그림 75. MongoDB의 물리적 저장 후보. graphs Collection은 Graph ID와 Revision 등 Metadata를 관리하고 entities Collection은 Graph ID와 Entity ID의 조합으로 Entity를 식별한다. 서로 다른 Graph에 같은 local ID P001이 존재할 수 있다(DP-32). 점선은 저장 레코드의 범위 대응이며 논리적 Entity 관계 Edge가 아니다.*

Canonical `entities` 배열을 MongoDB의 한 document로 저장할 필요는 없다. 두 Collection 분할은 설명용 Adapter 후보이며 구체적인 물리 Schema를 이번에 확정한 것은 아니다. `graphId`와 각 `id`를 함께 고려하는 유일 키를 사용할 수 있고, Python `dict`, JavaScript `Map`, MongoDB document 사이의 직접 변환도 공통 의미·값 계약을 지키면 된다. Checkpoint에 필요한 Schema와 ID 이력 상태의 실제 저장 방법은 별도 설계한다. DP-33에 따라 Runtime 고유의 자료구조와 공통 Interchange Format은 구별한다.

<a id="sec-12"></a>
## 12. AGraph API Contract and Conformance (agreed)

**DP-34 / D-18 (agreed).** AGraph의 모든 구현은 언어와 저장소에 독립적인 공통 연산 계약(Operational Contract)을 만족해야 한다. 지원하는 각 연산의 전제조건, 성공 후 조건, 관찰 가능한 결과 및 실패 의미를 명시한다. 논리적 변경은 무결성 검증을 우회할 수 없으며, 선언한 Profile과 Capability에 대한 공통 Conformance Test로 검증한다. 기존 응용의 계산 및 도메인 정확성은 별도의 Regression Test로 검증한다. API 및 구조의 하위 호환성은 DP-16에 따라 선택 사항이며 테스트 호출부 수정이 가능하다.

<a id="sec-12-1"></a>
### 12.1. Common API Contract

추상 AGraph Model은 무엇이 유효한 Graph인지를 정의한다. API Contract는 그 Graph에서 어떤 연산을 수행할 수 있으며 어떤 결과를 보장하는지를 정의한다. Canonical Representation(DP-33)은 서로 다른 구현 간의 데이터 교환과 결과 비교를 가능하게 한다. Language Binding(Python/JavaScript의 메서드, 반환 객체, 예외 등) 및 Storage Adapter, HTTP/네트워크 Protocol은 이러한 논리 계약의 구체적 구현이다.

```mermaid
flowchart TD
  M["AGraph Formal Model<br/>DP-01 to DP-33"] --> A["Common API Contract<br/>Operations, Preconditions, Results"]
  A --> P["Python"]
  A --> J["JavaScript"]
  A --> D["MongoDB Adapter"]
  P --> T["Common Conformance Tests"]
  J --> T
  D --> T
  classDef model fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef api fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class M,T model;
  class A,P,J,D api;
```

*그림 76. 하나의 Formal Model과 API Contract를 다양한 언어 및 저장 Adapter에서 구현하고 공통 Conformance Test로 검증한다. MongoDB Adapter는 DB의 고유 API를 AGraph의 논리적 연산 계약에 연결하는 구현이다.*

| Contract element | Requirement |
|---|---|
| Entity, Identity, Attribute, Relationship | 공통 추상 정의와 값 의미를 보존 |
| Operation semantics, Preconditions, Postconditions | 지원 범위 및 같은 조건에서 동일한 논리 의미 |
| Errors and result semantics | 관찰 가능한 성공/실패, 조회 결과와 무결성 보장 |
| Method naming | 가능한 한 일관되게 유지하되 언어별 관례와 명세 중심의 API 재설계 허용 |
| Classes, memory representation, indexes, algorithms | 구현별로 선택 가능 |
| Synchronous / asynchronous execution, transport | 의미를 보존하는 한 구현별로 선택 가능 |

따라서 "같은 API"는 언어의 함수 이름과 Signature, 반환 객체 또는 저장 자료구조까지 획일화한다는 의미가 아니다. 다만 지원하는 동일 연산을 동일 논리 상태와 동일 옵션에서 실행하면 계약에 부합하는 관찰 가능 결과가 나와야 한다. 기존 API와 신규 계약의 충돌을 숨겨서 해결하지 않는다.

<a id="sec-12-2"></a>
### 12.2. Formal operational contract

연산 명세 $o$에 대해 입력 공간을 $I_o$, 결과 공간을 $R_o$, 유효한 확정 상태의 공간을 $\mathcal S$라 하자. 제8.1절의 부분함수 $\delta$와 달리 다음의 실행 계약은 성공과 확정된 Reject를 모두 결과로 나타낸다.

$$
\operatorname{Exec}_o:\mathcal S\times I_o
\longrightarrow \mathcal S\times R_o.
$$

각 연산에는 전제조건 $\operatorname{Pre}_o(S,i)$, 성공 후 조건 $\operatorname{Post}_o(S,i,S',r)$ 및 실패 의미를 정의한다. 제8.7절의 확정 상태와 후보 상태, 실제 할당 이력, 활성 Schema, Revision의 구별을 유지한다. 다른 Transaction의 변경이 없는 확정된 결과의 단순 모형은 다음과 같다.

$$
\operatorname{Exec}_o(S,i)=
\begin{cases}
(S',r_{\rm success}), & \text{accepted},\\
(S,r_{\rm error}), & \text{rejected}.
\end{cases}
$$

성공하면 해당 전제조건과 사후조건을 만족하고 적용 가능한 공리와 Schema를 보존한다. 확정된 실패는 해당 연산의 변경을 Publish하지 않으며 이전에 확정된 ID 이력을 훼손하지 않는다. 미확정 후보에서만 예약된 ID나 생성기 내부 상태는 제8.7.2절의 후속 정책에 따른다. 동시 실행에서 다른 Transaction의 확정 결과를 원래 상태로 Rollback하는 것은 이 계약에 포함하지 않는다. 통신 실패로 Commit 여부가 확인되지 않은 상황은 확정된 Reject와 별개이다.

읽기 전용 Query의 경우 $\operatorname{Exec}_q(S,i)=(S,r_q)$이며, Query의 결과 구조, 순서 보장, scope 및 완전성은 제6.5절의 계약을 적용한다. 명시적 Transaction 내부에서는 개별 후보 연산의 전제조건, Core 공리 및 최종 Schema 검증의 경계를 DP-29와 같이 유지한다.

**API operation families (candidate names).** 다음 이름은 공통 연산의 의미를 분류하기 위한 예시이고 구체적 Language Binding은 미확정이다. 모든 기능의 즉시 구현을 요구하지 않는다.

| Operation family | Candidate API |
|---|---|
| Entity creation / retrieval | `addVertex`, `addEdge`, `getEntity`, `containsEntity` |
| Attributes | `setAttribute`, `removeAttribute` |
| Structural mutation / deletion | `reconnectEdge`, `changeType`, `removeEntity` |
| Query / traversal | `selectEntities`, `outEdges`, `inEdges`, `neighbors`, `traverse`, `findPaths` |
| Validation | `validate` |
| Transaction | `beginTransaction`, `commit`, `rollback` |
| Partial Graph | `extractSubgraph` |
| Equality | `equals`, `isIsomorphic` |
| Merge | `mergeEdges`, `mergeGraphs` |
| Schema management | `activateSchema`, `migrateSchema` |
| Serialization | `serialize`, `deserialize` |

예를 들어 `AddEdge(id, source, destination, attributes)`의 전제조건은 기존 할당 이력에 없는 ID, 두 끝점의 존재, 선언된 Value/Structural Profile 준수 및 다른 Edge와의 내용 중복 부재이다. $e$의 내용을 $(s(e),t(e),a(e))$로 나타낼 때 새 Edge의 유일성 조건은 다음과 같다.

$$
\nexists f\in E:\quad
s(f)=s(e)\land t(f)=t(e)
\land a(f)\equiv_{\mathcal M}a(e).
$$

성공 후에는 $V'=V$, $E'=E\cup\{e\}$이고 기존 Entity의 ID/Attribute 및 기존 관계는 보존된다. FE/BE와 관련된 파생 Index는 새 관계를 반영한다(DP-10). 적용 Schema 및 Cardinality는 단독 연산 확정 또는 명시적 Transaction의 최종 Commit에서 만족해야 한다(DP-29).

```mermaid
flowchart LR
  A(("A")) -->|"e1: weight = 10 (existing)"| B(("B"))
  A -. "e2: weight = 10.0 (Reject)" .-> B
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class A,B vertex;
  linkStyle 1 stroke:#dc2626,stroke-width:2px,stroke-dasharray:5 4;
```

*그림 77. 동일 끝점 A, B의 기존 Edge e1과 Attribute weight=10을 보존한다. 수치적으로 동등한 weight=10.0을 갖는 새 Edge e2는 모든 구현에서 DP-18/19/23에 따라 Reject한다.*

<a id="sec-12-3"></a>
### 12.3. Error contract and outcome semantics

공통 논리 오류 유형은 구현별 오류 전달 방식과 구별한다. Python Exception, JavaScript Error 또는 비동기 Result, HTTP 오류 응답은 해당 계약에 대응시킬 수 있다. 사람이 읽는 오류 메시지나 예외 클래스 이름까지 동일할 필요는 없다. 아래 이름은 향후 표준 Error Code 후보이며 정확한 이름, 다중 위반 시 우선순위 및 상세 필드, HTTP Mapping은 별도 API 사양에서 결정한다.

| Candidate Error Code | Meaning |
|---|---|
| ENTITY_NOT_FOUND | 대상 Entity가 존재하지 않음 |
| DUPLICATE_ENTITY_ID | 현재 존재하는 ID 중복 |
| ENTITY_ID_REUSED | 삭제된 Entity의 ID 재사용 |
| DUPLICATE_EDGE | 동일한 내용의 Edge 존재 |
| INVALID_ENDPOINT | 유효하지 않은 Source/Destination |
| INVALID_ATTRIBUTE_VALUE | 허용하지 않는 Attribute 값 |
| SCHEMA_VIOLATION | 선언된 Schema 위반 |
| CARDINALITY_VIOLATION | 선언된 관계 수 제약 위반 |
| REVISION_CONFLICT | 명시된 Revision 충돌 정책에 따른 충돌 |
| UNSUPPORTED_FEATURE | 선언된 지원 범위를 벗어남 |

비지원 입력이나 기능은 조용히 변환, 삭제 또는 부분 적용하지 말고 명시적인 오류로 처리한다. 같은 조건의 단일 위반에 대해서는 의미가 일치해야 하고, 여러 위반의 동시 발생에 대해서는 정의된 오류 우선순위 또는 허용 오류 집합을 따른다(정확한 정책은 후속 사양).

| Outcome | Interpretation |
|---|---|
| Rejected | 해당 변경의 실패가 확정되어 Publish하지 않음 |
| Validation Unknown | Partial Graph 및 View의 정보 부족으로 적합성 판단 불가 |
| Commit outcome unknown | 예: 요청 전달 후 네트워크 단절로 실제 Commit 결과 미확인 |

Validation Unknown은 오류로 인한 확정 Reject 또는 확정 성공과 다르며 DP-30에 따른다. Commit outcome unknown을 임의로 성공 또는 Rollback으로 보고하지 않는다. 실제 결과 조회, 재시도 및 중복 실행 방지 Protocol은 제8.7.2절의 후속 설계 사항이다.

<a id="sec-12-4"></a>
### 12.4. Controlled mutation and invariant protection

신규 정규 AGraph에서는 논리적 변경이 무결성 검증을 우회할 수 없어야 한다. 예를 들어 다음과 같은 mutable reference를 통해 직접 Attribute를 수정하면 문제가 발생할 수 있다.

```python
edge = graph.getEntity("e1")
edge.attrs["weight"] = 20
```

다른 Edge와 내용이 중복되거나 Schema를 위반할 수 있고, FE/BE 등 파생 Index의 일관성, DB 저장 및 Revision 갱신이 보장되지 않을 수 있다. List/Map 내부의 값을 변경하거나 외부 mutable container를 등록한 뒤 변경하는 경우도 동일하다. 관리되는 변경 연산의 예는 `graph.setAttribute("e1", "weight", 20)`이다.

```mermaid
flowchart TB
  subgraph U["Unmanaged mutation (not conformant)"]
    U1["Application"] --> U2["Direct mutable Attribute"]
    U2 --> U3["Bypass validation / indexes / persistence"]
  end
  subgraph M["Managed mutation"]
    M1["Application"] --> M2["Graph or Entity mutation API"]
    M2 --> M3["Validate identity, duplicates, schema"]
    M3 --> M4["Atomic commit / consistent indexes"]
  end
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  class U2,U3 bad;
  class M2,M3,M4 good;
```

*그림 78. 검증을 우회하는 직접 Attribute 변경과 관리되는 Mutation API 비교. Entity 객체의 메서드나 관리되는 property도 동일한 검증과 Transaction 경계를 준수하면 사용할 수 있다.*

이는 모든 구현이 불변 객체를 사용하거나 Graph에만 변경 메서드를 둬야 한다는 의미가 아니다. Detached copy, read-only view, managed mutation/proxy 또는 Transaction 내부의 관리 대상 객체 등은 구현 후보이다. 읽기 전용 반환값이나 등록 전 입력 객체의 참조를 변경해도 확정 Graph를 검증 없이 바꿀 수 없어야 한다. 변경 연산의 validation timing은 DP-29를 따르고, 정체성 불변성과 Type 변경 규칙을 우회하지 않는다. 기존 SOCS의 직접 변경 인터페이스는 새 무결성 계약에 맞춰 변경하고 관련 호출부와 테스트를 수정할 수 있다. 도메인 계산 정확성은 회귀 검증한다. 구현 기술, 객체 반환/복사 비용과 Legacy 지원 범위는 별도 결정 대상이다.

<a id="sec-12-5"></a>
### 12.5. Cross-implementation conformance

Conformance는 구현이 선언된 Specification과 지원 범위를 만족하는 성질이다. Python(P), JavaScript(J), MongoDB Adapter(M)에 동일한 논리적 초기 상태 $S_0$와 순서 있는 연산열 $T=(o_1,\ldots,o_n)$을 제공하자. 지원 Profile, 활성 Schema, 입력 ID, 옵션, 권한 및 동시 실행 조건을 일치시킨다.

$$
S_P=\delta_P^*(S_0,T),\qquad
S_J=\delta_J^*(S_0,T),\qquad
S_M=\delta_M^*(S_0,T).
$$

여기서 $\delta_i^*$는 명세에 따라 각 연산을 실행하고 확정된 상태 및 결과의 열을 기록하는 논리적 실행을 나타내며, 위 $S_i$는 그 최종 확정 상태를 가리킨다. 동일한 결정적 실행의 논리 상태 보존 요구는 다음과 같다.

$$
\boxed{S_P\equiv S_J\equiv S_M.}
$$

동등성은 DP-32의 ID-preserving content equality와 해당 Graph identity, Schema, Revision 및 ID 이력 보장을 포함한 연산별 관찰 계약(DP-33)을 의미한다. 독립 구현이 생성한 내부 Revision token이나 UUID 문자열 자체를 무조건 동일하게 요구하지 않는다. 비교 Fixture는 명시적인 Graph/Entity ID와 통제된 입력 또는 명시된 ID 대응을 사용하고, 생성기 테스트에서는 값 자체보다 유일성, 불변성 및 관계를 검사한다.

최종 상태가 같더라도 잘못된 중간 결과나 실패 후 부분 적용을 숨길 수 있으므로 각 연산의 성공/실패 유형, 반환 결과, Query의 scope와 completeness, 확정 상태와 무결성도 비교한다. 정렬 보장이 없는 집합은 순서를 무시하고 보장된 List, Walk/Path의 순서 및 Edge ID를 보존한다. 명세가 둘 이상의 적합한 결과를 허용하는 경우에는 그 허용 결과 집합의 원소인지 검증하고, 서로 다른 허용 결과를 임의로 실패로 판정하지 않는다. 동시 실행은 각 허용 실행 이력과 원자성/충돌 정책을 검증한다. Canonical JSON의 바이트 동일성이 아니라 논리적 의미를 비교한다(DP-33).

<a id="sec-12-6"></a>
### 12.6. Common fixtures and test runners

언어 독립 Test Fixture를 AGraph Repository에 보관한다. Fixture는 초기 논리 상태(필요 시 Checkpoint의 Schema/ID 이력 포함), 적용 Profile, 연산열, 각 연산의 기대 결과 또는 허용 결과 집합, 기대 상태 및 검증 공리를 표현한다. 각 구현의 Test Runner가 공통 연산을 해당 API에 Mapping하고 관찰 결과를 비교한다. Python과 JavaScript 테스트 코드가 동일할 필요는 없지만 같은 Fixture와 같은 기대 계약을 공유한다.

```mermaid
flowchart TD
  F["Common Test Fixture (JSON)<br/>Initial Graph + Operations + Expected"]
  F --> P["Python runner"]
  F --> J["JavaScript runner"]
  F --> M["MongoDB adapter runner"]
  P --> RP["Observed result"]
  J --> RJ["Observed result"]
  M --> RM["Observed result"]
  RP --> V["Semantic comparison<br/>Expected contract and observed trace"]
  RJ --> V
  RM --> V
  V --> T["PASS / FAIL"]
  classDef api fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  class F,P,J,M api;
  class V,T good;
```

*그림 79. 공통 JSON Test Fixture를 각각의 Runner가 실행하여 연산별 관찰 결과와 기대 계약을 비교한다. 실제 MongoDB 기능의 적합성 테스트는 선언된 Adapter와 해당 저장소 환경에서 수행한다.*

아래는 그림 77과 동일한 Duplicate Edge 검증 Fixture의 간단한 JSON 예시이다. 초기 상태는 명시적 ID를 사용하는 비어 있는 untyped Portable Graph이고 각 요청은 단독 원자 연산이다. 마지막 AddEdge는 실패하므로 e1의 전체 내용 및 기존 Vertex들이 보존되어야 한다. 실제 Fixture의 필드 이름, 상태/결과 record의 문법이나 Error Code 이름을 확정하는 것은 아니다.

```json
{
  "testId": "duplicate-edge-001",
  "initialState": "empty-untyped-portable-graph",
  "operations": [
    {"op": "addVertex", "id": "A"},
    {"op": "addVertex", "id": "B"},
    {
      "op": "addEdge", "id": "e1",
      "source": "A", "destination": "B",
      "attributes": {"weight": 10}
    },
    {
      "op": "addEdge", "id": "e2",
      "source": "A", "destination": "B",
      "attributes": {"weight": 10.0},
      "expectedError": "DUPLICATE_EDGE"
    }
  ],
  "expected": {
    "vertexCount": 2,
    "edgeCount": 1,
    "edgeIds": ["e1"]
  }
}
```

위 축약 예시에서 expectedError 없는 연산은 성공을 기대한다. 실제 Conformance Test는 개수뿐 아니라 e1의 ID, 끝점 A/B, 전체 Attribute, Vertex 내용, 실패 전후의 확정 상태를 비교한다. API 언어별 이름은 Runner가 연결한다. 제12.8절에 누적 정의한 검증 시나리오를 실행 가능한 공통 Fixture로 발전시킨다.

<a id="sec-12-7"></a>
### 12.7. Capability declarations and regression validation

모든 구현이 추상 모델의 모든 기능을 당장 제공할 필요는 없다. Structural Profile, Value Profile, 선택적 Schema 및 지원 Operation/Capability를 서로 구별한다. 구현은 선언한 범위에 대해 해당 공리와 모든 적용 가능한 Conformance Test를 만족해야 한다. 지원하지 않는 기능은 그 사실을 명시하고 요청을 Reject하며 정규 모델의 불변식을 약화하지 않는다. Legacy 호환 표현이 정규 AGraph의 공리와 충돌하면 호환 표현임을 구별한다.

| Profile / capability | Scope |
|---|---|
| Vertex-only | Vertex만 Edge 끝점으로 허용; Vertex-only 알고리즘 지원 |
| Initial General / General | 네 끝점 조합; 초기에는 Edge 참조 의존 DAG, 전체 General에서는 참조 cycle 허용 |
| Portable / Runtime Values | 공통 의미의 값 또는 명시적 런타임 확장 |
| Typed Schema, Transactions | 선언된 Schema 및 지원 복합 연산 |
| Persistence, Partial Graph | 영속 복원/ID 이력 보장, 또는 scope/closure 보존 조회 |
| Additional capabilities | Merge, schema migration, traversal, isomorphism 등 필요한 지원 범위를 선언 |

아직 구현하지 않은 기능의 테스트를 성공으로 보고하지 않는다. 명시적으로 비지원(N/A)과 실제 PASS/FAIL을 구별하며, 지원한다고 선언한 기능의 테스트는 누락하지 않는다. Capability를 선언하는 정확한 인터페이스, 지원 필수/선택 연산 목록 및 버전 호환성은 별도 API 사양의 설계 항목이다.

```mermaid
flowchart TB
 I["Refactored / redesigned implementation"]
 I --> R["SOCS domain regression<br/>Adapted tests and examples<br/>Verify simulation, paths, optimization"]
 I --> C["AGraph conformance<br/>Declared profiles and contracts"]
 R --> G{"Both applicable validations pass?"}
 C --> G
 G -->|Yes| OK["Accept integration"]
 G -->|No| N["Fix and retest"]
```

*그림 80. 회귀 검증은 개정된 API를 사용해 기존 시뮬레이션·경로·최적화의 계산 정확성을 확인한다. 선언 기능에 대한 신규 적합성 검증과 독립적으로 수행하며 두 검증을 통과해야 통합을 완료한다.*

기존 메서드 이름, 반환 타입, 직접 참조, 예외 및 호출 순서는 새 계약에 맞게 변경할 수 있다. Regression Test의 호출 방식과 Fixture를 수정할 수 있지만 계산·업무 정확성 기대값을 임의 변경하지 않는다. 기존 비적합 동작의 기대값 변경은 명세 및 명시적 Migration에 근거하여 사유를 기록한다. 실제 코드와 테스트의 baseline 확보 및 실행은 후속 작업이다.

공통 사양/Fixture와 구현을 동일 Repository에서 관리하는 예시는 다음과 같다. 이 구조는 제안된 Repository Layout이며 기존 Repository를 지금 변경하지 않는다.

```text
agraph/
  spec/
    FORMAL_MODEL.md
    DESIGN_PRINCIPLES.md
    API_CONTRACT.md
    INTERCHANGE_FORMAT.md
  javascript/
  python/
  persistence/
    mongodb/
    relational/
  tests/
    fixtures/
      identity/       edges/          attributes/
      deletion/       transactions/   queries/
      serialization/
    conformance/
      python/         javascript/     mongodb/
```

<a id="sec-12-8"></a>
### 12.8. Conformance scenario register

다음은 지금까지 합의한 요구사항의 누적 검증 시나리오이다. 아래는 v1.0의 검증 시나리오 목록이지 실행된 테스트 결과가 아니다. 구체적인 Test Fixture 및 실행기는 후속 구현 대상이다.

| Test ID | Test objective | Expected result |
|---|---|---|
| C-01 | 동일 Graph 내 Vertex/Edge ID 충돌 | 중복 Entity 거부 |
| C-02 | Namespace가 다른 동일 local ID | 두 Entity 모두 보존 |
| C-03 | 두 팀의 Attribute가 다른 병렬 경기 | 서로 다른 두 Edge와 속성 보존 |
| C-04 | Vertex/Edge의 네 가지 연결 조합 | General Profile에서 ID와 끝점 참조 보존 |
| C-05 | Edge source/target integrity | complete graph에 존재하지 않는 끝점 거부 |
| C-06 | null vs absent, list order, typed number | DP-14 및 DP-23의 값 의미 보존 |
| C-07 | JS→Canonical→Python→Canonical→JS | ID-preserving equivalence |
| C-08 | Python→MongoDB→Python | ID-preserving equivalence |
| C-09 | DB→Python→JS와 DB→JS 의미 비교 | 지원 범위 내 경로 독립성 |
| C-10 | Projection and partial graph | 선택한 scope만 보존하며 누락을 전체 삭제로 해석하지 않음 |
| C-11 | Default deletion dependency closure | 기본 Cascade; 최소 구조적 삭제 집합 제거 |
| C-12 | Two clients update same revision | 정의된 충돌 처리 또는 명시적 실패 |
| C-13 | Storage migration without rekeying | logical IDs와 끝점 보존 |
| C-14 | SOCS domain regression and adapted examples | API/반환 타입/예외 변경 및 사례 호출부 수정 허용; 기준 DEVS/시뮬레이션 및 최적화 계산 정확성 검증, 기대 결과 임의 완화 금지 |
| C-15 | Vertex-only profile | 기존 호출은 Vertex 끝점만 허용하며 새 Edge 끝점 입력을 명시적으로 거부 |
| C-16 | Legacy Vertex/Edge ID collision | 충돌 없는 ID 대응 및 기존 참조 보존 |
| C-17 | Vertex Self-loop, directed cycle | 기존 순환 및 Self-loop 동작 보존 |
| C-18 | Non-cyclic Edge dependency; loop on another Edge | ID와 끝점 보존; 정상 생성 및 변환 |
| C-19 | Self-reference and circular edge dependency | 초기 구현에서 명시적으로 거부; 추상 모델에서는 유효 |
| C-20 | 동일 끝점 및 동등한 전체 Attribute | 다른 ID로 중복 등록 불가 |
| C-21 | Update creates duplicate edge content | Reject; 이전 Graph 및 참조 상태 보존 |
| C-22 | Explicit edge merge | 명시적 요청과 무결성 검증; 암묵적 병합 없음 |
| C-23 | Legacy identical edges | 사용 사례 조사; 신규 중복 Reject에 맞춘 명시적 Migration/호출부 수정 및 도메인 정확성 검증 |
| C-24 | Entity ID immutability | Attribute/끝점/물리적 저장 위치 변경 후 동일 ID 유지 |
| C-25 | Deleted or merged ID reuse | 새 Entity에 과거 ID 할당 시 거부 |
| C-26 | Persistent ID non-reuse | 재시작 및 Migration 이후에도 과거 ID 재사용 불가 |
| C-27 | Graph merge and ID mapping | 원본 ID 유지; 대상 ID 공간 및 이력에 충돌 없음 |
| C-28 | Legacy ID lifecycle | 삭제 후 재등록 및 Snapshot/Restore의 신규 공리·명시적 변환 및 계산 정확성 검증 |
| C-29 | Candidate generator collision | 활성 또는 삭제 ID 후보 충돌 시 신규 할당 거부 또는 안전한 재생성 |
| C-30 | Concurrent ID allocation | 동일 Graph의 동일 ID에 대해 하나의 신규 할당만 성공 |
| C-31 | Edge-to-Edge cascade | 참조하는 모든 Edge 재귀 삭제; 나머지 끝점 보존 |
| C-32 | Cascade with ordinary loops and cycles | 방문 ID 중복 없이 종료; 직접 참조하지 않는 Entity 보존 |
| C-33 | Cascade in cyclic Edge references | 추상 모델의 최소 closure 검증; 실제 cyclic profile 구현 시 검증 |
| C-34 | Atomic cascade and concurrent changes | 완전 commit 또는 기존 상태 유지; 최신 참조 검증 |
| C-35 | Cascade followed by ID allocation | 제거한 모든 Entity ID 재사용 거부 |
| C-36 | Numeric equality across storage types | 10과 10.0 동일; 1과 true, 숫자와 문자열은 상이 |
| C-37 | Safe integer and floating-point limits | 안전 정수 경계 보존; 허용 범위 벗어난 정수 또는 비유한 기본 Portable 값 거부 |
| C-38 | Recursive attribute equality | List 순서 보존, Map key 순서 무시, 중첩 숫자 동등성 |
| C-39 | DateTime portability | UTC 밀리초 시점 보존; 모호한 시간과 무단 정밀도 손실 거부 |
| C-40 | Duplicate edge with different numeric representation | cost 10과 cost 10.0을 갖는 동일 끝점 Edge의 중복 등록 및 변경 거부 |
| C-41 | Runtime-only attribute conversion | 지원 codec, 명시적 projection 또는 오류; 암묵적 데이터 손실 없음 |
| C-42 | Explicit relationship creation | 관계를 Source/Destination 및 독립 Attribute를 갖는 Edge로만 등록 |
| C-43 | Logical reference in Attribute or nested value | 명시적 논리적 Entity 참조 Attribute 거부; Edge로 표현 |
| C-44 | Scalar equal to an Entity ID | 문자열·숫자 데이터 값 보존; 자동 관계 해석 또는 삭제 전파 없음 |
| C-45 | ID mapping and structural isomorphism | Entity ID 및 Edge 끝점 매핑; Attribute 값 동등성 보존 |
| C-46 | Legacy foreign-key/reference migration | 명시적 규칙으로 Edge 변환; 원본 논리 의미 및 응용 계산 정확성 검증 |
| C-47 | Untyped core and opt-in typed profile | Core에서 Type 없는 Entity 허용; 선택적 Schema/Type 및 SOCS 계산 정확성 검증 |
| C-48 | Type-as-Attribute and parallel edges | Type만 다른 Edge 허용, 같은 Type 및 전체 Attribute의 동등한 Edge 중복 Reject |
| C-49 | Attribute schema validation | 필수 key 누락, 잘못된 값 타입/범위는 Reject; 선언한 추가 key 및 null 정책 준수 |
| C-50 | Edge endpoint schema validation | 선언된 Source/Destination Kind/Type 조합만 허용; Edge 끝점도 표현 가능 |
| C-51 | Schema-constrained mutation | 허용된 Type/Attribute/끝점 변경이 Schema 또는 기존 Edge 유일성을 위반하면 Reject |
| C-52 | Cross-platform schema consistency | 동일한 Domain Schema 계약에서 Client, Server, 저장 계층의 의미적 검증 결과 일치; 부분 검증은 완전 검증과 구별 |
| C-53 | Typed representation transformation | Type Attribute 보존; 완전한 typed 계약과 버전의 의미 보존 |
| C-54 | Explicit valid ChangeType | 동일 ID, Kind와 전체 연결 관계를 보존하고 새 Type만 변경 |
| C-55 | Reclassification with attribute patch | 새 Type과 명시적으로 요청한 Attribute 변경을 하나의 원자 연산으로 적용 |
| C-56 | Invalid related edge schema | Vertex/Edge Type 변경에 따른 관련 Edge 끝점 Schema 위반 Reject; 기존 Graph 유지 |
| C-57 | Edge duplication by ChangeType | 변경 후 기존 Edge와 전체 내용이 동등하면 Reject; 자동 Merge 없음 |
| C-58 | Restricted type mutation and rollback | 응용 정책상 금지, 검증/commit 실패 시 기존 Type, 속성, 구조 보존; 자동 삭제·수정 없음 |
| C-59 | Typed entry point and legacy | Typed profile에서 검증 우회 불가; 비선언 일반 type Attribute의 의미 보호 및 API 개정 허용 |
| C-60 | Full graph validation at commit | 부분 Client에서 보이지 않는 관련 Edge 및 동시 변경을 최종 일관 상태에서 검증 |
| C-61 | Published schema version immutable | 발행 계약 직접 변경 불허; 새 Version 정의; 이전 계약 보존 |
| C-62 | Compatible schema activation | 데이터 변경 없이 전체 검증 통과 후 새 계약 활성화 |
| C-63 | Breaking schema but valid current graph | 실제 Graph가 새 계약을 만족하면 Migration 없이 활성화 가능 |
| C-64 | Invalid existing entities and edges | 새 계약 위반 시 활성화 Reject; 기존 Graph와 계약 유지; 자동 삭제/변환 금지 |
| C-65 | Atomic explicit schema migration | 명시적 Migration 결과와 새 Schema를 하나의 논리 commit으로 적용; 기존 ID 및 공리 준수 |
| C-66 | Migration/activation failure | 실패 시 이전 Schema 및 Graph, ID 이력 보존 |
| C-67 | Single active contract and consistent validation | 초기 Graph당 하나의 활성 Schema Version; 부분 Client 검증만으로 활성화 불가; 동시 변경 재검증 또는 충돌 |
| C-68 | Typed representation schema version | 활성 Domain Schema 계약을 교환 형식 Version과 구별하고 불변 정의의 검증 의미를 보존 |
| C-69 | Optional cardinality / direction | Schema에 미선언하면 0..*; Incoming과 Outgoing 독립 검증; Vertex 및 Edge 적용 |
| C-70 | Count mode and parallel edges | Edge count와 distinct 상대 Entity count 구별; Self-loop 방향별 한 번; Type별 필터링 |
| C-71 | Min/max and pair cardinality | 범위 경계 통과; 위반 Reject; 명시적 쌍별 multiplicity 제약 검증 |
| C-72 | Minimum and atomic creation | 여러 Edge 생성 포함 복합 연산의 최종 Graph를 검증; 미달 Commit Reject |
| C-73 | Cascade/cardinality conflict | 살아 있는 Entity의 Cardinality 위반 시 삭제 전체 Reject; 기존 Graph 보존 |
| C-74 | Reconnect/type change/merge | 관계 수에 영향을 주는 모든 변경 결과를 검증; 자동 보정 금지 |
| C-75 | Cardinality schema evolution | 새 Schema Version 및 전체 검증/명시적 Migration; 실패 시 이전 상태 유지 |
| C-76 | Authoritative concurrent validation | 부분 Client Graph로 전체 검증 확정 금지; 동시 Max 위반 방지; 충돌 Reject |
| C-77 | Successful atomic multi-operation | 하나의 Transaction에서 모든 후보 연산을 성공적으로 적용하고 유효한 최종 Graph를 한 번에 확정 |
| C-78 | Failed elementary operation / rollback | 중간 연산 실패 시 해당 Transaction의 변경 미확정; 기존 확정 상태와 확정 ID 이력 보존 |
| C-79 | Core-valid candidate | 중간 후보의 ID 중복, 누락 끝점, 금지된 Attribute 및 동일 Edge 중복 Reject; 개별 공리 우회 불가 |
| C-80 | Deferred domain validation | 일시적 Schema/Cardinality 미충족 후보는 허용; 최종 위반 시 전체 Reject; 단독 연산은 바로 전체 검증 |
| C-81 | Isolation and concurrent commit | 미확정 후보는 외부의 확정 Graph로 보이지 않음; 동시 변경으로 Max/ID 유일성 우회 금지 |
| C-82 | Cross-representation transaction | 같은 확정 Revision/Schema의 완전 표현은 의미 일치; 실패한 요청을 확정 변경으로 공개하지 않음 |
| C-83 | Correctness and scoped durability | SOCS 계산 정확성 회귀 검증; Memory-only와 영속 복구 계약 구분; 한 논리 Graph 내 원자성 |
| C-84 | Endpoint-closed partial graph | 선택 Edge의 양 끝점 재귀 포함; ID, Kind, 관계 및 전체 Attribute 그대로 보존 |
| C-85 | Minimum closure and fixed point | 포함, 단조성, 멱등성 및 최소성; Self-loop/이론적 참조 cycle에서 종료; DP-17 구현 범위 준수 |
| C-86 | No implicit neighborhood expansion | 선택 Edge 끝점 외 다른 Edge 자동 로드 금지; query-driven traversal과 구별 |
| C-87 | Partial View versus canonical Graph | 누락 끝점 또는 일부 Attribute의 결과는 View/오류; 가짜 Entity 및 누락 값의 임의 해석 금지 |
| C-88 | Domain constraint with incomplete information | Valid/Invalid/Unknown 구분; 동일 Revision의 관찰 하한 및 알려진 완전성; Unknown으로 Commit 승인 금지 |
| C-89 | Origin identity, revision and scope | 부분 표현의 출처, Revision 및 범위 명시; 누락 Entity/Edge를 삭제로 해석하거나 전체 교체하지 않음 |
| C-90 | Authorization and authoritative mutation | Closure로 비공개 정보 노출 금지; 권위 있는 상태의 Cascade/Schema/ID 검증; SOCS 선택 기능 독립 |
| C-91 | Read-only query / result types | 원본 Entity/관계/Attribute/Schema/ID 이력 변경 없음; scalar, Entity, Path, Graph, View 결과 의미 구별 |
| C-92 | Selection and type/value predicates | Vertex/Edge 공통 필터; 선택적 Type, Attribute 값 의미, 누락/Null/부분 정보 구별 |
| C-93 | Derived adjacency and distinct neighbors | F/B가 Source/Destination과 일치; Parallel Edge 각각 반환, Neighbor ID 중복 제거, Both Edge 집합 및 Self-loop 검증 |
| C-94 | Edge-to-Edge traversal / endpoint inspection | Edge Entity에 도달해도 그 자신의 Source/Destination으로 자동 이동하지 않음; 명시적 끝점 조회 |
| C-95 | Multi-hop reachability and filters | 정확한 k-hop과 최대 k-hop 구별; 방향, Edge Type/Attribute 필터 및 종료 조건 검증 |
| C-96 | Walk / trail / simple path identity | 반복 방문 정책, 통과 Edge ID 보존 및 Parallel Edge 경로 구분; 제한 없는 Walk 열거의 무한 가능성 고려 |
| C-97 | Composite GetRankPoint query | 가상 단식 Graph의 Forward/Backward PlayedIn 조합; 상대 B/C, 경기 수 2/1, Entity 중복 제거 |
| C-98 | Partial and cross-representation query | 동일 원본 Revision의 조회 의미 보존; 부분 결과의 scope/완전성, Closure 및 권한 검증; SOCS 경로 계산 정확성 검증 |
| C-99 | Persistent Graph identity | 같은 논리 Graph의 DB/Server/Client, 재시작 및 Migration에서 Graph/Entity ID 보존; 독립 Graph의 동일 local ID 구별 |
| C-100 | Identity vs. revision equality | 같은 g·다른 Revision은 같은 Graph이지만 다른 상태 식별; 다른 g·같은 Revision은 별개; Partial scope 구별 |
| C-101 | Content equality | 구조·ID·전체 Attribute 비교; 10/10.0 동등, List 순서 보존; Index/Cache/저장 순서 무시 |
| C-102 | Attribute-preserving isomorphism | 전단사, Kind, 모든 Edge 끝점 및 전체 Attribute 보존; 원본 ID 변경 없음 |
| C-103 | Independent graph merge mapping | 충돌 없는 ID 유지 가능; 명시적 Mapping, Edge-to-Edge 끝점 대응, 원본 불변 및 대상 할당 이력 검증 |
| C-104 | Reconciliation and duplicate relations | 이름/속성 일치 Vertex 자동 병합 금지; 명시적 동일성 판정, Edge 중복 및 미해결 값 충돌 Reject |
| C-105 | Atomic merge validation | 대상 Schema/Cardinality/ID/지원 Profile 최종 검증; 실패 시 기존 대상과 원본 상태 및 할당 이력 유지 |
| C-106 | Snapshot, fork and sync | Snapshot 원본/Revision 기록, 독립 Fork 새 Graph ID, Revision 충돌 Reject 기본 및 Partial 누락을 삭제로 해석 금지; SOCS 분기 계산 의미 검증 |
| C-107 | Canonical layer and JSON contract | 추상 모델/공통 Record/실제 인코딩 분리; 물리 자료구조 및 직접 최적화 경로와 무관하게 동일 의미 보존 |
| C-108 | Unified Entity Record and endpoint order | 공통 ID/Kind/Attribute, Vertex와 Edge 필드 구분, Edge-to-Edge 끝점 및 Entity 순서 독립 복원 |
| C-109 | Graph metadata and versions | Graph ID·Revision·활성 Schema/Version·Value Profile·Format Version 구별; 원본 ID 보존, Schema 자동 Migration 금지 |
| C-110 | Portable numeric and DateTime codec | 10/10.0 동등, 큰 Integer의 암묵 반올림 금지; 유한 Float64 round-trip 및 DateTime/String 구분; 비지원 값 Reject |
| C-111 | Tagged encoding / Map escape | 일반 사용자 Map과 타입 태그 구분, 중첩 데이터 및 key 보존, 모호하거나 지원하지 않는 인코딩 Reject |
| C-112 | Payload kinds and checkpoint | Full, Partial, View, Delta, Checkpoint 구분; 원본 Revision과 scope 및 Checkpoint의 ID 이력 보장; 누락을 삭제로 해석 금지 |
| C-113 | Deserialization validation | ID/끝점/Edge 내용/지원 Profile 및 적용 Schema 검증, Partial Unknown 구분, 파생 Index 재구성, 실패 시 미공개 |
| C-114 | Semantic versus byte equality | Map/Entity 순서 및 저장 표현과 독립적인 의미 보존; Attribute List 순서 유지, Byte 동일성 요구하지 않음 |
| C-115 | Adapter and legacy identity | MongoDB 물리 구조 변경에 의한 의미 손실 금지; Legacy ID 가역적 Encoding 및 충돌 방지; API 변경 허용 |
| C-116 | Common operation contract and language bindings | 같은 논리 상태/옵션의 지원 연산에서 전제조건·성공/실패·사후조건 및 관찰 결과의 의미 일치; 구현 API 및 물리 자료구조 자유 |
| C-117 | AddEdge contract / numeric equality | 동일 끝점/weight=10 및 10.0 중복 Reject, 기존 Edge 및 Vertex의 완전한 내용·확정 상태 유지 |
| C-118 | Semantic error classification | 동일 단일 위반의 공통 오류 유형 일치; 언어별 Error/Exception/응답으로 전달; 다중 위반은 추후 정한 허용 계약 적용 |
| C-119 | Rejected vs. validation unknown vs. commit unknown | 확정 실패와 부분 정보 부족·확정 여부 미확인 구별; 무단 성공 또는 Rollback 보고 금지 |
| C-120 | Controlled mutation / mutable aliases | 직접 Attribute, 중첩 List/Map 및 등록·조회 참조를 통한 무결성 우회 금지; 관리되는 변경은 DP-29에 따름 |
| C-121 | Cross-implementation operation traces | 공통 초기 상태와 입력에서 각 연산의 관찰 결과, 확정 상태, Query 결과 및 명시적 순서/ID 의미 보존; 허용된 비결정적 결과 구별 |
| C-122 | Shared fixture and runner | 동일 Test Fixture를 Python/JavaScript/DB Adapter의 Runner로 해석하고 기대 계약·상태를 비교; Byte equality를 강제하지 않음 |
| C-123 | Capability and profile declaration | 선언 기능에 해당하는 적합성 검증, 비지원 기능 명시적 Reject; N/A와 PASS 구별, 추상 기능 전체의 즉시 구현을 요구하지 않음 |
| C-124 | Conformance and domain regression integration gate | 신규 계약 검증, 개정 호출부/예제의 SOCS 계산 정확성 회귀 검증 후 통합 확정. 실패 시 수정·재검증; API의 무수정 통과 요구 없음 |
| C-125 | Deterministic fixture and ID generation | 명시적 ID/통제된 입력 또는 명시적 대응으로 비교; 생성기 자체는 출력 문자열 동일성 대신 유일성 및 ID 생애주기 검증 |
| C-126 | Optional persistence and storage abstraction | Memory-only Graph가 DB 없이 동작; 저장 기능의 책임과 지원 범위 명시; 기존 SOCS 동작 보호 |
| C-127 | Persistent checkpoint round-trip | 지원되는 Checkpoint의 Graph/Entity ID, 전체 관계와 Attribute, 활성 Schema, 확정 Revision 및 ID 생애주기 보장 복원 |
| C-128 | Storage layouts B and C | 별도 Vertex/Edge Collection 및 공통 Entity Collection에서 동일 논리 상태/Query 의미; 다른 Collection 간 ID 충돌과 삭제 ID 재사용 Reject |
| C-129 | Multi-club / multi-league participation | 하나의 Player P001 및 세 Participation Edge 유지; Player 변경을 중복 저장하지 않음; 한 참가 관계 삭제 후 Player와 다른 참가 관계 보존 |
| C-130 | Logical graph boundary and scope | 통합 Graph의 Club/League Partial Graph가 원본 ID/Revision/closure/scope 보존; 독립 Graph 간 동일 Player 자동 추론 금지, 권한 유지 |
| C-131 | Storage index semantics and Edge uniqueness | FE/BE 원본 incidence와 일관; Parallel Edge를 src/dst 유일 키로 오판하지 않음; 동등 Attribute 중복 및 동시 충돌 거부 |
| C-132 | Incremental changes vs full checkpoint | 생성/수정/삭제와 Metadata/ID 이력 변경 원자 적용; 생성 후 삭제된 확정 ID 보장; Full Save와 같은 논리 상태 |
| C-133 | Authoritative atomic commit and concurrency | 후보는 미확정; 권위 있는 검증/Revision/저장이 원자적으로 진행; 실패·경쟁으로 Schema/ID/Edge 공리 위반 없음 |
| C-134 | Recovery and unknown commit outcome | 저장 성공 후 Memory 갱신 실패/재시작 시 DB 확정 상태 복원; 미확인 Commit을 성공 또는 Rollback으로 임의 보고 금지 |
| C-135 | Full / partial / lazy loading | 지원하는 조회가 revision·scope·Endpoint Closure 및 Unknown 의미 보존, 누락을 전체 삭제로 처리 금지 |
| C-136 | Storage-independent query semantics | 지원 동일 Query가 Memory와 저장 실행 간 동등 의미; 안전한 fallback 또는 명시 비지원 |
| C-137 | B/C conversion and storage migration | 같은 Graph의 저장 분할 변경 또는 DB 교체에서 ID/Schema/Revision/내용/할당 이력 보존; 무효 변환 Reject, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16) |
| C-138 | Distributed revision and scope identity | 같은 Graph ID의 서로 다른 유효 확정 Revision 및 scope 구분; 오래된 표현을 최신으로 간주하지 않음 |
| C-139 | Ordered authoritative commits | 모든 확정 상태의 공리 및 Schema/ID 이력 보존; 확정 실패는 이력 불변, 후보 비공개 |
| C-140 | Default optimistic conflict policy | 동일 base에서 A 확정 후 B Reject; 별개 Entity의 변경도 초기 Graph 단위 정책에 따라 stale 검사; 자동 병합 금지 |
| C-141 | Snapshot and exact-base delta | 올바른 Graph/Revision/schema/scope의 완전한 Delta를 적용하면 목표 상태와 동등; 저장 복제 시 ID 이력 보장 |
| C-142 | Gap, reordered or repeated delta | base 불일치/누락을 부분 적용하지 않고 연쇄 또는 재조회; 이미 적용한 동일 Delta 중복 Apply 방지 |
| C-143 | Scoped projection delta and closure | 원본 변화가 기존 scope 밖의 Entity 진입 또는 closure 변화 유발 시 필요한 Record 전송; 부분 결과 원자 적용 |
| C-144 | Scope exit versus original deletion | LeaveScope를 원본 Cascade/ID 폐기와 혼동하지 않음; Delete/Update/Enter의 의미 보존 |
| C-145 | Scope authorization change | 동일 데이터 Revision에서도 권한 변경 시 갱신; 권한 없는 정보/존재/삭제 이유의 전송·조회 차단 |
| C-146 | Commit response lost then same retry | 확정 성공 기록과 Mutation 원자 보존; 동일 Request ID 재시도는 원래 결과 확인 및 중복 Commit 금지(stale base여도 기존 성공 확인) |
| C-147 | Request ID conflict and unknown history | 같은 ID의 다른 요청 Reject; 권한 보호; 과거 실행 여부가 미확인이면 임의 재실행/성공 보고 금지 |
| C-148 | Offline pending and reconnect | Offline 읽기 및 선택 Pending을 확정 상태와 구별; 권위 있는 검증/Commit 전 확정 보고 금지; 재접속 시 권한/Revision 확인 |
| C-149 | Conditional convergence | 최종 권위 상태와 scope가 안정적이고 동기화가 정상 완료되면 해당 표현이 의미적으로 수렴; 권위 무결성 유지 |
| C-150 | Existing applications and transport independence | 기존 Memory-only SOCS/Snapshot/Restore 분기 보호; 네트워크 기능 지원 범위 내 의미 동일; 특정 전송 방식 강제 금지 |
| C-151 | Independent authorization and integrity | 권한이 있어도 공리 위반 Reject, 유효한 후보라도 미승인 요청 Reject; Revision/원자성 보존 |
| C-152 | Default deny and trusted principal | 명시 허용이 없거나 판단 불가 시 보호 요청 Reject; Client가 주장하는 Role만 신뢰하지 않음 |
| C-153 | Resource and operation scope | Graph/Type/Entity/Attribute/Operation별 승인 판단; Vertex/Edge 공통 Entity, 연결·ID만으로 권한 자동 부여 금지 |
| C-154 | Shared Player, Club boundaries | 단일 Player ID 보존; Club A의 권한으로 Club B 경기 및 참가 관계 또는 Global Rating의 무단 변경 차단 |
| C-155 | Relationship-based authorization | 선언된 관계 방향/Type/경로로 판단; 일반 Traversal 및 관계 순환을 권한으로 자동 해석하지 않음 |
| C-156 | Protected policy administration | 자신의 Role/Manages Edge 등의 무단 수정 및 후보 정책에 의한 자기 승인 Reject |
| C-157 | Authorized endpoint closure | 반환 권한 없는 끝점 및 의존 Edge 재귀 제외; 허용된 닫힌 결과 또는 명시 Partial View/Reject; 가짜 Record 금지 |
| C-158 | Attribute projection and query visibility | 일부 Attribute는 Partial View; 보호 Entity/관계를 Query/Traversal/집계/오류/Metadata 등으로 누설 금지 |
| C-159 | Authorized cascade and transaction effects | 전체 Cascade 및 실제 보호 효과의 권한 검사; 하나라도 거부 시 전체 변경 미확정 |
| C-160 | Current authorization and commit coherence | 승인 후 정책·권한·Revision 변경 시 안전한 검증/확정 또는 Reject; 오래된 권한 사용 금지 |
| C-161 | Enforcement on all protected paths | API/Core/Adapter 직접 접근, Query/Delta/Export/Retry 결과 및 복합 관리 Operation을 통한 우회 금지 |
| C-162 | Optional capability and compatibility | 권한 지원 선언의 의미를 공통 검증; 기존 Memory-only SOCS와 Snapshot/Restore/Optimizer에 권한 기능 강제 금지 |
| C-163 | Ordered committed history | 같은 Graph의 성공 확정 이력 보존; 실패·미확정 후보·이미 확정한 동일 Request 재시도는 새 변경으로 기록하지 않음 |
| C-164 | History representation equivalence | 같은 Revision을 Full Snapshot, Delta 연쇄 및 Hybrid로 복원할 때 지원 Metadata와 의미 보존 |
| C-165 | Checkpoint and delta validation | 정확한 Graph/Schema/Base/Target 및 완전한 순서 확인; 누락·손상·불일치를 정상 복원으로 보고하지 않음 |
| C-166 | Audit and committed change coherence | 선언한 확정 효과/Actor/Request/Revision/Schema의 대응과 원자 정합성; 실패 Audit과 확정 History 구분 |
| C-167 | History retention and authorization | 선언한 보존 범위 및 현재 권한 적용; 이력 정리 이후 과거 ID·중복 Commit 방지 보장 유지 |
| C-168 | Historical query versus restoration | 과거 조회는 읽기 전용; 권위 Graph의 복원은 새 확정 Revision으로 수행, 이전 확정 이력 및 정상 Revision 식별 보존 |
| C-169 | Allocation history under restoration | 복원 이후 누적 할당 보장 보존; 과거에 할당된 ID를 신규 Entity에 재할당하지 않음 |
| C-170 | Explicit same-entity restoration | 지원 시 원래 Entity임을 명시 검증; 현재 Schema/Closure/권한·유일성 검증, 신규 Add와 구별, Merge 제거 Entity 자동 복원 금지 |
| C-171 | Compensation and derived data | 경기 오류 수정 시 다른 정상 기록 보존 및 영향을 받는 파생 Ranking 보정; 원자 Commit 또는 Reject |
| C-172 | Replay versus business recomputation | 실제 확정 Delta로 과거 상태를 재구성; 변경된 입력에 대한 업무 재계산은 별개 Operation |
| C-173 | Simulation branch compatibility | 기존 SOCS Snapshot/Restore/Optimizer 보호; 가상 후보를 권위 있는 확정 History로 오인하지 않음, 독립 Fork의 Graph ID 구별 |
| C-174 | Crash recovery and external effects | 마지막 복구 가능한 확정 상태/ID/Schema/Revision/필요 Request 결과 재구성; 외부 효과 무단 재실행 금지 |
| C-175 | Incomplete disaster recovery | Backup 이후 이력 소실·미확인을 숨기지 않음; ID/Revision/Request 보장 없는 권위 Graph 쓰기 재개 금지 |
| C-176 | Optional history graph and capability | History 표현과 기록 경계 분리, 재귀적 무한 기록 금지; 기존 Memory-only Core에 History/Audit/DB 강제 금지 |
| C-177 | Core versus domain invariant boundary | Endpoint 누락 또는 중복 Edge는 개별 논리 연산 경계에서 Reject; 선언 Schema의 최소 Cardinality 미충족 후보는 Transaction 내부만 허용 |
| C-178 | Standalone operation and final schema validation | 단독 변경은 Core와 Schema 모두 만족; 복합 Transaction의 최종 위반 시 해당 변경 미확정 및 이전 상태 보존 |
| C-179 | Logical operation boundary and candidate isolation | 복수의 내부 자료구조 갱신을 하나의 논리 연산으로 처리 가능; 중간 물리 상태 및 Schema 미충족 후보를 확정 상태로 공개 금지 |
| C-180 | Legacy differences and explicit redesign | 기존 API/동작 차이 조사; 동일 내용 Edge 등의 비적합 동작은 신규 규범에 맞게 변경하고 명시적 Migration 및 계산 정확성 검증 |
| C-181 | Optional compatibility layer / explicit migration | 호환 계층 선택; ID·관계·Attribute 의미와 계산 결과 검증; 비적합 상태의 정상 Profile 오인 및 자동 병합/삭제 금지 |
| C-182 | Specification-first integration gate | 기존 구현 직접 수정/완전 재설계 허용; 새 API 호출부와 테스트 조정 가능. 신규 Conformance 및 SOCS 도메인 Regression 통과 후 통합 확정; 기대 결과 임의 완화 금지 |
| C-183 | Equality-preserving schema predicates | 같은 Profile 및 Schema에서 동등 Attribute 값/Map의 판정 일치; 같은 완전 Graph 내용과 Schema/Version의 논리 판정 일치 |
| C-184 | Portable Integer and Number predicates | 10/10.0/-3.0 동일 Integer 수용, 10.5는 Number만 수용, Boolean/String/Null 구별 및 안전 정수 경계 확인 |
| C-185 | Representation and codec admission | 범위 밖 Integer의 암묵 Float 반올림 금지, 손실 없는 큰 유한 Float64는 Number만 수용; 비유한/비지원 입력 Reject |
| C-186 | Schema-valid duplicate Edge | 동일 끝점과 동등 전체 Attribute의 10/10.0 Edge 모두 Integer Schema 만족, 두 번째 Add는 중복으로 Reject |
| C-187 | Cross-layer predicate conformance | Python/JavaScript/Canonical Codec/MongoDB Adapter에서 수치 및 중첩 값의 의미 보존과 같은 논리 Schema 판정 |
| C-188 | Lifetime Kind immutability | 동일 Graph/ID의 Vertex-to-Edge 및 Edge-to-Vertex 상태 전이 Reject; 두 상태 각각 유효한 경우에도 거부 |
| C-189 | Kind-preserving permitted mutations | 명시 Type 변경, Attribute 변경, Edge Reconnect는 ID/Kind 보존; 적용 제약 확인 |
| C-190 | Kind integrity in migration and delta | 동일 Graph ID/Entity ID에 대한 Migration/Canonical/Delta의 Kind 보존; 위조 Kind 변경 Reject |
| C-191 | Same-entity restoration and historical Kind | 지원되는 복원에서 최초 할당 Kind를 확인; 다른 Kind의 복원 및 일반 Add에 의한 과거 ID 재사용 Reject |
| C-192 | Explicit replacement with a new ID | Kind가 다른 새로운 Entity로 대체 시 미할당 ID 사용; 관계 명시적 이전, 삭제 Cascade 및 원자성 검증; 자동 전환 없음 |
| C-193 | Sequential swap rejection | 두 Parallel Edge의 cost 10/20 교환에서 양쪽 순서의 첫 독립 SetAttribute가 중복 Core 위반으로 Reject; 기존 상태 보존 |
| C-194 | Atomic batch swap | 지원 시 하나의 Batch로 10/20을 20/10으로 교환; 전체 Core 유효, ID/Kind/끝점/나머지 Attribute 보존 |
| C-195 | Complete candidate uniqueness | 변경 대상 밖 Edge와의 충돌 및 의미적으로 동등한 Attribute 중복을 포함하여 Reject; 부분 효과 없음 |
| C-196 | Batch and transaction validation boundaries | Batch 완료 시 Core 검증, 단독 또는 외부 Transaction 최종 Schema 검증; 미충족 후보 및 중간 물리 상태 비공개 |
| C-197 | Batch capability and atomic physical execution | 지원 범위·권한·동시성 검증, 물리 실패 시 Batch 전체 효과 없음; 기존 명시적 Merge/Type/Cascade 규칙 우회 금지 |
| C-198 | Cross-Graph endpoint rejection | 독립 Graph의 qualified endpoint를 지정하면 local ID 중복 여부나 물리 DB 공유 여부와 무관하게 Reject; 기존 상태 보존 |
| C-199 | Shared player across clubs | 하나의 Graph에서 Player와 두 Club의 MemberOf Edge를 유지; Player 이름의 단일 변경 반영, 각 관계 독립 |
| C-200 | Logical boundary / physical layout equivalence | 동일 논리 Graph의 B/C 및 지원되는 물리 분할에서 동등한 ID/끝점/내용 보존; 같은 물리 DB의 독립 Graph 연결 금지 |
| C-201 | Partitioned atomicity | 지원되는 분할 레이아웃에서 단일 권위 있는 Revision 및 원자성 검증; 중간 실패 시 부분 Commit 비공개; 미지원 연산 Reject |
| C-202 | Explicit reconciliation and scope | 독립 Graph Merge의 명시적 ID Mapping, 대상 Graph 내 끝점 검증, 미해결 충돌 Reject; 부분 조회 원본 Graph ID 보존, 권한/Attribute 참조 규칙 우회 금지 |
| C-203 | Permission-limited attribute projection | 일부 Attribute만 허용된 Entity는 정규 Partial Graph가 아닌 Partial View; 미표시 key 존재/값/Null 추론 금지 |
| C-204 | Mutation of a restricted view | 이름의 명시적 변경만 수행; 누락 email/rank 미변경, 무권한 삭제/전체 Replacement 거부 |
| C-205 | Authorized recursive endpoint closure | 보호 끝점 및 의존 Edge 재귀 제외 또는 계약상 Reject/View; 숨겨진 ID/관계 수 누설 금지; 원본 Graph 삭제 없음 |
| C-206 | Same revision, changed authorization context | 권한 철회로 변경된 Context 검증; 같은 Graph Revision이어도 이전 표현 무효화/갱신/재조회, 추가 보호 정보 제공 금지 |
| C-207 | View context and authoritative mutation | Graph ID/Revision/Query Scope/Authorization Context 구별, 최신 권한 및 원본 무결성·Atomicity 검증, 제한 View의 Checkpoint 오인 금지 |
| C-208 | Lifetime identity without state history | DP-38 미지원 Graph도 삭제·병합된 ID의 신규 Entity 재할당 Reject; 전체 과거 Record 저장 강제 없음 |
| C-209 | Identity preservation after retention and migration | History 만료/Compaction, 지원되는 Checkpoint/Migration/재시작 후 같은 Graph의 ID 비재사용 및 원래 Kind 보장; 복원 증거 불충분 시 동일 ID 복원 Reject |
| C-210 | Request guarantee independent of Graph history | DP-36 지원 시 State History 미지원이어도 동일 Request 재시도 중복 Commit 방지; 기존 결과만 현재 권한에 따라 확인 |
| C-211 | Expired or unavailable request outcome | 유효한 이전 결과를 확인할 수 없을 때 과거 Request를 신규 Mutation으로 재실행하지 않음; Reject 또는 outcome unknown |
| C-212 | Recovery and declared capabilities | 동기화/영속 지원 계약에 필요한 확정 Revision·ID 할당·Request 보장 복원; 불확실하면 동일 Graph의 권위 쓰기 재개 금지; DP-38 미지원이면 전체 과거 상태 복원 강제 없음 |

C-03, C-04, C-06, C-11, C-13 및 C-14~C-212는 합의된 끝점 범위, 명세 중심 구현 변경 및 회귀 검증, 초기 순환 참조 정책, Edge 내용 유일성, ID 생애주기, Cascade 삭제, Portable 값 의미, 명시적 관계 표현, 선택적 Type/Schema, 제약된 Type 변경, Version 기반 Schema 변경, Cardinality 제약, Graph Transaction/Atomicity, Partial Graph/Endpoint Closure, Graph Query/Traversal, Graph Identity/Equality/Merge, Canonical Representation/Interchange, API Contract/Conformance, Persistence/Storage Adapter Synchronization/Distributed Consistency Authorization/Access Control 및 History/Audit/Recovery에 대한 검증 항목이다. C-22, C-23 및 C-26~C-28의 세부 구현별 기대 결과는 후속 설계에서 확정한다. 실제 테스트는 아직 실행하지 않았다. C-10 및 C-12 등의 구체적 기대 결과는 해당 정책이 승인된 후 확정한다. Cross-language 테스트 fixture는 독립적인 synthetic graph를 사용하며, 운영 데이터를 Repository에 커밋하지 않는다.

<a id="sec-13"></a>
## 13. AGraph Persistence and Storage Adapter Architecture (agreed)

**DP-35 / D-19.** Persistence는 명시적인 Storage Adapter 계약을 통해 제공하는 선택적이고 저장 기술에 독립적인 Capability이다. 영속 표현은 Graph ID, Entity ID, 관계, Attribute, 확정 Revision, Schema 및 ID 생애주기 보장을 유지한다. 권위 있는 확정 상태에 대해 변경을 원자적으로 Commit하고 Full Checkpoint, Incremental Change 및 Partial Retrieval을 구별한다. 기존 Memory-only 구현을 저장소에 의존시키지 않는다. Vertex와 Edge를 물리적으로 별도 Collection에 저장하는 방법 B와 공통 Entity Collection에 저장하는 방법 C를 **모두 허용**한다. 어느 방법을 택하든 공통 Entity ID 공간 및 Graph 공리를 보존해야 한다. 실제 저장 레이아웃은 응용과 workload를 분석한 후 정한다.

<a id="sec-13-1"></a>
### 13.1. Memory-only and persistent AGraph

AGraph Core의 존재와 동작은 Database를 전제로 하지 않는다. SOCS의 DEVS Simulation, Decision Tree/Optimizer, Path Planning의 실행 중 Graph는 Memory-only Graph로 독립적으로 동작할 수 있다. GetRankPoint, 도서관리 등 장기 데이터 관리가 필요한 응용은 선택적으로 Persistence를 구성한다. 필요하다면 Memory-only Graph도 명시적인 Checkpoint 변환 기능을 사용할 수 있으나 실행 중 모든 변경의 영속화를 강제하지 않는다.

```mermaid
flowchart LR
  subgraph M["Memory-only AGraph"]
    M1["AGraph Core / Memory"]
    M2["Simulation, Decision Tree, Optimization"] --> M1
  end
  subgraph P["Persistent AGraph"]
    P1["AGraph Core / Memory"] <-->|Load / Commit| P2[("Persistent storage")]
    P3["GetRankPoint, library management"] --> P1
  end
  classDef mem fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef db fill:#dcfce7,stroke:#15803d,color:#14532d;
  class M1,P1 mem;
  class P2 db;
```

*그림 81. Memory-only AGraph와 Persistent AGraph. 동일한 추상 모델 및 Core 연산 계약을 적용하며 Persistence만 선택적으로 제공한다.*

<a id="sec-13-2"></a>
### 13.2. Storage Adapter architecture and responsibilities

Application은 AGraph의 논리적 연산 계약(DP-34)을 사용한다. MongoDB나 PostgreSQL, File 등 물리적 저장소의 위치와 스키마, native query는 Storage Adapter 내부에서 처리한다. 영속 실행을 조정하는 Persistence Manager와 물리 Adapter의 책임을 개념적으로 구별하되, 이를 반드시 각각 독립 Class로 구현할 것을 요구하지 않는다.

```mermaid
flowchart TD
  A["Application"] --> C["AGraph Core<br/>Entity / Edge / Query / Validation / Transaction"]
  C --> M["Persistence Manager<br/>Load / Commit / Revision / Synchronization"]
  M --> I["Storage Adapter Contract"]
  I --> B["MongoDB Adapter"]
  I --> S["SQL Adapter"]
  I --> F["File Adapter"]
  B --> BD[("MongoDB")]
  S --> SD[("Relational DB")]
  F --> FD[("File")]
  classDef core fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef contract fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef adapter fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class C core;
  class M,I contract;
  class B,S,F adapter;
```

*그림 82. AGraph Core와 Persistence Manager, 공통 Storage Adapter 계약 및 교체 가능한 물리적 저장 구현. 응용은 특정 DB의 CRUD API가 아니라 공통 Graph 연산을 사용한다.*

| Component | Responsibility |
|---|---|
| Application | 랭킹 계산 등 Domain Logic과 도메인 정책 |
| AGraph Core | Entity/Edge, 공리, Schema 검증, Query 및 논리 Transaction |
| Persistence Manager | Load/Commit 조정, 권위 있는 상태 확인, Revision/동기화/복원 |
| Storage Adapter | 논리/물리 변환, 값 Codec, 저장소별 Index와 검증/물리 Transaction의 실행 |
| Database / File | 선언된 지속성과 저장된 확정 상태의 보존 |

가상 Binding에서 저장소를 구성하는 세 가지 독립적인 호출의 예이다.

```python
graph = AGraph()
graph = AGraph(storage=MongoDBAdapter(...))
graph = AGraph(storage=PostgreSQLAdapter(...))
```

구체적인 생성자와 의존성 주입 방식은 미확정이다. 실제 CPython/JavaScript 클래스의 일치, 모든 Adapter의 즉시 개발 또는 기존 SOCS API 변경을 요구하지 않는다. Adapter는 단순한 CRUD Wrapper가 아니라 의미 보존, 지원 기능 및 원자성 계약을 책임지는 연결 계층이다.

<a id="sec-13-3"></a>
### 13.3. Authoritative committed state and round-trip preservation

Memory-only 실행에서는 Memory의 확정 Graph가 권위 있는 상태이다. 일반적인 GetRankPoint 영속 실행에서는 DB의 확정 상태를 권위 있는 원본(Source of Truth)으로 삼는다. Server Memory와 Client Memory는 그 표현이며, 같은 시점에 모든 물리 표현이 동일한 Revision으로 동기화되어야 한다는 요구는 아니다. 서로 독립적인 두 권위 있는 상태로 암묵적으로 Commit하지 않는다. 후보 변경 및 조회 결과는 원본 Graph ID, base/confirmed Revision과 scope를 구분한다(DP-29/30/32).

```mermaid
flowchart TD
  C["Client AGraph<br/>Partial / Revision 100"] -->|"Request"| S["Server AGraph<br/>Memory / Revision 101"]
  S -->|"Confirmed sync"| C
  S -->|"Validate and commit"| D[("Persistent AGraph<br/>Authoritative / Revision 101")]
  D -->|"Confirmed result"| S
  classDef cache fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef auth fill:#dcfce7,stroke:#15803d,color:#14532d;
  class C,S cache;
  class D auth;
```

*그림 83. 영속 Graph의 권위 있는 원본과 Server/Client Memory 표현. Revision 100의 Client는 최신 상태인 Revision 101에 맞춰 재검증 또는 동기화해야 하며, 오래된 상태를 그대로 전체 원본에 덮어쓰지 않는다.*

제10.4.1절에서 정의한 Checkpoint $K=(g,r,G,\Sigma,A)$를 사용한다. $g$는 Graph ID, $r$은 확정 Revision, $G$는 전체 활성 Graph, $\Sigma$는 활성 Schema 계약 및 Version, $A$는 할당 이력 또는 ID 재사용 금지에 대한 동등한 보장 상태이다. 저장 표현 공간 $\mathcal P$와 유효한 Checkpoint 공간 $\mathcal K$에 대해 성공적인 저장 및 복원 연산을 다음처럼 나타낼 수 있다.

$$
\operatorname{Store}:\mathcal K\rightharpoonup\mathcal P,
\qquad
\operatorname{Load}:\mathcal P\rightharpoonup\mathcal K.
$$

지원하는 Profile 및 Value Codec에서 손실 없이 정상 저장·복원이 이루어지면 다음의 **Persistence Round-trip Invariant**를 만족해야 한다.

$$
\boxed{\operatorname{Load}(\operatorname{Store}(K))\equiv K.}
$$

여기서 동등성은 Graph 및 Entity의 논리적 내용, Graph ID, 저장된 확정 Revision, Schema 계약과 과거 ID 재사용 방지의 관찰 가능한 보장을 포함한다. 물리 저장소의 문서 ID, 인덱스, 객체 주소, Key 순서는 포함하지 않는다. 읽기 과정이 동시에 수행되는 변경과 섞이지 않도록 일관된 확정 상태를 복원하거나 명시적으로 실패/재시도한다. 저장되지 않은 값, 무효 Checkpoint, 미지원 Schema 또는 기능을 임의로 변환하거나 삭제하여 성공을 보고하지 않는다. 과거 Snapshot/Checkpoint를 현재 운영 Graph의 상태에 다시 적용하는 정책은 단순 Deserialization과 구별한다(DP-20/32/33).

<a id="sec-13-4"></a>
### 13.4. Physical storage alternatives A, B and C

논리적 Entity 단위와 물리적 Document/Collection 단위는 독립적인 설계 선택이다. DB Adapter가 Graph-local 공통 Identity, 연결 무결성, Edge 내용 유일성, 값 의미 및 Atomicity를 보존하면 물리적 저장 레이아웃이 달라도 된다.

```mermaid
flowchart TB
  subgraph A["A: One graph document"]
    G["G001: entities = V1, V2, V3, E1, E2, E3"]
  end
  subgraph B["B: Separate vertices and edges collections"]
    V["vertices: V1, V2, V3"]
    E["edges: E1, E2, E3"]
  end
  subgraph C["C: Unified entity collection"]
    U["entities: V1, E1, V2, E2, V3, E3"]
  end
  classDef doc fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef edge fill:#dcfce7,stroke:#15803d,color:#14532d;
  class G,V,U doc;
  class E edge;
```

*그림 84. 방법 A(전체 Graph document), B(Vertex/Edge 별도 Collection), C(공통 Entity Collection). B와 C는 모두 지원 가능한 설계이며 어느 하나를 강제하지 않는다. A는 적절한 크기/용도의 Graph나 Checkpoint 등에 이용할 수 있다.*

| Aspect | B: separate collections | C: unified collection |
|---|---|---|
| Logical identity | 공통 Entity ID 공간을 Collection 간 보장 | 같은 Collection의 공통 Identity |
| Entity document | 각각의 Vertex 및 Edge를 독립 저장 | 각 Entity를 독립 document로 저장; Kind로 구별 |
| Player participating in several leagues | 한 Player와 여러 Edge | 한 Player와 여러 Edge |
| Vertex/Edge query/index | 유형별 Collection 및 Index 구성 | Kind 및 공통 필드 기반 조회/Index |
| Edge-to-Edge and closure | 공통 ID로 양쪽 Collection의 끝점 조회 | 공통 ID로 Entity Collection의 끝점 조회 |
| Physical performance | 실제 workload 및 인덱스/DB 실행 환경에 따라 확인 | 실제 workload 및 인덱스/DB 실행 환경에 따라 확인 |

A는 작은 Graph 또는 Full Checkpoint의 보존 등에는 편리할 수 있지만 큰 Graph를 독립적으로 변경하고 조회할 때의 비용과 저장소의 제한을 고려해야 한다. **B/C 모두 허용한다는 합의는 B와 C를 동시에 구현하거나 물리적으로 같은 레코드를 두 번 중복 저장하라는 뜻이 아니다.** 실제 GetRankPoint의 레이아웃은 데이터 규모, Query, Index, 갱신/Transaction 비용을 Benchmarking한 뒤 선택할 수 있다. 예시 C의 공통 Entity라는 철학은 논리적 관점이며 B도 같은 철학을 만족해야 한다.

GetRankPoint의 가상 Vertex 및 Edge document 예는 다음과 같다. B이면 각각 해당 Collection에, C이면 동일한 `entities` Collection에 저장될 수 있다. Key 이름과 실제 DB Schema는 후보이다.

```json
{
  "graphId": "G001",
  "id": "P001",
  "kind": "vertex",
  "attrs": {"type": "Player", "name": "John"}
}
```

```json
{
  "graphId": "G001",
  "id": "E001",
  "kind": "edge",
  "src": "T001",
  "dst": "T002",
  "attrs": {"type": "Match", "score": "6-4, 6-3"}
}
```

| Collection / logical records (candidate) | Contents |
|---|---|
| graphs | Graph ID, 확정 Revision 및 활성 Schema 등 Metadata |
| vertices + edges (B) or entities (C) | 모든 활성 Entity와 논리적 관계 |
| allocated_ids or equivalent | 과거 ID 할당과 재사용 금지 보장; B에서도 단일 Graph identity namespace |
| schemas (optional) | 발행된 불변 Schema Version 또는 이를 재현하는 보존 정보 |

B에서 각 Collection별 유일성 제약만으로는 Vertex와 Edge의 동일 ID 충돌이나 과거 삭제 ID 재사용을 막을 수 없다. Graph ID와 Entity ID의 공통 (활성 및 과거) 할당 규칙을 원자적으로 검증하는 Strategy가 필요하다. C에서도 현재 Collection의 활성 레코드 Unique Key만으로 삭제 ID 재사용을 방지할 수 없으므로 두 방식 모두 DP-20/21을 준수한다. Registry, Tombstone 또는 동등한 방법의 구체적 저장 방식은 별도 설계이다. Edge의 끝점은 어느 Collection에 위치하더라도 공통 Graph-local Entity ID를 참조한다. Attribute 내부의 숨겨진 논리 참조를 사용하지 않는다(DP-24).

<a id="sec-13-5"></a>
### 13.5. GetRankPoint example: one Player, multiple Clubs and Leagues

가상의 Player John이 Club A의 League A1 및 A2, Club B의 League B1에 참가한다고 하자. Player를 각 League에 복제할 필요가 없다. 하나의 Player Entity P001과 세 Participation Edge를 정의한다. 예시로 Club이 League를 조직하는 관계와 참가 관계를 다음처럼 표현할 수 있다.

```mermaid
flowchart TD
  C1["Club A / C001"] -->|"Organizes / E001"| L1["League A1 / L001"]
  C1 -->|"Organizes / E002"| L2["League A2 / L002"]
  C2["Club B / C002"] -->|"Organizes / E003"| L3["League B1 / L003"]
  P["Player John / P001"] -->|"Participates / E004"| L1
  P -->|"Participates / E005"| L2
  P -->|"Participates / E006"| L3
  classDef club fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef league fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef player fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class C1,C2 club;
  class L1,L2,L3 league;
  class P player;
```

*그림 85. 하나의 Player Entity와 여러 Club/League의 관계. 세 Participate Edge가 같은 Player P001을 참조하므로 Player 정보는 중복 저장할 필요가 없다.*

**B: vertices Collection**

| ID | Type | Name |
|---|---|---|
| P001 | Player | John |
| C001 | Club | Club A |
| C002 | Club | Club B |
| L001 | League | League A1 |
| L002 | League | League A2 |
| L003 | League | League B1 |

**B: edges Collection**

| ID | Source | Destination | Type |
|---|---|---|---|
| E001 | C001 | L001 | Organizes |
| E002 | C001 | L002 | Organizes |
| E003 | C002 | L003 | Organizes |
| E004 | P001 | L001 | Participates |
| E005 | P001 | L002 | Participates |
| E006 | P001 | L003 | Participates |

**C: entities Collection**

| ID | Kind | Type | Source | Destination |
|---|---|---|---|---|
| P001 | vertex | Player | - | - |
| C001 | vertex | Club | - | - |
| C002 | vertex | Club | - | - |
| L001 | vertex | League | - | - |
| L002 | vertex | League | - | - |
| L003 | vertex | League | - | - |
| E001 | edge | Organizes | C001 | L001 |
| E002 | edge | Organizes | C001 | L002 |
| E003 | edge | Organizes | C002 | L003 |
| E004 | edge | Participates | P001 | L001 |
| E005 | edge | Participates | P001 | L002 |
| E006 | edge | Participates | P001 | L003 |

위 표의 Graph ID 및 전체 Attribute Map은 가독성을 위해 생략한 동일한 예시이다. League별 계산 시점의 Rank/Point(예: E004의 Rank와 E005의 Rank)를 해당 Participation Edge의 독립 값 Attribute로 관리할 수도 있다. 순위 이력, 실제 경기 및 출전 자격의 상세 Domain Schema와 계산 로직은 별도 GetRankPoint 설계 대상이다.

한 Player가 여러 League에 참가한다는 성질은 AGraph의 논리적 관계와 Entity Identity에 관한 것이지, B 또는 C 중 한 저장 방식만으로 가능한 성질이 아니다. 두 방식에서 Player의 이름을 수정하면 그 한 Entity의 내용만 변경한다. 하나의 League 참가를 취소한다면 해당 Participation Edge를 기본 Cascade 정책 및 적용 Schema로 검증하여 삭제할 수 있으며, 다른 League의 참가 Edge와 Player는 그 이유만으로 삭제하지 않는다.

**Graph identity / Club boundary (제4.1.5절).** GetRankPoint가 여러 클럽에 걸친 경기 결과와 선수 랭킹을 통합 관리하려는 응용이라면, 초기 논리 모델로 전체 GetRankPoint를 하나의 Graph로 두고 각 Club 및 League를 Entity와 관계로 표현하는 것을 권장한다. Club마다 독립 Graph를 생성하는 경우에는 같은 실세계 대상을 나타내더라도 각 Graph-local ID가 독립적이며 동일 Player임을 자동 추론할 수 없다(DP-32). 독립 Graph 간 직접 연결을 만들기보다는 명시적인 identity reconciliation 및 응용 수준의 통합 결과를 정의해야 한다.

```mermaid
flowchart LR
  subgraph A["Independent club graphs"]
    subgraph GA["Graph A"]
      PA["John (Graph A)"] --> LA["League A"]
    end
    subgraph GB["Graph B"]
      PB["John (Graph B)"] --> LB["League B"]
    end
  end
  subgraph B["One integrated graph (recommended for shared ranking)"]
    P["John / one Player"] --> LC["League A"]
    P --> LD["League B"]
  end
  classDef player fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef league fill:#fef3c7,stroke:#b45309,color:#78350f;
  class PA,PB,P player;
  class LA,LB,LC,LD league;
```

*그림 86. Club별 독립 Graph와 하나의 통합 GetRankPoint Graph 비교. 독립 Graph에서 실세계 동일 인물의 식별/통합은 명시적 reconciliation이 필요하다. 통합 Graph에서 Club별 Partial Graph를 추출할 수 있다.*

통합 Graph를 사용하는 것이 물리 Collection을 하나로 만들거나 권한을 통합한다는 의미는 아니다. 여러 물리 저장 위치에 걸쳐 단일 논리 Graph를 유지할 수 있는 Adapter의 조건은 제4.1.5절에 정의한다. Club별 조회와 변경 권한을 독립적으로 적용하고, 권한 없는 데이터를 Closure라는 이유만으로 공개하지 않는다(DP-30). 위 내용은 실제 운영 DB Schema를 확인한 결과가 아닌 초기 모델링 권고이다.

<a id="sec-13-6"></a>
### 13.6. Storage indexes and semantic integrity

FE/BE는 DP-10/31에 따라 원본 Edge의 Source/Destination으로 유도되는 Index이다. 저장소별로 물리 Index나 파생 관계 Map을 유지할 수 있지만, 이를 Edge 관계와 경쟁하는 별도 논리적 원본으로 취급하지 않는다. 아래의 A, B, C는 Entity 이름이다(저장 레이아웃 방법 A/B/C와 무관).

```mermaid
flowchart LR
  A(("A")) -->|"e1"| B(("B"))
  B -->|"e2"| C(("C"))
  G["Source index (FE): A -> e1, B -> e2"]
  H["Destination index (BE): B -> e1, C -> e2"]
  B -. Derived from edges .-> G
  B -. Derived from edges .-> H
  classDef vertex fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef index fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A,B,C vertex;
  class G,H index;
```

*그림 87. A에서 B로 향하는 e1, B에서 C로 향하는 e2의 원본 관계에서 FE와 BE Index를 유도한다. 동일한 원칙은 Edge-to-Edge incidence에도 적용된다.*

| Candidate index | Purpose |
|---|---|
| (graphId, id) | Graph-local Entity identity 조회 및 활성 ID 유일성; B이면 Collection 간 보장 별도 |
| (graphId, src) | Forward Edge 조회 |
| (graphId, dst) | Backward Edge 조회 |
| (graphId, kind) | Vertex/Edge 검색(C의 경우 등) |
| (graphId, attrs.type) | 선택적 Domain Type 조회 |

ID 이력까지 포함한 생애주기 유일성을 해당 인덱스만으로 보장한다고 해석하지 않는다. Source/Destination Index는 일반적으로 비유일 검색 Index이며 해당 Pair만으로 Edge 중복을 금지하지 않는다. DP-18/19/23의 동등한 전체 Attribute 내용까지 검사하고, 정규화 Fingerprint를 최적화에 활용할 경우 실제 동등성 및 충돌 가능성과 동시성 안전성을 해결한다. Cascade Deletion은 원본의 모든 구조적 의존 Edge를 권위 있는 상태에서 계산해 원자적으로 확정한다(DP-22/29/30). 구체적인 Index 및 DB 실행 계획은 구현 workload에 따라 결정한다.

<a id="sec-13-7"></a>
### 13.7. Full checkpoint and incremental commit

일반적인 Persistent Graph 변경은 Incremental Commit을 기본으로 하며, Full Checkpoint는 초기 저장, Backup, 복원, Migration 등 전체 영속 상태 표현이 필요한 경우 사용한다. 일관된 전체 저장 방식으로 원자적 계약을 만족하는 Adapter도 허용하며 이 구분은 구체적인 물리적 쓰기 알고리즘의 강제가 아니다. Partial Graph의 누락을 원본 Entity의 삭제로 해석하지 않으며 부분 Payload를 전체 원본으로 대체하지 않는다(DP-30/33).

```mermaid
flowchart TB
  G["Example: 10,000 vertices + 100,000 edges"]
  G --> A["Add one new Match Edge"]
  A --> F["Full save: 110,001 active Entity records"]
  A --> I["Incremental commit: 1 new Entity record<br/>+ metadata / ID history / index updates"]
  classDef full fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef inc fill:#dcfce7,stroke:#15803d,color:#14532d;
  class G,F full;
  class I inc;
```

*그림 88. 가상의 110,000개 Entity Graph에서 Edge 하나 추가 시 전체 Entity를 저장하는 방식과 변경된 Entity를 저장하는 방식의 비교. 실제 비용에는 Revision, ID 이력, Schema 및 파생 Index 갱신 등이 포함될 수 있으며 Benchmark 측정 결과가 아니다.*

두 확정 상태의 활성 Entity ID 집합을 $X_n$, $X_{n+1}$이라 하자. 추가, 삭제, 내용 변경의 집합은 다음과 같다.

$$
\Delta X^+=X_{n+1}\setminus X_n,\qquad
\Delta X^-=X_n\setminus X_{n+1},
$$

$$
\Delta X^\sim=
\{x\in X_n\cap X_{n+1}:c_n(x)\not\equiv c_{n+1}(x)\}.
$$

$c_n(x)$는 ID로 식별된 Entity의 Kind와 전체 Attribute, Edge의 Source/Destination 등 비교에 필요한 논리적 내용이다. DP-23의 정확한 Attribute 동등성을 사용한다. Change Set의 추상적 구성은 다음과 같다.

$$
\Delta=(\Delta X^+,\Delta X^-,\Delta X^\sim,\Delta_{\rm meta}).
$$

실제 Change Set은 생성/수정 Record 및 삭제 ID, base/target Revision, 적용 Schema 변경과 ID 이력 변경을 포함해야 한다. 예를 들어 하나의 확정 Transaction에서 Entity를 생성하고 삭제하였다면 순 활성 집합의 차이는 없을 수 있지만, 실제 확정된 ID 할당에 관한 생애주기 보장은 유지해야 한다. 실패한 후보의 예약 ID 정책과 구별한다. Delta 적용 전 최종 Change Set은 DP-29의 개별 연산 및 최종 검증 계약을 만족해야 한다. 내부 실행에 필요한 명령열, Dependency 순서, 저장 엔진의 atomic write 방법을 선택할 수 있다.

<a id="sec-13-8"></a>
### 13.8. Commit ordering, atomicity and recovery

영속 Graph의 논리 Transaction은 Server에서 후보 상태를 구성하고, 권위 있는 확정 상태를 기준으로 검증 및 원자적 저장을 수행한 뒤 새로운 확정 Revision을 Publish한다. DB 저장 성공보다 먼저 Server 또는 Client의 후보 상태를 확정 상태로 공개하지 않는다.

```mermaid
flowchart TD
  A["1. Client Transaction Request"] --> B["2. Server: build candidate"]
  B --> C["3. Validate and commit Change Set<br/>against authoritative state"]
  C -->|"Confirmed success"| D["DB committed / new Revision"]
  D --> S["Update Server Memory / synchronize Client"]
  C -->|"Confirmed reject"| F["Reject / no candidate published"]
  C -. "Outcome unknown" .-> U["Check authoritative commit result"]
  classDef normal fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef success fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class A,B,C normal;
  class D,S success;
  class F reject;
```

*그림 89. 영속 Graph 변경의 확정 과정. 확정된 DB 변경 후 메모리 표현을 갱신하며, 저장 실패 또는 미확인 결과를 서로 구별한다.*

검증과 저장소의 원자적 Commit 사이에 동시 변경이 끼어들어 공리를 위반할 수 없어야 한다. DP-29/36에 따라 초기 정책은 base Revision 비교에 따른 Optimistic Concurrency Control이다(제14.3절). 동일 Revision에서 출발한 두 요청은 저장소가 제공하는 보호된 실행으로 직렬화/충돌 확인하고, 권위 있는 상태 검증, Edge/Entity ID 이력 및 Schema/Revision 변경을 하나의 원자적 논리 결정으로 확정한다. Revision 비교 후 별도의 보호 없이 쓰는 절차는 충분하지 않다. 실제 배치의 DB 기술과 설정이 요구된 원자성 및 선언된 지속성을 제공하는지 Adapter의 Conformance Test로 검증해야 한다.

DB Commit이 성공한 이후 Server가 종료되거나 Cache 갱신에 실패할 수 있다. 재시작이나 재동기화 과정에서 DB의 확정 Checkpoint/Revision을 복원하고, 이미 성공한 Commit을 임의로 이전 상태로 돌리지 않는다. Client/Server 보호된 Cache의 Revision을 명시하고 stale 상태를 확정 최신 상태로 사용하지 않는다. Commit 결과가 확인되지 않은 경우 DP-34의 Commit outcome unknown으로 처리한다. DP-36에서 Request ID 기반 중복 Commit 방지와 결과 확인을 합의했다. 결과 조회/재시도 Protocol의 구체적 구현은 제14.6절과 같이 후속 설계 사항이다. 원자성은 전체 논리 변경의 계약이며, 장애 복구 및 영속성(Durability)의 제공 범위는 저장 기능이 선언한 실행 환경과 지원 계약에 따라 정의한다. DP-38에 따라 장애 복구의 확정 상태 재구성과 업무 오류를 위한 새 Revision의 보정, 가상 Simulation Branch를 명시적으로 구별한다(제16.4절 및 제16.8절).

<a id="sec-13-9"></a>
### 13.9. Full, partial and lazy loading

Graph 전체를 Memory에 유지해야 할 필요는 없다. 서버 및 클라이언트의 Memory 표현은 원본 Graph의 명시된 Revision과 scope를 갖는 전체 또는 부분 Graph가 될 수 있다. Lazy Loading은 구체 요청 시 필요한 데이터의 추가 조회를 지연시키는 실행 전략이며, Lazy 상태 자체를 불완전한 끝점을 포함한 정규 Graph로 취급할 수 없다.

```mermaid
flowchart LR
  D[("Persistent Graph")]
  D --> F["Full loading<br/>All entities"]
  D --> P["Partial loading<br/>Selected entities + endpoint closure"]
  D --> L["Lazy loading<br/>Fetch on demand"]
  classDef mem fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef db fill:#dcfce7,stroke:#15803d,color:#14532d;
  class F,P,L mem;
  class D db;
```

*그림 90. Full Loading, 명시적인 Partial Loading, Lazy Loading의 비교. 정상 Partial Graph는 선택 Entity와 최소 Endpoint Closure를 보존한다. 아직 적재되지 않은 정보를 존재하지 않는 관계로 간주하지 않는다.*

| Loading strategy | Description |
|---|---|
| Full Loading | 일관된 Revision의 전체 Graph를 Memory에 적재 |
| Partial Loading | 명시적으로 선택한 영역과 재귀적 Endpoint Closure를 적재, source/scope 기록 |
| Lazy Loading | 필요한 Entity/관계를 접근 시점에 추가 조회; 원본 Revision 및 scope 일관성 관리 |

GetRankPoint의 단순한 초기 전략 후보는 Persistent DB에 전체 논리 상태를 보존하고 Python Server는 Full Memory Graph(실제 규모 및 시작 시간 검토), JavaScript Client는 필요한 Partial Graph만 획득하는 것이다. 대규모 응용에서 실제 측정 결과가 필요성을 보이면 Partial/Lazy Loading 또는 DB Query 실행으로 확장한다. 여러 Revision의 Entity를 암묵적으로 섞지 않고, 부족한 정보에 대해서는 scope 및 완전성/Unknown을 보존한다(DP-30). 재조회 또는 다른 Revision 이용이 필요한 경우 명시적으로 갱신한다. 지원하는 조회는 Storage Adapter 내부 최적화나 Memory 실행 방식과 관계없이 DP-31/34의 동등한 결과 의미를 만족해야 한다. Query Pushdown이 지원 의미를 충족하지 못하면 적절한 안전한 대체 실행 또는 명시적 비지원 결과를 사용한다.

<a id="sec-13-10"></a>
### 13.10. Storage Adapter contract and implementation scope

| Operation (candidate names) | Role |
|---|---|
| `createGraph` | Graph ID 및 초기 확정 상태 생성 |
| `loadCheckpoint` | 일관된 전체 영속 상태 및 ID 이력 보장 복원 |
| `loadEntity` | 지정된 Entity 조회; 필요 시 Graph/Revision 및 결과 scope 계약 적용 |
| `loadPartialGraph` | 규범적 Endpoint Closure를 갖는 부분 Graph 조회 |
| `query` | 선언된 Graph Query 의미의 저장소 내 실행 |
| `getRevision` | 권위 있는 확정 Revision 확인 |
| `commit` | 검증한 Change Set의 원자적 확정과 확정 결과 보고 |
| `saveCheckpoint` | 전체 복원용 상태 저장(현재 운영 상태의 임의 덮어쓰기와 구별) |
| `close` | 저장소 연결 및 자원 해제 |

DP-34의 공통 연산/오류/Capability 계약을 적용하여 선택한 저장 Adapter에 대한 Conformance를 검증한다. 저장 기술 간 이동 및 저장 레이아웃 B/C 전환이 같은 논리 Graph의 Migration인 경우 Graph/Entity ID, 확정 Revision, Schema, ID 이력 및 논리 내용을 보존한다. 변환 중 오류를 조용히 병합/누락하지 않는다. Memory-only SOCS의 계산 정확성 및 독립 실행을 회귀 검증하며 API는 수정 가능하고 Persistence 기능을 요구하지 않는다.

정확한 Storage Adapter API, Connection/Transaction Protocol, DB Schema와 ID Registry, Codec, Index 및 Query Pushdown, Checkpoint/Backup/복구와 동시성/재시도 Protocol은 구현 시 결정한다. 전체 GetRankPoint Graph 구성 및 Server Full/Client Partial 전략은 권고되는 초기 응용 설계이고 실제 기존 DB 분석, Benchmark, 권한 설계 후 확정한다. B와 C 중 하나를 반드시 선택해야 하는 이론적 제약은 없다.

<a id="sec-14"></a>
## 14. AGraph Synchronization and Distributed Consistency (agreed)

**DP-36 / D-20.** 동일한 논리 AGraph의 분산 표현은 원본 Graph ID, 확정 Revision 및 Scope를 명시한다. 변경은 권위 있는 Graph에 대해 검증한 뒤 명시적인 충돌 정책에 따라 원자적으로 확정한다. Revision을 인식하는 Snapshot과 Delta의 전송은 Graph 의미를 보존해야 하며, 동일 논리 요청의 재전송 때문에 변경이 중복 확정되지 않아야 한다. 미확정 또는 Offline 변경을 권위 있는 확정 상태로 취급하지 않는다. 초기에는 Graph 단위 Revision의 Optimistic Concurrency Control과 충돌 Reject를 기본으로 하며, 자동 Merge나 Offline Editing은 실제 요구가 생길 때 확장한다. Memory-only SOCS의 기존 Graph 및 Snapshot/Restore 계약을 보호한다.

<a id="sec-14-1"></a>
### 14.1. Distributed representations and authoritative state

이미 합의한 DP-32/35에 따라 같은 논리 Graph를 DB, Python Server Memory, JavaScript Client Memory에서 서로 다른 물리 표현으로 유지할 수 있다. Memory-only 실행과 독립 Graph의 Merge/Fork는 동일한 Graph ID의 분산 동기화와 구별한다. 일반적인 Persistent GetRankPoint에서는 DB의 확정 상태를 권위 있는 원본으로 삼고, 여러 Server process나 Client가 있어도 그 권위 있는 확정 이력은 논리적으로 하나이다. 모든 물리 표현이 매 순간 동일한 Revision으로 동기화되어야 한다는 요구는 아니다.

```mermaid
flowchart TD
    C1["Client 1<br/>Partial / Revision 100"]
    C2["Client 2<br/>Partial / Revision 101"]
    C3["Client 3<br/>Partial / Revision 98"]
    S["Python Server AGraph<br/>Memory / Revision 101"]
    D[("Persistent AGraph<br/>Authoritative / Revision 101")]
    C1 <-->|Request / Sync| S
    C2 <-->|Request / Sync| S
    C3 <-->|Request / Sync| S
    S <-->|Commit / Confirm| D
    classDef client fill:#dbeafe,stroke:#2563eb,color:#1e40af;
    classDef auth fill:#dcfce7,stroke:#15803d,color:#14532d;
    class C1,C2,C3,S client;
    class D auth;
```

*그림 91. 하나의 Graph ID가 여러 Revision 및 scope의 Client/Server Memory로 표현된다. 권위 있는 DB의 확정 Revision은 101이며 오래된 Client 표현도 자신의 해당 Revision에서 일관될 수 있다.*

각 분산 표현 $M_c$는 논리적으로 다음 Metadata를 갖는다.

$$
M_c=(g,r_c,Q_c,P_c),
\qquad P_c\equiv\Pi_{Q_c}(G_{r_c}),
$$

여기서 $g$는 Graph ID, $r_c$는 그 표현이 반영한 확정 Revision, $Q_c$는 권한이 적용된 조회 범위 및 완전성 계약, $P_c$는 해당 Revision의 Graph 또는 부분 표현이다. $\Pi$는 DP-30에 따른 조회/Projection의 추상적 연산이다. 정상 Partial Graph인 경우 포함 Entity의 전체 Attribute와 최소 Endpoint Closure를 만족한다. 불완전 View는 정보 부족 및 scope를 별도로 기록한다. Full Graph, Partial Graph 및 View의 구별을 유지하며, Pending 후보 변경은 $P_c$의 확정 표현으로 혼합하지 않는다. 오래된 표현이 최신이라는 주장을 하거나 권위 있는 전체 Graph의 유효성을 대신 증명하지 않는다.

**Graph 무결성과 분산 동기화 상태를 구별한다.** 저장 지연이나 네트워크 단절 중에도 권위 있는 모든 확정 상태의 무결성을 보호하며, 동기화에 필요한 정보를 획득할 수 있고 정상적으로 동기화하면 동일 scope의 최신 표현으로 수렴하도록 한다.

<a id="sec-14-2"></a>
### 14.2. Graph revision and ordered committed history

권위 있는 Graph의 확정 상태열을 $G_0,G_1,\ldots,G_n$이라 하고 성공적으로 확정한 Transaction을 $T_i$라 하면 다음과 같이 쓸 수 있다.

$$
G_0\xrightarrow{T_1}G_1\xrightarrow{T_2}G_2
\xrightarrow{T_3}\cdots\xrightarrow{T_n}G_n.
$$

$$
\boxed{\forall i,\quad\operatorname{Valid}(G_i)=\mathrm{True}.}
$$

제8.7절의 정의와 같이 각 확정 상태의 적용 가능한 Schema, ID 생애주기 및 관계 무결성까지 보존한다. 여기서 Revision은 각 확정 상태를 식별하는 논리 정보이며 다이어그램의 수치는 설명용이다. Revision 표현이 반드시 연속하는 Integer일 필요는 없으며 base/target 연결 및 동일 여부를 계약으로 확인한다. 실패한 Transaction은 확정 상태열을 변경하지 않는다. 성공했으나 논리적 상태 변경이 없는 연산의 Revision 증가 여부는 후속 Protocol 사양에서 정한다.

```mermaid
flowchart LR
  G0["G0<br/>Revision 100"] -->|"T1"| G1["G1<br/>Revision 101"]
  G1 -->|"T2"| G2["G2<br/>Revision 102"]
  G2 -->|"T3"| G3["G3<br/>Revision 103"]
  classDef state fill:#dcfce7,stroke:#15803d,color:#14532d;
  class G0,G1,G2,G3 state;
```

*그림 92. 성공한 Transaction에 따라 생성되는 순서 있는 유효 확정 상태열. 제시된 Revision 번호는 예시이며 저장소별 내부 Token 형식을 정한 것은 아니다.*

초기에는 Graph 전체에 대한 단일 Revision을 권장한다. 이는 전체 Graph의 공리와 Schema, Cardinality 검증을 단순하게 유지하는 보수적인 정책이다. Entity별 Version, Club별 변경 이력이나 변경 범위별 검사는 실제 충돌 및 비용 분석 후 별도의 정책으로 정의할 수 있다. 같은 Revision의 복제 상태에서 서로 다른 물리 로드 시각이 같은 Graph 의미를 훼손해서는 안 된다(DP-32/33/35).

<a id="sec-14-3"></a>
### 14.3. Concurrent changes and conflict policy

동일한 확정 Revision 100에서 John의 Rating이 1500이고 Client A가 1520으로, Client B가 1530으로 변경하려 한다고 가정한다. 이 예에서 A의 요청이 먼저 정상 확정되면 B의 오래된 base Revision 요청은 충돌로 Reject한다. 자동 평균을 적용하거나 최후 수정값이 승리하도록 암묵적으로 정책을 설정하지 않는다.

```mermaid
flowchart TD
  G["Revision 100<br/>Rating = 1500"]
  G --> A["Client A: set rating = 1520"]
  G --> B["Client B: set rating = 1530"]
  A --> V["Validate base Revision against authority"]
  B --> V
  V -->|"A commits first"| AC["A: Commit<br/>Revision 101 / Rating = 1520"]
  V -->|"B: stale base 100"| BR["B: Reject<br/>REVISION_CONFLICT"]
  classDef prev fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class G,A,B prev;
  class AC good;
  class BR bad;
```

*그림 93. 동일한 Revision에서 시작한 두 Client의 경쟁 요청. 예시에서 A가 먼저 확정되므로 B는 Revision 충돌로 Reject하고 A의 확정 Rating 1520을 보존한다.*

| Policy | Meaning / initial position |
|---|---|
| Last Write Wins | 마지막 수정으로 덮어쓰기; 기본 비권장 |
| Automatic Merge | 자동 병합; 실제 요구 및 명시적 계약이 생길 때 검토 |
| Pessimistic Locking | 변경 충돌을 제한하기 위해 잠금; 필요한 경우 물리적 실행 기법으로 활용 가능 |
| Optimistic Concurrency Control | 확정 시 base Revision과 무결성 검사; 초기 기본 정책 |

요청의 추상적 형식을 $T=(g,r_{\rm base},O)$로 정의한다. $O$는 변경 연산열이다. 아직 실행하지 않은 신규 요청에 대한 초기 Revision 검사 조건은 다음과 같다.

$$
r_{\rm base}=r_{\rm current}.
$$

불일치 시 해당 요청을 Reject하고 최신 상태를 획득한 후 명시적으로 새로운 판단 및 요청을 수행한다. 일치만으로 성공을 보장하는 것은 아니다. 권한, ID/관계 공리, 선택 Schema/Cardinality 등 최종 무결성 검증을 수행한 후 원자적으로 확정한다. 권위 있는 상태를 검사한 뒤 보호 없이 쓰는 것이 아니라, 검사·확정 및 Revision 갱신의 원자적 결정이 필요하다(DP-29/35). 단일 Graph Revision의 보수적 검사에서는 서로 다른 Entity를 변경하는 요청도 먼저 확정된 다른 변경 때문에 Reject될 수 있다. 이러한 거부가 성능상 실제 문제가 되면 충돌 범위 검사와 명시적 Merge/재검증 계약을 추가로 설계한다. 독립 Graph 간 Merge(DP-32)와 동일 Graph 내 Revision 충돌을 구별한다. 이미 확정된 동일 Request ID의 재시도는 제14.6절의 확정 결과 확인 규칙을 따른다.

<a id="sec-14-4"></a>
### 14.4. Revision-aware snapshot and delta synchronization

제10.4절 및 제13.7절의 변경분 개념을 네트워크 동기화에 적용한다. Server가 확정한 Graph 상태 $G_i$에서 $G_j$로 가는 논리적 변경분을 다음과 같이 정의할 수 있다.

$$
\Delta_{i,j}=\operatorname{Diff}(G_i,G_j).
$$

해당 Revision의 유효한 기준 상태에 대한 올바른 Delta는 다음 조건을 만족한다.

$$
\boxed{\operatorname{Apply}(G_i,\Delta_{i,j})\equiv G_j.}
$$

```mermaid
flowchart TD
  subgraph H["Authoritative Server revision history"]
    R0["100"] -->|"Delta"| R1["101"]
    R1 -->|"Delta"| R2["102"]
    R2 -->|"Delta"| R3["103"]
  end
  R0 --> C0["Client revision 100"]
  R3 --> D["Delta 100 -> 103<br/>or ordered complete chain"]
  C0 -->|"Apply with exact base"| D
  D --> C3["Client revision 103"]
  H -. "Gap / unavailable delta: reload snapshot" .-> C3
  classDef state fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  class R0,R1,R2,R3,C0 state;
  class D,C3 good;
```

*그림 94. Revision 100인 Client에 100에서 103으로의 완전한 확정 Delta(또는 순서 있는 Delta 연쇄)를 전달한다. 필요한 Delta가 없으면 일관된 최신 Snapshot으로 재동기화한다.*

동기화 payload는 아직 승인되지 않은 Client의 Mutation 요청과 구별하며 확정 변경 결과를 의미한다. Delta에는 Graph ID, base/target Revision, Format/Schema와 적용 scope, 필요한 Record 및 삭제/범위 변경 의미가 있어야 한다. 대상 Revision에서 해당 scope의 모든 필요한 변경 정보가 포함되어야 하며, 권위 있는 저장 상태를 복제하는 경우에는 ID 이력 보장과 변경 Metadata도 보존한다(DP-33/35). 읽기 전용 Client의 부분 Snapshot을 전체 영속 Checkpoint로 오인하지 않는다.

| Check / outcome | Requirement |
|---|---|
| Graph ID & base Revision | 같은 Graph, 현재 가지고 있는 확정 base에 정확히 적용 |
| Format, Schema, Value Profile | 지원 여부 및 버전 확인; 무효/비지원 Reject |
| Scope / authorization | 지정된 조회 범위 및 현재 권한에 부합하는 정보 |
| Ordering / completeness | target에 필요한 모든 변경; 순서와 누락 검증 |
| Atomic application | 변경분 전체가 검증된 뒤 새 로컬 확정 표현으로 교체 |
| Duplicate / stale message | 이미 적용이 확인된 Delta는 또 적용하지 않음; 현 상태에 맞지 않는 새 Delta는 재조정 |
| Missing delta / gap | 필요한 Delta를 요청하거나 최신 범위 Snapshot을 재조회 |

예를 들어 Client가 Revision 100인데 base=102, target=103의 Delta만 도착하면 그대로 Apply하지 않는다. Revision 100에서 출발하는 전체 Delta 또는 중간 연쇄를 얻는다. 없거나 오래된 이력이 보존되지 않은 경우에는 현재 권한 및 scope에 맞는 일관된 Snapshot으로 교체한다. 다른 Graph나 다른 scope의 payload를 암묵적으로 Merge하지 않는다. Client는 새 Revision의 변경을 일부만 적용한 Graph를 정상 확정 표현으로 공개하지 않는다. Server-origin Commit의 승인 결과(acknowledgement)와 해당 Client의 그래프 표현이 최신으로 동기화되었는지는 별개이므로, 응답에 맞는 Delta 또는 Snapshot을 검증하고 갱신한다.

<a id="sec-14-5"></a>
### 14.5. Partial Graph synchronization and scope transitions

Client가 특정 Club 또는 League의 Partial Graph만 사용하는 경우, DP-30의 최소 Endpoint Closure 및 전체 Attribute 보존을 적용한다. 권한이 적용된 조회 규칙을 $Q$라고 하면 동일한 $Q$에 대한 두 정상 부분 Graph를 다음과 같이 나타낼 수 있다.

$$
P_i=\Pi_Q(G_i),\qquad P_j=\Pi_Q(G_j).
$$

따라서 실제 전송할 부분 Delta는 단순히 전체 Delta에서 현재 Client에 있는 ID만 필터링한 것과 항상 같지는 않다.

$$
\Delta^Q_{i,j}=\operatorname{Diff}(P_i,P_j),
\qquad
\operatorname{Apply}(P_i,\Delta^Q_{i,j})\equiv P_j.
$$

```mermaid
flowchart LR
  subgraph G["Authoritative AGraph"]
    subgraph Q["Client A authorized scope + closure"]
      P1(("P1")) --> L1(("L1"))
      P2(("P2")) --> L1
    end
    P1 --> L2(("L2"))
    P3(("P3")) --> L2
  end
  G -->|"Authorized projection / delta"| C["Client A<br/>Only required entities and closure"]
  classDef inside fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef outside fill:#f1f5f9,stroke:#64748b,color:#334155;
  class P1,P2,L1,C inside;
  class P3,L2 outside;
```

*그림 95. 전체 Graph에서 Client A에 허용된 scope와 필요한 Endpoint Closure에 해당하는 부분만 전송한다. 표시되지 않은 다른 Entity 또는 관계가 원본에 존재하지 않는다는 뜻은 아니다.*

예를 들어 GetRankPoint의 Player가 특정 League 참가 범위에서 벗어나도 Player 자체가 원본 Graph에서 삭제되는 것은 아니다. 동기화 의미는 다음과 같이 구별한다(이름은 전송 형식의 후보).

| Change type | Meaning |
|---|---|
| AddEntity | 원본에서 새 Entity가 생성됨 |
| UpdateEntity | 포함된 Entity의 내용 또는 관계 변경 |
| DeleteEntity | 원본 Entity의 실제 삭제 |
| EnterScope | 기존 또는 새 Entity가 조회 범위에 포함됨 |
| LeaveScope | 조회 범위에서 제외되나 원본 Entity의 삭제를 의미하지 않음 |

원본 생성/삭제와 scope 포함/제외의 논리적 차이를 보존하며, 권한으로 인해 원본의 존재나 삭제 이유를 전달할 수 없는 경우에는 필요한 범위 변화만 표현한다. 하나의 원본 변경은 복수 scope 변화와 Endpoint Closure 변화를 유발할 수 있다. LeaveScope에서 원본에 대한 Cascade Deletion이나 ID 이력 폐기를 수행하지 않는다. 로컬 표현에서 제외할 Entity 및 Edge의 변경은 최종 Endpoint Closure에 맞추어 함께 원자 적용한다. Partial View의 불완전성 및 Unknown을 정규 Partial Graph와 구별한다.

조회 조건이나 권한이 변하면 $Q$의 의미도 달라질 수 있다. 예를 들어 데이터 Revision이 그대로더라도 권한이 철회될 수 있으므로 scope의 적용 범위 및 해당 계약을 명시적으로 갱신/재조회한다. 권한 없는 Entity, Attribute 또는 존재 정보를 Delta/Closure/오류 결과에 포함하지 않는다. 접근 철회 이후에는 새 권한에 적합한 표현으로 제한하며 이전 범위의 데이터를 정상 권한 정보로 계속 사용하는 것을 허용하지 않는다. DP-37에서 권위 환경의 권한 검증, Deny by Default 및 선택적 Authorization Capability를 합의한다(제15절). 범위 식별/Version, 실제 정책 구현 및 cache 무효화의 Protocol은 후속 설계 대상이다.

<a id="sec-14-6"></a>
### 14.6. Network failure, request identity and idempotent retry

Client가 경기 입력 등의 Mutation을 제출한 후 실제 DB Commit은 성공했지만 응답을 받기 전 네트워크가 끊어질 수 있다. 이 경우 Client가 그 요청을 Reject되었다고 간주하거나 새로운 Mutation으로 재실행하면 중복 경기 등록이나 랭킹 중복 계산이 발생할 수 있다. DP-34의 Commit outcome unknown을 처리할 수 있어야 한다.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server / authority
    C->>S: Request T001 / base 100
    Note over S: Atomic commit + receipt (Revision 101)
    S--xC: Response lost
    Note over C: Commit outcome unknown
    C->>S: Retry same request T001
    Note over S: Find existing receipt / no new mutation
    S-->>C: Confirm original result
```

*그림 96. 확정 이후 응답이 손실된 요청 T001의 안전한 재시도. 동일한 논리 요청을 식별하여 기존 실행 결과를 확인하고 Mutation을 다시 확정하지 않는다.*

각 논리적 Transaction 요청은 고유한 Request ID로 식별하며, 인증된 호출자/요청 범위 및 Graph ID와 연관된 namespace, 원래 base Revision과 의미적으로 동일한 요청 내용이 검증되어야 한다. Strong한 확정 결과 보장을 제공하는 저장소에서는 해당 요청의 성공 기록과 Graph의 확정 변경을 하나의 원자적 논리 결정으로 관리한다. 서로 경쟁하는 동일 요청의 중복 확정을 방지한다. 다음은 표기 예시이며 API 및 ID 형식의 확정된 문법은 아니다.

```json
{
  "graphId": "G001",
  "requestId": "T001",
  "baseRevision": 100,
  "operations": [
    {
      "op": "addVertex",
      "id": "P123",
      "attrs": {"type": "Player", "name": "John"}
    }
  ]
}
```

동일 논리 요청의 재전송에 대한 **Idempotency(멱등성)**는 요청의 중복 확정을 방지하는 성질이다. 확정 Graph 상태와 필요한 Request outcome 기록을 포함한 권위 있는 상태를 $S$라고 할 때, 성공적으로 처음 실행된 요청 $T$의 안전한 동일 재시도를 다음 추상식으로 나타낼 수 있다(중간에 다른 Transaction이 개입하지 않는 경우).

$$
\operatorname{Apply}(\operatorname{Apply}(S,T),T)
\equiv\operatorname{Apply}(S,T).
$$

실제 의미는 다음과 같다. 먼저 확정된 요청의 ID가 확인되면 같은 base Revision이 현재 권위 있는 Revision과 달라져도 신규 stale Mutation으로 오인하지 않고 기록된 결과를 검증한다. 다른 Transaction이 이미 Commit했다면 재시도 때문에 그 이후 상태를 옛 상태로 되돌리지 않는다. 이는 메시지 자체가 한 번만 전송되거나 응답이 반드시 수신된다는 보장이 아니며, 신규 Request ID를 가진 서로 다른 요청이나 의미적으로 같은 업무 사건의 중복을 자동 Merge하는 정책도 아니다. 별도의 Domain 및 Edge 유일성 검증(DP-18/19)을 유지한다.

| Retry case | Required behavior |
|---|---|
| Same Request ID, same logical request | 기존 기록 확인; 동일 성공을 재확정하지 않음 |
| Same Request ID, different request content | Reject; 기존 실행 결과를 변경하지 않음 |
| New Request ID / provably new | 신규 요청으로 권한, base Revision 및 무결성 검증 |
| Outcome unknown / history unavailable | 과거 실행 여부를 알 수 없다면 임의로 신규 실행하거나 성공을 보고하지 않음 |

기존 결과 확인도 현재 인증 및 권한 정책에 따라 수행하며 다른 호출자의 기록이나 권한 없는 데이터를 반환하지 않는다. Commit 기록의 내구성, Request ID namespace, 내용 정규화·비교, 결과 조회, Reject/미확정 기록, 이력 보존 기간 및 만료 후 안전한 처리의 실제 사양은 후속 설계에서 결정한다. 보존 기간 만료 후에도 과거 Request ID를 신규로 오인하여 재실행하면 안 된다. 필요한 실행 결과/중복 방지 정보는 DP-38의 선택적 전체 History와 별개로 유지한다(제16.10.1절). 이전 확정 결과가 확인되기 전에는 새 Request ID로 임의 재실행하거나 실패를 확정하지 않는다.

<a id="sec-14-7"></a>
### 14.7. Offline changes and consistency guarantees

권한 및 로컬 보관 정책에 부합하는 확정된 캐시의 조회는 Offline 상태에서 허용할 수 있다. 그러나 Client의 연결이 끊긴 동안 권위 있는 Graph의 검증 및 원자 Commit을 수행하지 못하면 로컬 후보를 확정 상태로 인정하지 않는다. 실제 필요성이 있을 때 Pending Transaction 또는 로컬 작성 내용을 확정 표현과 구분하여 유지하고, 연결 복구 후 최신 Revision/권한을 확인하면서 제출 및 재검증한다. 자동 Merge 및 Offline Editing을 초기 구현에 강제하지 않는다.

| Offline capability | Initial policy |
|---|---|
| Read existing scoped snapshot | 권한 및 보관 정책에 따름; stale 표시 |
| Local editing / pending queue | 필요한 경우 선택 지원; confirmed 표현과 분리 |
| Authoritative mutation commit | 권위 있는 상태를 확인할 수 없다면 확정하지 않음 |
| Automatic conflict repair | 초기 기본으로 허용하지 않음 |
| Reconnect / resync | 최신 권한과 scope, Revision 확인; 안전한 재시도 및 재검증 |

분산 일관성의 보장 영역을 다음과 같이 구별한다.

| Area | Contract |
|---|---|
| Authoritative Graph | 모든 확정 상태의 무결성, 원자적 변경과 일관된 Commit 이력 |
| Concurrent mutations | 초기 Graph Revision 및 권위 있는 원자 검사; 명시적 충돌 정책 |
| Server Memory | 표현 중인 확정 Revision과 의미 일치; 오래된 Memory로 신규 변경을 최종 승인하지 않음 |
| Client Memory | 명시된 확정 Revision 및 scope에서 유효한 표현, pending 분리 |
| Delta delivery | base/target 순서, 완전성 및 원자 적용; 중복 적용 금지 |
| Reconnection | 현재 scope/권한에 맞는 Delta 또는 Snapshot 및 Request outcome 확인 |

권위 있는 Graph가 Revision $r_*$에 더 이상 변경되지 않고 현재 권한/scope $Q$가 안정적이며, 필요한 동기화 정보를 얻을 수 있고 재동기화가 정상 완료된다면 해당 Client 표현 $P_c$는 다음을 만족해야 한다.

$$
P_c\equiv\Pi_Q(G_{r_*}).
$$

이 조건은 네트워크가 항상 가용하거나 모든 Client가 모든 순간에 최신 상태라는 보장이 아니다. 무한히 오래된 Replica를 최신으로 간주하지 않으며, 동기화 중에도 권위 있는 Graph의 무결성은 약화되지 않는다.

<a id="sec-14-8"></a>
### 14.8. GetRankPoint initial synchronization architecture

GetRankPoint 초기 응용의 권고안은 다음과 같다. 구체적인 네트워크 전달 기술은 Core Data Model과 독립적인 구현 선택으로 둔다.

| Function | Recommended initial strategy |
|---|---|
| Authoritative state | Persistent Graph(DP-35) |
| Revision | Graph 단위 단일 Revision |
| Mutation request | 명시적 Transaction 및 Request ID |
| Concurrent changes | Optimistic Concurrency Control / Reject stale base |
| Synchronization | 초기 Snapshot + 필요한 Revision-aware Delta 또는 재조회 |
| Client representation | 권한 있는 Partial Graph와 명시적인 scope/completeness |
| Duplicate requests | 동일 논리 Request ID 적용 결과 검증, 중복 확정 금지 |
| Automatic merge / offline editing | 필요한 실제 사용처가 생길 때 명시적 확장 |
| Transport | 단순 Request/Response 우선; Polling, WebSocket 등 필요에 따라 선택 |

예를 들어 경기 입력 및 그에 따른 랭킹 갱신은 응용의 도메인 계산 및 명시 Transaction 경계에서 수행한다. Client가 표시 중인 오래된 전체 선수 정보나 랭킹을 원본에 무단 덮어쓰지 않는다. 현재 실제 GetRankPoint Schema/사용 패턴 및 측정 결과에 따라 구현 세부 정책을 결정한다. 기존 SOCS의 메모리 실행 및 Snapshot/Restore, Decision Tree 분기 등은 이 네트워크 동기화 Protocol에 종속되지 않는다.

정확한 Revision token, Request ID 및 결과 기록의 수명/정규화, Delta 메시지의 문법, scope/권한 Version, 동기화 순서 확인 방법 및 재시도/결과 조회 API, 물리 DB Transaction 및 네트워크 전달 방법은 후속 사양 대상이다. 실제 분산 구현을 지금 완료했다는 의미가 아니다.

<a id="sec-15"></a>
## 15. AGraph Authorization and Access Control (agreed)

**DP-37 / D-21.** Authorization은 AGraph의 구조적 무결성과 독립적인 선택적 Capability이다. 활성화된 경우 기본 정책은 Deny by Default이며 신뢰할 수 있는 권위 실행 환경(Server 등)에서 모든 보호된 Query 및 Mutation의 사용자·서비스, 요청 대상, Operation 및 Context에 대한 권한을 검증한다. Vertex와 Edge를 공통 Entity 권한 대상으로 취급한다. Graph/Type/Entity/Attribute/Operation 단위 정책을 허용하고, 권한 관계 자체를 AGraph로 표현할 수 있지만 강제하지 않는다. 조회 결과의 권한과 Endpoint Closure를 함께 만족시키며 Attribute가 생략된 표현은 Partial View로 구별한다. 변경은 명시적 권한, Revision 및 Graph 무결성을 모두 만족해야 원자적으로 확정한다. 초기 Cascade Deletion은 삭제되는 전체 Entity에 대해 권한을 확인하고 위반 시 전체 Transaction을 Reject한다. 기존 SOCS의 Memory-only 실행에는 Authorization 의존성을 강제하지 않는다.

<a id="sec-15-1"></a>
### 15.1. Authorization versus graph integrity

DP-29의 Graph Transaction/Atomicity와 DP-36의 Revision 검증에 Authorization을 결합한다. Graph Integrity는 자료구조 공리, ID 생애주기, Edge 유일성 및 활성 Schema/Cardinality 등에서 후보 상태의 유효성을 판단한다. Authorization은 사용자 또는 서비스(Principal)가 해당 Operation과 실제 변경 효과를 수행하도록 허용되는지 판단한다. Authentication(신뢰할 수 있는 호출자 식별)과 Authorization(권한 판단)도 별개의 계약이다. 인증되었다는 사실 자체가 Graph 이용 권한을 부여하지 않으며, 명시적으로 허용한 공개 조회는 응용 정책에 따라 익명 Principal에 대해 정의할 수 있다.

사용자 또는 서비스를 $u$, 권위 있는 현재 상태를 $G$, Transaction을 $T$, 그 정상 적용에 따른 후보 상태를 $T(G)$라 하면, 활성화된 Authorization 계약에서 신규 Mutation의 최소 Commit 조건은 다음과 같다.

$$
\operatorname{CommitAllowed}(u,G,T)
=
\operatorname{Authorized}(u,G,T)
\land \operatorname{Valid}(T(G))
\land (r_{\mathrm{base}}=r_{\mathrm{current}}).
$$

이 표기는 개념적 조건이며 단순히 이 Boolean 값을 먼저 검사하고 나중에 보호 없이 쓰는 구현을 의미하지 않는다. 실제로 후보의 생성과 검증, 최신 권한 및 Revision의 검증, Commit은 하나의 일관된 논리 결정이어야 한다. DP-36의 이미 확정된 동일 Request ID의 재시도는 새로운 Mutation이 아니며, 현재 권한에 따라 공개 가능한 기존 결과를 확인하는 것으로 구별한다.

```mermaid
flowchart TD
  A["Transaction Request"] --> B{"Authorization"}
  B -->|"Denied"| R["Reject"]
  B -->|"Allowed"| C{"Revision and Graph Integrity"}
  C -->|"Invalid / conflict"| R
  C -->|"Valid"| D["Atomic Commit"]
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class D good;
  class R bad;
```

*그림 97. Authorization과 Revision/Graph Integrity를 독립적으로 확인하고, 모두 만족할 때만 원자적으로 확정한다. 도식은 개념적 검증 단계이며 실행 순서나 물리 Lock 방식을 확정하지 않는다.*

예컨대 John의 Rating을 1500에서 1600으로 변경하는 것은 자료형 및 Schema 관점에서 유효할 수 있지만 그 변경 권한이 없는 선수의 요청이면 Reject해야 한다. 반대로 권한 있는 관리자나 서비스라도 잘못된 Edge 또는 Cardinality를 등록할 수 없다. 안전한 기본 정책과 요청마다 권한을 검사하는 방향은 OWASP Authorization Cheat Sheet의 일반 지침과도 일치한다. 이 문서는 AGraph에 필요한 논리 계약을 정의하며 구체 보안 시스템의 구현 또는 외부 인증 표준을 확정하지 않는다.

<a id="sec-15-2"></a>
### 15.2. Authorization scope and decision semantics

권한 판단은 다음과 같이 추상화할 수 있다. $U$는 Principal 집합, $O$는 연산 집합, $X$는 해당 Graph의 Entity ID 집합, $C$는 인증된 Principal의 Context 및 권한 정책, Graph/Type/Attribute 식별, 해당 Revision 등의 신뢰할 수 있는 판단 조건이다. Graph 수준 또는 아직 생성되지 않은 Entity를 대상으로 하는 Operation을 포함하기 위해 $R$을 보호 대상(Resource)의 집합으로 정의한다. 기존 Entity 수준에서는 $R=X$인 제한된 경우를 사용한다.

$$
\mathcal{A}:U\times O\times R\times C
\longrightarrow \{\mathrm{Allow},\mathrm{Deny}\}.
$$

$R$에는 Graph, Entity Type, 개별 Entity, Attribute 및 생성 후보·관계 등의 대상을 표현할 수 있다. $O$에는 Query, Traversal, Create, Update, Delete, ChangeType, Merge, Schema 변경 및 권한 관리 등 해당 정책이 지원하는 Operation이 포함될 수 있다. 권한 집합의 실제 구현이나 상속 규칙을 강제하지 않는다. 선택한 상세 수준은 응용별 요구에 따라 선언한다.

| Level | GetRankPoint example |
|---|---|
| Graph-level | GetRankPoint 전체 관리 |
| Entity Type-level | 공개 Match 유형의 Entity 조회 |
| Entity-level | 특정 Player 정보 수정 |
| Edge-level | 특정 League 참가 관계 삭제 |
| Attribute-level | Player 이름 조회 허용, 비공개 이메일 조회 금지 |
| Operation-level | 경기 결과 입력 허용, 삭제 불허 |

Vertex와 Edge가 공통 Entity라는 DP-01~DP-09의 철학은 Authorization에서도 유지된다. Edge 조회/수정 권한과 양 끝점 조회/수정 권한은 서로 자동으로 전파되지 않는다. Entity ID를 안다는 사실, 이미 반환받았다는 사실, Graph의 연결 관계만으로 임의의 Operation이 허용되는 것은 아니다. 생성·변경하는 Edge의 끝점이나 Type 및 Attribute 또한 해당 Operation의 명시적 정책 조건에 따라 검증한다.

**Deny by Default.** Authorization이 활성화된 환경에서는 정책에 의해 명시적으로 허용되는 요청만 수행한다. 정책을 찾지 못하거나 신뢰할 수 있는 권한 판단을 할 수 없는 경우 보호 대상의 이용을 허용하지 않는다. 이 기본 정책은 Authorization Capability 자체를 사용하지 않는 기존 SOCS Memory-only Core에서 모든 연산을 거부한다는 의미가 아니다.

<a id="sec-15-3"></a>
### 15.3. GetRankPoint: shared Player and Club authority

제13.5절에서 하나의 Player Entity가 여러 Club/League에 참가하는 통합 Graph를 모델링했다. 해당 Player가 두 Club에 참가한다는 사실은 두 관리자가 Player에 대한 모든 변경 권한을 획득한다는 의미가 아니다.

```mermaid
flowchart LR
  UA["Club A Admin"] -->|"Manages"| CA["Club A"]
  UB["Club B Admin"] -->|"Manages"| CB["Club B"]
  CA -->|"Organizes"| LA["League A"]
  CB -->|"Organizes"| LB["League B"]
  P(("John")) -->|"ParticipatesIn"| LA
  P -->|"ParticipatesIn"| LB
  classDef shared fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef league fill:#dcfce7,stroke:#15803d,color:#14532d;
  class P shared;
  class LA,LB league;
```

*그림 98. 단일 Player John의 두 Club/League 관계와 각각의 관리 권한. Club별 권한을 분리하며 공유 Entity의 ID와 정체성을 보존한다.*

아래는 GetRankPoint의 초기 권한 정책 예시이다. 실제 운영 중인 응용의 권한 테이블이나 DB Schema를 확인한 결과가 아니며 상세 도메인 규칙을 확정하지 않는다.

| Operation | Club A Admin | Club B Admin |
|---|---|---|
| John의 공개 선수 정보 조회 | Allow | Allow |
| League A 경기 결과 입력 | Allow | Deny |
| League B 경기 결과 입력 | Deny | Allow |
| John의 League A 참가 관계 삭제 | Allow | Deny |
| John의 League B 참가 관계 삭제 | Deny | Allow |
| John의 전체 Player Entity 삭제 | Deny | Deny |
| John의 Global Rating 직접 변경 | Deny | Deny |

Global Rating 변경은 예를 들어 명시적 권한을 부여받은 Ranking Engine이 응용 도메인 규칙에 따라 수행할 수 있다. Club별 관리 권한이 불변 ID를 분리하거나 Player 정보를 중복 저장해야 한다는 뜻은 아니다. 동일 논리 Entity에 대해 별개의 Operation/Attribute/관계 권한을 적용할 수 있다.

<a id="sec-15-4"></a>
### 15.4. Authorization relationships as an AGraph

Role-Based Access Control(RBAC), Attribute-Based Access Control(ABAC), Relationship-Based Access Control(ReBAC) 등 서로 다른 정책 표현과 판단 방식을 사용할 수 있다. AGraph의 명시적인 Edge와 Traversal을 활용하는 Relationship-based 정책이 특히 자연스럽다. 예를 들어 사용자 David가 Club A를 관리하고 그 Club이 League A를 운영하며 League A가 Match 001을 포함한다는 관계를 표현할 수 있다.

```mermaid
flowchart LR
  U["User: David"] -->|"Manages"| C["Club A"]
  C -->|"Organizes"| L["League A"]
  L -->|"Contains"| M["Match 001"]
  R["Ranking Engine"] -->|"CanUpdateRating"| P["Player: John"]
  classDef principal fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef target fill:#dcfce7,stroke:#15803d,color:#14532d;
  class U,R principal;
  class M,P target;
```

*그림 99. AGraph로 관리 관계를 나타내는 ReBAC 예시. 명시된 정책이 허용한 관계 경로만 Operation의 권한으로 해석된다. Ranking Engine의 Rating 변경 권한은 별도로 부여한다.*

예시적인 권한 규칙을 다음과 같이 정의한다.

$$
\begin{aligned}
\operatorname{CanEditMatch}(u,m)\iff \exists c,l:\quad&
\operatorname{Manages}(u,c)\\
&\land\operatorname{Organizes}(c,l)\\
&\land\operatorname{Contains}(l,m).
\end{aligned}
$$

각 술어는 명시적인 방향, Type 및 적용 Context를 갖는 관계의 존재를 나타낸다. 실제 정책에는 해당 사용자의 유효성, 적용 Club, Operation, 필요한 서비스 권한 등의 조건을 추가할 수 있다. 이 예시에서 정책의 권한 경로는 일반 Graph Traversal의 임의의 경로와 다르다. 모든 연결, 역방향 관계, cycle 또는 Edge-to-Edge 참조가 자동으로 권한 상속을 발생시키지 않는다.

권한을 나타내는 User/Service/Role 및 관리 관계를 AGraph의 Entity/Edge로 모델링하는 것은 허용하되 강제하지 않는다. 하나의 논리 Graph 내에 보호된 권한 영역을 둘 수도 있고, 별도의 정책 저장소에서 결정하도록 할 수도 있다. 별도의 Graph를 사용하는 경우 DP-24 및 Graph-local identity를 위반하는 암묵적 Attribute 참조나 교차 Graph endpoint를 도입하지 않는다. 명시적인 정책 계약에 따라 보호 대상의 식별 및 권한 판단을 연결한다.

일반 응용 사용자가 자신의 Manages Edge를 추가하거나 Role 등을 수정하여 스스로 권한을 확대하지 못하도록 권한 정책과 관리 Entity 및 Edge, Schema/관리 Operation을 보호한다. 권한 부여·철회 자체에도 권한이 필요하며 승인되지 않은 후보 정책을 이용해 같은 Transaction을 스스로 승인할 수 없다. 구체적인 권한 관리와 위임, Role/정책 규칙 및 정책 충돌 해석은 후속 설계한다.

<a id="sec-15-5"></a>
### 15.5. Authorized Partial Graph and traversal

DP-30, DP-31, DP-36의 Partial Graph, Query 및 동기화는 권한을 우회할 수 없다. 현재 Principal $u$가 존재, Record, 전체 Attribute 및 (Edge인 경우) 관계 정보를 반환받을 권한이 있는 Entity의 후보 집합을 $X_u$라고 하자. 조회 조건 내에서 선택 및 필요한 허용 Endpoint Closure를 적용한 정규 Partial Graph의 Entity 집합을 $Y_u$라고 하면 다음 조건을 동시에 만족해야 한다.

$$
Y_u\subseteq X_u,
\qquad
\forall e\in Y_u\cap E:
\quad s(e),t(e)\in Y_u.
$$

```mermaid
flowchart TB
  subgraph G["Authoritative Graph"]
    A(("A")) -->|"E1"| B(("B"))
    B -->|"E2"| C(("C"))
  end
  subgraph Q["Authorized Partial Graph"]
    A2(("A")) -->|"E1"| B2(("B"))
    X["C and E2 excluded"]
  end
  G -->|"Authorized projection"| Q
  classDef allowed fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef denied fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class A,B,A2,B2 allowed;
  class C,X denied;
```

*그림 100. C를 조회할 권한이 없으므로 C를 끝점으로 갖는 E2도 정상 Partial Graph에서 제외한다. 주석은 설명용일 뿐 Client에 C의 존재를 공개해야 한다는 의미가 아니다.*

정규 Partial Graph를 만들 수 있는지 검사할 때 권한이 허용된 끝점만 Closure에 포함할 수 있다. 불가피하게 권한 없는 끝점이 필요한 Edge는 제외하며, 해당 Edge를 참조하는 다른 Edge 역시 Endpoint Closure를 만족할 때까지 재귀적으로 검사한다. 명시적인 Query Contract에 따라 허용된 닫힌 부분 결과로 제한하거나 필요한 정보가 없는 경우 Reject/Partial View로 반환할 수 있다. 제외된 Entity의 존재, ID, 숨겨진 관계 수 등 보호 정보를 공개하지 않으면서 제공할 수 있는 범위의 완전성을 명시한다. 어떤 Attribute만 조회할 수 있을 때는 그 Entity의 일부 Attribute를 정상 Entity Record인 것처럼 구성하지 않고 Partial View로 구별한다.

초기 Query/Traversal 정책은 사용자에게 허용된 Graph 범위에서 읽기와 경로 확장을 허용하는 것이다. 권한 없는 Entity나 Edge를 결과의 연결 경로, 결과 개수, 집계, 오류, Metadata, 부가 정보 등으로 노출하지 않는다. 단, 권한 판단을 수행하는 신뢰할 수 있는 정책 평가자가 필요한 보호된 권한 정보를 내부적으로 읽는 행위는 사용자에게 그 정보를 전송하거나 일반 Graph Query를 허가하는 것과 다르다.

DP-36에서 정한 권한 적용 scope의 변경 역시 동일하게 검증한다. 권한 철회 시 보호 대상의 추가 제공을 금지하고 새 권한에 맞는 표현으로 갱신하거나 재조회한다. 데이터 Revision이 같아도 권한 판단 Context는 다를 수 있다. 기존에 이미 전달한 정보를 사용자 기기에서 완전히 회수 또는 삭제할 수 있다고 가정하지 않는다. 권한 Version, Cache 무효화 및 scope 갱신의 실제 기술 계약은 후속 설계한다.

<a id="sec-15-5-1"></a>
#### 15.5.1. Authorization-aware Partial View and synchronization (agreed DP-12/30/36/37)

**Issue 7 — 합의.** DP-12의 Endpoint Closure는 정규 Full/Partial Graph의 구조 공리이며, 권한에 의해 생략된 정보가 있는 표현은 그 공리 및 DP-30의 전체 Attribute 보존 조건을 완화하는 예외가 아니다. 별도의 Partial View로 명시한다. 권한 내에서 선택된 Entity 각각의 전체 Attribute Map과 재귀 Endpoint Closure를 모두 확보할 수 있는 경우에만 정규 Partial Graph로 반환한다. 필요한 권한이 부족하면 요청 계약에 따른 범위 제한, Partial View 또는 Reject를 적용한다.

예를 들어 GetRankPoint의 Player P001은 Administrator에게 전체 Record가 반환될 수 있으나 일반 사용자는 email의 조회 권한이 없을 수 있다.

```mermaid
flowchart TB
  S["Authoritative Player P001<br/>type: Player; name: John<br/>email: john@example.com; rank: 1500"]
  A["Administrator<br/>P001; type: Player; name: John<br/>email: john@example.com; rank: 1500"]
  U["Regular user: Partial View<br/>P001; type: Player; name: John<br/>rank: 1500"]
  S --> A
  S --> U
```

*그림 101. 같은 논리 Entity P001의 권한별 표현. Administrator의 Record에는 모든 Attribute가 있지만 일반 사용자의 제한된 표현에는 email이 없다. 숨겨진 key 자체의 존재를 알려야 한다는 뜻은 아니다.*

원본 Graph의 Attribute 함수를 $a_G$, Client View의 Attribute 함수를 $a_C$라고 하자. 포함된 Entity $x$에 대해 정규 Partial Graph는 다음 조건을 만족한다.

$$
a_C(x)=a_G(x).
$$

Attribute projection으로 원본의 일부 Attribute가 생략되면 다음과 같은 경우가 성립한다.

$$
\operatorname{dom}(a_C(x))\subsetneq\operatorname{dom}(a_G(x)).
$$

이 경우는 Partial View이며 값과 key가 누락되어 있다는 사실을 원본에 해당 key가 존재하지 않거나 그 값이 Null이라는 정보로 해석하지 않는다. 포함되지 않은 Entity 및 Edge 역시 원본에서 삭제되었다고 간주할 수 없다. 응답의 오류, 집계, Metadata 또는 생략된 key 목록 등으로 보호 정보를 노출해서는 안 된다.

**명시적 Mutation.** Client는 권한이 있는 명시적 변경 Operation을 요청한다. 일반 사용자가 Player P001의 이름만 John Kim으로 바꾸는 경우 요청하지 않은 email과 rank는 원본에서 그대로 유지되어야 한다. Partial View에 기반한 전체 Record Replacement로 누락 Attribute를 제거하지 않는다. Attribute 삭제는 권한 검증을 통과한 명시적인 삭제 Operation에 의해서만 이루어진다.

```mermaid
flowchart TB
  S["Original: P001<br/>name: John; email: john@example.com; rank: 1500"]
  M["SetAttribute(P001, name, John Kim)"]
  T["Correct<br/>name: John Kim; email unchanged; rank unchanged"]
  F["Incorrect<br/>name: John Kim; email/rank deleted"]
  S --> M
  M --> T
  M -. "Do not replace" .-> F
```

*그림 102. 제한된 Client에서 이름 변경만 요청할 때, 의도하지 않은 email 및 rank 삭제는 금지한다. 권위 Server가 최신 권한, 원본 Revision 및 모든 적용 공리에 따라 변경을 검증한다.*

제15.5절의 Endpoint Closure 그림(그림 100)에서처럼 권한 없는 C 및 E2를 정규 Partial Graph에서 제외한다. E2를 끝점으로 갖는 Edge도 재귀적으로 판단하며, 보호 Entity를 임의 Placeholder로 만들거나 ID를 반환하여 권한을 우회하지 않는다. Client 표현에서 제외하는 행위는 원본 Graph의 Cascade Deletion과 다른 연산이다. 권한 적용 범위의 완전성을 전체 Graph의 완전성과 혼동하지 않는다.

**Revision과 Authorization Context.** Graph Revision은 확정 Graph 데이터 상태의 식별자이며 권한 적용 Context와 동일하지 않다. 같은 Graph ID $g$, Revision $r$, Query Scope $q$에서도 권한 Context $\kappa$가 다를 수 있다. View의 유효성을 판단하기 위한 논리적 식별 정보는 다음과 같이 구별한다.

$$
\mathrm{ViewContext}=(g,r,q,\kappa).
$$

$\kappa$는 Principal 및 현재 적용 권한 Context를 식별하기 위한 추상 개념이며 실제 토큰, 정책 Version 및 Cache key의 구체 문법을 확정하지 않는다. 권한 변경 시 Graph 데이터 Revision이 그대로라도 새로운 Context에서 Client 표현을 갱신, 무효화 또는 재조회해야 한다. 이전 Context에서 승인된 결과를 새로운 Context에서 승인된 것으로 간주하지 않는다. 권위 Server는 매 보호 요청마다 최신 권한을 강제하며 철회 이후의 추가 제공을 금지한다. 이미 전달된 정보의 원격 완전 회수나 삭제는 보장하지 않는다.

```mermaid
flowchart TB
  B["Before: G001 / Revision 1024<br/>Authorization Context: Administrator<br/>Email access allowed"]
  C["Administrator privilege revoked<br/>No Graph-data mutation"]
  A["After: G001 / Revision 1024<br/>Authorization Context: Regular user<br/>Email access denied"]
  B --> C --> A
```

*그림 103. Graph Revision이 같더라도 권한 Context가 변경될 수 있으므로 Client 표현을 갱신하거나 무효화한다. 이전에 이미 전달된 정보의 완전한 회수는 가정하지 않는다.*

이 계약은 DP-12의 구조 공리를 변경하지 않고 DP-30/36/37을 일관되게 연결한다. Partial View는 원본과의 관계 및 정보 제한을 명시한 별도 payload이며, 정규 AGraph의 완전한 Record 또는 Checkpoint로 오인하지 않는다. 기존 Memory-only SOCS의 권한 없는 실행 경로는 변경하지 않는다. 실제 권한 판단, Query, Mutation 및 동기화 Protocol의 문법은 후속 구현에서 정한다.

<a id="sec-15-6"></a>
### 15.6. Authorization for cascade deletion and atomic mutations

DP-22의 Cascade Deletion은 입력 대상이 Vertex인지 Edge인지에 관계없이 해당 Entity에 의존하는 Edge들을 모두 재귀적으로 삭제한다. 삭제 대상 $x$와 현재 권위 있는 Graph에서 구한 최소 삭제 집합 $D_G(x)$에 대해 초기 권한 정책은 다음과 같다.

$$
\operatorname{AuthorizedDelete}(u,G,x)
\iff
\forall y\in D_G(x):
\ \operatorname{CanDelete}(u,y)=\mathrm{True}.
$$

이는 삭제 집합의 개별 Entity 삭제가 승인돼야 한다는 초기 보수적 정책이다. 전체 효과를 승인하더라도 최종 Graph가 모든 적용 가능한 공리 및 Schema/Cardinality 제약을 만족해야 한다.

```mermaid
flowchart TD
  A["Club A Admin"] -->|"Delete request"| P["John"]
  P --> EA["League A participation"]
  P --> EB["League B participation"]
  EA --> C{"Authorize all deletion effects"}
  EB --> C
  C -->|"Unauthorized effect"| R["Reject entire transaction"]
  classDef denied fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  class R,EB denied;
```

*그림 104. Club A 관리자가 John의 전체 Player Entity를 삭제하려 할 때 Club B 참가 관계까지 영향을 받을 수 있다. 전체 삭제 효과에 대한 권한이 없으면 Transaction 전체를 Reject한다.*

개별 요청 대상에만 권한이 있다고 해서 Cascade가 발생시키는 다른 보호 Entity 삭제가 허용되는 것은 아니다. 삭제 권한 검증 중 숨겨진 Entity나 관계의 정보를 호출자에게 누설하지 않는다. 여러 Operation의 Transaction, Type 변경, Merge, Schema Migration 등도 실제 보호 대상에 미치는 효과를 명시적 정책에 따라 검증한다. 권한 부족으로 발생한 실패는 일부 Edge 또는 Entity를 남긴 비정상적인 상태로 확정하는 방식으로 처리하지 않는다. 필요한 서비스 전용 삭제/자동 처리 규칙은 초기 기본 정책을 우회하는 암묵적 예외가 아니라 명시적이고 별도로 권한이 부여된 정책으로 검토한다.

DP-29/36에 따라 Mutation의 권한, 권위 있는 Revision 및 실제 변경 효과의 검증과 확정 사이에 권한이나 관련 상태가 달라지면 보호되지 않은 기존 승인 결과로 Commit하지 않는다. 최신 상태 및 권한에 대한 동등한 원자적 결정을 보장하거나 충돌/권한 오류로 Reject한다. 이 원칙은 물리적으로 단일 DB Transaction을 사용할지, 별도의 정책 Version 및 직렬화 계약으로 보장할지를 확정하는 것이 아니다.

<a id="sec-15-7"></a>
### 15.7. Optional authorization module and conformance

Authorization은 Core 구조를 바꾸는 필수 요소가 아니라 순수 Memory-only 실행과 보호된 다중 사용자 실행을 구별하는 선택적 기능이다. GetRankPoint 같은 보호된 Server 환경에서 사용할 논리적 계층의 예시는 다음과 같다.

```mermaid
flowchart TD
  A["Application / GetRankPoint / Web API"] --> B["Authorization Module<br/>Principal / Role / Relationship / Policy"]
  B --> C["AGraph Core<br/>Entity / Query / Mutation / Validation / Transaction"]
  C --> D["Persistence Manager / Storage Adapter<br/>MongoDB / SQL / File"]
  classDef app fill:#f1f5f9,stroke:#64748b,color:#334155;
  classDef policy fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef core fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef storage fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A app;
  class B policy;
  class C core;
  class D storage;
```

*그림 105. 선택적 Authorization Module과 공통 Core 및 Persistence 계층의 역할 분리. 실제 보호된 실행 환경에서는 Core나 Adapter로 직접 접근하여 검사를 우회하는 경로가 허용되지 않는다.*

Authorization을 활성화한 환경에서는 Client의 UI 버튼 표시, Local AGraph 또는 Client가 제출한 Role/권한 정보만 신뢰하여 보호된 요청을 확정하지 않는다. 신뢰할 수 있는 Server 등 권위 실행 환경에서 Principal과 현재 정책을 확인하고 보호된 모든 조회·변경 경로에 적용한다. Client 검사는 사용자 경험을 위한 보조 기능일 뿐 권한 강제의 대체가 아니다. Query/Delta/Export/Retry 결과 전달, bulk mutation, Graph 및 Schema 관리, 저장 Adapter 등의 직접 접근 역시 보호 정책을 우회하지 않도록 구성한다. 실제 API 및 오류 코드는 DP-34의 공통 계약과 호환하도록 후속 정의한다. 오류 및 결과의 표현은 권한 판단 정보를 불필요하게 누설하지 않아야 한다.

권한 관리 지원을 선언한 구현은 같은 Principal/정책/Graph 상태/Revision 및 Operation에서 일관된 권한 의미를 보존해야 한다. 제12.8절의 C-151~C-162를 공통 검증 시나리오로 추가한다. 기존 SOCS의 메모리 Graph 및 Optimization, Snapshot/Restore, Decision Tree의 사용은 로그인, 네트워크 또는 Authorization Module에 의존시키지 않는다. 실제 Server 구현, 정책 문법과 보관 및 권한 수명, 인증/위임, 충돌 해결, 정책 Revision/캐시/보호 및 Regression Test는 후속 구현 과제이다.

<a id="sec-16"></a>
## 16. AGraph History, Audit and Recovery (agreed)

**DP-38 / D-22.** History, Audit 및 과거 상태 재구성·복구는 Snapshot, 확정 Delta 또는 동등한 표현을 통해 제공할 수 있는 선택적 Capability이다. 선언된 이력 보존 범위 안에서 확정 이력은 Append-only를 기본으로 하며 조용히 재작성하지 않는다. 권위 있는 Graph의 과거 상태 복원 또는 잘못된 업무 변경의 보정은 명시적으로 검증된 새 Transaction과 새 Revision으로 확정하며 Graph/Entity 정체성과 생애주기 ID 할당 보장을 유지한다. 동일 Entity의 명시적 복원은 새 Entity에 과거 ID를 재할당하는 것과 구별하여 조건부로 허용하고, 실제 사용 사례가 생길 때 구현한다. 장애 복구는 복구 가능한 확정 상태를 재구성하며 외부 효과를 중복 실행하지 않는다. 기존 SOCS의 Memory-only Snapshot/Restore와 Simulation Branch의 의미를 보호한다. History/Audit를 사용하지 않는 경우에도 DP-20/35/36의 ID 할당, 영속성 및 중복 Commit 방지에 필요한 정보는 해당 지원 계약에 따라 유지한다.

<a id="sec-16-1"></a>
### 16.1. Graph history and committed changes

제14.2절의 순서 있는 확정 상태열을 확장한다. 동일 논리 Graph의 성공적으로 확정된 Transaction을 $T_1,\ldots,T_n$, 그 결과를 $G_0,\ldots,G_n$이라 할 때, 추상적인 Graph History를 다음과 같이 나타낼 수 있다.

$$
G_0\xrightarrow{T_1}G_1\xrightarrow{T_2}G_2
\xrightarrow{T_3}\cdots\xrightarrow{T_n}G_n,
\qquad
\mathcal H_n=(G_0,T_1,G_1,\ldots,T_n,G_n).
$$

$$
\forall i:\quad \operatorname{Valid}(G_i)=\mathrm{True}.
$$

여기서 $G_i$는 해당 확정 Revision의 Graph 내용이며, 해당 Schema와 ID 할당 이력 등 논리 상태에 필요한 Metadata를 함께 고려한다. 순서 표기 $i$는 논리적 이력 순서이며 실제 Revision token이 연속 정수이거나 시간과 같아야 한다는 의미가 아니다. 실패한 Transaction이나 미확정 후보는 이 상태열의 새로운 확정 상태가 아니다. DP-36의 성공한 동일 Request ID 재시도도 이미 확정된 결과를 확인하는 것이며 추가 확정 변경을 발생시키지 않는다.

```mermaid
flowchart LR
  G0["Revision 100"] -->|"T1"| G1["Revision 101"]
  G1 -->|"T2"| G2["Revision 102"]
  G2 -->|"T3"| G3["Revision 103"]
  classDef hist fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef now fill:#dcfce7,stroke:#15803d,color:#14532d;
  class G0,G1,G2 hist;
  class G3 now;
```

*그림 106. 동일 Graph ID의 확정 History. 과거 Revision과 최신 Revision을 구별하고 성공한 Transaction의 논리적 순서를 보존한다.*

추상 History가 모든 $G_i$의 물리적 전체 복사본을 저장하라는 의미는 아니다. 지원하는 보존 범위의 특정 상태를 재구성할 수 있는 표현으로 구현할 수 있다.

<a id="sec-16-2"></a>
### 16.2. History representation: full snapshots, deltas and hybrid checkpoints

**A. 모든 Revision의 Full Snapshot.** 각 Revision의 전체 상태를 직접 보존한다. 전체 상태의 저장 크기가 대략 일정하여 $S$이고 최초 상태 포함 $n+1$개의 Snapshot을 보존한다면 단순한 공간 추정치는 다음과 같다.

$$
M_A\approx(n+1)S.
$$

```mermaid
flowchart LR
  S0["Full Graph<br/>Rev 100"] --> S1["Full Graph<br/>Rev 101"]
  S1 --> S2["Full Graph<br/>Rev 102"]
  S2 --> S3["Full Graph<br/>Rev 103"]
  classDef full fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class S0,S1,S2,S3 full;
```

*그림 107. 방법 A: 모든 확정 Revision마다 Full Snapshot을 저장한다. 직접 과거 상태 조회가 가능하지만 동일 정보를 반복 보존할 수 있다.*

**B. 초기 Snapshot과 확정 Delta.** 최초 상태와 DP-33/35/36에 따른 Revision-aware 확정 변경을 순서대로 보존한다.

$$
\Delta_i=\operatorname{Diff}(G_{i-1},G_i),
\qquad G_i\equiv\operatorname{Apply}(G_{i-1},\Delta_i),
$$

$$
M_B\approx S+\sum_{i=1}^{n}|\Delta_i|.
$$

```mermaid
flowchart LR
  S["Full Snapshot<br/>Rev 100"] --> D1["Delta<br/>100 to 101"]
  D1 --> D2["Delta<br/>101 to 102"]
  D2 --> D3["Delta<br/>102 to 103"]
  classDef full fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef delta fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class S full;
  class D1,D2,D3 delta;
```

*그림 108. 방법 B: 초기 Full Snapshot과 순서 있는 확정 Delta를 저장한다. 변경 정보가 작을 때 공간을 절약할 수 있지만 복원할 Delta의 길이가 늘어날 수 있다.*

**C. 주기적 Full Checkpoint와 Delta(Hybrid).** 필요한 Revision마다 일관된 전체 Checkpoint를 저장하고 사이의 변경을 기록한다. Revision $i$를 복원할 수 있는 가장 가까운 이전 Checkpoint $G_j$와 끊김 없는 확정 Delta 연쇄가 보존되어 있다면 다음과 같이 복원한다.

$$
\operatorname{Reconstruct}(i)=
\operatorname{ApplySeq}(G_j,\Delta_{j+1},\ldots,\Delta_i).
$$

```mermaid
flowchart LR
  C0["Full<br/>100"] --> D1["Delta<br/>101"]
  D1 --> D2["Delta<br/>102"]
  D2 --> C3["Full<br/>103"]
  C3 --> D4["Delta<br/>104"]
  D4 --> D5["Delta<br/>105"]
  D5 --> C6["Full<br/>106"]
  classDef full fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef delta fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class C0,C3,C6 full;
  class D1,D2,D4,D5 delta;
```

*그림 109. 방법 C: 주기적 Full Checkpoint와 Incremental Change. 그림의 103/106 Checkpoint는 그 상태의 완전한 표현을 뜻하며 이력 계약에 필요한 해당 변경 기록은 별도로 보존할 수 있다.*

| Approach | Storage characteristics | Reconstruction characteristics |
|---|---|---|
| A: Full Snapshot | 전체 상태의 반복 저장 | 원하는 보존 Revision을 직접 적재 |
| B: Initial Snapshot + Delta | 변경이 작으면 공간 절약 가능 | 최초 보존 기준점부터 Delta 연쇄 적용 |
| C: Periodic Checkpoint + Delta | Checkpoint 간격으로 절충 가능 | 가까운 기준점부터 필요한 Delta 적용 |

위 비용 비교는 설명용이며 압축, 중복 제거, Metadata·Index, 기록 수명과 상태 크기 변화, DB 구현 등을 고려한 실제 Benchmark가 아니다. 방법 A/B/C를 모두 허용한다. 초기 GetRankPoint의 권장 방법은 C이며 구체 Checkpoint 주기 및 이력 보존 정책은 workload 및 복구 요구를 분석해 결정한다. 이는 제13.4절의 물리 Collection 레이아웃 A/B/C와 다른 선택 축이다.

복원에는 원본 Graph ID, 목표 Revision, 완전한 기준점과 필요한 확정 변경이 있어야 한다. Schema Version 및 실제 ID 할당 생애주기, 필요에 따라 Commit 결과 등 해당 지원 계약의 Metadata를 보존한다. Delta의 base/target 불일치 또는 누락이 있으면 완전한 복원이라고 주장하지 않는다. 실제 과거 업무 연산을 다시 실행하여 당시 상태를 추정하는 것과 확정 변경 효과를 재구성하는 것을 구별한다.

<a id="sec-16-3"></a>
### 16.3. Audit trail and retained history

Graph History는 무엇이 확정됐는지 나타내고, Audit Trail은 누가(Principal), 언제, 어떤 요청 및 사유로 변경을 수행했는지 설명한다. 변경 사유는 필요한 응용 Operation에서 명시하도록 할 수 있다. 시간 표기는 감사에 유용하지만 Graph Revision의 논리 순서를 대신하지 않는다. 다음은 GetRankPoint의 경기 결과 수정에 대한 예시적인 감사 기록이다. 예시 ID, 날짜, Operation 및 필드 이름은 실제 운영 데이터나 확정된 API 형식이 아니다.

```json
{
  "graphId": "G001",
  "transactionId": "T105",
  "requestId": "REQ105",
  "baseRevision": 104,
  "targetRevision": 105,
  "actor": "Admin001",
  "timestamp": "2026-12-26T22:00:00Z",
  "reason": "Correct match result",
  "schemaVersion": "1",
  "operations": [
    {
      "operation": "UpdateAttribute",
      "entityId": "M001",
      "attribute": "score",
      "oldValue": "6-4",
      "newValue": "4-6"
    }
  ]
}
```

| Field | Purpose |
|---|---|
| Graph ID / Transaction ID | 해당 확정 변경의 논리 식별 |
| Request ID | DP-36의 중복 Commit 방지 및 기존 결과 확인 |
| Base/target Revision | 실제 확정 상태의 논리적 연결 |
| Actor | 신뢰할 수 있는 실행 Principal |
| Timestamp | 변경 및 감사 사건의 시간 정보 |
| Reason | 필요한 경우 변경의 응용상 사유 |
| Operations / committed Delta | 실제 확정 변경 효과 및 관련 대상 |
| Schema Version | 당시 적용된 Schema 식별 |

History 지원을 선언한 경우 확정 변경과 필요한 이력 기록의 정합성을 하나의 원자적 논리 결정으로 보장한다. Audit을 지원할 경우 선언한 감사 정보와 해당 Commit의 대응 역시 보장한다. 별도의 물리 저장소를 사용하는 경우에도 이력 누락, 미확정 후보의 확정 기록, 중복 기록을 정상 상태로 허용해서는 안 된다. 실제 확정 Delta는 원래 요청의 고수준 Operation과 같지 않을 수 있으며 재계산/자동 Cascade 등 확정 효과를 반영한다. 거부된 요청, 권한 위반 및 시스템 오류를 별도의 감사 사건으로 기록할 수 있으나 새 확정 Graph Revision으로 오인하지 않는다.

보존 범위 내 이력에 대한 Append-only 원칙은 정상적인 수정이 과거 확정 변경을 삭제하거나 바꾸는 방식이 아니라 새 기록으로 추가됨을 뜻한다. 무기한·무제한 보관 자체를 강제하지 않는다. 응용별로 보존 기간, 접근 권한, 보관/정리 정책을 선언하고 삭제나 압축 후에 지원하는 복원 가능 범위를 정확히 알린다. 과거 기록에는 현재 삭제되거나 접근 권한이 철회된 Attribute 및 관계가 있을 수 있으므로 제15절의 권한을 History 조회, Audit, Export, 복구 요청 및 응답에도 적용한다. 과거에 권한이 있었다는 이유만으로 현재 비공개 History를 제공하지 않는다. 감사 기록/Delta의 보호 및 데이터 최소화, 물리적 보존·정리 방식은 후속 설계한다. 복원용 History 삭제가 DP-20의 ID 재사용 금지 또는 DP-36의 재시도 보장을 암묵적으로 약화시켜서는 안 된다.

<a id="sec-16-4"></a>
### 16.4. Historical reconstruction versus authoritative restoration

현재 확정 Revision이 105이고 과거 Revision 102의 상태를 원하는 경우, 읽기 전용 History 조회(또는 독립적인 Snapshot 표현)와 권위 있는 현재 Graph의 업무 상태 변경을 구별한다.

```mermaid
flowchart TB
  subgraph A["A: rewind authoritative history (not default)"]
    A102["102"] --> A103["103"] --> A104["104"] --> A105["105"]
    A105 -. "Erase later history?" .-> A102
  end
  subgraph B["B: append a validated restoration"]
    B102["102"] --> B103["103"] --> B104["104"] --> B105["105"]
    B105 --> B106["106 / restoration"]
    B102 -. "Eligible past content" .-> B106
  end
  classDef reject fill:#fee2e2,stroke:#dc2626,color:#991b1b;
  classDef valid fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A103,A104,A105 reject;
  class B106 valid;
```

*그림 110. 권위 Graph의 Revision을 과거로 조용히 되돌리는 방법 A와, 과거 이력을 보존한 채 새 Transaction에서 복원하는 방법 B를 비교한다. 기본 정책은 B이다.*

정상 운영에서 과거 확정 History를 지우고 최신 Revision token을 과거 값으로 되돌리지 않는다. 필요한 내용의 복원은 현재 상태를 base로 하는 명시적인 복원 Transaction으로 나타낸다.

$$
G_{106}=\operatorname{Apply}(G_{105},T_{\mathrm{restore}}).
$$

$T_{\mathrm{restore}}$는 과거 상태를 참고하여 정의한 적법한 변경으로서 DP-27/29/36/37에 따라 현재 Schema, 관계 및 ID 생애주기, 권한, Revision 등을 검증한다. 현재 상태와 과거 상태의 모든 Metadata를 동일하게 덮어쓰는 것이 아니며, 선택한 복원 대상의 내용만 동등하게 만들 수 있다. 동일한 현재 Graph ID와 불변 Entity ID를 보존하며 새로운 확정 Revision을 생성한다. 복원 전후의 활성 ID 집합은 달라질 수 있지만 DP-20의 누적 할당 집합은 축소할 수 없다.

$$
A_{105}\subseteq A_{106},
\qquad N_{105}\cap A_{105}=\varnothing.
$$

예를 들어 Revision 102 이후에 할당되어 현재는 삭제된 ID도 새 Entity의 신규 ID 후보가 되어서는 안 된다. 권위 있는 전체 그래프를 복원할 때도 과거의 Schema, 권한, Request 결과 기록 등 현재 계약을 자동으로 과거로 돌리지 않는다. 과거 Schema로 돌아갈 필요가 있다면 별도의 명시적 Schema 변경/Migration 정책을 적용한다. 기존 권한 및 부여/철회 이력 또한 일반 데이터 복원으로 우회하지 않는다. 전체를 되돌리는 대신 영향을 받은 변경을 보정하는 Compensating Transaction을 일반적인 업무 오류 처리로 권장한다. 현재의 정상 변경과 충돌하거나 정확한 복원 대상 확인이 불가능하면 Reject하며, 복원 API/계획 및 세부 오류는 후속 사양이다.

<a id="sec-16-5"></a>
### 16.5. Entity restoration without identity reuse

DP-20은 기존에 할당한 ID를 다른 신규 Entity로 재할당하는 것을 금지한다. 특정 Revision의 과거 Entity 조회는 신규 할당이 아니다. 동일 논리 Entity의 명시적 복원과 신규 Entity 생성도 구별한다.

$$
\operatorname{RestoreEntity}(x)
\ne
\operatorname{CreateNewEntity}(x).
$$

복원을 지원할 경우 현재 활성 집합 $X_r$에 없는 과거 할당 ID $x\in A_r\setminus X_r$에 대해, 보호된 이력에서 동일한 원래 Entity임을 검증하고 새 Revision에서 그 Entity를 재활성화하는 별도의 명시적 연산으로 모델링할 수 있다. 복원 ID는 신규 할당 집합 $N_r$에 포함하지 않으며 $A_{r+1}$에서 과거 할당 이력을 제거하지 않는다. ID만 같거나 Attribute가 같다는 사실은 동일한 원래 Entity임을 증명하기에 충분하지 않다.

| Operation | Initial policy |
|---|---|
| 과거 Revision에서 John 조회 | 보존 범위 및 조회 권한 안에서 허용 |
| John의 삭제된 ID를 신규 선수에게 할당 | 금지 |
| 동일한 원래 John Entity임을 확인하고 명시적으로 복원 | 추상적으로 조건부 허용; 필요한 실제 사용처에서 구현 |
| 복원 시 과거 Edge를 검증 없이 일괄 등록 | 금지 |
| 명시적 Merge로 제거된 Entity 복원 | 별도 Mapping·정합성·정체성 검증 대상; 자동 복원 금지 |

일반 AddVertex/AddEdge는 미할당 ID만 허용한다. 권위 있는 상태에서 복원 연산의 정체성 및 최초 할당 Kind의 증거(DP-11), 권한, 현재 Schema/Cardinality, Edge 내용 유일성, Endpoint Closure 및 현재 관계를 검사한 뒤 원자적으로 확정한다. Edge-to-Edge 참조를 복원하는 경우에도 동일한 Core 공리를 지킨다. 검증할 이력이 없거나 원래 Entity임을 보장할 수 없으면 동일 ID 복원을 허용하지 않는다. 과거 Entity 복원 지원이 아직 구현되지 않았다고 해서 정규 과거 상태 조회/재구성을 제한할 필요는 없다. 기존 SOCS의 Snapshot/Restore 계산 의미는 제16.7절에 따라 회귀 검증하며 API는 DP-16에 따라 변경 가능하다.

<a id="sec-16-6"></a>
### 16.6. GetRankPoint example: correcting a match and derived rankings

예를 들어 경기 결과에 의존하는 Ranking Engine이 다음과 같은 순차 계산을 수행한다고 가정한다. $M_i$는 $i$번째 경기, $R_i$는 해당 경기 후의 Rating 상태, $F$는 규칙에 맞는 도메인 계산이다.

$$
R_i=F(R_{i-1},M_i).
$$

```mermaid
flowchart TD
  S["Initial Ranking"] --> M1["Match 001 / John wins"]
  M1 --> R1["Ranking after Match 001"]
  R1 --> M2["Match 002"]
  M2 --> R2["Ranking after Match 002"]
  R2 --> M3["Match 003"]
  M3 --> R3["Current Ranking"]
```

*그림 111. 각 경기 결과와 이전 Ranking에 의존하는 순차 Ranking 계산의 예. 경기 001의 결과가 이후 Rating에 영향을 줄 수 있다.*

나중에 Match 001의 결과가 잘못 입력되었다는 사실이 확인되면, 이전의 정상 경기 기록을 삭제하거나 해당 변경 전 Revision을 최신 상태로 만드는 대신 Match 001의 업무 내용을 명시적으로 보정한다. 이후 Rating 계산이 이전 Rating에 의존하는 경우 영향을 받는 결과를 재계산한다.

$$
\begin{aligned}
M_1&\longrightarrow M'_1,\\
R'_1&=F(R_0,M'_1),\\
R'_2&=F(R'_1,M_2),\\
R'_3&=F(R'_2,M_3).
\end{aligned}
$$

```mermaid
flowchart TD
  A["Correct Match 001"] --> B["Recompute Ranking 1"]
  B --> C["Recompute Ranking 2"]
  C --> D["Recompute Ranking 3"]
  D --> E["Validate new Graph"]
  E --> F["Atomic Commit / New Revision"]
  classDef change fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef calc fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  class A change;
  class B,C,D calc;
  class F good;
```

*그림 112. 경기 001을 보정하고 영향을 받는 Ranking을 다시 계산한 뒤 새로운 확정 Revision을 원자적으로 생성한다. 다른 정상 경기의 기록과 Graph 이력은 보존한다.*

실제 Ranking Algorithm이 다른 선수/League 결과 또는 시점과 Version에 의존한다면 영향을 받는 계산의 범위 및 규칙은 GetRankPoint의 도메인 계약에 따라 결정한다. 예시는 실제 운영 알고리즘이나 Database 구조를 확인한 결과가 아니다. 과거 정확한 확정 상태를 재구성하는 Replay는 당시 실제 확정 Delta를 사용하고, 변경된 경기 사실에 따른 새로운 업무 재계산은 별개의 Operation으로 취급한다. 필요한 경우 계산 규칙/입력의 Version을 식별한다. 권위 있는 현재 Revision에서 권한과 전체 후보의 무결성을 검증하고 관련 경기 변경·파생값 갱신을 하나의 명시된 원자적 변경 단위로 확정한다. 경기 결과 취소는 응용 정책에 따라 실제 Entity를 삭제하는 대신 예를 들어 `status = "voided"`로 표시할 수 있으며, 이 방법은 같은 경기 ID와 이력을 보존하는 선택지이다. AGraph Core가 특정 Ranking 계산 또는 Void 정책을 내장하지 않는다.

<a id="sec-16-7"></a>
### 16.7. SOCS snapshot, restore and simulation branches

기존 SOCS의 LogBridge, Decision Tree 및 Optimizer에서 탐색 경로의 후보 상태를 저장하고 다른 판단을 시험하는 개념과 관련이 있다. 실제 SOCS의 기술적 구현을 이 문서 작성 시 추가로 검증했다는 의미가 아니다.

```mermaid
flowchart TD
  S["Original Snapshot"] --> A["Decision A"]
  S --> B["Decision B"]
  A --> R1["Simulation Result A"]
  B --> R2["Simulation Result B"]
  R1 --> O["Optimizer"]
  R2 --> O
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef res fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef opt fill:#dcfce7,stroke:#15803d,color:#14532d;
  class S start;
  class R1,R2 res;
  class O opt;
```

*그림 113. SOCS의 Snapshot에서 시작하여 서로 다른 가상 Simulation Branch를 평가하는 개념. 가상 후보는 권위 있는 운영 Graph의 확정 History가 아니다.*

| Concept | Meaning |
|---|---|
| Snapshot | 특정 원본 Graph 상태/Revision의 보존 표현 |
| Restore | 보존시킨 상태의 재구성; 실행 Context에 따른 별도 계약 |
| Simulation Branch | 가상 의사결정 및 후보 탐색 |
| Fork | 독립적으로 변경/발전하는 새로운 논리 Graph |
| Committed History | 권위 있는 확정 상태열 |
| Compensation | 과거 변경을 보정하는 새로운 Transaction |

SOCS의 Memory-only 후보 탐색은 운영 Graph의 권위 있는 확정 변경이 아니므로 Snapshot으로 돌아가거나 다른 Decision을 탐색할 때마다 영속 Graph의 새 변경 History를 생성할 필요는 없다. DP-16/32와 일치하게 기존 실행·ID 관련 인터페이스를 수정할 수 있다. 새 계약과 명시적인 ID 대응 및 시뮬레이션/최적화 정확성을 검증한 후 통합을 확정한다. 독립적으로 발전하는 정규 논리 Graph의 Fork는 새 Graph ID를 가지며 원본 Graph와 섞이지 않는다. 단지 동일 과거 상태를 읽기 전용으로 표현하는 Snapshot에는 원본 Graph ID와 해당 Revision을 보존한다. 가상 후보의 ID 할당 및 분기 복원 동작을 권위 있는 영속 Graph의 ID 이력에 암묵적으로 반영하지 않는다. 기존 메모리 기반 분기를 새 DB, History, 인증 또는 네트워크에 종속시키지 않는다.

<a id="sec-16-8"></a>
### 16.8. Crash recovery and disaster recovery

시스템 중단이나 DB 장애 이후 확정 상태를 재구성하는 Crash Recovery는 업무상 과거 데이터를 보정하는 Compensating Transaction과 다르다. 일관된 Full Checkpoint와 연속된 확정 Delta를 이용할 수 있다면 마지막으로 복구 가능한 확정 상태를 재구성한다.

```mermaid
flowchart LR
  C["Checkpoint<br/>Revision 100"] --> D1["Committed Delta<br/>101"]
  D1 --> D2["Committed Delta<br/>102"]
  D2 --> D3["Committed Delta<br/>103"]
  D3 --> R["Recovered Graph<br/>Revision 103"]
  classDef good fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef d fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  class C,R good;
  class D1,D2,D3 d;
```

*그림 114. 장애 복구 예시: 확정 Checkpoint 100과 검증된 100→103 Delta 연쇄로 이미 확정된 Revision 103을 재구성한다. 새로운 업무 Transaction을 실행하는 그림이 아니다.*

복구 결과에는 지원 계약에 필요한 Graph ID와 Entity ID, 확정 Revision/Schema Version, ID의 생애주기 할당 보장, 필요한 Request ID/Commit 결과 기록 및 실제 확정 변경 효과가 일관되게 보존되어야 한다. 마지막 완전한 확정 상태를 재구성하는 작업은 그 상태의 새로운 의미를 창조하지 않으며, 재구성만으로 새로운 업무 Revision을 생성하지 않는다. 미확정 후보는 확정 상태로 취급하지 않고 결과가 미확인된 요청은 DP-36에 따라 확인한다. 적용할 Delta의 순서, base/target 및 완전성을 검증한다. 필요한 Record가 없거나 손상되어 유효한 상태를 확정할 수 없으면 성공으로 보고하지 않는다.

복구 Replay에서 외부 이메일 발송, 알림, 같은 경기 재입력, 랭킹 계산 요청 등의 업무 효과를 다시 무조건 실행하지 않는다. 재구성은 저장된 확정 결과를 대상으로 한다. 이미 외부에 수행된 효과 및 그 결과가 미확인된 경우의 별도 조정·중복 방지 절차는 응용과 후속 구현 계약에서 정의한다. AGraph가 임의의 모든 외부 서비스에 정확히 한 번의 실행을 제공한다고 주장하지 않는다.

Backup 이후의 확정 변경이 실제로 소실되었거나 ID/Revision/Request 이력이 완전하지 않을 수 있다. 이 경우 복구 가능한 범위를 명시하고 소실된 Commit이 없었다고 간주하거나 고객에게 최신 상태 복구라고 보고하지 않는다. 최신 권위 상태와 관련 이력을 안전하게 확인하기 전 오래된 Backup에서 같은 Graph ID/Revision을 그대로 사용하여 신규 변경을 받는 것은 피한다. 동일 Graph의 권위 있는 쓰기를 재개하려면 생애주기 및 Revision/중복 Commit 계약을 다시 보장할 수 있어야 한다. 별도 복구된 Graph/Fork를 운영하는 경우 새 Graph ID와 출처를 명시하는 등의 정책을 후속 설계한다(DP-32). 물리적 저장 보장, 장애 모형, Backup 주기, 복구 가능 시점 및 데이터 손실 대응은 선언 지원 범위에 맞추어 별도로 검증한다.

<a id="sec-16-9"></a>
### 16.9. Representing history as an AGraph

AGraph의 관계 중심 모델에 따라 History 자체도 별도의 보호된 AGraph로 표현할 수 있다. 예를 들어 Audit Actor, Transaction, 변경 대상의 역사적 Record, Revision을 Entity로 정의하고 그 관계를 Edge로 표현한다.

```mermaid
flowchart LR
  U["User: Admin001"] -->|"Performed"| T["Transaction T105"]
  T -->|"Modified"| M["Match M001 record"]
  T -->|"Produced"| R["Revision 105"]
  R -->|"Previous"| P["Revision 104"]
  classDef hist fill:#dbeafe,stroke:#2563eb,color:#1e40af;
  classDef rev fill:#dcfce7,stroke:#15803d,color:#14532d;
  class U,T,M hist;
  class R,P rev;
```

*그림 115. History의 AGraph 표현 예시. Transaction의 수행자, 변경된 대상의 역사적 Record, 결과 Revision 및 이전 Revision을 관계로 나타낸다.*

History를 저장하는 Graph와 업무 Graph의 논리 ID 및 기록 경계를 명시한다. 별도 History Graph 내의 Match Record는 해당 History Graph의 지역 Entity로 표현하는 예시이며, 다른 Graph의 실제 활성 Match에 대해 암묵적인 교차 Graph Edge를 생성한다는 뜻이 아니다(DP-24/32). History와 운영 데이터 간 provenance는 명시적으로 설계한 식별/변환 계약으로 보존한다. History를 운영 Graph의 일반 Mutation으로 계속 기록하여 History 자체의 변경이 또 History를 생성하는 무한 순환을 방지한다. History를 별도 논리 영역 또는 변경과 함께 정합성을 보장하는 보호된 시스템 영역에 두고 기록의 경계를 정의할 수 있다. 모든 구현에 History의 AGraph 표현을 강제하지 않으며 일반 로그, Snapshot/Delta 저장소 또는 동등한 표현도 허용한다.

<a id="sec-16-10"></a>
### 16.10. Optional capability, policy and conformance

| Decision | Agreed direction |
|---|---|
| History and Audit | 선택적 Capability; 선언한 보존 범위의 확정 기록을 보호 |
| Identity and request guarantees | ID Allocation History는 필수; Request Execution History는 DP-36 지원 시 필수; 전체 State History와 독립 |
| History representation | Full Snapshot, Delta and Hybrid 모두 허용; GetRankPoint 초기 Hybrid 권장 |
| Replay | 기준점 및 실제 확정 Delta와 필요한 Metadata에 의한 상태 재구성 |
| Restoration and compensation | 현재 상태에 대해 명시적으로 검증한 신규 Transaction 및 Revision으로 원자 확정 |
| Entity ID | 과거 ID 재할당 금지; 동일 원래 Entity의 명시적 복원은 조건부 허용, 실제 필요 시 구현 |
| Crash / disaster recovery | 복구 가능한 확정 상태 및 필요한 보장을 재구성; 손실·미확인을 숨기지 않음 |
| Audit security | 선언한 기록의 정합성 및 현재 권한 보호; 보존 범위와 상세 정책 후속 설계 |
| History Graph | 선택적 표현, 명시적 기록 경계 및 정체성 보존 |
| SOCS | 기존 Memory-only Snapshot/Restore 및 탐색 분기 보호 |

선택적 History/Audit 기능의 유무와 별개로 DP-20의 ID 비재사용과 DP-35의 영속 지원 범위, DP-36의 동기화 지원 범위에 필요한 보장을 유지한다. 세 종류 이력의 요건은 제16.10.1절에서 구별한다. 이력의 보존 기간, 실제 성능 및 Snapshot 주기, 기록 형식, 명시적 동일 Entity 복원 API, 보정 계획과 장애 복구 Protocol을 후속 구현에서 정한다. 제12.8절에 C-163~C-176을 추가하여 선언된 지원 범위에서 검증한다. 실제 테스트를 수행하거나 GetRankPoint/SOCS의 운영 복구 구현을 완료했다는 의미가 아니다.

<a id="sec-16-10-1"></a>
#### 16.10.1. Identity, request and state history (agreed DP-20/35/36/38)

**Issue 8 — 최종 합의.** AGraph에서 이력을 보존하는 목적을 세 종류로 구별한다. Graph State History 또는 Audit을 제공하지 않는 구현도 Core의 ID 생애주기 보장을 약화해서는 안 된다. DP-36의 분산 동기화/재시도 기능을 지원하는 구현에서는 중복 Commit 방지에 필요한 Request 실행 보장을 추가로 유지해야 한다. 이 세 요구는 기능적 계약이며 세 개의 물리 Table 또는 Collection을 강제하는 것이 아니다.

```mermaid
flowchart TB
  G["AGraph: authoritative state"]
  A["Entity ID Allocation History<br/>Mandatory: DP-20"]
  R["Request Execution History<br/>Required for DP-36 support"]
  H["Graph State History / Audit<br/>Optional: DP-38"]
  G --> A
  G --> R
  G --> H
```

*그림 116. 세 종류의 이력 계약을 분리한다. Entity ID 비재사용은 필수, Request 중복 Commit 방지는 동기화 계약 지원 시 필수, 과거 Graph 상태 조회 및 Audit은 선택적이다.*

| History | Purpose | Requirement |
|---|---|---|
| Entity ID Allocation History | 동일 Graph 내 신규 Entity에 기존 ID 재할당 금지; 최초 Kind 보존 | 필수 Core 보장; 영속 Graph는 재시작, Migration 및 복구 이후에도 유지 |
| Request Execution History | 확정된 동일 논리 요청의 중복 Commit 방지와 결과 확인 | DP-36 지원 범위에서 필수; 지속성, 만료 및 안전한 재시도 계약 포함 |
| Graph State History / Audit | 보존 범위의 과거 확정 상태 조회, 변경 추적 및 조건부 복원 | 선택적 Capability; 선언된 범위에서 DP-38 준수 |

**ID Allocation History.** 확정 Revision $r$에서 활성 Entity ID 집합을 $X_r$, 해당 Graph 생애주기에서 확정적으로 할당된 전체 ID의 논리 집합을 $A_r$라고 하자. 다음 확정 전이에서 신규 할당되는 ID의 집합을 $N_r$라고 하면 DP-20은 다음을 요구한다(제4.1.2절).

$$
X_r\subseteq A_r,\qquad N_r\cap A_r=\varnothing,
\qquad A_{r+1}=A_r\cup N_r.
$$

삭제, Merge 및 History의 일반 보존 기간 만료로 $X_r$의 Entity나 그 과거 Attribute를 제거할 수 있지만 $A_r$의 생애주기 비재사용 보장을 잃어서는 안 된다. 이 성질은 논리적 집합을 정의하며 원본 Entity의 이름, email, 경기 이력 등 전체 Record를 영구 저장한다는 뜻이 아니다. 물리 구현은 ID Tombstone, 권위 있고 후퇴하지 않는 지속적 단조 ID 할당기 또는 동등한 보장 수단을 선택할 수 있다. 카운터만 사용하는 경우 모든 허용 ID 생성·명시적 입력 경로의 비재사용이 보장되어야 한다. DP-21의 UUID v4 후보 생성 자체는 중복 가능성에 대한 Graph의 할당 검증 책임을 제거하지 않는다. 과거 ID에 대한 최초 Kind/동일 원래 Entity의 증거를 충분히 보존하지 않았다면 그 ID의 신규 할당은 계속 금지되며 동일 ID 복원도 할 수 없다.

```mermaid
flowchart LR
  A["Revision r: P001 / John"]
  D["Revision r+1: John deleted<br/>P001 remains allocated"]
  B["Create Mary using P001<br/>Reject"]
  C["Create Mary using unused P002<br/>Allowed if valid"]
  A --> D
  D -.-> B
  D --> C
```

*그림 117. Player John의 Record를 삭제하더라도 P001의 재사용 금지 보장은 남는다. 새로운 Mary의 ID는 이전에 할당되지 않은 값이어야 한다. 동일 원래 John의 조건부 명시적 복원은 제16.5절의 별도 연산이다.*

**Request Execution History.** DP-36을 지원하는 경우 동일 논리 Request의 확정 결과와 필요한 식별 정보를 권위 Graph의 Commit과 일관되게 관리한다. 전체 Graph State History에 의존할 필요는 없다. 상세 Request 기록의 보존 기간이 지나거나 결과를 확인할 수 없으면 해당 요청을 새로운 Mutation으로 자동 적용해서는 안 된다. 보존 정책은 이전 요청의 재실행을 차단할 수 있어야 한다. 예를 들어 과거 Request 범위의 만료를 검증하여 Reject하거나 실행 결과를 확인할 수 없는 상태로 처리할 수 있다. 실제 보존 기간, namespace/epoch와 만료 처리, 결과 전달 방식은 제14.6절의 구현 계약으로 남긴다. 기록이 있는 경우에도 현재 권한을 검증하며 이전 결과 재확인은 새로운 Commit이 아니다.

```mermaid
flowchart TB
  C["Request T001 committed<br/>Revision 101; response lost"]
  Q["Retry T001"]
  H["Outcome available<br/>Return authorized recorded result"]
  U["Outcome unavailable / expired<br/>Unknown or reject; do not re-execute"]
  C --> Q
  Q --> H
  Q --> U
```

*그림 118. 상세 Record의 보존 여부와 무관하게 동일 Request의 재확정은 금지한다. 결과를 확인할 수 없는 경우는 신규 실행을 위한 승인 근거가 아니다.*

**선택적인 Graph State History와 Recovery.** DP-38의 History/Audit을 제공하는 경우 선언된 보호 범위에서 확정 이력의 Append-only 및 조용한 재작성 금지, 현재 권한 검사, 명시적 복원/보정의 신규 Transaction과 Revision을 유지한다. 과거 상태 조회가 가능한 범위와 필수 ID 할당/Request 이력의 보존 범위는 독립적이다. Checkpoint, 저장 이전, 이력 Compaction 및 장애 복구에서도 DP-20/35/36의 필요한 보장을 유지한다. 해당 보장을 복구할 수 없으면 동일 논리 Graph의 권위 있는 쓰기를 재개해서는 안 된다(제16.8절). 외부 효과의 무조건적인 재실행을 금지하며 실제 장애/외부 효과 조정 Protocol은 구현 대상이다.

이 원칙은 기존 SOCS의 Memory-only 사용 및 독립 가상 분기를 보호한다. DP-36 미지원 구현에 분산 Request 이력을 저장하도록 요구하지 않으며, DP-38 미지원 구현에 과거 Graph 전체를 복원하도록 요구하지 않는다. ID 비재사용은 같은 논리 Graph의 생애주기에 대해 유지한다. 선택적 기능의 미구현과 명세 위반은 DP-34의 지원 범위에 따라 구별한다.

<a id="sec-17"></a>
## 17. 확정 설계 결정 (Decision register)

| Decision | Options / question | v1.0.1 agreement |
|---|---|---|
| D-01 Endpoint domain | $X$ 전체; 각 끝점은 하나의 Entity | 합의 (DP-09/32/35 보완); 동일 논리 Graph의 끝점, Cross-Graph Edge Reject; Vertex-only 제약으로 기존 모델 포함 |
| D-02 Entity identity lifecycle | ID 및 구조적 Kind 불변, 삭제 ID 재사용 금지 | 합의 (DP-11/20 보완, DP-21); 필수 ID 비재사용과 선택적 History 구별, 새 ID 없는 Kind 전환 금지, Migration/복원에서도 원래 Kind 보존, UUID v4 기본 후보 생성, AGraph 검증; 할당·복원·호환 구현 검토 |
| D-03 Parallel edges and duplicates | 내용 유일성; 중복 충돌 처리 | 합의 (DP-18, DP-19 보완); Parallel Edge 허용, 동일 내용 금지, Reject 기본, 명시적 Merge; Atomic Batch는 하나의 Core-valid 논리 전이로 허용 |
| D-04 Self-loop and cyclic incidence | 일반 cycle과 Edge 참조 cycle 구분 | 합의 (DP-17); 추상 모델에서는 허용, 참조 cycle 구현은 실제 사용 사례까지 보류 |
| D-05 Deletion | Cascade; 선택적 Restrict 및 domain policy | 합의 (DP-22); 기본 Cascade, 최소 삭제 집합 및 원자성; DP-29 공통 계약, 물리적 실행 검토 |
| D-06 Portable type system and equality | 기본 Portable/Runtime 구분, 기본 값 의미, 확장 타입과 tagged codec | 합의 (DP-14, DP-23 보완); 논리적 동등성에 대한 Schema Predicate 불변성, 표현/Codec 검증과 논리 검증 분리; 별도 codec 및 확장 타입 사양 검토 |
| D-07 Explicit relationships | Entity 관계는 Edge로만 표현 | 합의 (DP-24); Attribute의 논리적 Entity 참조 금지; 호환·변환 구현 검토 |
| D-08 Partial graphs | minimal endpoint closure, partial view, scope, unknown validation | 합의 (DP-12/30/36/37 보완); 구조적으로 닫힌 부분 Graph, 전체 Attribute 보존, 권한 제한 View 구분, 누락 정보의 삭제 해석 금지, 원본/Revision/scope/권한 Context 구분; 조회 및 동기화 API 후속 설계 |
| D-09 Graph identity and merge | Graph ID, Revision, equality, mapping, reconciliation | 합의 (DP-32 보완); 불변 Graph ID, 물리 저장 경계와 독립, Cross-Graph Edge Reject, 명시적 Merge/Reject 및 대상 원자성; 발급·충돌 검증/Fork/동기화/동형성 구현 후속 설계 |
| D-10 Canonical format | 공통 Record, JSON, Codec, scope, version | 합의 (DP-33); 통합 Entity Record, 초기 JSON, 값 의미 보존, Payload 종류·Checkpoint·검증; Wire field/Codec/Version 및 물리 Adapter 세부 사양 후속 결정 |
| D-11 Transaction and consistency | invariant preservation, atomic batch, candidate/commit validation, revision, conflicts | 합의 (DP-13/29 보완); 단일 Graph 원자성, Core 개별 검증 및 Schema 최종 검증, 후보 비공개; Atomic Batch를 하나의 논리 연산으로 허용하고 실제 필요 시 구현; Revision/동시성/API/임시 ID 프로토콜 후속 설계 |
| D-12 Implementation and migration | 하나의 Core; API/구조 재설계 허용; 명시적 Migration | 합의 (DP-16 v1.0.1 개정); 정규 공리 준수, 기존 구현 및 호출부 변경 허용, 선택적 Adapter, 명시적 데이터 변환; Conformance와 도메인 Regression 통과 후 통합 확정 |
| D-13 Optional Entity typing and schemas | Type-as-Attribute; optional declarative Schema; attribute/endpoint validation | 합의 (DP-25 보완); Schema Predicate의 동등성 보존 및 Portable Integer 논리 값 정의; Version 변경 원칙은 D-15; Schema 문법 및 구체 전역 제약은 검토 대상 |
| D-14 Controlled Entity Type mutation | Explicit atomic reclassification preserving identity, kind and relations | 합의 (DP-26); 검증 위반 Reject; 응용별 추가 제한, 최초 Type 부여/제거 및 API/transaction 구현은 후속 설계 |
| D-15 Versioned Schema evolution | Immutable published version; validate candidate; explicit atomic migration/activation | 합의 (DP-27); 기본 Reject 및 이전 상태 보존, 초기 Graph당 활성 계약 하나; Registry/실행/동시성 구현 후속 설계 |
| D-16 Schema-defined cardinality | Optional direction/type-specific min/max, Edge or distinct Entity count | 합의 (DP-28); 최종 Graph 검증; 위반 및 Cascade 충돌 Reject; 표현/API/동시성 구현 후속 설계 |
| D-17 Query and traversal semantics | read-only selection, adjacency, endpoint inspection, walk/path, partial results | 합의 (DP-31, DP-10 포함); 방향/반복 조건과 Edge/Neighbor 구분, 표현 독립 및 완전성; Query API/문법/실행 계획 후속 설계 |
| D-18 API Contract and Conformance | common operation contract, errors, controlled mutation, shared fixtures, capability and regression tests | 합의 (DP-34); 언어 독립 의미, 검증 우회 금지 및 관찰 결과의 공통 검증; 실제 API/오류 코드/Capability/Fixture 및 실행 구현 후속 설계 |
| D-19 Persistence and Storage Adapter | optional persistence, authority, checkpoint/changes/loading, B/C physical layouts | 합의 (DP-35); B 및 C 모두 허용, common ID space, 논리 Graph 경계 독립, 물리 분할 시 권위 있는 Revision/의미 보존/원자적 변경·복원, Memory-only 호환성; 정확한 DB Schema, Adapter/API, 권한/동시성 및 Benchmark 후속 설계 |
| D-20 Synchronization and distributed consistency | one authority, graph revision OCC, snapshot/delta, scope and idempotent request, offline policy | 합의 (DP-36); 초기 Graph 단위 Revision/Reject, 확정·pending 구별, scope/권한 보호, Revision과 권한 Context의 분리 및 갱신, 동일 요청 중복 확정 금지. 구체적 Wire Protocol/이력 보존/충돌 정책/재동기화 구현은 후속 설계 |
| D-21 Authorization and access control | optional policy-driven authorization, graph, entity, attribute and operation scope, ReBAC, protected query and mutations | 합의 (DP-37); 기본 Deny, 권위 환경의 정책 강제, Vertex/Edge 공통 대상, 선택적 권한 Graph, Closure·Cascade 전체 효과 검증 및 Atomic Reject, 권한 제한 Partial View/명시적 Mutation 및 최신 권한 Context 검증, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 정책 문법/위임/권한 관리 및 동시성 구현 후속 설계 |
| D-22 History, audit and recovery | snapshots, committed deltas, hybrid, audit, explicit restoration, crash recovery | 합의 (DP-20/35/36/38 보완); 필수 ID 할당 및 동기화 지원 시 Request 이력과 별도인 선택 기능, Append-only 보존 범위, 새 Revision의 보정, 동일 원래 Entity 조건부 복원과 ID 비재사용, 확정 상태 복구 및 외부 효과 중복 방지, SOCS 계산 정확성 및 선택 기능 독립성 검증(DP-16). 실제 보존 기간·복구/복원/API 후속 설계 |

<a id="sec-17-1"></a>
### 17.1. Specification consistency review (completed)

프로젝트 소유자와 합의한 38개 설계 원칙(DP-01~DP-38), 22개 결정 항목(D-01~D-22) 및 다음 8개 일관성 Review를 완료하여 본 이론 명세 v1.0.1을 확정한다. v1.0 수학적 모델은 유지하고 DP-16 구현 정책 개정을 포함한다. 기존 합의를 변경하지 않고 합의된 추상 의미, 선택적 Capability 및 실제 구현에서 결정할 사항을 구별한다.

| Issue | 관련 원칙 | 확정된 계약 |
|---|---|---|
| 1. Invariant validation | DP-13 | Core 공리는 성공 개별 논리 연산, Domain Schema는 최종 Commit; 미확정 후보 비공개 |
| 2. Specification-first implementation | DP-16 (v1.0.1) | 기존 API·클래스·자료구조·응용 호출부 변경 및 재설계 허용; 호환 계층 선택; 명시적 Migration; Conformance/도메인 Regression 이중 검증 |
| 3. Attribute equality and schema | DP-23/25 | 논리 동등성에 대한 Schema 검증 일치; Portable Integer 값 제약, 표현/Codec 검증 분리 |
| 4. Entity identity and kind | DP-11 | 동일 논리 Graph에서 ID와 구조적 Kind의 생애주기 불변성 |
| 5. Edge uniqueness and atomic batch | DP-19/29 | 중복 기본 Reject; 명시적 Merge; Atomic Batch 전체 후보 Core 검증 및 원자성 |
| 6. Graph boundary | DP-09/32/35 | 동일 논리 Graph 끝점; Cross-Graph Edge 금지; 물리 저장 경계 독립 및 Adapter 보장 |
| 7. Partial Graph and authorization | DP-12/30/36/37 | 권한 제한 Partial View, 명시적 Mutation, 누락과 삭제 구분, Revision/Authorization Context 분리 |
| 8. History and lifetime identity | DP-20/35/36/38 | ID Allocation History 필수, Request Execution History는 동기화 지원 시 필수, Graph State History/Audit 선택 |

**명세 완료의 의미.** 본 버전은 언어 및 저장 기술 독립적인 이론과 의미 계약의 기준선이다. 이후 Python, JavaScript 또는 DB Adapter의 알고리즘·API·물리 구조 등을 설계하되 v1.0 수학적 공리 및 v1.0.1의 개정 구현 정책을 임의로 약화하지 않는다. 선택적 Capability는 구현하지 않을 수 있고, 지원을 선언하면 해당 의미 계약 및 적용 시험을 만족해야 한다. 기능적 예시를 최종 Wire Format, GetRankPoint의 실제 Schema 또는 확정 구현으로 해석하지 않는다. 제12.8절의 검증 시나리오는 아직 실행되지 않았으므로 본 문서의 확정은 구현이 완성되거나 적합성이 검증되었다는 선언이 아니다. 향후 이론 규범의 변경이 필요한 실제 요구가 생기면 새 명세 개정으로 관리한다.

<a id="sec-18"></a>
## 18. 다음 단계

1. 본 문서와 DESIGN_PRINCIPLES의 이론 명세 v1.0.1을 기준선으로 확정한다. v1.0 수학적 모델은 유지하고 DP-16 구현 정책만 개정하였다. DP-01~DP-38 및 D-01~D-22, Issue 1~8의 Review는 완료했다(제17.1절). 아래 항목은 추가 이론 논의가 아니라 구현 단계의 작업이다.
2. 기존 JavaScript와 Python 구현 및 테스트를 비교하고 기존 SOCS Regression Test와 대표 예제의 baseline을 확보한다. 완전히 동일한 Edge, 기존 삭제 전파 및 Attribute 참조의 사용 사례를 확인하고 명시적 변경 및 Migration 정책을 결정한다. 기존 구현 및 호출부 유지가 의무는 아니다.
3. 공통 ID 생성기 인터페이스·할당 이력 및 동시성, 기본 Portable 값의 codec 및 확장 타입, mutation, Transaction API/충돌 처리와 serialization, 부분 조회 scope 및 Revision-aware 동기화, Request ID 이력/재시도/Delta Protocol, Authorization 정책 및 강제/권한 Context의 확정 정합성, History/Audit 보존·Checkpoint 및 복원/보정·장애 복구 Protocol, Canonical JSON Wire Format 및 Conformance Fixture, Graph ID 및 Merge/Reconciliation, Query 및 Traversal API, 공통 Domain Schema 계약의 세부 사양을 정의한다.
4. API_CONTRACT 및 Canonical Interchange의 세부 사양과 공통 Fixture/Runner 규칙을 작성하고 적용 가능한 Conformance Test부터 개발한다. 기존 SOCS Regression Test는 독립적으로 유지하되 API 사용 부분을 새 인터페이스에 맞게 조정할 수 있다.
5. JavaScript/Python 구현을 공통 사양에 맞추고 MongoDB Adapter의 저장 레이아웃 B/C, Index, Incremental Commit 및 복원 계약을 설계한다. GetRankPoint workload와 실제 DB Schema를 확인하여 B/C를 선택하며 두 방법을 이론적으로 허용한다.
6. GetRankPoint의 기존 Relational DB 구조를 확인한 후 일부 가상/비식별 데이터로 migration 및 ranking 결과를 검증한다.
7. 신규 Conformance Test 및 새 API에 맞게 조정한 SOCS 회귀 테스트와 대표 예제를 통과하여 계산 정확성을 검증한 후 통합을 확정한다. 기존 구현·호출부의 직접 변경과 재설계는 허용한다.

<a id="sec-19"></a>
## 19. Source basis and limitations

이 모델은 프로젝트 소유자의 AGraph 설계 철학과 기존 구현을 토대로 만든 독자적 v1.0.1 이론 Specification이다(수학적 모델 v1.0 유지). 외부에서 이미 정립된 하나의 표준 모델을 그대로 재현한다는 주장이 아니다. 기존 JavaScript 전체 테스트, SOCS의 계산 정확성에 대한 Regression Test 및 GetRankPoint의 실제 Database Schema와 장애 복구/History 구현은 이 문서 작성 시 검증하지 않았다.

- [JavaScript AGraph README](https://github.com/mhhwang2002/agraph/blob/master/README.md)
- [JavaScript AGraph implementation](https://github.com/mhhwang2002/agraph/blob/master/AGraph.js)
- [SOCS Python AGraph](https://github.com/mhhwang2002/SOCS/blob/main/src/socs/graph/agraph.py)
- [SOCS AttrDict](https://github.com/mhhwang2002/SOCS/blob/main/src/socs/graph/attributes.py)
- [AGraph Design Principles](DESIGN_PRINCIPLES.md)
- [OWASP Authorization Cheat Sheet — general authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) (DP-37의 기본 Deny 및 매 요청 권한 확인 관련 일반 지침)

---

**Core thesis:** Same logical model, different physical representations, explicitly defined transformations, and verifiable semantic preservation. Common operational semantics and shared conformance tests connect the abstract model to its implementations.

<!-- INDEX-BEGIN -->
<a id="topic-index"></a>
## Index — 주제 색인

주요 정의와 검증 규칙을 찾아가기 위한 알파벳순 주제 색인이다. Markdown에서는 절 링크를, PDF에서는 해당 절의 시작 페이지를 제공한다.

| Topic | Section |
|---|---|
| ACID / Durability | [§8.7.4](#sec-8-7-4) |
| Adjacency, Forward / Backward | [§6.1](#sec-6-1), [§6.5.3](#sec-6-5-3) |
| AGraph, formal definition | [§2.4](#sec-2-4), [§3.2](#sec-3-2) |
| Algorithmic correctness / Regression | [§3.5](#sec-3-5), [§12.7](#sec-12-7) |
| API Contract / Language Binding | [§12.1](#sec-12-1), [§12.2](#sec-12-2) |
| Atomic Batch Operation / Edge uniqueness | [§8.2.1.1](#sec-8-2-1-1), [§8.7.3](#sec-8-7-3) |
| Atomic commit / Transaction | [§8.7](#sec-8-7), [§8.7.2](#sec-8-7-2) |
| Attribute equality | [§5.1.4](#sec-5-1-4), [§9.1](#sec-9-1) |
| Attribute function / value | [§2.3](#sec-2-3), [§5.1](#sec-5-1) |
| Audit trail / Actor / Reason | [§16.3](#sec-16-3) |
| Audit trail / Security and retention | [§15.7](#sec-15-7), [§16.3](#sec-16-3) |
| Authentication / Principal | [§15.1](#sec-15-1), [§15.7](#sec-15-7) |
| Authoritative committed state | [§8.7.6](#sec-8-7-6), [§13.3](#sec-13-3), [§14.1](#sec-14-1) |
| Authorization / Access control | [§15](#sec-15), [§15.1](#sec-15-1), [§15.2](#sec-15-2) |
| Authorization / Cascade and transaction effects | [§8.3](#sec-8-3), [§15.6](#sec-15-6) |
| Authorization / Commit coherence | [§14.3](#sec-14-3), [§15.6](#sec-15-6) |
| Authorization / Default deny | [§15.2](#sec-15-2), [§15.7](#sec-15-7) |
| Authorization / Enforcement and optional module | [§15.7](#sec-15-7) |
| Authorization / Entity, Attribute, Operation scope | [§15.2](#sec-15-2), [§15.5](#sec-15-5) |
| Authorization / Protected permission graph | [§15.4](#sec-15-4) |
| Authorization / RBAC, ABAC, ReBAC | [§15.4](#sec-15-4) |
| Authorization / Scope version | [§6.4.3](#sec-6-4-3), [§14.5](#sec-14-5), [§15.5](#sec-15-5) |
| Authorization / Shared Player and Club rights | [§13.5](#sec-13-5), [§15.3](#sec-15-3) |
| Authorization / Traversal and information exposure | [§6.5](#sec-6-5), [§15.5](#sec-15-5) |
| Authorization Context / Same revision | [§15.5.1](#sec-15-5-1), [§14.1](#sec-14-1) |
| Authorization, partial retrieval | [§6.4.3](#sec-6-4-3), [§15.5](#sec-15-5) |
| Backward compatibility (SOCS) | [§3.5](#sec-3-5), [§5.4](#sec-5-4), [§8.7.7](#sec-8-7-7), [§15.7](#sec-15-7) |
| Backward compatibility / API, behavior, data | [§3.5](#sec-3-5), [§12.7](#sec-12-7) |
| Batch / Complete candidate validation | [§8.2.1.1](#sec-8-2-1-1), [§12.8](#sec-12-8) |
| Candidate states / Validation timing | [§8.7.1](#sec-8-7-1), [§8.7.3](#sec-8-7-3) |
| Canonical Entity Record | [§10.3.3](#sec-10-3-3) |
| Canonical representation | [§10.3](#sec-10-3), [§10.3.2](#sec-10-3-2), [§11.1](#sec-11-1) |
| Capability declarations / Unsupported features | [§12.7](#sec-12-7), [§15.7](#sec-15-7), [§16.10](#sec-16-10) |
| Cardinality constraints | [§8.6](#sec-8-6), [§6.4.1](#sec-6-4-1) |
| Cardinality, deletion conflict | [§8.6.6](#sec-8-6-6) |
| Cardinality, Edge vs. Distinct Entity | [§8.6.2](#sec-8-6-2), [§8.6.3](#sec-8-6-3) |
| Cascade Deletion | [§8.3](#sec-8-3), [§8.6.6](#sec-8-6-6), [§6.4.4](#sec-6-4-4), [§15.6](#sec-15-6) |
| Checkpoint / Historical reconstruction | [§10.4.1](#sec-10-4-1), [§16.2](#sec-16-2), [§16.8](#sec-16-8) |
| Closed subgraph | [§6.3](#sec-6-3), [§6.3.1](#sec-6-3-1) |
| Closure vs. graph traversal | [§6.3.4](#sec-6-3-4), [§6.5.4](#sec-6-5-4) |
| Club boundary / Integrated graph | [§13.5](#sec-13-5), [§15.3](#sec-15-3) |
| Commit outcome / Retry | [§12.3](#sec-12-3), [§14.6](#sec-14-6) |
| Commit outcome unknown | [§8.7.2](#sec-8-7-2), [§12.3](#sec-12-3) |
| Compatibility, Schema versions | [§8.5.2](#sec-8-5-2) |
| Compensating transaction / New revision | [§16.4](#sec-16-4), [§16.6](#sec-16-6) |
| Concurrency / Revision | [§8.7.5](#sec-8-7-5) |
| Conditional convergence | [§14.7](#sec-14-7) |
| Conformance tests | [§12.5](#sec-12-5), [§12.6](#sec-12-6), [§12.8](#sec-12-8) |
| Controlled mutation / Mutable aliases | [§12.4](#sec-12-4) |
| Core-valid and Schema-valid state spaces | [§8.7.3](#sec-8-7-3) |
| Crash recovery / External effects | [§13.8](#sec-13-8), [§16.8](#sec-16-8) |
| Cross-Graph Edge / Same-graph endpoints | [§4.1.5](#sec-4-1-5), [§7](#sec-7) |
| Cycle / Self-loop | [§3.4](#sec-3-4), [§3.4.1](#sec-3-4-1) |
| Decision register | [§17](#sec-17) |
| Degree / Multiplicity | [§6.1](#sec-6-1), [§6.5.3](#sec-6-5-3), [§8.6.3](#sec-8-6-3) |
| Deserialization / validation | [§10.3.6](#sec-10-3-6) |
| Direct vs. canonical transformation | [§10.3.1](#sec-10-3-1) |
| Directed walk | [§6.2](#sec-6-2), [§6.5.7](#sec-6-5-7) |
| Disaster recovery / Loss of committed history | [§16.8](#sec-16-8) |
| Distributed representations / Consistency | [§14.1](#sec-14-1), [§14.7](#sec-14-7) |
| Duplicate delta / Missing delta | [§14.4](#sec-14-4) |
| Edge dependency | [§3.4.1](#sec-3-4-1) |
| Edge uniqueness / duplicate rejection | [§3.4](#sec-3-4), [§8.2.1](#sec-8-2-1) |
| Endpoint closure / fixed point | [§6.3.2](#sec-6-3-2), [§6.3.3](#sec-6-3-3) |
| Endpoint inspection | [§6.5.4](#sec-6-5-4) |
| EnterScope / LeaveScope | [§14.5](#sec-14-5) |
| Entity ID Allocation History / Mandatory guarantee | [§4.1.2](#sec-4-1-2), [§16.10.1](#sec-16-10-1) |
| Entity identity / lifetime | [§4.1](#sec-4-1), [§4.1.1](#sec-4-1-1), [§4.1.2](#sec-4-1-2), [§16.5](#sec-16-5) |
| Entity Kind / Type | [§2.2](#sec-2-2), [§5.4](#sec-5-4) |
| Entity Kind immutability / Lifetime invariant | [§4.1.1](#sec-4-1-1), [§7](#sec-7), [§8.2.2](#sec-8-2-2) |
| Entity restoration / Lifetime ID non-reuse | [§4.1.2](#sec-4-1-2), [§16.5](#sec-16-5) |
| Error codes / Failure semantics | [§12.3](#sec-12-3) |
| Explicit Merge | [§4.4](#sec-4-4), [§8.2.1](#sec-8-2-1) |
| Explicit relationships (Attribute prohibition) | [§5.2](#sec-5-2), [§5.2.1](#sec-5-2-1) |
| Full / Partial / Lazy Loading | [§13.9](#sec-13-9) |
| Full snapshots / Delta / Hybrid history | [§16.2](#sec-16-2) |
| Graph content equality | [§9.1](#sec-9-1) |
| Graph envelope / format version | [§10.3.4](#sec-10-3-4) |
| Graph identity | [§4.1.4](#sec-4-1-4), [§9.1](#sec-9-1) |
| Graph merge / reconciliation | [§4.4](#sec-4-4), [§4.4.1](#sec-4-4-1), [§4.4.2](#sec-4-4-2) |
| Graph operation contracts | [§9.3](#sec-9-3) |
| Graph projection / delta | [§6.4.2](#sec-6-4-2), [§10.4](#sec-10-4) |
| Graph Query / result types | [§6.5](#sec-6-5), [§6.5.1](#sec-6-5-1) |
| Graph revision / identity equality | [§4.1.4](#sec-4-1-4), [§9.1](#sec-9-1) |
| Graph State History / Optional capability | [§16.10.1](#sec-16-10-1), [§16.10](#sec-16-10) |
| Graph validity / invariants | [§7](#sec-7), [§8.1](#sec-8-1) |
| Historical query / Authoritative restoration | [§16.4](#sec-16-4) |
| History / Append-only and retention | [§16.3](#sec-16-3), [§16.10](#sec-16-10) |
| History / Audit / Recovery | [§16](#sec-16), [§16.1](#sec-16-1) |
| History graph / Recording boundary | [§16.9](#sec-16-9) |
| ID generation / UUID | [§4.1.3](#sec-4-1-3) |
| ID namespace | [§4.2](#sec-4-2) |
| Idempotency / Request ID | [§14.6](#sec-14-6) |
| Implementation redesign / DP-16 | [§3.5](#sec-3-5), [§12.7](#sec-12-7), [§17.1](#sec-17-1) |
| Incidence | [§3.2](#sec-3-2) |
| Incremental commit / Change Set | [§13.7](#sec-13-7), [§13.8](#sec-13-8) |
| Integration gate / Conformance and regression | [§3.5](#sec-3-5), [§12.7](#sec-12-7), [§12.8](#sec-12-8) |
| Invariant preservation / Core and Domain | [§7](#sec-7), [§8.7.3](#sec-8-7-3) |
| Isomorphism | [§9.2](#sec-9-2) |
| JSON / Tagged Encoding | [§10.3.5](#sec-10-3-5) |
| Kind versus domain Type / Replacement | [§4.1.1](#sec-4-1-1), [§5.4.1](#sec-5-4-1), [§8.2.2](#sec-8-2-2) |
| Kind-preserving migration / Restoration | [§4.1.1](#sec-4-1-1), [§4.1.2](#sec-4-1-2), [§16.5](#sec-16-5) |
| Legacy compatibility / Explicit migration | [§3.5](#sec-3-5), [§12.4](#sec-12-4) |
| Logical Graph boundary / Physical storage | [§4.1.5](#sec-4-1-5), [§13.5](#sec-13-5) |
| Logical mutation boundary | [§8.7.3](#sec-8-7-3), [§12.4](#sec-12-4) |
| Map escape / reserved tag | [§10.3.5](#sec-10-3-5) |
| MongoDB / memory mapping | [§11.2](#sec-11-2) |
| Multi-club / League participation | [§13.5](#sec-13-5) |
| Multi-hop reachability | [§6.5.5](#sec-6-5-5) |
| Mutation operations | [§8.2](#sec-8-2) |
| Offline / Pending changes | [§14.7](#sec-14-7) |
| Operation preconditions / postconditions | [§8.2](#sec-8-2), [§12.2](#sec-12-2) |
| Operation trace / Semantic comparison | [§12.5](#sec-12-5) |
| Optimistic concurrency control / Stale base | [§8.7.5](#sec-8-7-5), [§14.3](#sec-14-3) |
| Parallel Edge | [§3.4](#sec-3-4), [§8.6.3](#sec-8-6-3) |
| Partial Graph / Partial View | [§6.3](#sec-6-3), [§6.4.2](#sec-6-4-2) |
| Partial scope / origin / revision | [§6.4.3](#sec-6-4-3) |
| Partial synchronization / Scope transitions | [§14.5](#sec-14-5) |
| Partial View / Protected attributes | [§6.4.2](#sec-6-4-2), [§15.5.1](#sec-15-5-1) |
| Partitioned storage / Atomicity | [§4.1.5](#sec-4-1-5), [§13.5](#sec-13-5) |
| Payload kind / checkpoint | [§10.4.1](#sec-10-4-1) |
| Persistence / Memory-only graph | [§13.1](#sec-13-1), [§13.3](#sec-13-3) |
| Persistence round-trip / Checkpoint | [§10.4.1](#sec-10-4-1), [§13.3](#sec-13-3), [§16.8](#sec-16-8) |
| Physical adapters / MongoDB | [§11.2](#sec-11-2), [§13.4](#sec-13-4), [§13.6](#sec-13-6) |
| Physical storage alternatives A/B/C | [§11.2](#sec-11-2), [§13.4](#sec-13-4) |
| Portable and Runtime Profiles | [§5.1](#sec-5-1), [§5.3](#sec-5-3) |
| Portable Integer / Number predicates | [§5.1.2](#sec-5-1-2), [§5.4.6](#sec-5-4-6) |
| Provenance / physical locator | [§4.3](#sec-4-3) |
| Qualified entity identity | [§4.1.4](#sec-4-1-4) |
| Query pushdown | [§13.9](#sec-13-9) |
| Query, opponents example | [§6.5.6](#sec-6-5-6) |
| Query, partial completeness | [§6.5.8](#sec-6-5-8), [§6.4.1](#sec-6-4-1) |
| Ranking correction / Derived data | [§16.6](#sec-16-6) |
| Recovery / Commit ordering | [§13.8](#sec-13-8), [§16.8](#sec-16-8) |
| Regression vs. Conformance tests | [§3.5](#sec-3-5), [§12.7](#sec-12-7) |
| Replay / Business recomputation | [§16.6](#sec-16-6), [§16.8](#sec-16-8) |
| Representation / Codec validation vs logical validation | [§5.4.6](#sec-5-4-6), [§10.3](#sec-10-3) |
| Representation / transformation | [§10.1](#sec-10-1), [§10.2](#sec-10-2) |
| Request Execution History / Retention | [§14.6](#sec-14-6), [§16.10.1](#sec-16-10-1) |
| Restricted mutation / Missing attribute | [§15.5.1](#sec-15-5-1), [§8.2](#sec-8-2) |
| Revision history / Commit ordering | [§8.7.5](#sec-8-7-5), [§14.2](#sec-14-2), [§16.1](#sec-16-1) |
| Revision-aware Snapshot / Delta | [§10.4](#sec-10-4), [§14.4](#sec-14-4) |
| Rollback | [§8.7.2](#sec-8-7-2) |
| Schema, migration and activation | [§8.5](#sec-8-5), [§8.5.3](#sec-8-5-3), [§8.5.4](#sec-8-5-4) |
| Schema, validation | [§5.4](#sec-5-4), [§7](#sec-7) |
| Schema, version immutability | [§8.5.1](#sec-8-5-1) |
| Schema-valid duplicate Edge | [§5.4.6](#sec-5-4-6), [§12.8](#sec-12-8) |
| Selection / Filtering | [§6.5.2](#sec-6-5-2) |
| Semantic equality preservation / Schema predicates | [§5.1.4](#sec-5-1-4), [§5.4.6](#sec-5-4-6), [§9.1](#sec-9-1) |
| Semantic vs. byte canonicalization | [§10.3.7](#sec-10-3-7) |
| Sequential Edge swap / Core collision | [§8.2.1.1](#sec-8-2-1-1) |
| Simulation branch / SOCS Snapshot/Restore | [§16.7](#sec-16-7) |
| Snapshot / independent clone / fork | [§4.1.4](#sec-4-1-4), [§9.3](#sec-9-3) |
| Snapshot / Independent clone / fork | [§4.1.4](#sec-4-1-4), [§9.3](#sec-9-3), [§16.7](#sec-16-7) |
| Storage Adapter / Persistence Manager | [§13.2](#sec-13-2), [§13.10](#sec-13-10) |
| Storage indexes / FE / BE | [§6.1](#sec-6-1), [§13.6](#sec-13-6) |
| Storage migration / Layout conversion | [§13.4](#sec-13-4), [§13.10](#sec-13-10) |
| Synchronization / three-way merge | [§4.4.3](#sec-4-4-3), [§14.3](#sec-14-3) |
| Synchronization / Transport independence | [§14.8](#sec-14-8) |
| Synchronization, confirmed state | [§8.7.6](#sec-8-7-6) |
| Test fixtures / Test runners | [§12.6](#sec-12-6), [§12.8](#sec-12-8) |
| Type mutation / reclassification | [§8.2.2](#sec-8-2-2) |
| Unknown validation / incomplete knowledge | [§6.4.1](#sec-6-4-1) |
| v1.0.1 specification / Consistency review | [§17.1](#sec-17-1), [§18](#sec-18) |
| Vertex and Edge | [§2.2](#sec-2-2), [§3.3](#sec-3-3) |
| Walk / Trail / Simple Path | [§6.5.7](#sec-6-5-7) |
<!-- INDEX-END -->
