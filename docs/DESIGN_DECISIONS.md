# AGraph 설계 결정 및 명세 변경 이력

새 항목은 위에 추가한다. 결정 번호와 날짜, 상태, 근거, 결정 내용, 영향받는 명세 절과 버전, 구현·테스트 반영 여부를 남긴다. 기존 결정을 바꾸면 이전 번호를 연결한다.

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
