# P4-04 — Transaction 및 Active Schema 구현

2026-12-29 · 단일 동기 로컬 Full Graph · Python / JavaScript

## 1. 구현 범위와 기존 코드 보호

P4-01~03의 compiler, registry, default preparation, full reference validator를 실제 권위 mutation에 연결한다. [AC-13](API_CONTRACT.md#121-transaction-ac-13-decided-dp-1329), SS-05/08/09/10, DP-13/19/29의 의미는 그대로 유지한다.

| 작업 | 구현 |
|---|---|
| P4-04a | 동일 논리 Graph의 private candidate, 별도 로컬 쓰기 권위 없음 |
| P4-04b | Staged mutation/query, read-your-writes, detached 결과, fail-fast |
| P4-04c | Commit/Rollback, 상태 수명, Revision OCC, Ledger 포함 의미 no-op |
| P4-04d | 초기 Active Schema 활성화 및 생성 default 자동 적용 |
| P4-04e | 최종 domain/cardinality 검증, 직접 mutation의 원자성, Cascade 및 Type 보호 |
| P4-04f | 공통 fixture, 독립 기대값, 양쪽 비교, P1/P2/P4-01~03 회귀 및 문서 |

`AGraph`는 기존 untyped Structural Core이고 `TransactionalGraph`는 opt-in 확장 권위이다. 두 구현 모두 기존 AGraph의 API를 그대로 유지하며, 기존 P1 AGraph에서 Transaction은 여전히 UNSUPPORTED_FEATURE이다. 새 클래스는 Graph ID를 한 번만 등록하고 동일 Graph의 내부 후보를 만든다. 별도의 Graph ID, 별도 제어 가능한 Graph나 storage authority를 생성하지 않는다.

```mermaid
flowchart TD
    App["GetRankPoint / application"] --> G["TransactionalGraph (opt-in)"]
    G --> S["Active Schema (immutable exact ref)"]
    G --> C["Committed Core: records, ledger, revision"]
    G --> T["Private transaction candidate"]
    T --> V["Core checks on each stage"]
    V --> D["Final schema + cardinality + OCC"]
    D -->|success| C
    D -->|reject| X["Discard candidate"]
    L["Existing P1 / P2 AGraph"] --> U["Untyped Core (unchanged public API)"]
```

## 2. Stage와 Commit

권위 상태를 **G = (records, ledger, schema, revision)**으로 표시한다. Tx는 begin 시 G의 revision과 schema를 고정하고 copy-on-write 후보를 얻는다. 내부 Core의 stage용 증가 token은 공개하지 않는다. 각 stage는 ID, portable values, endpoint closure, Edge duplicate 등 Core 제약을 지킨다. Domain 제약은 최종 Commit에서만 검사한다. 생성 default는 알려진 Type에서 stage 중 적용하고 그 결과로 중복을 검사한다. 기존 Entity의 default 자동 backfill은 없다.

```mermaid
sequenceDiagram
    participant App
    participant G as Committed Graph r=1
    participant T as Private Candidate base=1
    App->>G: beginTransaction()
    G-->>T: records + ledger + schema
    App->>T: addVertex(M), addEdge(E1)
    App->>G: getEntity(M)
    G-->>App: null, revision=1
    App->>T: getEntity(M)
    T-->>App: staged M (baseRevision=1)
    App->>T: addEdge(E2), addEdge(MatchIn)
    App->>T: commit()
    T->>G: compare baseRevision; validate final candidate
    G-->>App: committed revision=2
```

Commit은 base와 현재 권위 revision을 먼저 비교한다. 불일치하면 REVISION_CONFLICT이며 다른 Tx가 확정한 상태는 보존한다. 이후 Core 및 active Schema를 검증한다. SCHEMA_VIOLATION은 CARDINALITY_VIOLATION보다 우선하며 전체 diagnostics를 detached `issues`에 제공한다. 활성화 단계의 issue.stage는 activate, commit 단계는 commit이다.

한 번의 동기 publish에서 records와 ledger가 함께 확정된다. 초기 Schema 활성화의 ref 변경도 revision을 증가시킨다. 의미상 같은 records, ledger, schema라면 revision을 유지한다. **stage 결과는 MutationResult가 아니며 authoritative revision 필드가 없다.**

```mermaid
stateDiagram-v2
    [*] --> open
    open --> open: successful stage / query
    open --> aborted: rejected stage / read / commit
    open --> closed: successful commit / rollback
    aborted --> aborted: TRANSACTION_ABORTED
    closed --> closed: TRANSACTION_CLOSED
```

Abort 후 rollback도 TRANSACTION_ABORTED이다. 명시 rollback은 open handle을 종료한다. Savepoint, retry/rebase, partial commit은 제공하지 않는다. 여러 open Tx는 가능하나 실제 stage/commit은 동기 직렬 실행이다. Allocator callback의 동일 권위 mutation/transaction 재진입은 INVALID_ARGUMENT; callback이 이를 전파하면 ID_ALLOCATION_FAILED가 된다. callback 자신의 외부 상태는 rollback하지 않는다.

## 3. ID Ledger

```mermaid
flowchart LR
    N["ID x: Never allocated"] -->|stage create| P["Private provisional x"]
    P -->|rollback / reject| N
    P -->|commit| L["Live"]
    P -->|stage delete then commit| R["Retired"]
    L -->|cascade delete commit| R
    R -->|reuse| J["Reject ENTITY_ID_REUSED"]
```

같은 Tx 내부에서는 생성 후 삭제한 ID도 다시 쓰지 못한다. 실패/rollback된 후보에서만 존재했던 ID는 권위 Ledger에 남지 않는다. 성공 Commit으로 생성 후 삭제된 ID는 Retired로 기록된다. 따라서 records가 동일하더라도 ledger가 증가하면 revision도 한 번 증가한다. 동시 후보의 같은 ID 사용은 허용되지만 먼저 확정된 Tx만 성공할 수 있다.

## 4. Active Schema와 GetRankPoint

Registry의 exact published ref로 최초 활성화한다. 이미 존재하는 records도 전체 검증한다. 불충족하면 schema/revision/records/ledger 모두 유지하며 default를 자동 보충하지 않는다. 같은 ref와 같은 정의는 no-op; 동일 ref에 다른 정의는 SCHEMA_VERSION_CONFLICT; 다른 ref로 교체는 P4-05의 명시 migration 전까지 UNSUPPORTED_FEATURE.

```mermaid
flowchart LR
    P1["Player P1"] -->|"PlayedIn {scores}"| M["SinglesMatch"]
    P2["Player P2"] -->|"PlayedIn {scores}"| M
    M -->|MatchIn| L["League"]
```

SinglesMatch는 선수 둘 및 League 연결을 함께 commit해야 한다. 단계별로 생성할 때 일시적인 cardinality 위반은 허용한다. 선수 한 명만 연결하거나 경기 하나만 직접 생성하면 commit은 실패하고 모든 변경 및 잠정 ID를 폐기한다. 다음 시도에서 해당 ID를 사용할 수 있다.

```mermaid
flowchart LR
    P1["P1"] -->|MemberOf| T1["DoublesTeam 1"]
    P2["P2"] -->|MemberOf| T1
    P3["P3"] -->|MemberOf| T2["DoublesTeam 2"]
    P4["P4"] -->|MemberOf| T2
    T1 -->|"PlayedIn {scores}"| M["DoublesMatch"]
    T2 -->|"PlayedIn {scores}"| M
    M -->|MatchIn| L["League"]
```

DoublesMatch만 삭제하면 cascade는 경기의 incident Edge를 삭제하나 팀 Vertex는 삭제하지 않는다. 생존 팀의 teamMatch min=1을 위반하므로 **전체 Reject**이다. 경기와 두 팀을 같은 Tx에서 삭제하면 독립 선수 및 나머지 관계는 보존되고 commit 가능하다. 이 과정에서 Cascade는 Edge-to-Edge 참조도 따라간다. 일반 attribute patch는 active schema에서 type을 set/remove하는 모든 시도를 SCHEMA_VIOLATION으로 거부한다(동일 Type 값 포함). P4-05 명시 ChangeType은 아직 미지원이다.

## 5. Binding 예제

Python:

```python
from python.transaction import TransactionalGraph
from python.schema import SchemaRegistry

registry = SchemaRegistry()
schema = registry.publish(open("tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json",
                               encoding="utf-8").read())
g = TransactionalGraph.create(graph_id="sports")
g.activate_schema(registry, schema.ref)  # revision "1"
tx = g.begin_transaction(base_revision="1")
tx.add_vertex({"type": "Player", "names": {"ko": "김민수", "en": "Minsu Kim"}}, id="P001")
assert g.get_entity("P001").value is None
assert tx.get_entity("P001").value["attrs"]["active"] is True
result = tx.commit()  # revision "2"
```

JavaScript:

```javascript
import {TransactionalGraph} from "./javascript/transaction.mjs";
import {SchemaRegistry} from "./javascript/schema.mjs";
import {readFileSync} from "node:fs";

const registry = new SchemaRegistry();
const schema = registry.publish(readFileSync("tests/schema/GETRANKPOINT_DEMO2_SCHEMA.json", "utf8"));
const g = TransactionalGraph.create({graphId: "sports"});
g.activateSchema(registry, schema.ref);
const tx = g.beginTransaction({baseRevision: "1"});
tx.addVertex({type: "Player", names: {ko: "김민수", en: "Minsu Kim"}}, {id: "P001"});
console.assert(g.getEntity("P001").value === null);
console.assert(tx.getEntity("P001").value.attrs.active === true);
const result = tx.commit();
```

| 항목 | Python | JavaScript |
|---|---|---|
| 초기 schema 활성화 | activate_schema(registry, ref, expected_revision=...) | activateSchema(registry, ref, {expectedRevision}) |
| Tx 시작 | begin_transaction(base_revision=...) | beginTransaction({baseRevision}) |
| Tx 데이터 연산 | Core 이름과 동일, expected_revision 미허용 | Core 이름과 동일, expectedRevision 미허용 |
| Tx query | get_entity, has_entity, select_entities, out_edges, in_edges, neighbors, inspect_endpoints | 동일 camelCase |
| Tx 종료 | commit(), rollback() | commit(), rollback() |
| 권위 검사 | validate(), validate_schema(schema) | validate(), validateSchema(schema) |
| Ledger 관찰 (trusted test) | capture_transaction_ledger(g) | captureTransactionLedger(g) |

Stage mutation 결과: `{status:"staged", graphId, baseRevision, changed, value}`. Stage query: `{status:"staged",value,context:{graphId,baseRevision,scope,completeness,staged:true}}`. Commit은 기존 MutationResult envelope이며 value는 {schema: ref 또는 null}. 직접 mutation은 동일 Core API 결과와 확정 Revision을 돌려준다.

## 6. 검증 및 남은 사항

[RUN-007](TEST_REPORT.md#run-007) 및 [재현 명령](../tests/transaction/README.md). 공통 33 시나리오, 223 step씩, native alias/reentry guards, 전체 normalized trace 비교. 기존 suite와 기대값은 변경하지 않았다. Demo-2의 38 Entity가 동일한 최종 records로 확정됨을 확인했다. 이 과정에서 의도한 default 중복 test input을 1200점의 E008 대신 0점의 E015에 맞추고, 39 - 3의 생존 수를 36으로 정정했다. 기존 사양 및 기대 오류 코드는 바꾸지 않았다.

현재 지원은 동기 단일 프로세스, Full Graph, trusted local input이다. 각 Tx가 records/ledger map을 얕게 복제하고 최종 full validation을 실행하므로 대규모 성능과 메모리는 검증하지 않았다. Python의 내부 private convention과 JS 모듈 내부 backend는 실행 권한이 있는 악성 코드에 대한 security sandbox가 아니다. 다중 스레드, 저장소 장애, 여러 서버 권위, 분산 Transaction, 인증/인가, 브라우저/Windows 실행은 미검증이다.

Typed interchange 및 writable checkpoint restore는 미지원이다. P2 codec은 새 권위 객체를 명시 Reject하므로 schema metadata가 조용히 사라지지 않는다. 다음은 P4-05 ChangeType, schema version/migration 및 typed full interchange이다. P3/SOCS는 변경하지 않는다.
