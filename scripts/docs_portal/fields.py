"""Per-document parameter definitions and interpretation boundaries."""

FIELDS = {
    "index": ("hat-system", "L1 → L2", [
        ("호출열 / Invocation stream", "동일 요청의 도착·세션 이력으로 vLLM 호출을 캡처합니다.", "Capture vLLM invocations under matched arrivals and session history."),
        ("트윈 / Twin", "호출을 처리하는 대상과 계층별 자원 한도를 선택합니다.", "Select the execution target and the capacities at its resource boundaries."),
        ("관측 창 / Window", "예측 구간과 물리 영수증의 시작·끝을 맞춥니다.", "Align the start and end of the prediction with the physical receipt."),
    ]),
    "overview": ("hat-system", "L1 → L2", [
        ("TTFT", "도착부터 첫 토큰까지의 대기를 포함합니다.", "Includes queueing from arrival to the first token."),
        ("TPOT", "첫 토큰 이후의 토큰 진행 시간을 확인합니다.", "Measures token progression after the first token."),
    ]),
    "quickstart": ("hatir", "L2", [
        ("backing_bytes", "빌더가 트윈의 외부 메모리에 청구한 바이트입니다.", "Bytes charged by the builder to the twin's backing memory."),
        ("analytical_us", "트윈에 지정한 용량과 처리율로 도출한 시간입니다.", "Time derived from the selected twin's capacities and rates."),
        ("boundary", "DeepEP 비용 예외가 보존하는 미지원 전송 범위입니다.", "The unmodeled transport boundary preserved by the DeepEP exception."),
    ]),
    "ecosystem-map": ("hat-system", "L1 → L2", [
        ("Invocation", "런타임에서 커널로 형상과 자료형을 전달합니다.", "Pass shapes and dtypes from runtime to kernel."),
        ("Frozen view", "자원 원장의 읽기 시점을 고정합니다.", "Fix the resource ledger state at the instant of evaluation."),
    ]),
    "multi-fidelity": ("hat-validation", "L1 → L3", [
        ("L1", "입출력 바이트와 논리 작업 수의 보존을 확인합니다.", "Reconcile logical work and input/output bytes."),
        ("L2", "선택한 트윈에서 시간과 자원 비용을 산정합니다.", "Estimate time and resource costs on the selected twin."),
        ("L3 · planned", "타임스탬프를 보존한 사건 재생이 필요합니다.", "Requires event replay with preserved timestamps."),
    ]),
    "canonical-execution-path": ("hattorch", "L1 → L2", [
        ("Invocation", "실제 호출 순서, 형상, 자료형을 고정합니다.", "Fix observed operator order, shapes and types."),
        ("Kernel plan", "연산별 빌더가 단계와 경계별 바이트를 산출합니다.", "The operator builder emits stages and per-boundary bytes."),
    ]),
    "two-number-resource-model": ("hat-rp", "L1", [
        ("nominal_B", "풀 예산의 분모는 선택한 트윈 티어의 capacity입니다.", "The capacity of the selected twin tier sets the budget."),
        ("physical_B", "호스트에서 구체화한 풀 데이터만 셉니다. Python 프로세스의 전체 RSS는 별도입니다.", "Count materialized pool backing. Total Python process RSS is a separate observable."),
    ]),
    "epistemic-hygiene": ("hat-validation", "L1 → L2", [
        ("MAPE", "각 케이스의 절대 오차를 해당 관측값으로 나눈 비율의 평균입니다.", "Mean of per-case absolute errors divided by their observations."),
        ("WMAPE", "같은 코호트의 절대 오차 합을 관측량 절댓값 합으로 나눕니다.", "Sum of absolute residuals divided by the sum of absolute observations in the same cohort."),
    ]),
    "vllm-oot-integration": ("hattorch", "L1", [
        ("Platform", "실행 장치를 선택해 worker로 전달합니다.", "Select the worker execution device."),
        ("AttentionBackend / CustomOp", "attention과 확장 연산 호출을 등록한 경로로 보냅니다.", "Route attention and custom operations to their registered implementations."),
        ("KVConnector", "스케줄러가 고른 블록과 워커가 옮길 슬롯을 연결합니다.", "Map blocks chosen by the scheduler to slots moved by the worker."),
    ]),
    "privateuse1-meta-capture": ("hattorch", "L1", [
        ("shape × dtype", "논리 텐서 크기를 도출해 연산 계약에 전달합니다.", "Derive logical tensor bytes and forward them to the operator contract."),
        ("after load / forward", "두 관측점에서 가중치의 물리 장치 할당을 확인합니다.", "Inspect physical device allocation attributable to weights at both boundaries."),
    ]),
    "host-v1-cpu-model": ("hattorch", "L2", [
        ("host_ready", "다음 배치의 준비가 완료된 시각입니다.", "Instant when host preparation finishes for the next batch."),
        ("device_free", "이전 배치가 공유 장치를 반환한 시각입니다.", "Instant when the previous batch releases the shared device."),
        ("exposed host delay", "준비가 늦은 만큼만 장치 유휴 시간이 늘어납니다.", "Only readiness later than device release creates an exposed idle interval."),
    ]),
    "hw-schema-overview": ("hat-schema", "L2", [
        ("LevelGraph", "다중 대상과 메모리 경계를 보존합니다.", "Preserves multiple targets and their memory boundaries."),
        ("LevelStack", "선택한 대상 하나의 바깥쪽 메모리부터 연산 leaf까지 투영합니다.", "Projects the path from outer memory to the compute leaf for one selected target."),
    ]),
    "l2-and-scratchpad-pools": ("hat-schema · hatir", "L2", [
        ("C_L2", "선택한 장치의 L2 총바이트를 분모로 사용합니다.", "Use total L2 bytes on the selected device as the capacity budget."),
        ("C_L1 × scheds × N_SM", "스트리밍에 예약한 부분을 먼저 빼고 잔여량을 0 이상으로 제한합니다.", "Reserve the streaming footprint first and clamp the remainder at zero."),
    ]),
    "catalog-and-custom-silicon": ("hat-schema", "L2", [
        ("card_max", "카드가 지원하는 최대 세대와 폭입니다.", "Maximum generation and width supported by the card."),
        ("negotiated", "실제 링크가 합의한 조건으로 정격 상한을 좁힙니다.", "Observed negotiation tightens the card limit."),
    ]),
    "architecture": ("hat-rp", "L1", [
        ("grant", "풀·세그먼트 단위로 예산을 확보하고 핸들로 수명을 관리합니다.", "Reserve pool or segment capacity and track lifetime by handle."),
        ("WAL / keyframe", "기준 상태에 이후의 할당·해제를 적용해 같은 시점의 원장을 복원합니다.", "Apply subsequent grants and releases to a baseline to reconstruct the ledger at a given step."),
    ]),
    "hbm-accounting-and-kv-sizing": ("hat-rp", "L1", [
        ("headroom", "실행을 위해 남겨 둘 공간을 KV 예산에서 제외합니다.", "Keep runtime headroom out of the KV budget."),
        ("block_bytes", "남은 바이트를 완전한 블록 단위로 내림합니다.", "Floor remaining bytes to a whole number of blocks."),
    ]),
    "folded-tiling-and-roofline": ("hatir", "L2", [
        ("backing bytes / bandwidth", "같은 경계의 트래픽과 유효 대역폭을 사용합니다.", "Use traffic and effective bandwidth at the same boundary."),
        ("MAC / throughput", "해당 연산 엔진이 처리할 작업만 셉니다.", "Count work assigned to the selected execution engine."),
    ]),
    "deepseek-mla": ("hatir", "L1 → L2", [
        ("latent rank", "압축 KV의 폭입니다. 고정 위치 성분은 따로 더합니다.", "Width of compressed KV. Add the fixed positional component separately."),
        ("num_splits", "decode 작업 분할을 고정해야 rank 변경 효과를 분리할 수 있습니다.", "Fix decode partitioning to isolate the effect of changing rank."),
    ]),
    "moe-and-deepep": ("hatir", "L1 → L2", [
        ("expert counts", "라우팅 후 전문가별로 정렬·패딩할 토큰 수를 정합니다.", "Determine aligned and padded token work per expert after routing."),
        ("payload / copy slots", "dispatch와 combine의 계약을 따로 구성합니다.", "Build distinct contracts for dispatch and combine."),
    ]),
    "lineage-state-laws": ("hat-sequence", "L1", [
        ("page_tokens", "토큰 수를 올림할 단위이며 계보별로 다릅니다.", "Lineage-specific token quantum for page rounding."),
        ("recurrent_bytes", "활성 hybrid 상태마다 한 번 더합니다.", "Add once per active hybrid state."),
    ]),
    "four-tier-memory-spill": ("hat-sequence", "L1 → L2", [
        ("D2H / H2D", "방향별 관측률로 payload 시간을 계산합니다.", "Compute payload time with the measured rate for each direction."),
        ("HBF / CXL fixture", "128 GiB씩 예약한 합성 시험의 초기 호스트 풀 backing은 0 B입니다.", "The fixture reserves 128 GiB per tier with zero initial host pool backing."),
    ]),
    "v5-a100-corpus": ("hat-validation", "L2", [
        ("Full48", "전체 실행을 직접 측정한 코호트입니다.", "Cohort of directly measured full executions."),
        ("Window16", "관측 창 안의 예측과 실측만 직접 대조합니다.", "Compare predicted and observed work within the direct window only."),
    ]),
    "stage-b1-cross-generation": ("hat-validation", "L2", [
        ("v5.1 blind", "관측 전 고정한 예측과 물리 영수증을 결합합니다.", "Pair a pre-observation frozen prediction with its physical receipt."),
        ("v5.2 repair", "실측 후 수정한 식을 같은 관측 집합에서 평가합니다.", "Evaluate the repaired equations against the same observations."),
    ]),
    "evidence-explorer": ("hat-validation", "L1 / L2", [
        ("pointer", "공개 JSON의 특정 잎 값을 가리킵니다.", "Selects a single leaf value in the public ledger."),
        ("commit / symbols", "고정 소스 블롭에서 정의가 존재하는지 확인합니다.", "Checks that the declared definitions exist in the pinned source blob."),
    ]),
    "publications-and-downloads": ("hat-system", "L1 / L2", [
        ("PDF", "페이지 조판과 수식을 고정해 인쇄합니다.", "Preserves equations and pagination for print."),
        ("PPTX", "도표와 발표 노트를 편집합니다.", "Supports editing figures and speaker notes."),
        ("Web deck", "설치 없이 슬라이드를 넘기고 현재 장의 노트를 확인합니다.", "Advance through slides and inspect the current speaker notes in the browser."),
    ]),
}
