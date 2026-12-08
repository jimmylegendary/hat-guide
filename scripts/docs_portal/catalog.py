"""Reading order, reusable source sections and media assignments."""

from sections import (getting_started, concepts, design, hardware, resource_plane,
                      kernels, sequence, benchmarks, reference)

GROUPS = [
    ("시작하기", "Getting started", getting_started), ("핵심 개념", "Concepts", concepts),
    ("설계", "Design", design), ("하드웨어", "Hardware", hardware),
    ("자원 관리", "Resource plane", resource_plane), ("커널", "Kernels", kernels),
    ("시퀀스", "Sequence", sequence), ("벤치마크", "Benchmarks", benchmarks),
    ("레퍼런스", "Reference", reference),
]
PAGES = {row[0]: row for _, _, module in GROUPS for row in module.PAGES}

# Example, source chapter, section index, diagram, walkthrough.
MATERIAL = {
    "index": ("capture", None, None, None, None),
    "overview": ("capture", "01-runtime", 0, None, None),
    "quickstart": ("kernel", "03-kernels", 0, None, None),
    "ecosystem-map": ("evidence", None, None, "repos", None),
    "multi-fidelity": ("residual", "05-validation", 0, "funnel", None),
    "canonical-execution-path": ("capture", "01-runtime", 3, "runtime", None),
    "two-number-resource-model": ("resource", None, None, None, None),
    "epistemic-hygiene": ("residual", "05-validation", 1, "validation", None),
    "vllm-oot-integration": ("capture", "01-runtime", 1, "runtime", None),
    "privateuse1-meta-capture": ("capture", "01-runtime", 2, None, "01-runtime"),
    "host-v1-cpu-model": ("host", None, None, "host", None),
    "hw-schema-overview": ("hardware", "02-hardware", 1, None, None),
    "l2-and-scratchpad-pools": ("hardware", "02-hardware", 2, "tile", "02-hardware"),
    "catalog-and-custom-silicon": ("hardware", "02-hardware", 3, None, None),
    "architecture": ("resource", None, None, None, None),
    "hbm-accounting-and-kv-sizing": ("resource", None, None, None, None),
    "folded-tiling-and-roofline": ("kernel", "03-kernels", 2, "tile", "03-kernels"),
    "deepseek-mla": ("kernel", "03-kernels", 3, "state", None),
    "moe-and-deepep": ("moe", "03-kernels", 3, None, None),
    "lineage-state-laws": ("state", "04-state", 1, "state", "04-state"),
    "four-tier-memory-spill": ("spill", "04-state", 3, "tier", None),
    "v5-a100-corpus": ("residual", "05-validation", 2, None, None),
    "stage-b1-cross-generation": ("residual", "05-validation", 3, "validation", "05-validation"),
    "evidence-explorer": ("evidence", None, None, None, None),
    "publications-and-downloads": ("kernel", None, None, None, None),
}

# Chart captions explain the population or design point shown.
CHARTS = {
    "v5-a100-corpus": [(1, "4×A100 실측, 전이 실측, 정준 회귀의 서로 다른 표본", "Separate physical, transfer and regression populations"),
                        (2, "4×A100 코퍼스에서 관측량별 오차", "Error by observable on the physical 4×A100 corpus"),
                        (5, "고동시성 구간에서 실행 방식과 prefix 재사용의 상호작용", "Execution mode and prefix reuse at high concurrency")],
    "host-v1-cpu-model": [(3, "관측 프로토콜에 따른 호스트·장치 귀속 오차", "Host and device attribution by measurement protocol")],
    "ecosystem-map": [(4, "계보별 실행과 비교 가능한 설계점 수", "Lineage executions and comparable design points")],
    "deepseek-mla": [(6, "MLA 상태 폭 변경과 결합 설계점의 분석 결과", "MLA width and the joint design intervention")],
    "stage-b1-cross-generation": [(7, "같은 Stage B.1 표본의 블라인드 예측과 사후 수정", "Blind and repaired estimates on matched Stage B.1 cases")],
    "four-tier-memory-spill": [(8, "방향별 PCIe 실측과 HBM 시작 점유 진단", "Directional PCIe measurements and HBM startup diagnostics")],
}

IMPLEMENTATIONS = {
    "two-number-resource-model": ["rp.account-from-twin", "rp.derive-kv-pool", "hattorch.connector-audit-fixture"],
    "architecture": ["rp.account-from-twin", "rp.derive-hma-live-bytes", "rp.compute-hbm-peak"],
    "hbm-accounting-and-kv-sizing": ["rp.derive-dynamic-cudagraph-pool-and-capture", "rp.vllmkvpoolbudget", "rp.derive-kv-pool"],
    "ecosystem-map": ["sys.canonical-contract","hattorch.capture-vllm","schema.level-graph","hatir.derive-multilevel",
                      "rp.account-from-twin","sequence.live-snapshot","plane.build-matrix","validation.evaluate-verdict"],
    "host-v1-cpu-model": ["hattorch.run-modeling", "plane.extract-kpis", "validation.evaluate-verdict"],
}
