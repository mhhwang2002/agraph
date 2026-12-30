# Phase 5 — MongoDB Storage Adapter 초기 구현 검토

2026-12-29 · phase-5 · 초기 구현 및 Test Double 검증, **P5-04 실제 MongoDB 단일 member 개발 gate PASS**. 운영 인증 전.

## 1. 목적과 진행 상태

DP-35에 합의한 B/C 배치를 모두 지원한다. Logical AGraph는 동일하고 MongoDB Collection만 다르다. DP-20/21 ID 불변/재사용 금지, DP-29 원자성, DP-30/31 Partial Graph/Query, DP-33 Interchange, DP-34 API Contract를 유지한다.

| 항목 | 상태 |
|---|---|
| P5-01: B/C 물리 매핑, metadata, ledger, schema pin | 초기 구현, Test Double PASS |
| P5-02: durable authority read/write, expected revision, atomic batch | 초기 구현, Test Double PASS |
| P5-03: Full/Partial observation, B↔C 변환, 실제 PyMongo 연결 계층 | 초기 구현, Test Double 및 실제 MongoDB PASS |
| P5-04: 실제 DB 장애·동시성·BSON 및 배포 제약 확인 | 단일 member 실제 43 checks PASS; multi-member/운영 보안 미검증 |
| P5-05: 성능 비교, storage query pushdown, schema migration/restore 운영 설계 | [실제 B/C benchmark](P5_LAYOUT_BC_BENCHMARK_kr.md) 36 trials 완료. [Query Pushdown](P5_QUERY_PUSHDOWN_kr.md) RUN-013 완료. migration/restore 개선은 이후 |

위 P5 세부 구분은 초기 구현 추적을 위한 선택이다. P3/SOCS는 보류, P6 GetRankPoint 운영 및 P7 Authorization/History/Recovery는 이 단계에 포함하지 않는다.

## 2. 동일한 Logical Graph, 두 가지 Collection 배치

```mermaid
flowchart TB
  P["Player p"] --> M["Match m"]
  P --> N["Match n"]
  P -. "PlayedIn e" .-> M
  P -. "PlayedIn f" .-> N
  subgraph B["Layout B"]
    V["vertices: p, m, n"]
    E["edges: e, f"]
  end
  subgraph C["Layout C"]
    X["entities: p, m, n, e, f"]
  end
  V --- L["allocated_ids: p, m, n, e, f"]
  E --- L
  X --- L
  L --- G["graphs: layout, revision, schema, digest"]
```

B에서는 Vertex/Edge 별도 Collection, C에서는 kind 필드가 있는 공통 Collection. 두 물리 모델의 DB 내부 PK는 동일한 복합 식별자 {graphId,id}를 사용한다. Graph-local ID 체계는 Collection 경계와 무관하다. 하나의 선수가 여러 클럽/종목에 참가해도 Player Entity를 복제해야 하는 것은 아니다.

- agraph_graphs: Graph ID, layout, logical revision, structural/value profile, ledger strategy, schema ref/definition, entity/ledger counts, digest.
- agraph_vertices, agraph_edges, agraph_entities: 한 Entity당 한 document. _id는 graphId/id 순서의 embedded document, graphId, id, kind, attrs, Edge의 src/dst를 저장.
- agraph_allocated_ids: 최초 Kind와 ID를 저장하고 해당 Graph의 모든 할당 이력을 보존. Entity가 없으면 Retired이다. 별도 상태 필드는 중복 저장하지 않는다.
- agraph_schemas: ID/version별 정규화된 Schema Definition을 저장. 동일 ID/version에 다른 정의를 물리적으로 저장할 수 없다. 이 DB namespace 내 Graph들이 계약을 공유한다.
- 그래프별 물리 배치 선택 가능. Graph의 두 배치에 동일 Entity를 중복 유지하지 않는다. 전환 시 metadata와 entity 배치를 같은 transaction으로 변경하고 논리 revision은 유지한다.
- graphId,id unique index 및 graphId,src/dst index. simple collation으로 ID의 대소문자/Unicode를 그대로 구분한다. Graph-level OCC와 ledger가 B에서 cross-Collection ID 중복을 방지한다. DB 인덱스만으로 모든 AGraph 제약을 보장한다고 주장하지 않는다.

## 3. Attribute의 물리 표현

P2 portable-v1 wire 값과 P4 Schema를 사용한다. 단순 String/Bool/Null/안전한 정수, Map/Array는 BSON의 native 구조로 넣는다. 정수와 동일한 Float는 정수로 정규화하고 그 외 Float64는 정확한 비트, DateTime은 UTC millisecond 태그로 보존한다. JS Decimal128과 Python Decimal 같은 추가 값은 이번 범위가 아니다.

BSON key 제한과 충돌을 피하기 위해 빈 키, 시작이 $ 또는 ~인 키, . 또는 NUL을 포함한 키를 ~ + base64url UTF-8 (padding 없음)으로 escape한다. 역변환은 canonical encoding을 확인한다. 정상 key는 그대로 읽을 수 있다. Reserved $agraph wire tag 역시 escape된다. Schema definition은 정규화된 JSON 문자열이다. BSON 16 MiB/document 및 transaction 실행 한계는 실제 DB에서 검증해야 한다.

예: Player document의 attrs.names.ko와 attrs.names.en은 일반 BSON nested fields로 직접 확인 가능하다. 특수 키나 Float/DateTime은 codec 변환을 거쳐야 한다.

## 4. DB가 유일한 쓰기 권위인 경우의 Commit

```mermaid
flowchart TD
  A["Client → server command batch + expectedRevision"] --> B["Begin MongoDB transaction / snapshot read"]
  B --> C["Read metadata + records + ledger + schema"]
  C --> D{"expectedRevision == current?"}
  D -->|no| X["Reject REVISION_CONFLICT"]
  D -->|yes| E["Private P4 candidate"]
  E --> F{"Invariant / Schema valid?"}
  F -->|no| Y["Abort; no publication"]
  F -->|yes| G["Revision CAS + changed records + ledger inserts"]
  G --> H{"DB commit acknowledged?"}
  H -->|yes| I["Return committed revision / operation values"]
  H -->|uncertain| J["COMMIT_OUTCOME_UNKNOWN; reconcile before retry"]
```

GraphStorageAdapter는 저장소에서 읽고 검증한 checkpoint만 private candidate로 만든다. 기존 AGraph process-local registry에 새 authority를 등록하지 않는다. 외부에서 임의의 checkpoint를 받아 쓰기 권위로 복원하는 API는 제공하지 않는다. Candidate의 공개/반환은 금지하며 기존 P4 transaction gate를 그대로 사용한다.

MongoBackend는 같은 session에서 snapshot read, majority+journal write concern, primary read preference 및 PyMongo with_transaction으로 작업한다. Standalone은 지원하지 않는다. 첫 실행에 Collection/index를 provision한다. 사용자 callback을 받지 않고 신뢰된 server-side command data만 받는다. Driver callback retry에서 UUID 후보가 바뀔 수 있으므로 최종 확정된 결과만 반환한다. 접속 단절 또는 Commit 결과가 불확실한 오류는 보수적으로 COMMIT_OUTCOME_UNKNOWN으로 반영한다. P6 request ID 기반 idempotency/reconciliation은 아직 없다. 이때는 반드시 최신 committed state를 확인하고 임의 재시도하지 않는다.

Ledger는 추가만 가능하며 live delete는 Entity document 삭제와 함께 commit한다. Edge의 source/destination으로 해당 Entity를 참조하는 다른 Edge도 P1/P4 cascade 규칙에 따라 제거된다. No-op은 revision을 유지한다. Graph commit은 CAS 및 전체 domain validation 후 진행된다.

저장된 checkpoint의 SHA-256은 정규화된 logical JSON key 순서에 대해 계산한다. 복원할 때 record/ledger counts, 배치, duplicate/endpoint/domain validation, schema pin, revision issuer와 함께 비교한다. 단순 손상 검출 목적이며 신뢰할 수 없는 DB/관리자에 대한 인증 또는 서명은 아니다.

## 5. API 예제

```python
from pymongo import MongoClient
from python.mongo_backend import MongoStorageAdapter

# URI is supplied by deployment configuration, not checked into Git.
import os
with MongoClient(os.environ["AGRAPH_MONGO_URI"]) as client:
    store = MongoStorageAdapter(client["agraph_demo"])
    store.create_graph("sports", layout="B")
    result = store.commit("sports", [
        {"op": "add_vertex", "id": "p",
         "attrs": {"names": {"ko": "김민수", "en": "Minsu Kim"}}},
        {"op": "add_vertex", "id": "match"},
        {"op": "add_edge", "id": "played", "src": "p", "dst": "match",
         "attrs": {"score": [6, 4]}}
    ], expected_revision="0")
    snapshot = store.load_graph("sports")
    partial = store.load_partial_graph(
        "sports", ["played"], scope_id="sample", scope_version="1")
    # Server-only: store.load_checkpoint("sports")
```

위 예는 untyped synthetic graph이다. Typed Graph 생성은 registry 및 schema_ref, 필요한 operations를 함께 제공한다. Create는 초기 batch를 최종 domain validation하고 원자적으로 저장하며, graph ID는 명시적으로 지정한다. 현재 active schema는 생성 시 고정한다. Schema migration 및 activation의 저장소 경로는 이후 추가한다.

API: create_graph, commit, load_checkpoint, load_graph, load_entity, load_partial_graph, get_revision, change_layout. Commit에는 add_vertex, add_edge, update_attributes, set_attribute, remove_attribute, remove_entity, P4 change_type만 명시적으로 허용한다. Qualified key는 data map으로 전달한다. 서버 내부 API이며 Authorization을 구현한 HTTP/RPC endpoint가 아니다. Full/Partial 관찰에는 ledger를 전달하지 않는다. Trusted embedded schema를 포함한 observation은 의도한 client 범위에 대해서만 보내야 한다.

## 6. 실제 검증 범위와 한계

Test Double은 transaction 동안 memory copy를 쓰고 실패하면 버리는 작은 테스트 코드다. 실제 MongoDB API나 BSON 엔진을 흉내 낸다는 의미의 emulator가 아니다.

```mermaid
flowchart LR
  A["GraphStorageAdapter"] --> T["Test Double"]
  T --> G["검증: AGraph 의미 / B,C / rollback / CAS"]
  A --> M["MongoBackend / PyMongo"]
  M --> D["MongoDB Replica Set"]
  D --> U["검증 필요: BSON / session / index / 실제 장애·경쟁"]
```

- 12개 storage semantic tests: B/C roundtrip, cross-Graph, Retired IDs/UUID, duplicate edge/no-op, create·commit write 단계별 실패, 8개 경쟁 요청, partial closure/Node decode, demo-2 typed graph (38 Entity), schema version conflicts, corruption, invalid commands.
- P1/P2/P4 전체 회귀는 [RUN-010](TEST_REPORT.md#run-010)에서 재검증.
- MongoDB 실제 통합 runner는 새 disposable UUID 이름의 DB에서만 실행하며 종료 시 생성한 DB만 삭제한다. 운영 URI로 실행하지 않는다. 별도 실행 허가 및 DB create/drop 권한이 필요하다. URI/credentials는 Git에 기록하지 않는다.
- RUN-011에서 공식 MongoDB 7.0.50 + PyMongo 4.20.3 설치 및 localhost 단일 member Replica Set 실제 통합 37 checks, 실제 server 강제 종료/동일 data path 재시작 6 checks PASS. MongoDB 8.0.40은 Cloud /sys 부재로 실행하지 못했다. 다중 member failover, network partition, unknown commit outcome, sharded cluster, 운영 규모의 성능은 NOT RUN. 소규모 합성 B/C 성능은 이후 [RUN-012](TEST_REPORT.md#run-012) 검증. 실서비스 인증 아님.
- 기본 verified query는 전체 Graph + ledger를 읽어 P4 Python QuerySnapshot을 생성한다. 명시 indexed 모드의 부분 조회는 [RUN-013](P5_QUERY_PUSHDOWN_kr.md)에서 구현·검증했다. Graph 단위 OCC metadata write는 병목이 될 수 있다. 다중 hop pushdown, cache, paging, schema migration retention, graph import/delete, history/backup/recovery, client security는 추가 개발/검증이 필요하다.

## 7. 실제 Replica Set 검증 흐름

```mermaid
flowchart TD
  A["Local mongod / single member PRIMARY"] --> B["Adapter commit: revision 2 / majority+journal"]
  B --> C["Separate writer: actual transaction writes, no commit"]
  C --> D["Separate reader: revision 2 remains visible"]
  D --> E["SIGKILL only test mongod"]
  E --> F["Restart same dbpath / PRIMARY"]
  F --> G["Checkpoint + retired ledger: equal to revision 2"]
  G --> H["Retry never-committed IDs / revision 3"]
```

실제로 37 integration checks와 6 crash/restart checks가 통과했다. 상세 [RUN-011](TEST_REPORT.md#run-011). 독립 Python worker와 PyMongo session을 사용하며 서버 PID 확인, 새 data path, loopback binding과 실행 후 종료를 강제한다. 서버 파일 및 시험 data/log는 Git에 포함하지 않는다. Docker는 필요 없음.

## 8. 재현 명령

```powershell
# From repository root; no database needed:
python -B tests/storage/test_storage.py -v
python -B tests/phase4/run_phase4.py --output phase5-regression

# Actual disposable replica set (requires a running replica set and authorization):
python -m pip install -r requirements-mongo.txt
$env:AGRAPH_MONGO_URI = "mongodb://localhost:27017/?replicaSet=rs0"
python -B tests/storage/mongo_integration.py
```

Cloud Linux에서 실행한 방식(공식 mongod binary 및 PyMongo 설치 후):

```bash
python -B tests/storage/run_local_replica_set.py --mongod /path/to/mongod --output ./new-run-dir
```

MongoDB 공식 참고: [Transactions](https://www.mongodb.com/docs/manual/core/transactions/), [PyMongo transactions](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/crud/transactions/), [MongoDB limits](https://www.mongodb.com/docs/manual/reference/limits/). 문서의 적용 가능성은 실제 환경 시험에서 확인한다.
