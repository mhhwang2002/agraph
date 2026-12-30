# P5-05 Query Pushdown 구현 및 실제 MongoDB 시험

2026-12-29 · phase-5 · RUN-013. P5-05 성능 최적화 후속. 기존 [B/C 비교](P5_LAYOUT_BC_BENCHMARK_kr.md)의 읽기 병목을 개선한다.

## 1. 설계

DP-30/31/35 및 P4의 QuerySnapshot 의미 유지. DB는 신뢰된 AGraph Adapter만 쓰는 논리 권위이다. 동일한 관찰 결과와 revision을 유지하나 **읽기 검증 범위는 다르다.** 기본 `query_mode="verified"`는 매번 전체 checkpoint를 복원하여 SHA-256, 전체 ledger/구조/Schema/cardinality 검증을 수행한다. 신뢰된 서비스에서 명시적으로 `query_mode="indexed"`를 선택하면 아래의 한정된 읽기 경로를 사용한다. 이 모드는 전체 Graph 무결성 보증이나 인증이 아니다. 읽지 않은 레코드의 변경, 누락된 live row와 retired의 구분, 미관측 ledger 손상, 전체 cardinality를 검출할 수 없다. 전체 checkpoint/Graph, get_revision, 쓰기, layout 변환, 비선택적 filter에는 계속 완전 검증이 적용된다. 외부 직접 DB 수정 금지, 권한 부여·인가·정기적 전체 감사 계획(P7) 필요.

```mermaid
flowchart LR
  Q["Server application query"] --> M["Snapshot transaction: Graph metadata + schema pin"]
  M --> V["verified: 전체 Entity + Allocation Ledger"]
  V --> D["Checkpoint SHA-256 + 구조/Domain 전체 검증"]
  D --> R["P4 result"]
  M --> I["indexed: graphId + ID / incidence / kind + Type candidate"]
  I --> C["재귀 endpoint closure + 해당 Ledger"]
  C --> S["Portable value, known structure, observed Schema + residual predicate"]
  S --> R
```

### API

```python
from python.mongo_backend import MongoStorageAdapter
verified = MongoStorageAdapter(database)  # default
store = MongoStorageAdapter(database, query_mode="indexed")
store.load_entity("sports", "p000000")
store.load_partial_graph("sports", ["e000000-0"], scope_id="client", scope_version="1")
store.load_adjacency("sports", "p000000", "out")
store.select_entities("sports", {"kind": "vertex", "attrsEq": {"type": "Player"}})
```

- Point/partial은 모든 참조 ID를 graphId+id로 조회한다. 최대 256 ID씩 batch. 해당 ID에 대해 세 Collection의 배치/중복과 allocation ledger/Kind를 검사한다. Edge endpoint가 다른 Edge면 재귀 고정점까지 가져오고 P2/P4 부분 codec과 관측된 Schema 조건을 검증한다. 원래 scope, revision, 응답 구조 유지. Ledger는 클라이언트로 내보내지 않는다.
- Adjacency는 source/destination index로 후보를 찾고 closure를 구성하여 P4의 기존 filter, 방향, ID 정렬 규칙을 적용한다.
- Selection은 kind 및 문자열 type만 안전한 DB 후보 조건으로 사용한다. `$agraph` 키가 있는 Attribute Map은 tagged wire 구조라서 별도 후보 조건에 포함한다. Mongo의 배열/동등성 규칙이 portable equality와 다르므로 native P4 filter를 반드시 다시 적용한다. 기타 attrsEq/hasAttrs/missingAttrs는 Python residual. 비선택적 filter는 verified fallback. C의 (graphId,kind) index를 추가했다. 임의 Attribute의 BSON 값/배열에 새 인덱스 제약을 강제하지 않는다. Type 전용 인덱스 및 다중 hop traversal pushdown은 후속.
- 기존 데이터 포맷/Checkpoint와 JavaScript codec 변경 없음. 인덱스 하나 추가(C Collection) 및 읽기 전용 경로를 구현했으며 쓰기/전체 검사 정책과 DP 변경 없음.

## 2. 실험 방법

실제 MongoDB 7.0.50, PyMongo 4.20.3, Python 3.12.16, localhost 단일 member Replica Set, 0.25 GB WiredTiger cache. 각 규모(140/700/2100 Entity)와 B/C 별 1개 fresh DB를 사용하여 같은 고정 revision에 두 방식의 호출 순서를 교대했다. 각 작업 5쌍(4작업 × 6 DB × 5쌍 = 120쌍, 240 timed API calls), 결과 전체 동등 및 checkpoint hash 불변 검증. 따로 1회 warm-up/command monitoring으로 DB 반환 document 수와 snapshot transaction 수를 확인했다. 실행 시간은 transaction, 네트워크/driver, decode 및 각각의 검증 범위를 포함하며 create/provision은 제외. paired speedup은 각 쌍 verified/indexed 시간 비율의 중앙값이다. 환경 자원은 전용이 아니며 초기 일부 측정과 회귀 suite가 동시에 실행되었다. 따라서 절대 ms나 비율을 production SLA로 일반화하지 않는다.

## 3. 성능 결과

| Entity | Layout | 작업 | Verified ms | Indexed ms | paired speedup × |
|---:|:---:|---|---:|---:|---:|
| 140 | B | Entity 1개 | 229.67 | 22.78 | 10.4 |
| 140 | B | Partial Graph (3 Entity) | 230.75 | 76.54 | 2.9 |
| 140 | B | Outgoing adjacency (4 Edge) | 227.32 | 55.11 | 4.9 |
| 140 | B | Player 선택 | 227.89 | 37.58 | 5.4 |
| 140 | C | Entity 1개 | 129.71 | 15.03 | 10.6 |
| 140 | C | Partial Graph (3 Entity) | 163.86 | 20.47 | 8.0 |
| 140 | C | Outgoing adjacency (4 Edge) | 143.16 | 27.65 | 5.0 |
| 140 | C | Player 선택 | 142.35 | 32.03 | 3.8 |
| 700 | B | Entity 1개 | 1,061.10 | 23.29 | 39.5 |
| 700 | B | Partial Graph (3 Entity) | 894.53 | 22.80 | 30.3 |
| 700 | B | Outgoing adjacency (4 Edge) | 606.45 | 36.07 | 21.9 |
| 700 | B | Player 선택 | 668.37 | 63.04 | 10.6 |
| 700 | C | Entity 1개 | 579.30 | 12.71 | 40.1 |
| 700 | C | Partial Graph (3 Entity) | 602.56 | 15.87 | 38.0 |
| 700 | C | Outgoing adjacency (4 Edge) | 702.92 | 20.64 | 25.5 |
| 700 | C | Player 선택 | 527.33 | 51.58 | 10.6 |
| 2,100 | B | Entity 1개 | 1,643.03 | 15.06 | 108.4 |
| 2,100 | B | Partial Graph (3 Entity) | 1,906.39 | 28.97 | 65.8 |
| 2,100 | B | Outgoing adjacency (4 Edge) | 2,146.51 | 41.40 | 54.0 |
| 2,100 | B | Player 선택 | 1,831.62 | 181.93 | 10.1 |
| 2,100 | C | Entity 1개 | 1,698.68 | 14.93 | 118.4 |
| 2,100 | C | Partial Graph (3 Entity) | 1,676.89 | 15.73 | 106.6 |
| 2,100 | C | Outgoing adjacency (4 Edge) | 1,742.19 | 40.55 | 45.2 |
| 2,100 | C | Player 선택 | 1,761.63 | 221.72 | 8.0 |

### 실제 DB document 전송량 (2,100 Entity)

| 작업 | 기존 B/C (동일) | Indexed B | Indexed C |
|---|---:|---:|---:|
| Entity 1개 | 4,201 | 3 | 3 |
| Partial Graph (3 Entity) | 4,201 | 7 | 7 |
| Outgoing adjacency (4 Edge) | 4,201 | 23 | 23 |
| Player 선택 | 4,201 | 901 | 901 |

MongoDB command monitoring의 find/getMore document 개수 합계. metadata/ledger 및 반복 조회 포함; docsExamined나 바이트 크기와 다르다. Selection은 type 전용 인덱스 없이 DB candidate를 줄이므로 조회 검사량과 반환량은 다르다. Explain 결과는 [원시 측정 JSON](../tests/storage/P5_RUN_013_REPORT.json)에 포함한다.

## 4. 검증 결과 및 경계

- 실제 semantic 58 checks PASS: B/C, ID 및 Retired/never, edge-to-edge closure/loop, tagged map/array 동등성, cross-Graph rejection, typed schema, JS partial decode, 읽기 중 타 session Commit/layout 전환에도 동일 snapshot 유지, touched ledger 손상 검출.
- Test Double 기존 12 + 신규 9 tests PASS. P1/P2/P4 6 regression gates 및 crossLanguageGate PASS.
- Benchmark 240 measured API calls의 모든 쌍 결과 동일, 두 Layout checkpoint 동일/읽기에 의한 변이 없음. MongoDB 프로세스 정상 종료.
- Full 검증을 indexed 읽기 결과로 대체할 수 없다. Indexed mode를 믿을 수 없는 DB나 외부 Write가 가능한 운영 구성에 사용하지 않는다. 실제 typed 대규모 latency, cold cache, concurrent writer load, network, multi-member, ACL, 백업 및 정기 scrub, DML/증분 validation은 아직 검증하지 않았다. B/C 새 인덱스의 추가 쓰기 비용은 이번 측정에 포함하지 않았다.
- 다음: GetRankPoint 시범 적용 P6. P5에서 필요해지는 paginated query / type selective index 설계, traversal pushdown, incremental validation은 별도 필요에 따라 개선한다.

## 5. 재현

```bash
python -m pip install -r requirements-mongo.txt
python -B tests/storage/test_storage.py -v
python -B tests/storage/test_pushdown.py -v
python -B tests/phase4/run_phase4.py --output ./new-phase4-regression
python -B tests/storage/benchmark_pushdown.py \
  --mongod /path/to/mongod --output ./new-pushdown-benchmark \
  --players 20 100 300 --repeats 5
```

실제 명령은 자체 mongod의 PID를 확인하고 test server만 종료한다. 운영 DB를 읽거나 기존 URI를 받지 않는다. 원시 증거/소스 SHA: [P5_RUN_013_REPORT.json](../tests/storage/P5_RUN_013_REPORT.json).
