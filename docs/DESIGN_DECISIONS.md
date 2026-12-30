# AGraph 설계 결정 및 명세 변경 이력

새 항목은 위에 추가한다. 결정 번호와 날짜, 상태, 근거, 결정 내용, 영향받는 명세 절과 버전, 구현·테스트 반영 여부를 남긴다. 기존 결정을 바꾸면 이전 번호를 연결한다.

<a id="i-013"></a>

## I-013 · 2026-12-29 · Query Pushdown의 명시적 검증 경계

DP-30/31/35 및 P4 Query semantics 유지. 완전 검증은 기본. indexed는 adapter-controlled DB snapshot을 신뢰할 때 명시적으로 선택하며 전체 checkpoint digest 및 모든 unseen constraints를 증명하지 않는다. graphId-qualified ID batch/recursive closure/ledger, indexed incidence, kind + string type 후보 및 portable residual. Tagged map false negative 방지; 임의 Attribute index 제한 없음. C graph_kind index 도입. Write/full/checkpoint/revision 및 비선택적 filter는 verified. [구현 및 결과](P5_QUERY_PUSHDOWN_kr.md), [RUN-013](TEST_REPORT.md#run-013). API 계약/DP/Interchange 변경은 없음; 새 server-side adapter 메서드만 추가.

<a id="i-012"></a>

## I-012 · 2026-12-29 · P5-05 benchmark 기준 및 해석

동일 untyped synthetic AGraph, 독립 DB, 교차 순서 paired repetitions 및 실제 adapter API/직접 DB diagnostics 분리. 검증과 측정의 의미를 혼동하지 않는다. B/C 모두 유지하며 GetRankPoint 초기 B는 후보(확정된 영구 정책 아님). 전체 Graph 복원을 수행하는 현 API의 비용을 향후 안전한 query pushdown/증분 검증에서 비교한다. DP/API/Storage 구현 변경 없음. [RUN-012](TEST_REPORT.md#run-012) 및 [성능 문서](P5_LAYOUT_BC_BENCHMARK_kr.md).

<a id="i-011"></a>

## I-011 · 2026-12-29 · P5 실제 DB 시험 구성

Cloud의 MongoDB 8.0.40 실행 불가(/sys 부재)로 공식 7.0.50 Community를 사용한다. Docker나 환경 우회 없이 localhost 단일 member replica set을 구성하며 production 데이터/credential은 사용하지 않는다. 실제 crash/restart gate는 worker의 transaction callback이 끝나기 전에 mongod 프로세스를 SIGKILL하고 동일 경로를 재개하는 방식이다. 다중 member failover 또는 불확실한 commit acknowledgement는 별도 시험으로 분리한다. 기존 DP, API 계약, storage 구현 변경 없음. [RUN-011](TEST_REPORT.md#run-011).

<a id="i-010"></a>

## I-010 · 2026-12-29 · 초기 P5 구현 선택

DP-35 B/C 양쪽 및 storage-independent ID를 유지한다. DB namespace의 Graph metadata와 공통 allocation ledger를 유일한 authority 기준으로 삼는다. 외부 checkpoint import는 허용하지 않으며, DB에서 읽고 검증한 private P4 candidate에 command batch를 적용한다. Python server adapter만 추가하고 기존 JS P4 QuerySnapshot을 그대로 사용한다. 초기 schema pin은 생성 시점으로 제한한다. B↔C 전환은 논리 revision을 보존한다. SHA-256은 일관성 검사이며 인증책이 아니다. 실제 DB의 snapshot/majority+journal/CAS 동작 및 성능은 통합 시험을 통과해야 한다. 자세한 물리 표현, 제한 및 미검증은 [P5 구현 검토](P5_STORAGE_IMPLEMENTATION_kr.md) 참조.


<a id="i-009"></a>

## I-009 · 2026-12-29 · 구현 선택 · P4-06/07 query and scoped gate

- DP-30/31, AC-08/09, IF-09, SS-11의 의미에 따라 `QuerySnapshot`을 별도 읽기 전용 계층으로 구현. AGraph/TransactionalGraph의 committed full authority만 capture; open Tx, partial → full, checkpoint/delta, writable promotion은 비지원. Graph ID / Revision / schema / scope context 보존. Full codec의 P2 및 P4-05 외부 계약은 그대로 유지한다.
- Recursive minimal endpoint closure는 full snapshot의 명시적 선택 Edge와 필수 endpoint만 포함한다. Partial View는 명시 top-level field/endpoint projection이며 attrsCompleteness=partial을 보수적으로 발행한다. Scope complete는 선택 목록의 enumeration이 완전함을 뜻하며 arbitrary query/전체 Graph의 completeness, 권위 또는 인가를 주장하지 않는다. 새로운 scope 발행은 Full Graph에 제한. Projection은 trusted local helper이지 ACL 강제가 아니다.
- Lookup 및 Attribute의 present/absent/unknown, 3값 AND filter, P1 portable equality 재사용. Edge/neighbor ID set은 deduplicate, hop별 out/in/both, edge/entity filter 및 exact/within, walk/trail/simplePath은 Edge ID와 방향 보존. both loop의 두 실제 방향을 경로로 구별. 최대 32 hop/100,000 matching expansion 제한, 초과 시 UNSUPPORTED_FEATURE. Partial View traversal/adjacency는 명시 비지원.
- Scoped Schema는 exact 계약을 resolve하고 알려진 위반을 진단한다. 관측된 distinct/edge count의 lower bound, 최소 만족/최대 초과 증거를 보존한다. 별도 incidence completeness proof 없이 finite max의 만족 또는 min 미달의 실패를 추론하지 않는다. 전체 원본 status는 invalid 또는 unknown. Full typed gate 유지. Partial wire의 structural contradiction은 decode Reject; Domain 위반은 별도 validation report.
- P4-07 integrated gate: P1/P2/P4 6 suite의 actual target, 독립 기대값, normalized parity/round-trip, native guards 및 source hash를 새 run에서 검사. 기존 fixture/checker 변경 없음. [RUN-009](TEST_REPORT.md#run-009), [구현과 그림](P4_QUERY_IMPLEMENTATION_kr.md). P4 초기 reference scope 완료; DP 의미 변경 없음. SOCS, MongoDB, 분산, 실제 순위/점수 업무 규칙, 운영 인가는 별도 gate.

<a id="i-008"></a>

## I-008 · 2026-12-29 · 구현 선택 · P4-05 explicit migration and typed wire

- SS-09 ChangeType: core patch를 동일 record의 원자적 classification 변경에 재사용, ID/Kind/endpoints/ledger 보존. Actual transition은 allow/whitelist, 동일 Type no-op/patch 허용, missing Type only optional. Target defaults 자동 backfill 금지. Core duplicate / final Domain validation.
- SS-10 direct activation은 source_ref/sourceRef를 명시한 contract change에서만 활성화(이전 P4-04의 암묵 변경 reject 유지). OCC 및 exact ref, process-local successful contract pins; 동일 ref 정의 충돌 reject. Source/current ref mismatch SCHEMA_VERSION_CONFLICT.
- Explicit begin_migration/beginMigration은 pinned source 및 target, 승인된 exact old/new mapping, private candidate, commit-only target Domain 검사. map_type/mapType은 original Entity에 한 번만 적용, 같은 Kind 및 explicit pair 검사. ordinary ChangeType을 migration bypass로 사용하지 못한다. Source/target metadata 및 data atomic commit, rollback/abort/OCC는 기존 정책. 이 동기 trusted-local plan은 P7 authorization을 대신하지 않는다.
- IF-07 opt-in typed_interchange module: strict P2 Core codec 내부 재사용, trusted exact Registry 또는 명시 trusted embedded resolution, compiled definition equality, full schema validation. Typed snapshot/Checkpoint는 detached read-only, writable restore 미지원. Legacy P2 codec의 untyped 범위/Reject behavior 유지.
- [구체 binding 및 그림](P4_MIGRATION_IMPLEMENTATION_kr.md), [RUN-008](TEST_REPORT.md#run-008) 참조. DP 의미 변경 없음. 다음 P4-06.

<a id="i-007"></a>

## I-007 · 2026-12-29 · 구현 선택 · P4-04 atomic authority

- AC-13 및 SS-05/08/09/10에 대한 opt-in `TransactionalGraph`를 도입한다. 기존 AGraph는 untyped P1/P2 권위로 유지하며 capabilities를 변경하지 않는다. 내부 candidate는 같은 Graph ID/ledger의 copy-on-write 기록이며 등록되지 않은 별도 쓰기 권위가 아니다.
- Tx 상태 open/aborted/closed, 단계별 Core 및 최종 Domain 제약, authoritative OCC 비교 및 ledger 포함 no-op, callback reentry 금지. 실패 후보 전체 폐기, 생성 후 삭제한 확정 ID는 retired. Tx stage에는 authoritative revision이 없고 baseRevision만 제공한다. Open tx rollback은 closed, aborted handle rollback도 TRANSACTION_ABORTED.
- 최초 exact published schema ref 활성화는 전체 Graph를 검증하고 ref를 포함한 atomic publish. 동등 ref/정의 no-op; ref 충돌 SCHEMA_VERSION_CONFLICT; 타 버전 변경은 P4-05까지 UNSUPPORTED_FEATURE. Creation default는 Core duplicate 전에 적용한다. 기존 Entity에는 default backfill 금지. Typed generic type set/remove는 SCHEMA_VIOLATION으로 거부한다.
- Direct mutation은 동일한 private candidate의 단일 연산과 final validation 후 확정한다. P1의 기존 group ordering을 Core 연산에서 유지한다. Explicit Tx commit은 stale base 검사를 먼저 한다. P2 codec은 확장 권위 입력을 거부하며 typed wire/restore를 주장하지 않는다.
- [구현 명세·그림·binding](P4_TRANSACTION_IMPLEMENTATION_kr.md) 및 [RUN-007](TEST_REPORT.md#run-007) 참조. DP의 규범 의미는 변경하지 않는다. 동기 local Full Graph 한정; thread/DB/distributed atomicity와 security sandbox가 아니다. P3는 보류.

<a id="i-006"></a>

## I-006 · 2026-12-29 · 사용자 결정 및 구현 선택 · P3 보류 / P4 reference schema

- 사용자 결정: GetRankPoint 우선. P3 독립 후보는 phase-3 및 보존 Patch에 유지하며 P4는 원격 승인 P2 `eb6ba1b`의 사본에서 분기한다. 실제 SOCS 통합/Review는 추후 재개 시 진행한다. P4가 P3에 의존하지 않는다.
- SS-02~07/10/14의 초기 reference 구현. Strict JSON text/bytes, P2 parser의 4 MiB/64 container levels(정규화 정의 포함), exact fields/Type reference, canonical logical value/default/enum/recursive constraints, immutable normalized definition; registry는 id/version 정확히 일치하는 local in-memory publication. Cardinality/pair, enum, endpoint pairs 및 transitions는 SS-10의 정규화 규칙을 따르며 추가적인 논리 동치 증명은 하지 않는다.
- 공개 Python `compile_schema`, `SchemaRegistry.publish/resolve`, `CompiledSchema.materialize_defaults`, `validate_graph`; JS 대응 camelCase. Full AGraph 또는 P2 GraphSnapshot에 선택 계약을 검사하며 read-only 결과는 context 및 schema ref를 포함한다. Default helper만 구현; Core mutation에 자동 주입하거나 active schema를 선언하지 않는다. 일반 Runtime/authorization/typed wire 기능을 확대하지 않는다.
- 참조 값 비교는 기존 P1/P2 논리 의미를 재사용한다. endpoint pair OR, edge/distinct count 및 pair limit은 동일 Core의 정확한 duplicate rejection과 구별한다. 진단 rule/path/stage를 공유하되 Entity당 첫 Attribute 위반만 반환할 수 있다.
- P4-04에서 AC-13/DP-29 atomicity 및 active schema를 연결할 때 final candidate validation/ledger/Revision을 한 번에 publish하고 기존 Core의 standalone untyped API와 capability 기대값을 유지할 방법을 설계한다. P4-05 이후 explicit ChangeType/activation/migration 및 typed wire, P4-06 partial/unknown, P4-07 전체 공통 검증을 남긴다. 이번 결과는 P4 전체 완료가 아니다. [RUN-006](TEST_REPORT.md#run-006).


<a id="i-004"></a>

## I-004 · 2026-12-29 · 구현 선택 · P2 strict portable codec

IF-01~12 초안의 §15.1 초기 필수 범위를 구현한다. 이번 단계의 구현 승인을 아직 모든 후속 IF 정책의 최종 승인으로 기록하지 않는다. Formal Model과 API Contract, P1 fixture는 변경하지 않는다.

- `agraph-json/1.0`, portable-v1, 초기 두 structural profiles, untyped fullGraph/checkpoint. 바이트 또는 JSON text를 엄격히 읽는다. object 중복 key/escape, safe integer token, Unicode scalar, UTF-8/BOM, 정확한 문법 확인. JS는 string token에만 JSON.parse를 사용한다. 두 런타임의 로컬 한도는 UTF-8 4 MiB, object/array nesting 64 levels. 한도 실패는 INVALID_PAYLOAD.
- 10.0→10, finite Float64 bits big-endian, -0→0, UTC millisecond DateTime, reserved $agraph map escape 및 __proto__ 등 데이터 key 보존. JS unsafe integral Float64만 명시 wrapper로 복원하며 nonintegral Number는 native로 복원한다.
- 모든 ID table을 먼저 구성한 후 closure/endpoint, profile, 의미적 Edge 중복과 DAG를 검증한다. ID 순서는 scalar order. 비교는 의미적 정규화이며 byte hash 동등성 계약이 아니다.
- Python `encode(graph, checkpoint=False)` / `decode(source)`, JS `encode(graph, {checkpoint:false})` / `decode(source)`. Snapshot의 records는 native 값을 포함한 detached copy이며 Graph registry나 권위 mutation API에 등록하지 않는다. Full Graph에서 Ledger를 추정하거나 checkpoint로 승격하지 않는다. Checkpoint export는 명시적 trusted local operation; active 및 retired IDs, 최초 Kind, revision/next 및 초기 빈 capabilities를 보존한다. Checkpoint validation과 read-only round-trip은 지원하되 writable restore는 P5 이후 권위 연속성/배타성 확인과 함께 구현한다. 기존 JS test observer와 별개 codec 전용 Ledger capture를 추가했다.
- Partial/Delta/Schema resolver/general profile 및 확장 capabilities는 명시 Reject. Snapshot은 최소 관찰 representation이며 전체 Core query surface를 구현하지 않는다. Browser/Windows 실환경, 자원 한계 성능 및 운영 보안은 미인증. [RUN-004](TEST_REPORT.md#run-004) 참조.

<a id="i-003"></a>

## I-003 · 2026-12-29 · 구현 선택 · P1 공통 값/Reference/Revision 및 검증

P1-02~05 구현 선택이며 DP-01~38, API Contract 0.1.0 및 공통 fixture의 기대값을 변경하지 않는다.

- AC-02/06/08/11: qualified key는 명시 EntityRef 또는 정확한 graphId/id map. Python expected_revision / JS expectedRevision은 String token이며 비문자열 option은 INVALID_ARGUMENT (호출 구조), 유효한 비교 token 불일치는 REVISION_CONFLICT. Local issuer는 "0"에서 의미 변경마다 1 증가, Reject/no-op/read에서 보존. ID와 scope → revision → 할당/대상 → 값 및 endpoint → duplicate 순으로 검증한다. GraphError의 code(AGraphError alias 포함)를 공통 결과로 사용.
- AC-07/10: Python의 built-in dict/list와 aware datetime(timezone/ZoneInfo), JS의 inert plain data object/dense Array/string-keyed Map/valid Date를 지원. 임의 실행 객체, non-finite 값, 잘못된 Unicode, 순환 값 및 명시 EntityRef를 Attribute에서 거부. ordinary graphId/id map은 값이며 암묵적 참조가 아니다. JS float64(number)의 브랜드 불변 wrapper는 모호한 unsafe 정수-valued Number를 명시 Float 의미로 받아들이고, 안전한 정수와 동등성은 수치 기준. date_time/dateTime explicit ISO constructor는 source calendar/offset 및 sub-ms 정확성을 검사(밀리초 뒤 0만 있는 표현 허용). 이는 P2 wire codec이 아니다.
- 안전성 범위: Node는 native util.types.isProxy로 객체 반사 전 Proxy를 거부하고 accessor를 평가하지 않는다. Browser에서 임의 Proxy trap 없는 판별은 보장할 수 없으므로 parsed/trusted data 경계를 전제로 하며 Browser hostile-object conformance는 주장하지 않는다. Python 사용자 정의 tzinfo/Mapping 등은 실행 위험 때문에 built-in data representation으로 변환해 전달해야 한다. Server 경계는 이후 Codec/Authorization으로 보호해야 한다.
- AC-09, OP-11~18: adjacency는 별도 인덱스를 저장하지 않고 records에서 계산한다. Cascade는 reverse dependency worklist/visited를 사용해 I-001의 삽입 순서 전제를 제거한다(이 점에서 I-001 구현 선택을 대체). JS 기존 단일 {filter, order} option과 계약의 (filter, options)를 모두 지원. Entity 결과와 삭제 ID의 명시 정렬은 Unicode scalar comparator. ContentEquals는 Graph metadata/Ledger와 분리하고 독립 Graph 비교는 compareLocalIds 명시가 필요하다. Validate는 metadata, identity, ledger, values, incidence/profile, content uniqueness 및 Edge-dependency DAG 검사; adjacency는 derived이다.
- AC-12/15: OP-01~18을 선언하고 Reconnect/Transaction은 UNSUPPORTED_FEATURE; P1 테스트에서 optional capability를 성공한 것처럼 표시하지 않는다. 실제 두 어댑터는 각 scenario를 별도 프로세스에서 실행해 관찰한 원시 revision과 record/ledger, 입력·반환 alias 및 allocator 호출 근거를 독립 checker에 제공한다. 원래 fixture/checker는 그대로 두고 [RUN-003](TEST_REPORT.md#run-003)에 결과를 기록한다.

<a id="i-002"></a>

## I-002 · 2026-12-29 · 구현 선택 · 계층별 자동 ID 할당

기존 AC-03/AC-05와 DP-20/21의 의미는 변경하지 않는다. 양 언어에서 Graph ID와 Entity ID에 각각 trusted synchronous candidate generator를 주입한다. 자동 후보의 전체 검사 횟수 상한을 16회로 하고, 명시 ID는 generator를 호출하지 않는다. Graph ID는 해당 프로세스의 등록 집합, Entity ID는 해당 Graph의 확정 Ledger를 검사한다. 후보는 선택만 수행하고 Commit에 성공할 때만 ID와 최초 Kind를 기록한다. 실패한 generator의 내부 호출 횟수를 되돌리지 않는다.

구체 binding의 선택: Python `graph_id_generator` / `entity_id_generator`, JS `graphIdGenerator` / `entityIdGenerator`. 잘못 구성된 non-callable generator는 `INVALID_ARGUMENT`, 후보 생성 예외나 유효하지 않은 자동 후보는 `ID_ALLOCATION_FAILED`로 즉시 Reject한다. 명시 ID의 `INVALID_ID`와 중복 오류는 유지한다. generator callback은 신뢰된 로컬 경계에서 후보를 생성하는 기능만 제공한다. 후보 생성 중 동일 Graph의 현재 mutation 경로 재진입을 차단한다. 기타 권위 변경·외부 효과를 일으키는 callback은 지원 대상이 아니며 다중 스레드/분산 권위 atomicity를 이 구현으로 인증하지 않는다. P1의 동기 단일 권위 범위이다.

실제 호출 횟수는 어댑터의 candidate source에서 측정하며 이전 fixture를 수정하지 않는다. `ProbeDefaultUuid`도 실제 생성·조회로 검증한다. [RUN-002](TEST_REPORT.md#run-002) 참조. 차후 P1-02의 mutation precondition과 오류 우선순위 구현에서 ID 할당 위치를 다시 확인한다.

## D-002

2026-12-28 · 합의 · D-001의 문서 구성 개정

사용자가 작업 이력과 실제 검증 근거를 구분해 다른 스레드에서도 추적할 수 있도록 네 문서를 지정했다. 파일별 역할과 명세 동시 갱신, 종료 보고, Push 승인 및 공개 범위는 [작업 규칙](../AGENTS.md)에 반영했다. Core 계약 변경은 없다.

## D-001 · 2026-12-28 · 합의 · 작업 기록 관리

사용자가 다른 Codex 및 ChatGPT 스레드에서 설계와 개발을 이어갈 수 있도록 Markdown 기록을 요청했다. [최신 상태](IMPLEMENTATION_STATUS.md)는 현재 상황을 요약하고 이 문서와 [개발 기록](DEVELOPMENT_LOG.md)은 변경 근거를 보존한다. [작업 규칙](../AGENTS.md)에 반영했다. Core 명세 변경은 없다.

## I-001 · 2026-12-28 · 임시 구현 선택 · 구조 우선 검증

초기 구현에서는 삽입 순서상 endpoint가 참조 Edge보다 앞선다는 성질을 이용해 연쇄 삭제를 한 번의 순회로 처리한다. 두 구현 모두 적용했다. 향후 재연결이나 순서가 보장되지 않는 import를 추가할 때 이 전제를 재검토한다. API 계약 OP-11의 삭제 의미는 유지한다. 검증 근거는 [RUN-001](TEST_REPORT.md#run-001)이다.

## 2026-12-28 인수 기준선

- [Formal Model v1.0.1](FORMAL_MODEL.md), [DP-01~38](DESIGN_PRINCIPLES.md), [API Contract v0.1.0](API_CONTRACT.md)을 인수했다. P1 필수 범위는 OP-01~18이다. DP-16에 따라 기존 API 호환은 강제하지 않으며 도메인 정확성 회귀 검증은 유지한다.
- [Interchange](INTERCHANGE_FORMAT.md), [Schema](SCHEMA_SPECIFICATION.md), [Application Generator](APPLICATION_GENERATOR_SPECIFICATION.md), [Conformance](CONFORMANCE_TEST_SPECIFICATION.md)는 검토 초안이다. 세부 합의는 각 원문과 최초 로컬 인수인계 자료(별도 AGRAPH_LOCAL_HANDOFF/HANDOFF.md)를 확인한다.
- 인수 후 규범 명세 및 공통 기대값 변경은 없다. 부분 구현의 제한은 [미해결 문제](IMPLEMENTATION_STATUS.md)에서 추적한다.
