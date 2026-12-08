"""Bilingual kernels documents, in reading order."""

PAGES = [
    (
        "kernels/folded-tiling-and-roofline",
        "타일 접기와 Roofline",
        "Folded tiling and roofline",
        "한 타일을 HBM에서 레지스터까지 따라가며 전송과 연산 하한을 계산합니다.",
        "Follow one tile from HBM to registers to derive transfer and compute floors.",
        "병목을 찾는 순서",
        "Locate the limiting boundary",
        "각 경계에서 움직인 바이트를 유효 대역폭으로 나누고 연산량을 해당 엔진 처리율로 나눕니다. 중첩할 수 있는 두 시간의 하한은 큰 쪽입니다. 직렬 의존성과 버퍼 교대, 상주 블록 제한을 적용한 뒤 요청 비용에 접어 넣습니다.",
        "Divide each boundary's traffic by effective bandwidth and each engine's work by its rate. The larger of two overlappable times bounds the pair. Apply serial dependencies, alternating buffers and residency limits before folding the tile cost into the request.",
    ),
    (
        "kernels/deepseek-mla",
        "DeepSeek MLA",
        "DeepSeek MLA",
        "latent KV 폭이 decode의 페이지 크기와 트래픽을 어떻게 바꾸는지 계산합니다.",
        "Trace how latent KV width changes decode page size and memory traffic.",
        "헤드 사이의 타일 재사용",
        "Reuse a latent tile across heads",
        "압축 상태의 폭과 위치 성분을 함께 보존해야 rank 변경의 바이트 절감량을 계산할 수 있습니다. 같은 토큰 수와 페이지 반올림을 적용해 비교한 뒤 query head가 공통으로 읽는 latent 타일의 재사용을 반영하세요.",
        "Include both the compressed width and positional components when evaluating a rank change. Hold token count and page rounding constant, then account for reuse of the same latent tile across query heads.",
    ),
    (
        "kernels/moe-and-deepep",
        "MoE와 DeepEP",
        "MoE and DeepEP",
        "전문가별 연산과 dispatch·combine 전송 계약을 따로 읽습니다.",
        "Separate expert work from the dispatch and combine transport contract.",
        "라우팅이 정하는 작업량",
        "How routing determines work",
        "top-k가 같아도 전문가별 토큰 수가 다르면 정렬과 패딩 후의 GEMM 타일 수가 달라집니다. DeepEP는 페이로드와 복사 경계를 계산할 수 있습니다. 외부 transport의 시간 근거가 없으면 미지원 예외를 보존해야 합니다.",
        "With fixed top-k, a different expert histogram changes padding and GEMM tile counts. DeepEP can specify payload and copy boundaries. Preserve the unsupported-cost exception when external transport timing is unavailable.",
    ),
]
