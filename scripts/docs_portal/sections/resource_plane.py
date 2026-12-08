"""Bilingual resource-plane documents, in reading order."""

PAGES = [
    (
        "resource-plane/architecture",
        "Resource Plane 아키텍처",
        "Resource Plane architecture",
        "노드의 자원 상태를 하나의 권위 있는 원장에서 관리합니다.",
        "Use one authoritative resource ledger per node.",
        "예약에서 스냅숏까지",
        "From reservation to snapshot",
        "실행 대상별 주소 공간에 grant를 만들고 핸들로 해제합니다. step 경계에서 접근을 묶어 기록하고 비용 계산에는 불변 뷰를 전달합니다. keyframe과 WAL을 대조하면 재생한 할당 이력이 같은 예산으로 돌아오는지 확인할 수 있습니다.",
        "Create a grant in the target address space and release it by handle. Batch touches at step boundaries and pass an immutable view to cost evaluation. Reconcile keyframes with the write-ahead log to check that replay restores the same budget.",
    ),
    (
        "resource-plane/hbm-accounting-and-kv-sizing",
        "HBM 회계와 KV 풀 크기",
        "HBM accounting and KV sizing",
        "가중치와 런타임 예약을 반영한 뒤 남은 예산에 페이지를 배치합니다.",
        "Size the KV pool from capacity remaining after weights and runtime reservations.",
        "바이트를 블록으로 바꾸기",
        "Convert bytes to blocks",
        "트윈의 대상별 capacity에서 이미 청구한 nominal을 뺍니다. 그래프 캡처용 풀과 가중치의 동시 상주까지 반영한 잔여량을 블록 크기로 나누고 내림합니다. rank별 페이지 크기가 다르면 가장 작은 안전 한도를 확인한 뒤 스케줄러에 전달합니다.",
        "Subtract charged nominal bytes from the target capacity, accounting for concurrent weights and graph capture pools. Floor the remainder in whole blocks. Where ranks have different block sizes, check the limiting safe count before handing the budget to the scheduler.",
    ),
]
