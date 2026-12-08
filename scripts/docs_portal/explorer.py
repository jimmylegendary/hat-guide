"""Static, searchable evidence index for both book editions."""
from html import escape
from pathlib import Path

# One responsibility for each pinned symbol group.
ROLES = {
    row.split("|")[0]: row.split("|")[1:] for row in """
sys.canonical-contract|버전별 실행 계약의 동기화를 검사한다.|Check synchronization of the versioned execution contract.
hattorch.runtime-warm|캡처 런타임을 준비한다.|Warm the capture runtime.
hattorch.capture-vllm|vLLM이 선택한 호출열을 기록한다.|Capture vLLM's selected invocations.
hattorch.run-modeling|캡처한 작업을 트윈에서 평가한다.|Evaluate captured work on the twin.
hattorch.run-job-files|파일에 담긴 작업을 정준 실행기로 보낸다.|Run a file-backed job through the canonical engine.
hattorch.connector-audit-fixture|티어 초기 할당과 블록 왕복을 검사한다.|Check lazy initialization and block round trips.
schema.level|트윈 자원 한 계층의 필드를 정의한다.|Describe one hardware resource level.
schema.level-graph|자원 계층 사이의 연결을 표현한다.|Represent edges between resource levels.
schema.level-stack|계층을 순서대로 보관한다.|Represent an ordered stack of levels.
schema.linearize-graph|비용 계산에 쓸 계층 순서를 도출한다.|Linearize the resource graph for evaluation.
schema.validate-twin|하드웨어 선언의 일관성을 검사한다.|Validate the hardware declaration.
schema.resolve-board|실행 대상 보드를 결정한다.|Resolve the target board.
schema.resolve-board-assembly|호스트와 장치로 보드 구성을 조립한다.|Resolve the host and device assembly.
schema.finalize-board-link|보드 간 전송 링크 조건을 확정한다.|Finalize the board link contract.
schema.runtime-ports|상태 구체화와 장치 실행 포트를 등록한다.|Register state-materialization and device runtime ports.
hatir.derive-multilevel|계층별 이동과 실행 비용을 합성한다.|Derive cost across the memory hierarchy.
hatir.mla-prefill|MLA prefill 타일 작업을 구성한다.|Build MLA prefill work.
hatir.mla-decode-latent|latent KV를 재사용하는 decode 작업을 구성한다.|Build decode work over latent KV.
hatir.author-mla|MLA 호출의 타일 계획을 작성한다.|Author the tile plan for MLA.
hatir.fused-moe|라우팅과 전문가별 연산을 단계로 구성한다.|Build routed expert execution stages.
hatir.shared-moe|공유 전문가의 연산을 구성한다.|Build shared-expert work.
hatir.derive-deepep-contract|dispatch와 combine의 페이로드 계약을 구한다.|Derive dispatch and combine payload contracts.
hatir.deep-ep-cost-boundary|외부 전송 비용의 미지원 경계를 표시한다.|Mark the unsupported external transport cost.
hatir.deep-ep-factory|DeepEP 연산을 계약 검사로 연결한다.|Route DeepEP operations through the contract check.
hatir.pcie-spill-builder|호스트 전송 작업을 구성한다.|Build host spill operations.
hatir.pcie-spill-predictor|방향과 크기로 전송 비용을 예측한다.|Predict transfer cost from direction and size.
rp.derive-kv-pool|KV 풀의 가용 예산을 구한다.|Derive the KV pool budget.
rp.derive-hma-live-bytes|활성 HMA 상태 바이트를 합산한다.|Count live HMA state bytes.
rp.compute-hbm-peak|HBM 최대 점유를 계산한다.|Compute peak HBM occupancy.
rp.account-from-twin|트윈 선언으로 자원 회계를 초기화한다.|Build resource accounts from the twin.
sequence.hybrid-page-spec|혼합 상태의 페이지 단위를 결정한다.|Determine the hybrid state page layout.
sequence.cache-put|캐시 항목을 저장한다.|Insert a cache entry.
sequence.cache-lookup|재사용할 캐시 항목을 찾는다.|Look up reusable state.
sequence.multiturn-schedule|여러 턴의 세션 작업을 편성한다.|Schedule work across conversation turns.
sequence.live-acquire|활성 블록의 참조를 획득한다.|Acquire a live block reference.
sequence.live-release|활성 블록의 참조를 해제한다.|Release a live block reference.
sequence.live-snapshot|활성 블록 회계를 기록한다.|Snapshot live block accounting.
validation.seal-source|검증에 쓴 소스를 고정한다.|Seal the source used by the verdict.
validation.evaluate-verdict|증거를 대조해 검증 판정을 내린다.|Evaluate the evidence verdict.
validation.schema-gate|검증 입력의 스키마를 검사한다.|Check the validation input schema.
plane.build-matrix|비교할 설계점 행렬을 만든다.|Construct the design-point matrix.
plane.extract-kpis|실행 결과에서 지표를 읽는다.|Extract KPIs from run results.
plane.physics-monotonicity|물리 조건 변화의 방향성을 검사한다.|Check monotonicity under hardware changes.
plane.verify-reports|설계점 보고서 집합을 대조한다.|Verify design-point reports.
sys.test-v50-keeps-hat-system-free-of-runtime-code|실행 구현이 계약 저장소에 들어오는지 검사합니다.|Checks the runtime boundary of the contract repository.
hattorch.isolated-capture|호출 캡처를 격리합니다.|Isolates the capture operation.
hattorch.resolve-model-source|캡처할 모델의 소스를 결정합니다.|Resolves the model source used by capture.
schema.executiontarget|계층 그래프에서 선택할 실행 대상을 나타냅니다.|Identifies an execution target within the hierarchy.
schema.derive-pcie-link-bandwidth-bps|PCIe 세대와 폭으로 링크 대역폭을 구합니다.|Derives link bandwidth from PCIe generation and width.
hatir.fit-mla-smem-tiles|공유 메모리에 들어가는 MLA 타일을 고릅니다.|Fits MLA tiles to shared-memory capacity.
hatir.routing-schedule|전문가 라우팅에 필요한 작업을 편성합니다.|Constructs the expert routing schedule.
hatir.deepepcontract|전송 레이아웃과 복사 조건을 표현합니다.|Represents transport layout and copy requirements.
hatir.directiontransferestimate|방향별 전송 추정치를 보관합니다.|Holds a direction-specific transfer estimate.
rp.vllmkvpoolbudget|vLLM이 쓸 KV 풀 예산을 나타냅니다.|Represents the KV pool budget available to vLLM.
rp.derive-dynamic-cudagraph-pool-and-capture|그래프 캡처가 점유할 풀을 계산합니다.|Computes the pool required for graph capture.
sequence.pinnedprefixpolicy|고정한 prefix의 퇴거 정책을 정의합니다.|Defines eviction policy for pinned prefixes.
sequence.transferevent|티어 사이의 상태 이동을 기록합니다.|Records state movement between tiers.
validation.create-start-marker|검증 시작 시점을 기록합니다.|Creates the marker for the start of validation.
plane.compute-calibrated-pacing|기준에 맞춰 요청 간격을 계산합니다.|Computes calibrated request pacing.
plane.ensure-hw-designs-verified|실행할 하드웨어 설계의 검증 상태를 확인합니다.|Checks hardware design verification before execution.
""".strip().splitlines()
}
