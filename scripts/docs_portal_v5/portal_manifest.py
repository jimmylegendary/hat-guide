"""HAT Guide portal manifest: 30 slugs, 7 shards, zoom levels, pinned symbols, metric macros.

This module is the single source of the portal contract consumed by the
builder, the shard validator and the canonical data extractor.
Nothing here names a host path: repository locations are derived at run time.
"""
import sys

sys.dont_write_bytecode = True

import re

# --------------------------------------------------------------------------------------
# Pinned repositories (40-hex commits). The eight core/validation repositories are read
# with ``git --no-optional-locks show`` only.
# --------------------------------------------------------------------------------------
GUIDE_BASE_COMMIT = "c23cf6111a992b92ecf5437e4d94e0a61ecfe249"

PINS = {
    "hat-system": "3d1f3d2c8243d9f93486e6691da5d7ca0c0a6186",
    "hat-schema": "c00be322a18349e3ff4da9ef46ccd68a870764ba",
    "hat-rp": "96e422b3825809a284809487da9d1e7fda5f6ee3",
    "hat-sequence": "40f4c350455fd05ef6b2c5eda083a617d39abd4f",
    "hatir": "41d9f29a32885e0156f8158813987d1171586329",
    "hattorch": "9af4c721dd94459966716c12e3f6eb281aeda2fd",
    "hat-validation": "977fef330e4adbb345efd35f6c626037bc012dab",
    "hat-plane-rp2": "6811ec2b049317c5597def6375b0db009879179e",
}

# Data-only pin (no code references): the paper ledger that projects the same Power-Pareto
# sweep. The extractor reads it at this commit and fails unless every recomputed value agrees.
DATA_PINS = {
    "hat-paper": "b1744293472e20b71f54ebcf93a24f7ccaf1651f",
}

# --------------------------------------------------------------------------------------
# Tracks, parts and the 30 canonical slugs (index -> book/01..20 -> reference/r1..r9).
# --------------------------------------------------------------------------------------
TRACKS = {
    "home": {"ko": "포털 홈", "en": "Portal home"},
    "A": {"ko": "Track A · 아키텍처 북", "en": "Track A · Architecture Book"},
    "B": {"ko": "Track B · 모듈·데이터 레퍼런스", "en": "Track B · Module & Data Reference"},
}

PARTS = {
    1: {"ko": "Part 1 · 제작 동기와 설계 철학", "en": "Part 1 · Motivation & Philosophy"},
    2: {"ko": "Part 2 · 전체 구조와 무수정 결합", "en": "Part 2 · Architecture & Zero-Mod Coupling"},
    3: {"ko": "Part 3 · 모듈 역할과 핵심 메커니즘", "en": "Part 3 · Module Roles & Mechanisms"},
    4: {"ko": "Part 4 · L1·L2·L3 실행 Flow", "en": "Part 4 · Fidelity Flows & Coverage"},
    5: {"ko": "Part 5 · 실험 결과와 실측 비교", "en": "Part 5 · Empirical Results & Interpretation"},
    6: {"ko": "Part 6 · L3 로드맵과 DSE 청사진", "en": "Part 6 · Roadmap & DSE Blueprint"},
}


def _page(slug, track, part, number, zoom, shard, ko, en, exempt=False):
    return {"slug": slug, "track": track, "part": part, "number": number, "zoom": zoom,
            "shard": shard, "title": {"ko": ko, "en": en}, "depth_exempt": exempt}


PAGES = [
    _page("index", "home", None, "00", "Z0", "g2_s1",
          "HAT Guide 포털 홈", "HAT Guide portal home", exempt=True),
    _page("book/01-motivation-and-four-way-dilemma", "A", 1, "01", "Z1", "g2_s1",
          "제작 동기와 4중 딜레마 돌파", "Motivation and the four-way dilemma"),
    _page("book/02-first-principle-and-four-pillars", "A", 1, "02", "Z1", "g2_s1",
          "제1원칙과 4대 철학 기둥", "The first principle and four pillars"),
    _page("book/03-architecture-and-four-contracts", "A", 2, "03", "Z1", "g2_s1",
          "전체 구조와 4대 계약 산출물", "Architecture and the four contract artifacts"),
    _page("book/04-zero-mod-vllm-and-privateuse1", "A", 2, "04", "Z1", "g2_s1",
          "vLLM 수정 0건 결합과 PrivateUse1 해부", "Zero-modification vLLM coupling and PrivateUse1"),
    _page("book/05-counterfactual-necessity-proof", "A", 2, "05", "Z1", "g2_s1",
          "5대 요소의 반사실적 부재 증명", "Counterfactual necessity of the five elements"),
    _page("book/06-hat-schema", "A", 3, "06", "Z2", "g2_s2",
          "hat-schema: .hw 트윈 단일 진실원", "hat-schema: the .hw twin as single source of truth"),
    _page("book/07-privateuse1-and-hattorch", "A", 3, "07", "Z2", "g2_s2",
          "PrivateUse1('hat:0')와 hattorch", "PrivateUse1('hat:0') and hattorch"),
    _page("book/08-hat-rp-and-hat-sequence", "A", 3, "08", "Z2", "g2_s2",
          "HAT RP와 hat-sequence", "HAT RP and hat-sequence"),
    _page("book/09-hatir-validation-and-plane", "A", 3, "09", "Z2", "g2_s2",
          "hatir · hat-validation · HAT Plane", "hatir, hat-validation and HAT Plane"),
    _page("book/10-cumulative-fidelity-matrix", "A", 4, "10", "Z2", "g2_s2",
          "누적 충실도와 전체 매트릭스", "Cumulative fidelity and the full matrix"),
    _page("book/11-l1-op-analytical-flow", "A", 4, "11", "Z2", "g2_s2",
          "L1 Op Analytical Flow", "The L1 op-analytical flow"),
    _page("book/12-l2-kernel-dynamic-rp-flow", "A", 4, "12", "Z2", "g2_s2",
          "L2 Kernel/Recipe Flow와 동적 RP 피드백", "The L2 kernel/recipe flow and dynamic RP feedback"),
    _page("book/13-l3-temporal-replay-flow", "A", 4, "13", "Z2", "g2_s2",
          "L3 Temporal Replay Flow", "The L3 temporal replay flow"),
    _page("book/14-measurement-invariants-and-reading", "A", 5, "14", "Z2", "g2_s3",
          "측정 불변식과 결과 해석법", "Measurement invariants and how to read results"),
    _page("book/15-kernel-anchors-and-a100-pass1", "A", 5, "15", "Z2", "g2_s3",
          "커널 앵커와 4×A100 Pass-1 실측 대조", "Kernel anchors and the 4×A100 Pass-1 comparison"),
    _page("book/16-stage-b-cross-architecture", "A", 5, "16", "Z2", "g2_s3",
          "3세대 GPU × 3계보 교차 아키텍처 대조", "Cross-architecture comparison over three GPU generations"),
    _page("book/17-pcie-spill-restore-and-l2-residuals", "A", 5, "17", "Z2", "g2_s3",
          "PCIe 스필·복원 24방향과 L2 잔차", "PCIe spill/restore in 24 directions and L2 residuals"),
    _page("book/18-l3-hat-replay-roadmap-and-hat-model", "A", 6, "18", "Z2", "g2_s4",
          "L3 HAT Replay 로드맵과 hat-model", "The L3 HAT Replay roadmap and hat-model"),
    _page("book/19-memory-centric-codesign-dse", "A", 6, "19", "Z2", "g2_s4",
          "메모리 중심 공동설계 DSE 방법론", "Memory-centric co-design DSE methodology"),
    _page("book/20-deepseek-v4-pro-6hw-power-pareto-dse", "A", 6, "20", "Z2", "g2_s4",
          "DeepSeek-V4-Pro × 6-HW Power-Pareto", "DeepSeek-V4-Pro across six next-generation systems"),
    _page("reference/r1-hat-schema", "B", None, "R1", "Z3", "g3_s1",
          "R1 · hat-schema 레퍼런스", "R1 · hat-schema reference"),
    _page("reference/r2-hattorch-and-privateuse1", "B", None, "R2", "Z3", "g3_s1",
          "R2 · hattorch & PrivateUse1 레퍼런스", "R2 · hattorch & PrivateUse1 reference"),
    _page("reference/r3-hat-rp", "B", None, "R3", "Z3", "g3_s1",
          "R3 · HAT RP 레퍼런스", "R3 · HAT RP reference"),
    _page("reference/r4-hatir", "B", None, "R4", "Z3", "g3_s2",
          "R4 · hatir 레퍼런스", "R4 · hatir reference"),
    _page("reference/r5-hat-sequence", "B", None, "R5", "Z3", "g3_s2",
          "R5 · hat-sequence 레퍼런스", "R5 · hat-sequence reference"),
    _page("reference/r6-hat-validation-and-hat-plane", "B", None, "R6", "Z3", "g3_s2",
          "R6 · hat-validation & HAT Plane 레퍼런스", "R6 · hat-validation & HAT Plane reference"),
    _page("reference/r7-empirical-case-explorer", "B", None, "R7", "Z3", "g3_s3",
          "R7 · 실측 원장 전수 탐색기", "R7 · Empirical case explorer", exempt=True),
    _page("reference/r8-power-pareto-and-dse-explorer", "B", None, "R8", "Z3", "g3_s3",
          "R8 · Power-Pareto & DSE 탐색기", "R8 · Power-Pareto & DSE explorer", exempt=True),
    _page("reference/r9-architecture-and-flow-atlas", "B", None, "R9", "Z3", "g3_s3",
          "R9 · 아키텍처 & Flow 도면 아틀라스", "R9 · Architecture & flow atlas", exempt=True),
]

SLUGS = [p["slug"] for p in PAGES]
PAGE = {p["slug"]: p for p in PAGES}

SHARDS = {
    "g2_s1": ["index", *SLUGS[1:6]],
    "g2_s2": SLUGS[6:14],
    "g2_s3": SLUGS[14:18],
    "g2_s4": SLUGS[18:21],
    "g3_s1": SLUGS[21:24],
    "g3_s2": SLUGS[24:27],
    "g3_s3": SLUGS[27:30],
}

# Generated "zoom in" card per page; the target is the next resolution level.
ZOOM_NEXT = {
    "index": "book/03-architecture-and-four-contracts",
    "book/01-motivation-and-four-way-dilemma": "book/10-cumulative-fidelity-matrix",
    "book/02-first-principle-and-four-pillars": "book/06-hat-schema",
    "book/03-architecture-and-four-contracts": "book/06-hat-schema",
    "book/04-zero-mod-vllm-and-privateuse1": "book/07-privateuse1-and-hattorch",
    "book/05-counterfactual-necessity-proof": "book/08-hat-rp-and-hat-sequence",
    "book/06-hat-schema": "reference/r1-hat-schema",
    "book/07-privateuse1-and-hattorch": "reference/r2-hattorch-and-privateuse1",
    "book/08-hat-rp-and-hat-sequence": "reference/r3-hat-rp",
    "book/09-hatir-validation-and-plane": "reference/r4-hatir",
    "book/10-cumulative-fidelity-matrix": "reference/r9-architecture-and-flow-atlas",
    "book/11-l1-op-analytical-flow": "reference/r2-hattorch-and-privateuse1",
    "book/12-l2-kernel-dynamic-rp-flow": "reference/r4-hatir",
    "book/13-l3-temporal-replay-flow": "reference/r3-hat-rp",
    "book/14-measurement-invariants-and-reading": "reference/r7-empirical-case-explorer",
    "book/15-kernel-anchors-and-a100-pass1": "reference/r7-empirical-case-explorer",
    "book/16-stage-b-cross-architecture": "reference/r7-empirical-case-explorer",
    "book/17-pcie-spill-restore-and-l2-residuals": "reference/r7-empirical-case-explorer",
    "book/18-l3-hat-replay-roadmap-and-hat-model": "reference/r9-architecture-and-flow-atlas",
    "book/19-memory-centric-codesign-dse": "reference/r8-power-pareto-and-dse-explorer",
    "book/20-deepseek-v4-pro-6hw-power-pareto-dse": "reference/r8-power-pareto-and-dse-explorer",
}

ZOOM_LEVELS = ["Z0", "Z1", "Z2", "Z3"]

# Track B page that lists the pinned symbols of each repository.
REFERENCE_FOR_REPO = {
    "hat-schema": "reference/r1-hat-schema",
    "hattorch": "reference/r2-hattorch-and-privateuse1",
    "hat-rp": "reference/r3-hat-rp",
    "hatir": "reference/r4-hatir",
    "hat-sequence": "reference/r5-hat-sequence",
    "hat-validation": "reference/r6-hat-validation-and-hat-plane",
    "hat-plane-rp2": "reference/r6-hat-validation-and-hat-plane",
    "hat-system": "reference/r6-hat-validation-and-hat-plane",
}
REPO_LABEL = {
    "hat-schema": "hat-schema", "hattorch": "hattorch", "hat-rp": "HAT RP (hat-rp)",
    "hatir": "hatir", "hat-sequence": "hat-sequence", "hat-validation": "hat-validation",
    "hat-plane-rp2": "HAT Plane", "hat-system": "HAT System",
}

# --------------------------------------------------------------------------------------
# Volume and structure limits (D15, L43 or higher), shared by the validator and the spec.
# --------------------------------------------------------------------------------------
LIMITS = {
    "general": {"ko_chars": 15500, "ko_words": 2800, "en_chars": 22000, "en_words": 3050,
                "h2": 5, "h3": 10},
    "exempt": {"ko_chars": 6500, "en_words": 1500},
    "edition_chars": {"ko": 430000, "en": 610000},
    "max_repeated_block_ratio": 0.03,
    "max_repeated_ngram_ratio": 0.05,
    "ngram_size": 8,
}

# --------------------------------------------------------------------------------------
# Six next-generation systems: slug -> original hardware label (fixed mapping).
# --------------------------------------------------------------------------------------
HW_LABELS = {
    "vr200-hbm4-nvl72": "VR200 HBM4 NVL72",
    "vr200-hbm5-nvl72": "VR200 HBM5 NVL72",
    "openai-zhbm-lpddr-rack72": "OpenAI zHBM+LPDDR Rack72",
    "aws-zhbm-4x3-rack72": "AWS zHBM 4x3 Rack72",
    "nvidia-zhbm-2x2-1h-rack256": "NVIDIA zHBM 2x2 1H Rack256",
    "lpx-sram-10rack-2560lpu": "LPX SRAM 10-Rack 2,560-LPU",
}

# --------------------------------------------------------------------------------------
# Publication patterns. The base list is the public guide's own denylist; regex sources
# use \x escapes so the patterns never match their own text. The version and history
# patterns enforce the latest-canonical rule (D7) inside the sealed compile as well.
# --------------------------------------------------------------------------------------
BASE_FORBID_PATTERNS = [
    r"(?i)/h\x6fme/",
    r"100\x2e103\x2e147\x2e31",
    r"(?i)\bw\x6b\x73_[a-z0-9_-]+",
    r"(?i)\bs\x72v_[a-z0-9_-]+",
    r"(?i)(?<!urn:c2pa:)\b(?!(?:0f89c1c7\x2d3dcd\x2d1040\x2da9cf\x2d14679d8b5ddd|5bcad085\x2de8a6\x2d8845\x2dbd4e\x2dcb4cca059fc4|5c22544a\x2d7ee6\x2d4342\x2db048\x2d85bdc9fd1c3a|5d1e9a70\x2d51ce\x2d4b24\x2d9e2e\x2d51d55e0fa511|bb5e49a5\x2d4136\x2d284d\x2d997b\x2d48e1d791ad67|bb962c8b\x2db14f\x2d4d97\x2daf65\x2df5344cb8ac3e|c1ff6da9\x2d008f\x2d8b48\x2d92a6\x2db652298478bf|d31a062a\x2d798a\x2d4329\x2dabdd\x2dbba856620510|e76ce94a\x2d603c\x2d4142\x2db9eb\x2d6d1370010a27)\b)[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b",
    r"(?i)(?<![^\s<>\"'()=,:;\[\]{}])[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b",
    r"(?i)(?:fonts\x2egoogleapis\x2ecom|fonts\x2egstatic\x2ecom|cdn\x2e[a-z0-9.-]+)",
    r"(?i)internal\x2donly",
]

# Latest-canonical patterns for the sealed compile. The package directory of the pinned
# HAT RP source is not listed here because Veridraft echoes code_refs paths verbatim into
# guide_provenance.json; past_version_gate.py enforces that name on every page instead.
CANONICAL_FORBID_PATTERNS = [
    r"(?i)(?<![A-Za-z0-9])v[45]\x2e[0-9]",
    r"(?i)(?<![A-Za-z0-9])v[45][0-9](?![0-9.])(?!\s+[HMLCSQTAZ][0-9\x2d])",
    r"(?i)(?<!docs)(?<!canonical)(?<!deepseek)(?<!portal)[\x2d_]v\x35(?![A-Za-z0-9])",
    r"(?i)hat[\x2d_ ]?vllm[\x2d_ ]?m\x6fck",
    r"(?i)\bhat\x72ace\b",
    r"(?i)\bs\x61w\b",
    r"(?<![0-9.])922\x2e10(?![0-9])",
    r"수리\s*전후",
    r"(?i)post[\s_\x2d]?m\x6frtem",
]

RESERVED_IDS = {"article", "sidebar", "search-dialog", "search-input", "search-results",
                "pinned-symbols", "zoom-in", "top"}
RESERVED_ID_PREFIXES = ("tab-", "panel-", "ref-", "svg", "fig-", "cot-", "widget-", "explorer-")
HEADING_ID = re.compile(r"[a-z][a-z0-9-]{1,63}")


def edition_path(slug, lang):
    return ("en/" if lang == "en" else "") + slug + ".html"


# --------------------------------------------------------------------------------------
# Pinned symbol contract. ``.py`` symbols are checked with Veridraft's AST collector;
# other suffixes are checked with a word-boundary match, at the pinned commit above.
# --------------------------------------------------------------------------------------
def _ref(ident, repo, path, symbols, ko, en):
    return {"id": ident, "repo": repo, "path": path, "symbols": symbols, "role": {"ko": ko, "en": en}}


_RP = "hat" + "os/"  # pinned package directory of the HAT RP repository
_PLANE = "caw01-workbench/services/plane-server/plane_server/"

CODE_REFS = [
    # ---- hat-schema (R1)
    _ref("schema.hardware-models", "hat-schema", "hat_schema/hardware_models.py",
         ["MemoryModelSpec", "ProgrammingModelSpec", "OffDeviceMemoryTierSpec", "GraphBreakSemantics",
          "ComputeEngineProfile", "MemoryTierProfile", "InterconnectProfile", "HostProfile",
          "ExtractedHardwareModels", "extract_hardware_models_from_twin"],
         "트윈에서 메모리 모델·프로그래밍 모델·계층 프로파일을 추출하는 스키마",
         "Schema that extracts memory, programming-model and hierarchy profiles from a twin"),
    _ref("schema.level-graph", "hat-schema", "hat_schema/hw.py",
         ["LevelGraph", "LevelStack", "Level", "ExecutionTarget", "linearize_graph", "twin_trace"],
         ".hw 트윈의 계층 그래프와 실행 대상 해석", "Level graph and execution targets of a .hw twin"),
    _ref("schema.hat-graph", "hat-schema", "hat_schema/hat_graph.py",
         ["HatGraph", "HatEdge", "validate_hat", "edge_traffic", "EDGE_KINDS"],
         "구성 요소 간 엣지와 트래픽 범위 검증", "Component edges and traffic-scope validation"),
    _ref("schema.verify-committee", "hat-schema", "hat_schema/verify/committee.py",
         ["convene", "deterministic_findings", "Expert", "evaluate_verifier", "load_kb"],
         "결정론적 verify 위원회 소집과 판정", "Deterministic verify committee and its findings"),
    _ref("schema.verify-rules", "hat-schema", "hat_schema/verify/rules.py",
         ["Rule", "run_rules"], "타당성 규칙 실행기", "Plausibility rule runner"),
    _ref("schema.verify-ppa", "hat-schema", "hat_schema/verify/ppa.py",
         ["verify_ppa"], "PPA 대역 검증", "PPA band verification"),
    _ref("schema.nextgen-power", "hat-schema", "hat_schema/nextgen_power_pareto.py",
         ["verify_rack_tdp_closure", "tier_placement_plan", "validate_pd_cluster_spec",
          "validate_power_pareto_record", "interpret_pd_cluster_spec"],
         "차세대 트윈의 랙 TDP 폐합과 P/D 클러스터 계약", "Rack TDP closure and P/D cluster contract of next-generation twins"),
    _ref("schema.composition", "hat-schema", "hat_schema/composition.py",
         ["resolve_twin_bundle", "write_composition_lock"],
         "트윈 번들 해석과 구성 잠금", "Twin bundle resolution and composition lock"),
    _ref("schema.execution-contract", "hat-schema", "hat_schema/execution_contract.py",
         ["resolve_execution_contract", "validate_execution_events", "ExecutionEventValidator"],
         "실행 계약 해석과 실행 이벤트 검증", "Execution contract resolution and event validation"),
    # ---- hattorch & PrivateUse1 (R2)
    _ref("torch.weightless-backend", "hattorch", "hattorch/vllm26/csrc/weightless_backend.cpp",
         ["WeightlessAllocator", "HatGuardImpl", "WeightlessAcceleratorHooks", "InstallAllocator",
          "InstallAcceleratorHooks", "delete_nothing", "hat_weightless"],
         "PrivateUse1 무중량 할당기·디바이스 가드·가속기 훅 (C++)",
         "PrivateUse1 weightless allocator, device guard and accelerator hooks (C++)"),
    _ref("torch.oot-platform", "hattorch", "hattorch/vllm26/platform.py",
         ["HatPlatform", "_ForbiddenNvml", "NvmlAccessForbidden", "CudaPublicPathBlocked",
          "HatBlockedCudaObject", "PlatformAttributeNotDeclared", "nvml_poisoned",
          "twin_backed_lane_enabled", "HatPlatform.mem_get_info", "HatPlatform.device_count"],
         "vLLM OOT 플랫폼 위장과 NVML·CUDA 공개 경로 차단",
         "vLLM out-of-tree platform and the NVML/CUDA public-path block"),
    _ref("torch.frontend-platform", "hattorch", "hattorch/frontend/platform.py",
         ["HatPlatform.get_device_total_memory", "HatPlatform.check_and_update_config", "register"],
         "트윈 용량으로 답하는 플랫폼 질의와 등록", "Platform queries answered from twin capacity, and registration"),
    _ref("torch.capture-dispatch", "hattorch", "hattorch/capture/dispatch.py",
         ["HatCapture"], "TorchDispatchMode 기반 연산 포착", "TorchDispatchMode-based op capture"),
    _ref("torch.hatir-bridge", "hattorch", "hattorch/hatir_dispatch_bridge.py",
         ["dispatch_hatir_op", "bind_registered_hatir_ops", "capture_hatir_dispatches",
          "HatPrivateUse1DispatchGuard", "install_hat_privateuse1_guard", "UnregisteredHatirKernelError",
          "HatirDispatchedOpEvent", "WEIGHTLESS_FACTORY_OPS", "ZERO_COST_VIEW_OPS"],
         "디스패치 브리지: 등록 커널 계약으로 무중량 텐서 반환",
         "Dispatch bridge returning weightless tensors through registered kernel contracts"),
    _ref("torch.custom-op-shims", "hattorch", "hattorch/vllm26/custom_op_shims.py",
         ["CUSTOM_OP_SHIMS", "HAT_DSV4_NAMESPACE"], "불투명 커스텀 커널 심볼 shim", "Shims for opaque custom kernel symbols"),
    _ref("torch.fx-oracle", "hattorch", "hattorch/vllm26/fx_oracle.py",
         ["FxOracleError", "assert_import_independence", "assert_no_active_dispatch_mode", "ATEN_ALIAS_RESOLVER"],
         "독립 FX 완전성 오라클", "Independent FX completeness oracle"),
    _ref("torch.l1-roofline", "hattorch", "hattorch/cost/l1_roofline.py",
         ["l1_cost", "op_flops", "op_bytes", "TwinCompute", "TwinCompute.ridge_intensity", "CostResult",
          "load_twin", "is_view_op"],
         "L1 op-roofline 비용 산식", "L1 op-roofline cost model"),
    _ref("torch.cost-levels", "hattorch", "hattorch/cost/levels.py",
         ["CostLevel", "CostEngine", "require_available_cost_level", "StageCReplayBackendUnavailableError"],
         "비용 레벨 선택과 미지원 레벨의 fail-closed", "Cost-level selection with fail-closed unavailable levels"),
    _ref("torch.l2-hatir", "hattorch", "hattorch/cost/l2_hatir.py",
         ["l2_cost", "L2Params", "l2_params_for_regime", "build_runtime_symbol_groups", "EXECUTION_REGIMES"],
         "L2 hatir 비용 연결", "L2 cost binding to hatir"),
    _ref("torch.power-pareto", "hattorch", "hattorch/system_runtime/power_pareto.py",
         ["evaluate_pd_operating_point", "pareto_frontier", "search_pd_operating_points",
          "PowerParetoError", "POWER_PARETO_VIEWS", "SHARDING_MODES"],
         "P/D 운영점 평가와 Power-Pareto 프런티어", "P/D operating-point evaluation and the Power-Pareto frontier"),
    _ref("torch.worker", "hattorch", "hattorch/frontend/worker.py",
         ["HatWorker", "HatWorker.determine_available_memory", "HatWorker.init_device"],
         "vLLM 워커 어댑터와 KV 예산 질의", "vLLM worker adapter and KV budget query"),
    _ref("torch.plugin-loader", "hattorch", "hattorch/plugins/loader.py",
         ["load_plugins", "PluginRegistry", "ENTRYPOINT_GROUP", "build_coverage", "CoverageReport"],
         "entry_points 플러그인 적재와 커버리지 보고", "entry_points plugin loading and coverage report"),
    _ref("torch.canonical-engine", "hattorch", "hattorch/canonical_engine.py",
         ["warm_canonical_vllm_runtime", "model_source_key", "MAX_VIRTUAL_WORLD_SIZE"],
         "정준 vLLM 런타임 예열과 가상 world 크기", "Canonical vLLM runtime warm-up and virtual world size"),
    # ---- HAT RP (R3)
    _ref("rp.resource-state", "hat-rp", _RP + "resource_state.py",
         ["RPResourceState", "rp_resource_state_sig"],
         "동적 자원 상태: 가용 SM·L2·SRAM·거주 티어·링크 대역폭",
         "Dynamic resource state: available SMs, L2, SRAM, resident tiers and link bandwidth"),
    _ref("rp.extent", "hat-rp", _RP + "extent.py",
         ["Extent", "AddressSpace"], "주소 구간 Extent와 주소 공간", "Address-range extents and the address space"),
    _ref("rp.dataplane", "hat-rp", _RP + "dataplane.py",
         ["MemStore", "DataPlane", "MemRecord", "Violation", "ReadResult"],
         "주소 범위 기반 MemStore 데이터플레인", "Address-range MemStore data plane"),
    _ref("rp.access-ledger", "hat-rp", _RP + "ledger.py",
         ["AccessLedger", "ExtentCounters", "OpTouch"], "접근 원장과 Extent 계수기", "Access ledger and extent counters"),
    _ref("rp.events", "hat-rp", _RP + "events.py",
         ["HATRPEventV3", "HATRPEventLedgerV3", "replay_hatrp_events", "execution_event_digest", "EventProvenance"],
         "실행 이벤트 원장과 리듀서", "Execution event ledger and reducer"),
    _ref("rp.tier-placement", "hat-rp", _RP + "tier_placement.py",
         ["plan_two_tier_placement", "TierPlacementError"], "2-티어 배치 계획", "Two-tier placement plan"),
    _ref("rp.hbm-accounting", "hat-rp", _RP + "hbm_accounting.py",
         ["derive_vllm_kv_pool_budget", "VLLMKVPoolBudget", "derive_dynamic_cudagraph_pool_and_capture",
          "derive_hma_dedup_live_kv_mamba_bytes", "compute_hbm_peak_accounting", "compressed_kv_bytes_per_token"],
         "HBM·KV 풀·CUDA Graph 풀 회계", "HBM, KV pool and CUDA Graph pool accounting"),
    _ref("rp.kv-budget", "hat-rp", _RP + "instance.py",
         ["available_kv_bytes", "free_bytes", "physical_bytes", "resource_state_snapshot", "Grant",
          "TransactionSavepoint"],
         "트윈 티어 용량에서 KV 예산 산출·물리 0바이트 회계·자원 상태 스냅숏",
         "KV budget from twin tier capacity, zero-byte physical accounting and resource-state snapshots"),
    _ref("rp.execution-state", "hat-rp", _RP + "execution_state.py",
         ["replay_execution_state"], "실행 상태 재생", "Execution state replay"),
    _ref("rp.blocks", "hat-rp", _RP + "blocks.py", ["BlockLedger"], "블록 원장", "Block ledger"),
    _ref("rp.snapshot", "hat-rp", _RP + "snapshot.py",
         ["write_stage_snapshot", "verify_stage_snapshot", "Keyframe"], "단계 스냅숏 기록과 검증", "Stage snapshot write and verify"),
    _ref("rp.twin", "hat-rp", _RP + "twin.py", ["Twin", "Tier"], "자원 권위의 트윈·티어 표현", "Twin and tier view of the resource authority"),
    # ---- hatir (R4)
    _ref("ir.dynamic-optimizer", "hatir", "impl/hatir/dynamic_optimizer.py",
         ["DynamicTilingOptimizer", "DynamicTilingOptimizer.optimize", "DynamicTileSchedule", "fit_capacity",
          "constrained_stack", "constrained_profile", "resource_signature", "backing_placement",
          "register_programming_model_schedule", "resolve_programming_model_schedule"],
         "RPResourceState를 받아 타일을 재적합하는 동적 최적화기",
         "Dynamic optimizer that refits tiles from RPResourceState"),
    _ref("ir.op-registry", "hatir", "impl/hatir/op_registry.py",
         ["HatirOpSpec", "PlanPhysicsTraits", "register_hatir_op", "resolve_registered_op_strict",
          "get_registered_op", "iter_registered_ops", "resolve_hatir_kernel_name", "DSV4_REGISTRY"],
         "커스텀 커널 의미론·출력 계약 레지스트리", "Registry of custom-kernel semantics and output contracts"),
    _ref("ir.unfold", "hatir", "impl/hatir/unfold.py",
         ["unfold", "unfold_iter", "unfold_count", "total_macs", "Event"],
         "결정론적 이벤트·MAC unfold (향후 L3 의존성 엣지 확장 기반)",
         "Deterministic event and MAC unfold (foundation for planned L3 dependency edges)"),
    _ref("ir.kernel-eval", "hatir", "impl/hatir/canonical_kernel_eval.py",
         ["evaluate_hatir_kernel", "normalize_kernel_invocation", "CANONICAL_KERNEL_EVAL_SCHEMA_VERSION"],
         "정준 커널 호출 평가", "Canonical kernel invocation evaluation"),
    _ref("ir.effective-cost", "hatir", "impl/hatir/effective_cost.py",
         ["EffectiveCostLayer", "CostSelection", "substitute_cost_level", "critical_path_us", "CostSubstitutionError"],
         "레벨 간 Effective Cost 치환", "Effective-cost substitution across levels"),
    _ref("ir.latency-roofline", "hatir", "impl/hatir/latency_roofline.py",
         ["MemoryLatencyPhysics", "NodeAdvancePhysics", "JunctionPhysics", "junction_cost_us",
          "graph_node_advance_us", "latency_extended_op_time_us"],
         "지연 확장 루프라인과 접합 비용", "Latency-extended roofline and junction cost"),
    _ref("ir.pcie-spill", "hatir", "impl/hatir/pcie_host_dram_spill.py",
         ["PCIE_HOST_DRAM_SPILL_SCHEMA_VERSION", "DEFAULT_SPILL_BLOCK_COUNTS"],
         "호스트 DRAM PCIe 스필·복원 물리", "Host-DRAM PCIe spill/restore physics"),
    _ref("ir.trend-validation", "hatir", "impl/hatir/trend_validation.py",
         ["report", "GPU_PEAKS"], "무보정 트렌드 검증 보고", "Uncalibrated trend validation report"),
    _ref("ir.kernelization", "hatir", "impl/hatir/kernelization.py",
         ["resolve_kernelization", "KernelizationResult", "ArchitectureRecipe", "KernelTemplate",
          "KernelInstance", "ProgrammingModel", "LaunchStageCost", "ExecutionEvent"],
         "아키텍처 레시피 기반 커널화", "Kernelization through architecture recipes"),
    _ref("ir.ncu-normalizer", "hatir", "impl/hatir/ncu_pmu_normalizer.py",
         ["DEV12_SUBUNITS", "NormalizedPmuProfile", "PmuNormalizationError"],
         "NCU PMU 12컴포넌트 정규화", "NCU PMU normalization into twelve components"),
    _ref("ir.host-physics", "hatir", "impl/hatir/canonical_eval_host_physics.py",
         ["alloc_6_host_stages", "compute_step_host_cpu_physics", "reconcile_post_loop_host_cpu_stages"],
         "호스트 6단계 CPU 물리", "Six-stage host CPU physics"),
    _ref("ir.residency", "hatir", "impl/hatir/residency.py",
         ["residency_report", "residency_cascade", "live_set_spill_bytes", "ResidencyReport"],
         "거주·스필 계층 분석", "Residency and spill cascade analysis"),
    _ref("ir.tier-route", "hatir", "impl/hatir/tier_route_cost.py",
         ["build_tier_route_cost", "two_tier_memory_access_cost", "TierStagingDemand"],
         "2-티어 메모리 접근 경로 비용", "Two-tier memory access route cost"),
    _ref("ir.zigzag-crosscheck", "hatir", "impl/validation/zigzag_crosscheck.py",
         ["crosscheck", "PRIMARY_CASES", "SPILL_CASES", "Case", "run_zigzag", "run_ours"],
         "ZigZag 교차 검증 사례와 실행기", "ZigZag cross-check cases and runner"),
    _ref("ir.zigzag-tests", "hatir", "impl/tests/test_zigzag_crosscheck.py",
         ["test_crosscheck_primary", "test_macs_exact_and_dram_exact_on_matched_mapping",
          "test_bound_classification_agrees", "test_partial_sum_spill_matches"],
         "ZigZag 7개 시험", "The seven ZigZag tests"),
    _ref("ir.mla-builder", "hatir", "impl/hatir/builders/mla.py", ["k_mla_decode_latent_attn"],
         "MLA 디코드 잠재 어텐션 커널 빌더", "MLA decode latent-attention kernel builder"),
    _ref("ir.moe-builder", "hatir", "impl/hatir/builders/moe.py", ["k_fused_moe"],
         "fused MoE 커널 빌더", "Fused MoE kernel builder"),
    _ref("ir.deepep-builder", "hatir", "impl/hatir/builders/deepep.py",
         ["derive_deep_ep_contract", "k_deep_ep", "DeepEPUnsupportedBoundary"],
         "DeepEP 계약과 미지원 경계", "DeepEP contract and unsupported boundary"),
    _ref("ir.rank-hardware", "hatir", "impl/hatir/canonical_graph_evaluator.py", ["resolve_rank_hardware"],
         "랭크별 하드웨어 해석", "Per-rank hardware resolution"),
    # ---- hat-sequence (R5)
    _ref("seq.kv-manager", "hat-sequence", "hat_sequence/manager.py",
         ["KVCacheManager", "Block", "Tier"], "KV 캐시 관리자", "KV cache manager"),
    _ref("seq.policy-engine", "hat-sequence", "hat_sequence/policy_engine.py",
         ["TieredSequenceCache", "PrefixHashTrie", "PrefixMatchResult", "BlockHashNode", "EvictionPolicy",
          "LRUPolicy", "FIFOPolicy", "LFUPolicy", "PinnedPrefixPolicy", "make_eviction_policy", "TierSpec",
          "TransferEvent", "HybridPageSpec", "derive_hybrid_page_spec", "KVCacheGroupSpec"],
         "계층 시퀀스 캐시·프리픽스 트라이·축출 정책", "Tiered sequence cache, prefix trie and eviction policies"),
    _ref("seq.prefix-reuse", "hat-sequence", "hat_sequence/prefix_reuse.py",
         ["plan_prefix_hit", "PrefixReuseError"], "블록 단위 프리픽스 히트 플랜", "Block-granular prefix-hit plan"),
    _ref("seq.offload-manager", "hat-sequence", "hat_sequence/integrations/vllm26/offload_manager.py",
         ["HatSequenceOffloadingManager", "SequenceStoreSpec", "SequenceLoadSpec"],
         "vLLM KV 오프로딩 관리자", "vLLM KV offloading manager"),
    _ref("seq.policy-offload", "hat-sequence", "hat_sequence/integrations/vllm26/policy_offload_manager.py",
         ["PolicyDrivenSequenceOffloadingManager", "PolicyStoreSpec", "PolicyLoadSpec"],
         "정책 구동 오프로딩", "Policy-driven offloading"),
    _ref("seq.connector-observer", "hat-sequence", "hat_sequence/integrations/vllm26/connector_observer.py",
         ["SequenceConnectorObserver"], "커넥터 관측기", "Connector observer"),
    _ref("seq.checkpoint-rp", "hat-sequence", "hat_sequence/checkpoint_rp.py",
         ["RPCheckpointPool", "MovementIntent", "StagingGrant"], "RP 연동 체크포인트 풀", "RP-backed checkpoint pool"),
    # ---- hat-validation, HAT Plane, HAT System (R6)
    _ref("val.recipes", "hat-validation", "recipes/verify_experiment_recipes.py",
         ["verify_catalog"], "실험 레시피 카탈로그 검증", "Experiment recipe catalog verification"),
    _ref("val.phase-verdict", "hat-validation", "common/phase_verdict.py",
         ["evaluate_phase", "write_phase_verdict", "check_phase_verdict", "evaluate_substrate_pair"],
         "단계 판정 게이트", "Phase verdict gates"),
    _ref("val.program-admission", "hat-validation", "common/program_admission.py",
         ["run_program_admission", "ProgramAdmissionError"], "프로그램 승인 게이트", "Program admission gate"),
    _ref("val.fidelity-gates", "hat-validation", "common/client_x0.py",
         ["gate_fidelity_boundary", "gate_l2_fidelity_boundary", "gate_real_kernel_dispatch",
          "gate_meta_kernel_dispatch_matches_fx"],
         "레벨 경계·디스패치 정합 게이트", "Fidelity-boundary and dispatch-parity gates"),
    _ref("plane.power-pareto", "hat-plane-rp2", _PLANE + "results/power_pareto.py",
         ["validate_power_pareto", "build_ingest_result", "validate_ingest_item"],
         "Power-Pareto 결과 검증과 적재", "Power-Pareto result validation and ingest"),
    _ref("plane.pcie-microbench", "hat-plane-rp2", _PLANE + "physical_stage_b/pcie_tier_microbench.py",
         ["fit_affine_transfer_model", "run_pcie_tier_microbench"], "PCIe 티어 마이크로벤치", "PCIe tier microbenchmark"),
    _ref("plane.stage-b-manifest", "hat-plane-rp2", _PLANE + "physical_stage_b/manifest.py",
         ["resolve_stage_b_assembly", "validate_case_eligibility", "AssemblySpec"],
         "교차 아키텍처 조립 해석과 사례 자격", "Cross-architecture assembly resolution and case eligibility"),
    _ref("plane.hbm-replayer", "hat-plane-rp2", _PLANE + "physical_stage_b/dynamic_hbm_replayer.py",
         ["compute_stage_b_active_live_hbm", "StageBReplayConfig"], "동적 HBM 재생기", "Dynamic HBM replayer"),
    _ref("plane.ncu-profiler", "hat-plane-rp2", _PLANE + "physical_a100/sm80_ncu_pmu_profiler.py",
         ["compute_9subunit_weights_from_metrics", "parse_ncu_sm80_csv", "build_reference_sm80_pmu_table"],
         "SM80 NCU PMU 수집", "SM80 NCU PMU collection"),
    _ref("plane.physical-report", "hat-plane-rp2", _PLANE + "reports/physical_6layer.py",
         ["build_physical_6layer_comparison", "build_multi_a100_physical_validation"],
         "물리 실측 6계층 비교 보고", "Six-layer physical comparison report"),
    _ref("plane.component-attribution", "hat-plane-rp2", _PLANE + "results/component_attribution.py",
         ["compute_component_runtime_breakdown", "attribute_kernel_item", "bottleneck_label_for"],
         "컴포넌트별 런타임 귀속", "Per-component runtime attribution"),
    _ref("plane.power-tags", "hat-plane-rp2", "caw01-workbench/packages/core/src/schemas/plane-tags.ts",
         ["PLANE_POWER_VIEW_KEYS", "PlanePowerParetoSchema", "PLANE_POWER_BREAKDOWN_PART_KEYS", "normalizePlaneTags"],
         "Plane Power-Pareto 스키마 (TypeScript)", "Plane Power-Pareto schema (TypeScript)"),
    _ref("sys.pre-exp-suite", "hat-system", "tools/hat_system_probes/pre_exp_suite.py",
         ["run_suite", "run_pre_exp_1", "run_pre_exp_2", "run_pre_exp_3", "run_pre_exp_4", "run_pre_exp_5",
          "load_preregistration", "overall_verdict", "kv_closed_form", "attention_flops_closed_form",
          "deepep_closed_form", "placement_closed_form"],
         "사전등록 PRE-EXP 탐침 묶음", "Preregistered PRE-EXP probe suite"),
    _ref("sys.dsv4-readiness", "hat-system", "tools/hat_system_probes/dsv4_6hw_readiness.py",
         ["Probe", "ProbeContractError", "POWER_PARETO_VIEWS", "TIER_PLACEMENTS", "PD_VALIDATOR_RULES", "DSV4_OP_SYMBOLS"],
         "DeepSeek-V4 6-HW 준비도 탐침", "DeepSeek-V4 six-system readiness probe"),
]
CODE_REF = {r["id"]: r for r in CODE_REFS}
SYMBOL_COUNT = sum(len(r["symbols"]) for r in CODE_REFS)

# --------------------------------------------------------------------------------------
# Metric macros: VD + letters only, bound by JSON Pointer to data/canonical-v5-bundle.json.
# ``suffix`` is rendered outside the data-vd span; Veridraft compares the span text with
# the formatted value exactly.
# --------------------------------------------------------------------------------------
def _m(macro, pointer, digits, suffix, ko, en):
    return {"macro": macro, "pointer": pointer, "digits": digits, "unit": "", "suffix": suffix,
            "label": {"ko": ko, "en": en}}


_A = "/a100_pass1/summary/"
_S = "/stage_b/summary/"
_P = "/power_pareto/"
_PB = _P + "best_by_system/"
_PY = "/combined/best_tokens_per_s_per_w/tokens_per_s_per_w"
METRICS = [
    _m("VDCasesAll", _A + "cases_all", 0, "", "Pass-1 실측 대조 건수", "Pass-1 physical comparisons"),
    _m("VDCasesFullFortyEight", _A + "cases_full", 0, "", "Full 실행 건수", "Full runs"),
    _m("VDCasesWindowSixteen", _A + "cases_window", 0, "", "Window 실행 건수", "Window runs"),
    _m("VDDirectOotCases", _A + "direct_oot_cases", 0, "", "Direct OOT 코호트", "Direct-OOT cohort"),
    _m("VDHttpCases", _A + "http_cases", 0, "", "HTTP 코호트", "HTTP cohort"),
    _m("VDRegressionSuiteCases", "/a100_pass1/regression_suite/total_cases", 0, "",
       "정준 회귀 스위트 건수", "Canonical regression suite cases"),
    _m("VDScaleFactor", _A + "scale_factor", 1, "", "scale_factor", "scale_factor"),
    _m("VDMakespanMapeAll", _A + "makespan_mape_all_pct", 2, "%", "Makespan MAPE", "Makespan MAPE"),
    _m("VDMakespanMapeFullFortyEight", _A + "makespan_mape_full_pct", 2, "%", "Full Makespan MAPE", "Full makespan MAPE"),
    _m("VDMakespanMapeWindowSixteen", _A + "makespan_mape_window_pct", 2, "%", "Window Makespan MAPE", "Window makespan MAPE"),
    _m("VDTtftMapeAll", _A + "ttft_mape_all_pct", 2, "%", "TTFT MAPE", "TTFT MAPE"),
    _m("VDTpotMapeAll", _A + "tpot_mape_all_pct", 2, "%", "TPOT MAPE", "TPOT MAPE"),
    _m("VDLiveHbmMape", _A + "live_hbm_mape_pct", 2, "%", "Live HBM MAPE", "Live HBM MAPE"),
    _m("VDReservedHbmMape", _A + "reserved_hbm_mape_pct", 2, "%", "Reserved HBM MAPE", "Reserved HBM MAPE"),
    _m("VDSpearmanRho", _A + "spearman_rho", 4, "", "Spearman ρ", "Spearman ρ"),
    _m("VDAnchorPairs", _A + "anchor_pairs", 0, "", "NCU 앵커 쌍", "NCU anchor pairs"),
    _m("VDDevTwelvePmuWmape", _A + "dev12_pmu_wmape_pct", 2, "%", "Dev12 PMU share WMAPE", "Dev12 PMU share WMAPE"),
    _m("VDCuptiSpinIncludedWmape", _A + "cupti_spin_included_wmape_pct", 2, "%", "CUPTI 스핀 포함 WMAPE", "CUPTI WMAPE with spin"),
    _m("VDCuptiSpinExcludedWmape", _A + "cupti_spin_excluded_wmape_pct", 2, "%", "CUPTI 스핀 제외 WMAPE", "CUPTI WMAPE without spin"),
    _m("VDHostWmapeWindowSixteen", _A + "host6_wmape_window16_pct", 2, "%", "Host6 Window-16 WMAPE", "Host6 Window-16 WMAPE"),
    _m("VDHostSchedulerWmapeWindowSixteen", _A + "host_scheduler_wmape_window16_pct", 2, "%",
       "Window-16 스케줄러 WMAPE", "Window-16 scheduler WMAPE"),
    _m("VDHostWmapeFullThirtySix", _A + "host6_wmape_full36_pct", 2, "%", "Host6 Direct-OOT 36건 WMAPE", "Host6 Direct-OOT 36 WMAPE"),
    _m("VDHostNonlaunchWmapeFullThirtySix", _A + "host_nonlaunch_wmape_full36_pct", 2, "%",
       "Direct-OOT 비런치 WMAPE", "Direct-OOT non-launch WMAPE"),
    _m("VDHostWmapeHttpTwelve", _A + "host6_wmape_http12_pct", 2, "%", "Host6 HTTP 12건 WMAPE", "Host6 HTTP-12 WMAPE"),
    _m("VDHttpNonlaunchWmape", _A + "http_nonlaunch_wmape_pct", 2, "%", "HTTP 비런치 WMAPE", "HTTP non-launch WMAPE"),
    _m("VDLineageCases", _A + "lineage_cases", 0, "", "3계보 사례 수", "Three-lineage cases"),
    _m("VDLineageCount", _A + "lineage_count", 0, "", "모델 계보 수", "Model lineages"),
    _m("VDPhysicalGpuCount", _A + "physical_gpu_count", 0, "", "물리 GPU 수", "Physical GPUs"),
    _m("VDMlaRankBase", _A + "mla_rank_base", 0, "", "MLA 기준 rank", "MLA base rank"),
    _m("VDMlaRankVariant", _A + "mla_rank_variant", 0, "", "MLA 변형 rank", "MLA variant rank"),
    _m("VDMlaBytesBase", _A + "mla_bytes_base", 0, "", "MLA 기준 바이트", "MLA base bytes"),
    _m("VDMlaBytesVariant", _A + "mla_bytes_variant", 0, "", "MLA 변형 바이트", "MLA variant bytes"),
    _m("VDNcuMeasuredAnchors", "/kernel_anchors/ncu/measured_anchor_count", 0, "", "NCU 실측 앵커", "Measured NCU anchors"),
    _m("VDNcuKernelCatalog", "/kernel_anchors/ncu/kernel_catalog_count", 0, "", "커널 카탈로그 크기", "Kernel catalog size"),
    _m("VDZigzagTests", "/kernel_anchors/zigzag/test_count", 0, "", "ZigZag 시험 수", "ZigZag tests"),
    _m("VDZigzagPrimaryCases", "/kernel_anchors/zigzag/primary_cases", 0, "", "ZigZag 주 사례", "ZigZag primary cases"),
    _m("VDZigzagSpillCases", "/kernel_anchors/zigzag/spill_cases", 0, "", "ZigZag 스필 사례", "ZigZag spill cases"),
    _m("VDTrendCurves", "/kernel_anchors/trend_curves/curve_count", 0, "", "트렌드 곡선 수", "Trend curves"),
    _m("VDTrendCurveFamilies", "/kernel_anchors/trend_curves/family_count", 0, "", "트렌드 곡선 계열", "Trend-curve families"),
    _m("VDStageBCases", _S + "case_count", 0, "", "교차 아키텍처 사례", "Cross-architecture cases"),
    _m("VDStageBAssemblies", _S + "assembly_count", 0, "", "GPU 조립 수", "GPU assemblies"),
    _m("VDStageBLineages", _S + "lineage_count", 0, "", "모델 계보 수", "Model lineages"),
    _m("VDStageBMakespanMape", _S + "makespan_mape_pct", 2, "%", "Makespan MAPE", "Makespan MAPE"),
    _m("VDStageBMakespanMedianApe", _S + "makespan_median_ape_pct", 2, "%", "Makespan 중앙 APE", "Makespan median APE"),
    _m("VDStageBTtftMape", _S + "ttft_mape_pct", 2, "%", "TTFT MAPE", "TTFT MAPE"),
    _m("VDStageBTpotMape", _S + "tpot_mape_pct", 2, "%", "TPOT MAPE", "TPOT MAPE"),
    _m("VDStageBLiveHbmMape", _S + "live_hbm_mape_pct", 2, "%", "Live HBM MAPE", "Live HBM MAPE"),
    _m("VDStageBDevTwelveWmape", _S + "dev12_mean_wmape_pct", 2, "%", "Dev12 평균 WMAPE", "Mean Dev12 WMAPE"),
    _m("VDStageBHostSixPooledWmape", _S + "host6_pooled_wmape_pct", 2, "%", "Host6 Pooled WMAPE", "Pooled Host6 WMAPE"),
    _m("VDStageBSignCancellationCases", _S + "sign_cancellation_case_count", 0, "",
       "부호 상쇄 검출 사례", "Cases with sign cancellation"),
    _m("VDStageBMakespanGate", "/stage_b/acceptance_gates/makespan_mape_pct/threshold", 1, "%",
       "Makespan 수용 한도", "Makespan acceptance bound"),
    _m("VDStageBDevTwelveGate", "/stage_b/acceptance_gates/dev12_mean_wmape_pct/threshold", 1, "%",
       "Dev12 수용 한도", "Dev12 acceptance bound"),
    _m("VDStageBHostSixGate", "/stage_b/acceptance_gates/host6_pooled_wmape_pct/threshold", 1, "%",
       "Host6 수용 한도", "Host6 acceptance bound"),
    _m("VDStageBScaleFactor", "/stage_b/evidence/scale_factor", 1, "", "scale_factor", "scale_factor"),
    _m("VDStageBCalibrationFactors", "/stage_b/evidence/post_hoc_calibration_factors_count", 0, "",
       "사후 보정 상수", "Post-hoc calibration factors"),
    _m("VDPcieCases", "/pcie/summary/case_count", 0, "", "PCIe 사례", "PCIe cases"),
    _m("VDPcieDirections", "/pcie/summary/direction_count", 0, "", "PCIe 방향", "PCIe directions"),
    _m("VDPcieSpillMape", "/pcie/summary/spill_mape_pct", 2, "%", "스필 MAPE", "Spill MAPE"),
    _m("VDPcieRestoreMape", "/pcie/summary/restore_mape_pct", 2, "%", "복원 MAPE", "Restore MAPE"),
    _m("VDDsePoints", "/dse192/point_count", 0, "", "DSE 설계점", "DSE points"),
    _m("VDDseComparableGroups", "/dse192/comparable_groups", 0, "", "비교 가능 그룹", "Comparable groups"),
    _m("VDDseModeledOnTwin", "/dse192/tier_counts/modeled_on_measured_silicon_twin", 0, "",
       "실측 트윈 위 모델링 점", "Points modeled on a measured twin"),
    _m("VDDseAnalyticalHypothesis", "/dse192/tier_counts/analytical_dse_hypothesis", 0, "",
       "분석적 DSE 가설 점", "Analytical DSE hypothesis points"),
    _m("VDDseMeasuredSilicon", "/dse192/tier_counts/measured_silicon", 0, "", "실리콘 직접 실측 점", "Directly measured points"),
    _m("VDPowerParetoEvaluated", "/power_pareto/counts/evaluated", 0, "", "평가 운영점", "Evaluated operating points"),
    _m("VDPowerParetoValid", "/power_pareto/counts/valid", 0, "", "유효 점", "Valid points"),
    _m("VDPowerParetoCapacityFailClosed", "/power_pareto/counts/capacity_fail_closed", 0, "",
       "capacity_fail_closed 배제", "capacity_fail_closed exclusions"),
    _m("VDPowerParetoHardware", "/power_pareto/counts/hardware", 0, "", "차세대 HW 수", "Next-generation systems"),
    _m("VDPowerParetoGridPoints", "/power_pareto/counts/grid_points", 0, "", "구성 격자", "Configuration grid"),
    _m("VDPowerParetoGlobalFrontier", "/power_pareto/counts/global_frontier_combined", 0, "",
       "전역 프런티어 점", "Global frontier points"),
    _m("VDPowerParetoSensitivityEvaluations", "/power_pareto/counts/sensitivity_evaluations", 0, "",
       "민감도 재평가", "Sensitivity re-evaluations"),
    _m("VDPowerParetoIslTokens", "/power_pareto/workload/isl_tokens", 0, "", "입력 길이", "Input length"),
    _m("VDPowerParetoOslTokens", "/power_pareto/workload/osl_tokens", 0, "", "출력 길이", "Output length"),
    _m("VDPowerParetoPrefixHit", "/power_pareto/workload/prefix_hit_ratio", 1, "", "프리픽스 히트율", "Prefix hit ratio"),
    _m("VDPowerParetoConfigsValid", _P + "counts/configs_valid", 0, "", "1:1 유효 구성", "Valid 1:1 configurations"),
    _m("VDPowerParetoComparisonRecords", _P + "counts/pd_role_comparison_1to1", 0, "",
       "1:1 비교 레코드", "1:1 comparison records"),
    _m("VDPowerParetoBalancedEqualRecords", _P + "counts/pd_role_balanced_equals_1to1", 0, "",
       "균형 비율이 1:1인 구성", "Configs balanced at 1:1"),
    _m("VDPowerParetoBalancedRecords", _P + "counts/pd_role_balanced", 0, "", "균형 P/D 재평가", "Balanced P/D re-evaluations"),
    _m("VDPowerParetoFrontierCoordinates", _P + "counts/global_frontier_combined_coordinates", 0, "",
       "전역 프런티어 좌표", "Global frontier coordinates"),
    _m("VDPowerParetoLimits", _P + "counts/limits", 0, "", "선언된 한계", "Declared limits"),
    _m("VDPowerParetoRackSips", _P + "full_rack_ep/rack72/sip_count", 0, "", "랙당 SiP", "SiPs per rack"),
    _m("VDPowerParetoRackEpPpOne", _P + "full_rack_ep/rack72/grid_ep_by_pp/1", 0, "", "pp=1의 EP", "EP at pp=1"),
    _m("VDPowerParetoRackEpPpTwo", _P + "full_rack_ep/rack72/grid_ep_by_pp/2", 0, "", "pp=2의 EP", "EP at pp=2"),
    _m("VDPowerParetoRackEpPpFour", _P + "full_rack_ep/rack72/grid_ep_by_pp/4", 0, "", "pp=4의 EP", "EP at pp=4"),
    _m("VDPowerParetoRackBusiestExperts", _P + "full_rack_ep/rack72/expert_split_pp1/busiest", 0, "",
       "가장 바쁜 랭크의 전문가", "Experts on the busiest rank"),
    _m("VDPowerParetoRackBaseExperts", _P + "full_rack_ep/rack72/expert_split_pp1/base", 0, "",
       "나머지 랭크의 전문가", "Experts on the other ranks"),
    _m("VDPowerParetoRackRemainderRanks", _P + "full_rack_ep/rack72/expert_split_pp1/remainder", 0, "",
       "전문가 하나를 더 든 랭크", "Ranks holding one extra expert"),
    _m("VDPowerParetoRoutedExperts", _P + "evaluator_boundary/routed_experts", 0, "", "라우팅 전문가", "Routed experts"),
    _m("VDPowerParetoModelLayers", _P + "evaluator_boundary/model_layers", 0, "", "디코더 층", "Decoder layers"),
    _m("VDPowerParetoCaveatPrefillBf", _P + "evaluator_boundary/caveat_records/prefill_attention_bf16_priced_at_fp8", 0, "",
       "BF16 prefill 어텐션 고지 레코드", "Records disclosing BF16 prefill attention"),
    _m("VDPowerParetoCaveatPaddedHeads", _P + "evaluator_boundary/caveat_records/attention_padded_heads", 0, "",
       "패딩 헤드 고지 레코드", "Records disclosing padded heads"),
    _m("VDPowerParetoCaveatTpCollectives", _P + "evaluator_boundary/caveat_records/tp_collectives_by_kind", 0, "",
       "TP 집합 통신 종류별 가격 레코드", "Records pricing TP collectives by kind"),
    _m("VDPowerParetoCaveatUnevenExperts", _P + "evaluator_boundary/caveat_records/ep_not_dividing_routed_experts", 0, "",
       "전문가가 고르게 나뉘지 않는 레코드", "Records with an uneven expert split"),
    _m("VDPowerParetoRackHops", _P + "evaluator_boundary/ep_alltoall_hops_at_rack", 2, "",
       "EP=72 all-to-all 홉 수", "All-to-all hops at EP=72"),
    _m("VDPowerParetoBestHbmFour", _PB + "vr200-hbm4-nvl72" + _PY, 3, "", "VR200 HBM4 최고 tok/s/W", "VR200 HBM4 best tok/s/W"),
    _m("VDPowerParetoBestHbmFive", _PB + "vr200-hbm5-nvl72" + _PY, 3, "", "VR200 HBM5 최고 tok/s/W", "VR200 HBM5 best tok/s/W"),
    _m("VDPowerParetoBestOpenAi", _PB + "openai-zhbm-lpddr-rack72" + _PY, 3, "", "OpenAI 최고 tok/s/W", "OpenAI best tok/s/W"),
    _m("VDPowerParetoBestAws", _PB + "aws-zhbm-4x3-rack72" + _PY, 3, "", "AWS 최고 tok/s/W", "AWS best tok/s/W"),
    _m("VDPowerParetoBestNvidia", _PB + "nvidia-zhbm-2x2-1h-rack256" + _PY, 3, "", "NVIDIA 최고 tok/s/W",
       "NVIDIA best tok/s/W"),
    _m("VDPowerParetoBestLpx", _PB + "lpx-sram-10rack-2560lpu" + _PY, 4, "", "LPX 최고 tok/s/W", "LPX best tok/s/W"),
    _m("VDPowerParetoLpxUserRate", _PB + "lpx-sram-10rack-2560lpu/combined/best_tokens_per_s_per_w/tokens_per_s_per_user",
       0, "", "LPX 최고점의 사용자당 tok/s", "Per-user tok/s of the LPX best point"),
    _m("VDPowerParetoAwsOverLpx", _P + "ratios/aws_over_lpx/combined", 1, "", "AWS/LPX 결합 효율 비", "AWS/LPX combined ratio"),
    _m("VDPowerParetoAwsOverLpxDecode", _P + "ratios/aws_over_lpx/decode_only", 1, "",
       "AWS/LPX decode 효율 비", "AWS/LPX decode ratio"),
    _m("VDPowerParetoAwsOverLpxPrefill", _P + "ratios/aws_over_lpx/prefill_only", 2, "",
       "AWS/LPX prefill 효율 비", "AWS/LPX prefill ratio"),
    _m("VDPowerParetoOpenAiTierZeroBest", _P + "openai_tier_split/by_tier/tier0_only/best_combined/tokens_per_s_per_w", 3, "",
       "OpenAI tier0_only 최고 tok/s/W", "OpenAI tier0_only best tok/s/W"),
    _m("VDPowerParetoOpenAiSplitGain", _P + "openai_tier_split/split_gain_combined", 1, "",
       "OpenAI 2-티어 분할 이득", "OpenAI two-tier split gain"),
    _m("VDExperimentCount", "/experiments/count", 0, "", "실험 레시피 수", "Experiment recipes"),
]
METRIC = {m["macro"]: m for m in METRICS}
MACRO_NAME = re.compile(r"VD[A-Za-z]+")
assert all(MACRO_NAME.fullmatch(m["macro"]) for m in METRICS)
assert len(METRIC) == len(METRICS) and len(CODE_REF) == len(CODE_REFS)
assert len(SLUGS) == 30 and sum(map(len, SHARDS.values())) == 30
assert set(SLUGS) == {s for v in SHARDS.values() for s in v}
