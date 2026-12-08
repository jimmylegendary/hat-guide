"""Bilingual hardware documents, in reading order."""

PAGES = [
    (
        "hardware/hw-schema-overview",
        ".hw 입력 스키마",
        "The .hw input contract",
        "트윈의 부품 그래프에서 연산이 실행될 대상을 명시적으로 고릅니다.",
        "Select the execution target explicitly from the twin's component graph.",
        "입력 검사와 누락값",
        "Validation and missing inputs",
        "같은 보드에도 여러 실행 leaf가 있을 수 있습니다. 대상 ID를 고른 뒤 외부 메모리부터 leaf까지 스택을 투영하세요. 용량과 대역폭의 단위를 확인하고 필수 물리 값의 출처가 없으면 해당 비용을 미해결로 남깁니다.",
        "One board may expose multiple execution leaves. Select the target ID, then project its stack from external memory to compute. Verify capacity and bandwidth units and leave a cost unresolved when a required physical input lacks a source.",
    ),
    (
        "hardware/l2-and-scratchpad-pools",
        "L2와 스크래치패드 풀",
        "L2 and scratchpad pools",
        "스트리밍용 공간을 빼고 재사용 타일이 들어갈 자리를 계산합니다.",
        "Reserve the streaming footprint before placing reusable tiles.",
        "두 종류의 상주 용량",
        "Two kinds of residency",
        "L2 잔여 공간에는 커널 간에 남길 타일을 놓습니다. SMEM은 CTA가 실행되는 동안 명시적으로 확보합니다. 이중 버퍼를 쓰면 두 슬롯이 동시에 들어가야 하므로 타일을 키우기 전에 블록당 점유량부터 확인합니다.",
        "Persistent L2 can retain tiles across kernels. A CTA reserves shared memory for its lifetime. Double buffering requires both slots to fit, so check bytes per resident block before increasing the tile shape.",
    ),
    (
        "hardware/catalog-and-custom-silicon",
        "보드 카탈로그와 맞춤형 실리콘",
        "Catalogs and custom silicon",
        "실측 보드와 가상 설계점의 입력 출처를 분리합니다.",
        "Keep observed board parameters separate from hypothetical design inputs.",
        "링크 조건을 고정한 비교",
        "Compare boards under a fixed link contract",
        "카드의 정격 링크와 호스트가 협상한 세대·폭을 함께 기록합니다. 가상 장치에서는 바꾼 필드와 고정한 필드를 따로 남깁니다. 브리지와 SMEM을 한 번에 바꾸면 결합 효과만 알 수 있으므로 개별 기여에는 단독 변경 설계점이 필요합니다.",
        "Record both the card limit and the negotiated width and generation. For a hypothetical device, record which fields changed. A joint bridge and shared-memory intervention measures their combined effect. To attribute each contribution, compare one change at a time.",
    ),
]
