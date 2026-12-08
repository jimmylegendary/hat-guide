"""Bilingual subsystem figures. Each edge connects two document-level concepts."""
from functools import lru_cache
from html import escape

from diagrams import diagrams

# Nodes are in row-major order. The first field is the implementation term,
# followed by the Korean and English descriptions of the value at that point.
GRAPHS = {
    "capture_meta": (
        "물리 가중치와 논리 텐서|Physical backing and logical tensors",
        ["Dummy loader|체크포인트 읽기 생략|Skip checkpoint reads", "Weightless storage|형상 · dtype 보존|Retain shapes and dtypes", "Forward|연산 호출 기록|Record the op stream",
         "After load|할당 바이트 검사|Audit allocated bytes", "After forward|신규 backing 검사|Audit new backing", "HATIR|호출과 피연산자|Invocation and operands"],
        [(0,1),(1,2),(0,3),(2,4),(2,5)]),
    "ir_lowering": (
        "호출의 원본에서 KV 바이트 범위까지|From captured origin to KV byte ranges",
        ["l2_capture_producer|원본 호출과 인자|Raw call and arguments", "Attention lowering|요청 ID로 결합|Join by request identity", "Plan|읽기와 쓰기 분리|Separate reads and writes",
         "Scheduler|요청 길이 · 블록 표|Lengths and block table", "Last page|유효 슬롯 계산|Count valid final slots", "Byte ranges|계층 오프셋과 슬롯 폭|Layer offset and slot width"],
        [(0,1),(3,1),(1,2),(1,4),(4,5),(2,5)]),
    "two_number_os": (
        "예약과 실체화의 두 장부|Reservation and backing over a slot lifetime",
        ["Reserve|티어 용량 확보|Reserve tier capacity","First write|대상 슬롯에 쓰기|Write destination slot","Release|마지막 참조 반환|Release final reference",
         "Nominal|예약 바이트|Reserved bytes","Physical|실체화한 backing|Materialized backing","Reclaim|빈 슬롯 회수|Reclaim empty slot"],
        [(0,1),(1,2),(0,3),(1,4),(2,5),(4,5)]),
    "collectives_ring": (
        "링의 한 rank가 전송하는 바이트|Traffic sent by one rank around the ring",
        ["Rank 0|부분 합을 다음 rank로|Send partial reduction","Rank 1|조각 크기 M / p|Chunk size M / p","Reduce-scatter|rank당 (p−1)회 전송|(p−1) sends per rank",
         "Rank 3|이웃으로부터 수신|Receive from neighbor","Rank 2|축약 조각을 순환|Circulate reduced chunks","All-gather|총 송신량 2M(p−1)/p|Total sent: 2M(p−1)/p"],
        [(0,1),(1,4),(4,3),(3,0),(2,5)]),
    "granularity_stack": (
        "계산·통신 공급자 선택과 공용 시계|Compute and communication on the core clock",
        ["Compute L2|호출 → 타입 Plan|Invocation → typed Plan","Kernel service|트윈에서 단가 계산|Price work on the twin","GPU / HBM lease|L3 양수 서비스|Positive L3 service",
         "Comm L2|이상적 링 전송|Ideal ring transport","Comm L3|외부 네트워크 완료|External completion","Core clock|준비 시점 · 자원 해제|Readiness and release"],
        [(0,1),(1,2),(2,5),(4,5)]),
    "hw_level_graph": (
        "대상 선택에서 계층 경로까지|From target selection to a level path",
        ["Board assembly|카드와 호스트 연결|Connect card and host","ExecutionTarget|rank가 사용할 장치|Device assigned to rank","Level graph|노드 · 연결 · 방향|Levels and directed links",
         "Compute leaf|연산 단위와 클록|Compute units and clock","On-chip store|L2 · 공유 메모리|L2 and shared memory","External memory|용량과 버스 한계|Capacity and bus limits"],
        [(0,1),(1,2),(2,5),(5,4),(4,3)]),
    "sm_alu_isa": (
        "SM의 자원 선언과 MMA 명령 매칭|From SM inventory to an MMA instruction match",
        ["Compute leaf|SM별 물리 자원|Physical resources per SM","units / partitions|ALU 구성과 분할|ALU inventory and partitions","exec_hierarchy|warp · warpgroup · CTA|Warp, warpgroup and CTA",
         "Residency bound|스레드·블록 상한|Thread and block limits","Operand types|입력 및 누산 dtype|Input and accumulator dtype","mma_isa|이름 · 범위 · mnk|Name, scope and mnk"],
        [(0,1),(1,2),(1,3),(2,5),(4,5)]),
    "package_ports": (
        "중립 포트 등록과 조회|Registering and retrieving neutral ports",
        ["Runtime producer|클래스와 후크|Classes and hooks", "register_runtime_ports|이름으로 등록|Register named hooks", "get_runtime_port|기본값 허용|Optional default",
         "Sequence producer|코덱과 데이터 클래스|Codecs and dataclasses", "register_sequence_ports|이름으로 등록|Register named codecs", "require_sequence_port|필수 코덱 조회|Require registered codec"],
        [(0,1),(1,2),(3,4),(4,5)]),
    "schema_layers": (
        "트윈 구성과 실행 계약의 식별자|Twin composition and execution contract identities",
        ["Assembly|로컬 소스 참조|Local source references","Composition lock|소스 집합과 해시|Source set and digests","Inflated twin|정준 트윈 다이제스트|Canonical twin digest",
         "Target contract|대상과 자원 요구사항|Target and requirements","Deployment overlay|계약 출처와 슬롯|Contract source and slots","Resolution|배포 바인딩 확인|Check deployment bindings"],
        [(0,1),(1,2),(3,4),(4,5)]),
    "hat_graph_inflate": (
        "조립 출처를 잠그고 이동 끝점을 확인한다|Lock composition and resolve movement endpoints",
        ["Local bundle|구성요소 참조 해소|Resolve component refs","inflate --locked|소스 집합 검증|Verify locked source set","Canonical twin|정준 다이제스트 대조|Match canonical digest",
         "HatEdge|src · dst · 방향|Source, target, direction","Level IDs|트윈 내부 ID 결합|Resolve IDs in this twin","ExecutionTarget|엄격한 타깃 추출|Strict target extraction"],
        [(0,1),(1,2),(2,4),(3,4),(4,5)]),
    "plausibility_committee": (
        "트윈 검증과 PPA 차원 검사|Twin verification and a dimensional PPA check",
        ["Twin fields|단위와 출처 등급|Units and source grades","hat_schema.verify|구조 · 범위 · 관계|Structure, ranges, relations","Discipline seats|메모리·연산·열 등|Memory, compute, thermal",
         "perf / W|동일 성능 정의|Matched performance basis","W / area|동일 다이 경계|Matched die boundary","Chair: perf / area|곱과 선언값 대조|Compare product to claim"],
        [(0,1),(1,2),(2,5),(3,4),(4,5)]),
    "rp_extent_wal": (
        "복구 상태와 제품 간 이벤트의 기록 경계|Recovery state and cross-product event provenance",
        ["Keyframe|extent · 원장 · ID|Extents, ledger, IDs","Internal WAL|체크포인트 이후 재생|Replay after checkpoint","Recovered state|지정 시점의 카운터|Counters at chosen point",
         "Step boundary|extent 접근 집계|Aggregate extent touches","OpTouch batch|접근량 · 카운터|Access volume and counters","HATRPEventLedger|생산자 · source_ids|Producer and source IDs"],
        [(0,1),(1,2),(3,4),(4,1)]),
    "folded_unfolded_chakra": (
        "같은 타일 계획의 요약과 사건 스트림|Summary and event views of one tile plan",
        ["FusionPlan|operand view 해소|Resolve operand views","Costed plan|공유 축 · 타일 검증|Reconcile axes and tiles","trace()|티어별 접힌 수요|Folded demand by tier",
         "unfold_count()|전체·나머지 타일 수|Full and remainder counts","unfold_iter()|사건을 순서대로 생성|Stream events in order","Chakra ET|사건과 의존성 출력|Export events and dependencies"],
        [(0,1),(1,2),(1,3),(1,4),(4,5)]),
    "mla_2stage_tile": (
        "MLA의 저장 폭과 분할 병합 경로|MLA storage width and split–merge work",
        ["Latent KV|압축 rank + RoPE 폭|Compressed rank + RoPE","Shared read|헤드 간 latent 재사용|Reuse latent across heads","Score tile|CTA 스크래치 예산|CTA scratch budget",
         "Output|최종 헤드 결과|Final per-head output","Combine|부분 결과 병합|Merge partial outputs","Split KV|부분 누산과 통계|Partial sums and statistics"],
        [(0,1),(1,2),(2,5),(5,4),(4,3)]),
    "moe_deepep_boundary": (
        "라우팅된 연산과 전송 비용의 경계|Routed expert work and the transport cost boundary",
        ["Router|토큰별 top-k 배정|Assign top-k per token","Dispatch|전문가별 히스토그램|Per-expert histogram","Expert DAG|투영 · 활성화 · 축소|Project, activate, reduce",
         "Contract|토큰 복사 경계|Token-copy bounds","DeepEP|전송 단가 미지원|Transport pricing unsupported","Combine|선택한 출력을 결합|Combine selected outputs"],
        [(0,1),(1,2),(2,5),(1,3),(3,4)]),
    "plane_pareto_cohorts": (
        "동일 부하 코호트에서 설계점을 비교한다|Compare design points inside a matched-load cohort",
        ["Matrix axes|모델·트윈·서빙 설정|Model, twin, serving policy","Trace / image|실행 식별자 고정|Pin execution identity","Offered load|도착과 부하 대조|Match arrivals and load",
         "Point report|설계점별 결과|Per-design-point results","Matched cohort|비교 좌표 일치|Match comparison axes","Pareto frontier|비지배 설계점 추출|Select non-dominated points"],
        [(0,1),(1,2),(2,4),(3,4),(4,5)]),
    "four_tier_spill": (
        "티어별 상태 이동과 물리 backing|Tier placement and physical backing",
        ["HBM|장치 활성 블록|Device live blocks","Host DRAM|방향별 PCIe 전송|Directional PCIe transfer","HBF|선택 가능한 확장 티어|Optional expansion tier",
         "TransferEvent|출발·도착·바이트|Source, destination, bytes","Tier ledger|사용량 보존 검사|Reconcile used counters","CXL|선택 가능한 확장 티어|Optional expansion tier"],
        [(0,1),(0,3),(3,4)]),
    "validation_4arm": (
        "독립 검증의 네 대조군|Four independent controls for validation",
        ["Pinned image|digest와 시작 표지|Digest and start marker","A · GPU-free|GPU 없이 실행 확인|GPU-free feasibility","B · HAT off|실제 vLLM 호출열|Physical vLLM op stream",
         "Run evidence|케이스별 영수증|Case-specific receipts","C · Meta|GPU 노출 · 할당 검사|Visible GPU, allocation audit","D · Guard|드라이버 접근 경계|Driver and cgroup boundary"],
        []),
}
LEGACY = {"overview_funnel":"funnel","runtime_oot":"runtime","repos_ports":"repos","host_v1_lanes":"host",
          "l2_tile_pool":"tile","lineage_state_hma":"state"}


@lru_cache(maxsize=2)
def legacy(en):
    return diagrams(en)


def diagram(key, en):
    if key in LEGACY:
        old = LEGACY[key]
        return legacy(en)[old].replace(f"tip-{old}", f"tip-{key}").replace('<figure ', f'<figure data-diagram="{key}" ', 1)
    caption, nodes, edges = GRAPHS[key]
    caption = escape(caption.split("|")[en])
    coords = [(18 + col * 238, 20 + row * 110) for row in range(2) for col in range(3)]
    if key == "validation_4arm":
        coords = [(12,73),(248,16),(486,16),(12,184),(248,132),(486,132)]
    marker = f"tip-{key}"
    shapes = [f'<defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10Z"/></marker></defs>']
    def wire(d):
        shapes.append(f'<path class="wire" d="{d}" marker-end="url(#{marker})"/>')
    if key == "validation_4arm":
        # Fan out from the pinned input. A bus above each pair preserves
        # independent controls without implying a sequence between the arms.
        wire("M208 108H230V51H246")
        wire("M230 51V7H584V14")
        wire("M230 108V167H246")
        wire("M230 167V116H584V130")
        wire("M110 143V182")
    for start, end in edges:
        x, y = coords[start]
        u, v = coords[end]
        if abs(u-x) > 250 and y == v:
            wire(f"M{x+98} {y+70}v14H{u+98}v-13")
        elif y == v:
            right = u > x
            wire(f"M{x+(196 if right else 0)} {y+35}H{u+(0 if right else 196)}")
        else:
            down = v > y
            wire(f"M{x+98} {y+(70 if down else 0)}L{u+98} {v+(0 if down else 70)}")
    for i, (node, (x,y)) in enumerate(zip(nodes,coords)):
        name, ko, english = node.split("|")
        shapes.extend([f'<rect x="{x}" y="{y}" width="196" height="70" rx="7" class="{("hot" if i==0 else "node")}"/>',
                       f'<text text-anchor="middle" x="{x+98}" y="{y+29}">{escape(name)}</text>',
                       f'<text class="small" text-anchor="middle" x="{x+98}" y="{y+50}">{escape(english if en else ko)}</text>'])
    height = 274 if key == "validation_4arm" else 222
    return (f'<figure data-diagram="{key}"><div class="diagram-scroll" tabindex="0"><svg viewBox="0 0 720 {height}" role="img" aria-label="{caption}">'
            + "".join(shapes) + f'</svg></div><figcaption>{caption}</figcaption></figure>')
