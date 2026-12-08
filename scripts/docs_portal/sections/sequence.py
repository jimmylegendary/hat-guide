"""Bilingual sequence documents, in reading order."""

PAGES = [
    (
        "sequence/lineage-state-laws",
        "모델 계보별 상태 법칙",
        "State laws by model lineage",
        "Dense GQA, hybrid, MLA의 상태를 같은 토큰 길이와 rank에서 비교합니다.",
        "Compare dense GQA, hybrid and MLA state at the same token length and rank.",
        "페이지와 recurrent 상태",
        "Paged and recurrent components",
        "토큰 수를 페이지 단위로 올림한 뒤 페이지 크기를 곱하세요. Hybrid의 recurrent 항은 활성 상태당 한 번만 더합니다. 여러 턴이 prefix를 공유하면 논리 참조 수와 물리 블록 수를 따로 세어 중복 청구를 피합니다.",
        "Round the token length up to pages and multiply by page size. Add the hybrid recurrent term once per active state. For shared prefixes, count logical references separately from backing blocks to avoid double charging.",
    ),
    (
        "sequence/four-tier-memory-spill",
        "4계층 메모리와 스필",
        "Four-tier memory and spill",
        "슬롯의 생존 기간과 방향별 전송 시간을 함께 추적합니다.",
        "Track slot lifetimes alongside directional transfer costs.",
        "선언 용량과 전송 근거",
        "Declared capacity and transport evidence",
        "합성 fixture는 HBF와 CXL의 용량만 예약합니다. 초기 호스트 풀 데이터는 physical=0이며 첫 쓰기에서 슬롯이 생깁니다. PCIe D2H와 H2D는 각 방향의 실측 전송률을 써야 합니다. 이 수치로 미출시 HBF의 지연을 정할 수 없습니다.",
        "The fixture reserves capacity for HBF and CXL. Initial host pool backing is physical=0 and first write materializes a slot. Use direction-specific measurements for PCIe D2H and H2D. Latency for the proposed HBF tier remains hypothetical.",
    ),
]
