# P5-05 Layout B/C 실제 MongoDB 성능 비교

2026-12-29 · phase-5 · RUN-012 · 기준 5aa105e · P5-05 초기 성능 비교 완료. Query pushdown/증분 검증/운영 성능 인증은 별도.

## 1. 목표

동일한 논리 AGraph의 B(별도 vertices/edges)와 C(공통 entities) 물리 배치에서 실제 MongoDB 저장/조회 및 공간 비용이 얼마나 다른지 측정했다. 기존 DP, Core, Storage Adapter, P4 계약을 바꾸지 않았다.

```mermaid
flowchart TD
  A["동일한 Logical AGraph: Player/Match/PlayedIn"] --> B["Layout B: vertices / edges"]
  A --> C["Layout C: entities"]
  B --> L["동일한 graph-local ledger / graph metadata"]
  C --> L
```

## 2. 실험 조건 및 절차

- MongoDB 7.0.50 Community, PyMongo 4.20.3, Python 3.12.16, Cloud Linux, localhost single-member replica set, WiredTiger cache 0.25 GB. 8.0 및 분산 환경은 미검증.
- 합성 untyped Graph: n Player, 2n SinglesMatch, 4n PlayedIn Edge, 총 7n Entity. 다국어 이름, ranking, 점수, 날짜를 포함. 각 배치는 독립 새 database에 완전히 동일한 명령/ID/값으로 생성.
- n=20/100/300(140/700/2100 Entity). 규모별 6쌍, B-C/C-B 교차, 총 36 trial. 각 trial은 초기 전체 원자적 생성 1회, ranking 한 속성 변경 1회, Full/Point/Partial 측정 각각 3회, raw point/adjacency 각각 24회, raw vertex/all scan 각각 3회. 측정 호출 2,340개. 읽기별 warm-up 1회, 작은 워크로드로 서버 untimed warm-up도 시행.
- perf_counter_ns elapsed wall time (ms). Collection/index provisioning, 입력 생성, 결과 확인, warm-up, 통계 수집 제외. 일반 API는 production adapter의 snapshot read와 majority+journal 쓰기를 사용. Raw MongoDB 진단 쿼리에는 전체 Graph 검증 및 snapshot transaction, 권한 검사, Ledger가 없다. 반환된 QuerySnapshot을 네트워크로 직렬화하는 비용 제외.
- 각 trial의 중앙값을 계산하고 6개 trial 중앙값의 중앙값 및 관측 범위를 보고한다. 동일 pair C/B를 구한 후 중앙값 및 범위를 구한다. 1 미만이면 C latency가 낮다. 관측 범위는 신뢰구간이 아니다. Cloud host scheduler 편차가 있고, 통계적 유의성을 주장하지 않는다.
- 두 배치 모두 초기/수정 후 checkpoint SHA-256이 모든 반복에 대해 동일. 각 read 결과, 실제 collection counts, revision, edge closure 확인. 서버 종료 code 0.

## 3. AGraph API latency

각 셀 단위 ms, B / C (trial median의 중앙값).

| Entity | Create B/C | Update B/C | Full B/C | Entity B/C | Partial B/C |
|---:|---:|---:|---:|---:|---:|
| 140 | 441.93 / 507.56 | 181.68 / 195.10 | 142.64 / 114.54 | 148.70 / 125.28 | 158.63 / 152.89 |
| 700 | 2,337.76 / 2,106.57 | 776.96 / 815.58 | 495.48 / 569.93 | 600.81 / 676.96 | 580.67 / 575.68 |
| 2100 | 5,478.64 / 7,128.68 | 2,766.40 / 3,022.18 | 1,819.64 / 1,395.31 | 2,208.44 / 1,860.09 | 2,194.30 / 2,078.06 |

```mermaid
flowchart LR
  A["MongoDB records + Ledger"] --> B["Checkpoint decode / digest / invariant validation"]
  B --> C["Full QuerySnapshot"]
  C --> D["Entity 1개"]
  C --> E["Partial Graph"]
```

현재 load_entity와 load_partial_graph도 load_graph를 호출하므로 전체 복원 및 검증이 비용의 일부이다. 초기 저장/단일 수정 역시 candidate, 무결성 검사, codec 및 실제 transaction을 포함한다.

## 4. Raw MongoDB 진단

| Entity | Point B/C | Out edges B/C | Vertex B/C | All B/C |
|---:|---:|---:|---:|---:|
| 140 | 0.73 / 1.37 | 0.60 / 1.69 | 1.61 / 4.90 | 5.70 / 3.97 |
| 700 | 0.86 / 0.68 | 0.83 / 0.86 | 7.30 / 6.76 | 17.48 / 11.48 |
| 2100 | 0.88 / 0.63 | 0.82 / 0.84 | 16.65 / 19.00 | 33.56 / 27.73 |

직접 query 성능은 AGraph API와 동일 의미가 아니다. Point에는 graphId/id, out edges에는 graphId/src, Vertex scan에는 graphId/kind 필터. 모든 entity 전송은 B=2 Collection query, C=1 query. Raw는 Graph/Ledger 복원·검증을 수행하지 않는다.

최대 규모 explain executionStats (첫 trial):

| Query | B docs examined / returned | C docs examined / returned | B/C index |
|---|---:|---:|---|
| raw_entity | 1 / 1 | 1 / 1 | graph_entity_unique / graph_entity_unique |
| raw_out_edges | 4 / 4 | 4 / 4 | graph_source / graph_source |
| raw_vertices | 900 / 900 | 2100 / 900 | graph_entity_unique / graph_source |

Vertex 필터의 scanned document 수는 별도 물리 Collection에서 좁아질 수 있으나, elapsed time은 cache/driver/scheduler의 영향을 받는다. 쿼리 계획의 scanned document 수와 실측 시간은 모두 판단 근거이며 어느 하나만으로 전체 성능 우열을 단정하지 않는다.

## 5. DB 공간

| Entity | Logical BSON B/C | Data allocated B/C | Index B/C |
|---:|---:|---:|---:|
| 140 | 43.8 / 43.8 | 88.0 / 76.0 | 204.0 / 176.0 |
| 700 | 217.0 / 217.0 | 108.0 / 96.0 | 308.0 / 296.0 |
| 2100 | 650.4 / 650.4 | 172.0 / 156.0 | 592.0 / 600.0 |

KiB. 각 trial 쓰기/조회 후 fsync 및 collStats. 6개 adapter collection의 합계(빈 Collection/index 포함), 각 layout의 trial 중앙값. Logical size는 비압축 document 크기, data storageSize와 totalIndexSize는 WiredTiger 할당량이다. DB 저널/oplog/filesystem/backup 제외. 동일 논리 document 수 및 값은 공간 할당의 동일함을 보장하지 않는다.

## 6. 최대 규모 반복 편차

| Operation | B median (min-max) ms | C median (min-max) ms | Pair C/B median (min-max) |
|---|---:|---:|---:|
| create | 5,478.64 (3,815.84-7,716.17) | 7,128.68 (4,990.23-8,962.81) | 1.44 (0.78-1.83) |
| update_one | 2,766.40 (2,278.73-3,407.96) | 3,022.18 (2,132.39-3,658.72) | 1.03 (0.77-1.57) |
| full_graph | 1,819.64 (1,622.54-2,254.54) | 1,395.31 (1,272.48-2,204.32) | 0.85 (0.57-1.04) |
| entity | 2,208.44 (1,935.12-2,452.48) | 1,860.09 (1,530.94-2,542.64) | 0.85 (0.72-1.04) |
| partial_graph | 2,194.30 (1,789.24-2,441.95) | 2,078.06 (1,374.21-2,208.36) | 0.90 (0.65-1.14) |
| raw_entity | 0.88 (0.41-1.25) | 0.63 (0.42-2.15) | 0.74 (0.51-1.94) |
| raw_out_edges | 0.82 (0.47-1.23) | 0.84 (0.40-1.06) | 0.92 (0.67-1.62) |
| raw_vertices | 16.65 (11.43-28.49) | 19.00 (10.32-22.73) | 1.00 (0.61-1.45) |
| raw_all_entities | 33.56 (21.71-52.93) | 27.73 (26.72-58.11) | 1.12 (0.50-1.44) |

## 7. 판단

- 초기 저장 및 전체 Graph 조회에서 어느 배치가 항상 우월한지는 단정할 수 없다. 최대 규모 저장 C/B paired median 1.44, Full C/B 0.85, Vertex raw C/B 1.00.
- B와 C 모두 지원 유지. GetRankPoint에서 선수/경기 Vertex 목록을 조회할 때 B는 명확한 Collection 구조와 Vertex 제한 스캔의 장점이 있다. C는 통합 Entity 관리 및 단일 Collection 전체 Entity 전송의 장점. 사용자 선호 B를 initial candidate로 유지하며 실제 업무 workload로 최종 결정.
- Query pushdown과 적절한 증분 무결성 검사, 필터 타입 인덱스 및 paging을 우선 평가할 필요가 있다. Full graph 검증을 우회하여 raw DB를 client에 공개하면 안 된다. 이번 작업에서는 pushdown/증분 검증 코드 미구현.
- typed schema, 큰 Graph/cold cache, remote network, 여러 client의 load, multi-member failover, sharded MongoDB, unknown commit outcome, 운영 보안/권한 미검증.

## 8. 재현

```bash
python -m pip install -r requirements-mongo.txt
python -B tests/storage/benchmark_layouts.py --mongod /path/to/mongod --output ./new-bench-dir --players 20 100 300 --repeats 6 --reads 3 --raw-reads 24
```

실제 새 localhost 서버와 fresh DB만 사용하며 프로세스 확인 후 종료한다. Raw 결과(모든 sample, paired ratio, explain, per-collection stats 및 source SHA)는 [RUN-012 JSON](../tests/storage/P5_RUN_012_REPORT.json), 작업 기록은 [TEST_REPORT](TEST_REPORT.md#run-012). 그림 포함 한국어 PDF는 별도 제공한다.
