# P4-05 — ChangeType, Schema Migration, Typed Interchange

2026-12-29 · Python / JavaScript · 단일 동기 local Full Graph

## 1. 목표 및 지원 범위

P4-04의 `TransactionalGraph`를 확장한다. SS-09, SS-10, IF-07에 따라 Entity identity와 구조를 그대로 유지하면서 명시적인 분류 변경, 버전 전환 및 typed full graph/checkpoint 교환을 지원한다. 기존 P1 AGraph와 P2 legacy codec은 변경된 의미를 암묵적으로 적용받지 않는다.

| 작업 | 구현 |
|---|---|
| P4-05a | Explicit ChangeType: 정책, transition whitelist, 동일 Kind, 명시 patch |
| P4-05b | 명시 source ref가 있는 direct version activation, final validation, OCC 및 immutable contract pin |
| P4-05c | Private migration candidate, explicit old/new mapping, atomic data + schema + revision + ledger |
| P4-05d | Typed full Graph/Checkpoint codec, exact schema resolution, registry/embedded identity check |
| P4-05e | 공통 scenario/wire fixtures, native guards, 양방향 교환, 회귀 검증 및 문서 |

## 2. ChangeType

Entity ID, structural Kind, Edge Source/Destination, 할당 Ledger는 보존된다. Type을 바꾸는 연산은 새 실세계 Entity를 생성하는 것이 아니다.

```mermaid
flowchart LR
    A["ID P001 / Type A"] --> C["ChangeType(B, explicit patch)"]
    C --> V{"Same kind / policy / whitelist?"}
    V -->|No| R["Reject"]
    V -->|Yes| K["Candidate Core + duplicate check"]
    K --> D{"Final domain valid?"}
    D -->|Yes| B["ID P001 / Type B"]
    D -->|No| R
```

동일 Type의 분류 no-op은 whitelist 및 실제 Type 변경 forbid의 대상이 아니며 patch는 일반 Attribute 제약을 받는다. optional policy에서 Type이 **없는** Entity는 null source로 분류할 수 있다. 명시 null Attribute는 untyped가 아니며 허용하지 않는다. Target은 등록된 동일 Kind Type이어야 하며 null로 untyping하지 않는다. patch의 `type` key set/remove는 SCHEMA_VIOLATION이다. Target default는 자동 채우지 않는다. 값의 admission과 Core duplicate 검사 후, direct operation은 전체 Schema 및 관련 Edge/Cardinality를 확인하고 한 번 publish한다. Explicit Transaction에서는 중간 Domain 위반을 허용하고 commit에서 전체 검증한다.

예제: A → B에 score Required/Default=0가 있더라도 ChangeType만 호출하면 기존 Entity에 score가 없는 경우 Reject한다. `change_type("a", "B", {"set":{"score":4}})`처럼 명시 변경해야 한다. Edge R이 S로 바뀌면 R을 endpoint로 가진 Meta Edge도 검증 대상이다. 필요한 관계 정정은 같은 Tx에서 명시적으로 수행해야 한다.

## 3. Schema Version의 직접 활성화

```mermaid
flowchart LR
    P["Published v2"] --> Q["Explicit sourceRef v1"]
    G["Graph r, Active v1"] --> Q
    Q --> V{"Base revision/source match<br/>and existing records valid in v2?"}
    V -->|Yes| C["Graph r+1, Active v2<br/>same records + ledger"]
    V -->|No| R["Graph r, Active v1"]
```

`activate_schema(registry, target_ref, source_ref=old_ref, expected_revision=...)`으로 기존 데이터의 변경 없이 활성 버전을 전환한다. P4-04 호환을 위해 source ref 생략 시 최초 activation과 같은 계약의 no-op만 지원하며 다른 ref이면 UNSUPPORTED_FEATURE이다. Source ref 불일치는 SCHEMA_VERSION_CONFLICT, revision 불일치는 REVISION_CONFLICT. 서로 다른 Schema ID도 현재 source를 정확히 명시하면 전환할 수 있다. 버전 문자열은 opaque이다.

동일 ref의 다른 normalized definition은 Reject한다. 현재 실행 권위가 성공적으로 활성화한 모든 ref/정규화 정의를 process-local contract pin에 기억하여 v1→v2 이후에도 다른 Registry의 변경된 v1을 받아들이지 않는다. 실패한 target의 정의를 활성화 이력에 기록하지 않는다. 영속적 publication 이력/신뢰된 Registry 관리, cross-process 본인성은 P5/P7 경계다. 동일 ref 및 동일 정의 활성화는 no-op; 실제 ref 변경은 Entity records/ledger가 같아도 Revision이 한 번 증가한다.

## 4. Explicit Migration

Direct activation이 기존 데이터에서 불가능하면 target Schema를 compile/resolve하고 명시적인 private candidate를 구성한다. Source/current ref, base Revision을 고정한다. 별도 사용자의 Migration 권한은 아직 구현하지 않았으므로 trusted-local caller가 승인한 plan으로 한정한다.

```mermaid
flowchart TD
    G["Authoritative: r, v1, records + ledger"] --> M["BeginMigration(target v2, source v1, typeMapping)"]
    M --> S["Staged mapType + explicit attr/edge operations"]
    S --> V{"OCC + full target Core/domain validity?"}
    V -->|Yes| C["Atomic publish: r+1, v2, new records + ledger"]
    V -->|No| X["Reject / rollback: retain r, v1, records + ledger"]
```

Mapping은 exact pair list:

```json
[
  {"from":"PracticeMatch","to":"RankedMatch"},
  {"from":"PracticeResult","to":"RankedResult"}
]
```

- Mapping의 원본 Type은 source schema, target Type은 target schema에서 각각 resolve한다. 동일 Kind 요구. Optional source이면 null→target을 허용한다. 같은 from/to는 일반 patch로 처리하며 identity mapping은 선언하지 않는다.
- `map_type`은 오직 Migration handle에서만 지원하고, begin 시 존재했던 동일 ID의 원본 분류에 승인된 pair를 한 번만 적용한다. 새로 생성한 Entity 또는 이미 mapped Entity에 대한 mapping은 거부한다. ordinary `change_type`는 migration 안에서 지원하지 않고 명시 mapping을 사용한다.
- Target Schema의 일반 ChangeType forbid/whitelist를 교차 계약 rename에 적용하지 않는다. 이 예외는 exact migration mapping에만 적용한다. 일반 Transaction, direct mutation은 우회하지 못한다.
- 명시적인 add/update/remove 및 Core Cascade를 허용한다. Creation default는 명시 Add에만 적용되며 기존 Entity에는 default backfill을 하지 않는다. 자동 삭제, 병합, 새 ID 발급 또는 자동 유형 변경은 없다.
- Tx candidate 중간 상태는 Core valid. Target Domain 전체 검증은 commit에서 수행한다. Schema, records, ledger, revision을 단일 동기 exclusive publication으로 확정한다. 실패/rollback에서는 source 계약 및 모든 데이터 보존. 기존 retired ID는 유지되고 성공 migration의 임시 생성/삭제 또한 retirement로 확정한다.
- Same-ref migration은 별도 schema 이동이 아니므로 INVALID_ARGUMENT. First activation은 activate API로만 수행하며 untyped graph의 migration은 미지원.

## 5. Binding 예제

Python:

```python
# registry contains published immutable schema v1 and v2.
source = {"id": "Sports", "version": "1"}
target = {"id": "Sports", "version": "2"}
tx = g.begin_migration(registry, target, source_ref=source,
    base_revision=g.info().context["revision"],
    type_mapping=[{"from": "PracticeMatch", "to": "RankedMatch"}])
tx.map_type("M001", "RankedMatch", {"set": {"rankingEnabled": True}})
# g still exposes v1; tx reads the candidate
result = tx.commit()  # all changes and v2 publish together or reject
```

JavaScript:

```javascript
const source={id:"Sports",version:"1"}, target={id:"Sports",version:"2"};
const tx=g.beginMigration(registry,target,{
  sourceRef:source,baseRevision:g.info().context.revision,
  typeMapping:[{from:"PracticeMatch",to:"RankedMatch"}]});
tx.mapType("M001","RankedMatch",{set:{rankingEnabled:true}});
const result=tx.commit();
```

| 작업 | Python | JavaScript |
|---|---|---|
| 단독 Type 변경 | change_type(key, target_type, patch, expected_revision=...) | changeType(key, target, patch, {expectedRevision}) |
| Tx Type 변경 | tx.change_type(key, target_type, patch) | tx.changeType(key, target, patch) |
| 직접 activation | activate_schema(registry, ref, source_ref=..., expected_revision=...) | activateSchema(registry, ref, {sourceRef,expectedRevision}) |
| Migration 시작 | begin_migration(registry, ref, source_ref=..., base_revision=..., type_mapping=...) | beginMigration(registry, ref, {sourceRef,baseRevision,typeMapping}) |
| Mapping | tx.map_type(key, target_type, patch) | tx.mapType(key, target, patch) |
| 종료 | tx.commit() / tx.rollback() | tx.commit() / tx.rollback() |

## 6. Typed Interchange

P2 `interchange`는 untyped codec으로 유지하고 신규 `typed_interchange` module에서 명시 enable한다. Typed export는 확정 authority 또는 validated typed read-only snapshot만 받는다. Staged handle, untyped authority, unsupported partial/delta는 Reject. Typed Checkpoint는 allocationLedger, revisionIssuer, domainSchema를 함께 보존하되 restore/writable authority를 생성하지 않는다.

```mermaid
flowchart LR
    S["Committed typed Graph"] --> W["agraph-json 1.0<br/>domainSchema exact ref"]
    R["Trusted published Registry"] --> V["Strict decoder<br/>Core + domain Validation"]
    W --> V
    E["Optional embedded definition"] --> V
    V -->|Pass| T["Typed read-only snapshot"]
    V -->|Fail| X["Reject: no authority"]
```

JSON structure/value, profile, unique IDs, endpoints/acyclicity, checkpoint ledger/issuer를 P2 strict codec으로 검증한다. 내부에서 schema-free projection을 오직 Core validation에만 사용하고 typed snapshot 그대로 외부 반환한다. Registry의 exact ref 확인 후 Schema와 Domain을 전체 검증한다. Embedded DSL은 지원 문법에서 compile하고 ref를 일치시킨다. Registry가 지정되면 반드시 Resolve하고 embedded definition도 일치해야 한다. Registry 없는 embedded-only decode는 명시 `trusted_embedded=True` / `trustedEmbedded:true`일 때만 허용한다. 이는 호출자가 trust domain에서 identity conflict를 이미 배제했다는 선언이지 보안 인증을 대신하지 않는다. Decode는 Registry를 자동 publish/mutate하지 않고 자동 migration하지 않는다.

```python
from python.typed_interchange import encode_typed, decode_typed
wire = encode_typed(g, embed_schema=True, checkpoint=True)
snapshot = decode_typed(wire, registry=registry)
assert snapshot.domain_schema == g.info().value["schema"]
```

```javascript
import {encodeTyped,decodeTyped} from "./javascript/typed_interchange.mjs";
const wire=encodeTyped(g,{embedSchema:true,checkpoint:true});
const snapshot=decodeTyped(wire,{registry});
```

Snapshot은 detached Entity data 및 schemaDefinition, exact ref, graphId/revision/payloadKind (Python snake_case), 명시 read-only `validate_schema/validateSchema`를 제공한다. Full Graph snapshot에서 Checkpoint를 새로 만드는 것은 거부한다. Checkpoint→Full Graph projection은 명시적으로 허용한다. Registry reference-only는 default export이며 embed_schema 선택 시 normalized definition을 포함한다. 두 Runtime의 의미 동일성은 JSON parsed value로 비교하며 byte-level signing/canonicalization은 이번 범위가 아니다.

## 7. 검증 및 한계

[RUN-008](TEST_REPORT.md#run-008), [실행 명령 및 fixture](../tests/migration/README.md). P4-05 공통 28 scenarios/178 steps씩, 24 wire fixtures씩, GetRankPoint demo-2 native typed Full Graph와 Checkpoint export 각 2개, 양방향 6개 round-trip씩. 38 Entity 원본 보존 및 별도 retired ID 1개 포함 checkpoint 검증. Native detached result 및 mapping alias, JS accessor/proxy admission, legacy codec reject를 검사했다.

P4-06 Partial Graph/Query/Traversal, P4-07 통합 gate, P5 durable storage/restore, P6 GetRankPoint domain actions/ranking 및 migration, P7 production authorization/history가 남는다. 오직 sync local authority이며 성능, 대규모 migration, Multi-thread, 분산 및 MongoDB 원자성, Windows/Browser는 미검증. 기존 SOCS와 P3을 변경하지 않았다.
