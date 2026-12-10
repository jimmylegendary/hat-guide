#!/usr/bin/env python3
"""Build two offline HAT overview presenters and SlideSmith editable-deck/v1 sources."""
import argparse
import hashlib
import html
import json
import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_LEDGER_SHA = hashlib.sha256((ROOT/"data"/"hat-guide-ledger.json").read_bytes()).hexdigest()

CITES = {
    "ledger": {"id":"ledger","text":"HAT public-safe ledger · SHA-256 " + PUBLIC_LEDGER_SHA,"source":"HAT public evidence through v5.3"},
    "system": {"id":"system","text":"hat-system@d6204be05dde90148b7cd223e7b02d2659d930bb · README.md","source":"hat-system"},
    "schema": {"id":"schema","text":"hat-schema@c89f1940eb86b6e4b281bea702f67c9dbe9a6e44 · README.md","source":"hat-schema"},
    "rp": {"id":"rp","text":"hat-rp@4f9c1569cc35c516161ce2431dbdeecff1738c66 · README.md","source":"hat-rp"},
    "sequence": {"id":"sequence","text":"hat-sequence@02aa6957181043854f6ac7c66f04f29930ebb75e · README.md","source":"hat-sequence"},
    "hatir_mla": {"id":"hatir_mla","text":"hatir@9c399f0157476295e255d6767ed73ef0e4f325af · impl/hatir/builders/mla.py","source":"hatir"},
    "hatir_moe": {"id":"hatir_moe","text":"hatir@9c399f0157476295e255d6767ed73ef0e4f325af · impl/hatir/builders/moe.py","source":"hatir"},
    "hatir_deepep": {"id":"hatir_deepep","text":"hatir@9c399f0157476295e255d6767ed73ef0e4f325af · impl/hatir/builders/deepep.py","source":"hatir"},
    "hattorch": {"id":"hattorch","text":"hattorch@da64c6808aac72f629cd33fc8b298504b5f4192f · README.md","source":"hattorch"},
    "fixture": {"id":"fixture","text":"hattorch@da64c6808aac72f629cd33fc8b298504b5f4192f · tests/test_v5_p2_connector_and_watcher_audit.py","source":"hattorch"},
    "capture_v53": {"id":"capture_v53","text":"hattorch@69d9c67bdbf07c830a434254b6ccfc558ff3d305 · hattorch/hatir_dispatch_bridge.py","source":"hattorch"},
    "runtime_v53": {"id":"runtime_v53","text":"hat-system@cca191f8086ff0fcf482f5c0ce8908eeeeb0558d · docs/plans/current-executable-contract.json","source":"hat-system"},
    "stage_v53": {"id":"stage_v53","text":"hat-plane-rp2@a8651d9ffa776dc7118548b5a579cf9c5eadffb6 · benchmarks/v5-stage-b-zero-shot-generalization/stage-bc-v53-dynamic-rp-closure.json","source":"hat-plane-rp2"},
    "dse_tiers": {"id":"dse_tiers","text":"hat-plane-rp2@a8651d9ffa776dc7118548b5a579cf9c5eadffb6 · benchmarks/v5-canonical-3lineage-and-192-dse/v5-192-dse-evidence-tiers.json","source":"hat-plane-rp2"},
    "plane": {"id":"plane","text":"hat-plane-rp2@dc39a6381b74611234b6a64093dff6eb86f3e698 · Stage B.1 physics closure","source":"hat-plane-rp2"},
    "validation": {"id":"validation","text":"hat-validation@511b7b1ecb470439fcf8ac79f3cfd0b8e91e9e2c · README.md","source":"hat-validation"},
    "timeloop": {"id":"timeloop","text":"Timeloop/Accelergy official overview","source":"Timeloop","url":"https://timeloop.csail.mit.edu/"},
    "scalesim": {"id":"scalesim","text":"SCALE-Sim official overview","source":"SCALE-Sim","url":"https://scalesim-project.github.io/"},
    "accelsim": {"id":"accelsim","text":"Accel-Sim primary paper record","source":"Accel-Sim","url":"https://ieeexplore.ieee.org/document/9138922"},
    "llmcompass": {"id":"llmcompass","text":"Zhang et al., A Hardware Evaluation Framework for Large Language Model Inference","source":"LLMCompass","url":"https://arxiv.org/abs/2312.03134"},
    "astrasim": {"id":"astrasim","text":"Won et al., ASTRA-sim2.0: Modeling Hierarchical Networks and Disaggregated Systems for Large-model Training at Scale","source":"ASTRA-sim","url":"https://arxiv.org/abs/2303.14006"},
    "vidur": {"id":"vidur","text":"Agrawal et al., VIDUR: A Large-Scale Simulation Framework for LLM Inference","source":"Vidur","url":"https://proceedings.mlsys.org/paper_files/paper/2024/hash/b74a8de47d2b3c928360e0a011f48351-Abstract-Conference.html"},
    "rllm": {"id":"rllm","text":"rLLM primary paper, DOI 10.1145/3845814.3850087; P/A are two configurations of one project","source":"rLLM","url":"https://doi.org/10.1145/3845814.3850087"},
}

def P(ko,en):
    return {"ko":re.sub(r"\s+\.", ".", ko),"en":en}

def S(i,z,sec,title,claim,bullets,talk,boundary,nxt,visual="text",cite=("ledger",),figure=None):
    if isinstance(claim,list):
        old_sec,old_title=sec,title
        old_bullets,old_talk,old_boundary,old_next=claim,bullets,talk,boundary
        old_visual,old_cite,old_figure=nxt,visual,cite
        if isinstance(old_figure,int):
            sec=P("증거 그림","Evidence figure")
            title=old_sec
            claim=old_title
            figure=old_figure
        else:
            sec=old_sec
            title=old_title
            claim=P(""," ")
            figure=None
        bullets,talk,boundary,nxt=old_bullets,old_talk,old_boundary,old_next
        visual=old_visual
        cite=old_cite if isinstance(old_cite,(tuple,list)) else ("ledger",)
    return {"id":i,"zoom":z,"section":sec,"title":title,"claim":claim,"bullets":bullets,
            "talk":talk,"boundary":boundary,"next":nxt,"visual":visual,"cite":list(cite),"figure":figure}

SLIDES = [
S("cover","Z0",P("관점","Overview"),P("HAT: 요청에서 실리콘까지","HAT: from request to silicon"),
  P("서빙 런타임이 실제로 선택한 일을 하드웨어 트윈으로 평가한다.","Evaluate runtime-selected work against a hardware twin."),
  [P("요청 · 커널 · 상태 · 자원을 하나의 추적 경로에 둔다.","Keep requests, kernels, state and resources on one trace."),P("L1/L2 근거를 분리하고 L3는 로드맵으로 남긴다.","Separate L1/L2 evidence and keep L3 on the roadmap.")],
  P("표지에서는 HAT의 중심 질문을 먼저 제시한다. 같은 모델 호출을 서로 다른 하드웨어 트윈에 넣었을 때 어떤 자원 경로가 바뀌고, 그 변화가 요청 지연과 메모리 상태까지 전파되는지 따라간다.","Open with HAT’s central question. Put the same model invocation against different hardware twins and follow which resource paths change, then whether those changes reach request latency and memory state."),
  P("이 덱은 구현 범위와 공개 가능한 근거를 설명한다. 모든 장치와 모델에서 보편 정확도를 보장한다고 주장하지 않는다.","This deck explains implementation scope and public evidence. It does not claim universal accuracy across devices and models."),
  P("먼저 런타임 선택을 하드웨어 모델과 함께 봐야 하는 이유부터 짚는다.","Start with why runtime choices and hardware costs must be modeled together."),
  "image:hero",("system","ledger")),
S("why","Z0",P("문제","Problem"),P("GPU를 바꿔도 서빙 동작은 고정되지 않는다.","Changing the GPU does not freeze serving behavior."),
  [P("배치와 KV 상주 상태가 다음 스텝의 일을 바꾼다.","Batching and KV residency change the next step’s work."),P("커널 시간은 요청 임계 경로의 일부다.","Kernel time is only part of a request’s critical path."),P("전송·스케줄링·동시성이 병목을 옮길 수 있다.","Transfers, scheduling and concurrency can move the bottleneck.")],
  P("세대가 바뀌면 계산 성능뿐 아니라 캐시, 대역폭, 인터커넥트와 메모리 티어도 달라진다. vLLM은 그 장치에 맞춰 요청을 다시 묶고 커널을 디스패치하므로, 고정 작업량에 고정 비용을 곱하는 방식은 실제 스텝과 어긋날 수 있다.","Across generations, compute, cache, bandwidth, interconnect and memory tiers change. vLLM also repacks requests and dispatches kernels for the target, so multiplying fixed work by fixed costs can miss the actual step."),
  P("작업 선택과 비용이 함께 바뀐다는 점은 일대일 실측 우월성을 뜻하지 않는다. 같은 트레이스와 분모를 고정한 비교가 별도로 필요하다.","Joint changes in work and cost do not establish an empirical win. A matched comparison must freeze the trace and denominator."),
  P("다음 장에서는 HAT이 무엇을 보존하고 무엇을 계산하는지 목표로 정리한다.","Next define what HAT preserves and what it calculates."),
  "text",("system","ledger")),
S("objectives","Z0",P("목표","Objectives"),P("같은 호출 의미를 보존하면서 다른 장치 비용을 시험한다.","Preserve invocation semantics while testing different device costs."),
  [P("호출 추적: 형상·자료형·연산·상태 경계.","Capture shapes, dtypes, operations and state boundaries."),P("자원 회계: 트윈의 계층·용량·대역폭 사용.","Account against the twin’s hierarchy, capacity and bandwidth."),P("검증: 예측·실측·수정 근거를 따로 기록.","Record predictions, observations and repairs separately.")],
  P("첫 목표는 런타임이 선택한 호출을 안정된 계약으로 남기는 것이다. 둘째는 장치 설명에서 서비스 비용을 도출하는 것이다. 셋째는 예측을 맞추는 과정과 독립 관측을 구분해 사후 수정을 블라인드 예측처럼 보이지 않게 하는 것이다.","First preserve runtime-selected calls as a stable contract. Second derive service cost from the hardware description. Third separate calibration from independent observation so a post-hoc repair is never presented as a blind prediction."),
  P("L1은 호출과 상태 보존, L2는 명시 자원에 대한 분석 비용이다. L3 사건 재생은 아직 목표 단계다.","L1 covers call and state accounting; L2 models cost against declared resources. L3 event replay remains future work."),
  P("이제 기존 도구들이 어디서 모델링을 멈추는지 아홉 축으로 본다.","Now compare where existing tools stop across nine axes."),
  "text",("system","ledger")),
S("comparison-work","Z1",P("비교 · 1/2","Comparison · 1/2"),P("첫 네 축은 입력부터 하드웨어 설명까지의 경계를 보여준다.","The first four axes locate the boundary from input to hardware description."),
  [P("독립 선행 도구 7개와 HAT을 비교한다.","Compare seven independent prior tools plus HAT."),P("rLLM-P/A는 같은 프로젝트의 서로 다른 설정이다.","rLLM-P/A are separate configurations of one project."),P("비교는 구조적 범위이며 공통 정확도 순위가 아니다.","This is a structural comparison, not a shared accuracy ranking.")],
  P("행마다 작업 입력, 스케줄링 위치, 장치 비용, 하드웨어 설명을 읽는다. Timeloop은 텐서/인덱스 workload와 mapping 탐색을 분석 비용 모델로 연결한다. SCALE-Sim은 layer/GEMM topology를 systolic array cycle 결과와 SRAM/DRAM trace로 푼다. rLLM-P/A는 같은 프로젝트의 serving 설정이다.","Read across work input, scheduling locus, device cost and hardware description. Timeloop connects tensor/index workloads and mapping search to analytical cost. SCALE-Sim models layer/GEMM topology on systolic arrays and reports cycles with SRAM/DRAM traces. rLLM-P/A are two serving configurations from one project."),
  P("이 표는 각 연구의 설정을 요약한다. 같은 하드웨어와 트레이스로 통제하지 않은 도구 간 정확도 순위는 만들지 않는다.","The table summarizes cited configurations. It does not rank tool accuracy without matched hardware and traces."),
  P("다음 장에서 나머지 다섯 축을 채운다.","The next slide completes the remaining five axes."),
  "table:compare-a",("ledger","accelsim","llmcompass","astrasim","vidur","rllm","timeloop","scalesim")),
S("comparison-boundaries","Z1",P("비교 · 2/2","Comparison · 2/2"),P("다섯 축은 상태와 검증이 어디까지 이어지는지 드러낸다.","Five axes show what state each model sees and how far validation reaches."),
  [P("7개 독립 선행 도구와 HAT을 비교한다.","Compare seven independent prior tools and HAT."),P("rLLM-P/A는 하나의 프로젝트에서 별도 행으로 보인다.","rLLM-P/A appear as separate rows from one project."),P("케이스 ID와 관측 창을 함께 묶어 검증한다.","Validation pairs case IDs with observation windows.")],
  P("GPU 캐시, 매핑 텐서, 네트워크 트래픽, serving batch, runtime cache, sequence page는 서로 다른 상태 추상화다. 호스트 경계와 검증 단위도 연구마다 다르다. HAT은 paired window/run을 기록하고 바꾼 변수를 twin 또는 kernel plan으로 남긴다.","GPU caches, mapped tensors, network traffic, serving batches, runtime caches and sequence pages are different state abstractions. Host boundaries and validation units also differ. HAT retains paired windows/runs and records the changed variable in the twin or kernel plan."),
  P("이 표는 모델 위치를 비교할 뿐, 다른 도구가 확장될 수 있음을 부정하지 않는다.","This locates model boundaries; it does not rule out extensions to other tools."),
  P("이 범위 차이를 염두에 두고 L1부터 L3까지 펼친다.","Keep these scope differences in mind as we move from L1 to L3."),
  "table:compare-b",("ledger","accelsim","llmcompass","astrasim","vidur","rllm","timeloop","scalesim")),
S("fidelity","Z1",P("증거 깊이","Evidence depth"),P("L1에서 호출을 맞추고 L2에서 비용을 계산하며 L3를 계획으로 둔다.","Reconcile calls at L1, model costs at L2 and reserve L3 for future replay."),
  [P("L1: 호출 수와 상태 바이트 보존.","L1: preserve invocation counts and state bytes."),P("L2: 트윈·커널 계획의 분석 비용.","L2: analytical costs from the twin and kernel plan."),P("L3: 사건·중첩·경합 재생은 계획 단계.","L3: event, overlap and contention replay is planned.")],
  P("퍼널은 후보를 좁히는 개념도다. L1에서는 호출과 상태가 같아야 하고, L2에서는 명시 자원 경로에서 비용을 계산하며, L3에서는 사건이 겹칠 때 대기·전송·실행의 인과를 재생해야 한다.","The funnel is conceptual. L1 requires call and state parity; L2 computes costs along explicit resource paths; L3 would replay causal relations among overlapping waits, transfers and execution."),
  P("폭은 측정된 통과율이나 후보 수를 나타내지 않는다.","Widths are not measured pass rates or candidate counts."),
  P("이제 vLLM에서 여덟 저장소로 이어지는 계약을 본다.","Now follow the contracts from vLLM to the eight repositories."),
  "image:funnel",("system","schema")),
S("architecture","Z1",P("아키텍처","Architecture"),P("vLLM 호출은 HATTorch를 거쳐 HAT 제품 계약에 연결된다.","vLLM calls pass through HATTorch into HAT product contracts."),
  [P("핵심 실행 경로: vLLM → HATTorch → HATIR.","Core execution path: vLLM → HATTorch → HATIR."),P("Schema·RP·Sequence가 트윈·자원·상태를 소유한다.","Schema, RP and Sequence own twin, resource and state contracts."),P("Plane은 결과를 읽고 Validation은 독립 검증한다.","Plane reads results; Validation owns independent checks.")],
  P("hat-system은 제품 간 계약을 고정하고 hat-schema 트윈과 HAT RP 회계가 같은 자원 상태를 해석한다. Plane 결과를 다시 읽을 때는 하나의 관측으로 다룬다. 여덟 저장소가 하나의 프로세스나 같은 소유권을 뜻하지는 않는다.","hat-system fixes cross-product contracts, while the twin and HAT RP accounting interpret one resource state. A Plane readback remains one observation. Eight repositories do not mean one process or one ownership boundary."),
  P("도식은 계약 흐름을 요약한다. 각 제품의 런타임 성숙도는 별도로 본다.","The diagram summarizes interfaces; runtime maturity must be checked per product."),
  P("다음은 vLLM V1의 네 OOT 표면이다.","Next are the four vLLM V1 OOT surfaces."),
  "diagram:architecture",("system","schema","hattorch","hatir_mla","rp","sequence","plane","validation")),
S("oot","Z1",P("vLLM V1 경로","vLLM V1 path"),P("API Server → EngineCore → Workers를 OOT 확장이 연결한다.","Out-of-tree extensions connect API Server → EngineCore → Workers."),
  [P("Platform · AttentionBackend · CustomOp.","Platform · AttentionBackend · CustomOp."),P("HatPolicySequenceKVConnector가 KV 상태 계약을 잇는다.","HatPolicySequenceKVConnector links the KV state contract."),P("post-install/import 훅이 HATTorch dispatch를 연결한다.","Post-install/import hooks connect HATTorch dispatch.")],
  P("API Server가 요청을 받고 EngineCore가 스텝을 편성하면 Workers가 연산을 호출한다. OOT는 코어를 포크하는 대신 네 접점에서 기능을 연결한다. 각 표면의 실제 호출자와 생명주기는 서로 다르다.","The API Server accepts requests, EngineCore schedules a step, and Workers invoke operations. OOT connects at four extension surfaces instead of forking the core. Callers and lifecycles differ by surface."),
  P("네 표면을 같은 플러그인 하나로 취급하지 않는다. 이는 pinned vLLM v0.26 경로 설명이다.","Do not collapse the four surfaces into one plugin type. This describes the pinned vLLM v0.26 path."),
  P("HATTorch는 GPU를 할당하지 않고 어떻게 호출을 포착하는지 본다.","Next, see how HATTorch captures calls without a GPU allocation."),
  "diagram:oot",("system","hattorch")),
S("capture","Z1",P("무가중치 캡처","Weightless capture"),P("PrivateUse1은 텐서 호출을 일대일로 포착한다.","PrivateUse1 captures tensor calls one-to-one."),
  [P("hat:0의 _WeightlessStorage는 GPU 페이로드를 할당하지 않는다.","_WeightlessStorage on hat:0 allocates no GPU payload."),P("HATIR 레지스트리의 기본 명세는 [[VDRegisteredOps]]개다.","The HATIR registry contains [[VDRegisteredOps]] built-in specs."),P("타일링은 트윈과 RPResourceState의 가용 자원을 사용한다.","Tiling uses the twin and available resources in RPResourceState.")],
  P("현행 경로는 PrivateUse1 위에서 shape, dtype과 뷰를 보존한다. DynamicTilingOptimizer가 자원 상태로 가능한 타일을 고르고, 사용자 커널은 @register_hatir_op으로 등록할 수 있다.","The current PrivateUse1 path preserves shape, dtype and views. DynamicTilingOptimizer selects feasible tiles from the resource state. Extensions register kernels through @register_hatir_op."),
  P("이전 Meta 커넥터 fixture는 축소 검증으로 보존한다.","The earlier Meta connector fixture remains a reduced validation case."),
  P("하드웨어 트윈이 비용 계산의 경계를 정한다.","The hardware twin defines the cost boundary."),
  "diagram:capture",("capture_v53","runtime_v53","fixture","ledger")),
S("twin","Z2",P("하드웨어 트윈","Hardware twin"),P(".hw가 용량·이동·처리율을 주고 누락 값은 추정하지 않는다.","The .hw file declares capacity, movement and throughput; missing values are not guessed."),
  [P("strict_zero_fallback=True는 조용한 폴백을 막는다.","strict_zero_fallback=True blocks silent fallback."),P("PCIe 세대 = min(card_max, negotiated).","PCIe generation = min(card_max, negotiated)."),P("트윈 검증과 비용 모델은 별도 계약이다.","Twin validation and cost modeling are separate contracts.")],
  P("트윈은 메모리 계층과 이동 경로, 용량, 대역폭, 스케줄러 수를 명시한다. strict_zero_fallback=True이면 필요한 값이 없을 때 기본값으로 통과하지 않는다. 보드 리졸버는 카드 최대와 호스트 협상 세대 중 낮은 값을 고른다.","The twin declares memory hierarchy, movement paths, capacity, bandwidth and scheduler count. With strict_zero_fallback=True, missing required data does not pass on a default. The board resolver selects the lower of card maximum and host-negotiated generation."),
  P("협상 세대는 링크 상한이지 payload 처리량 측정값은 아니다.","Negotiated generation is a link ceiling, not measured payload throughput."),
  P("이 트윈에서 영구 L2 풀을 계산한다.","Now compute the persistent L2 pool."),
  "diagram:twin",("schema","rp")),
S("l2-pool","Z2",P("영구 L2 풀","Persistent L2 pool"),P("L1 예약을 빼고 남은 L2만 타일 재사용 풀에 둔다.","Only L2 left after L1 reservations remains for tile reuse."),
  [P("L2_free = max(0, C_L2 − N_SM × scheds × C_L1).","L2_free = max(0, C_L2 − N_SM × scheds × C_L1)."),P("스트리밍 몫과 영구 타일 공간을 중복 계산하지 않는다.","Do not double-count streaming and persistent tile capacity.")],
  P("식은 선언된 L2에서 SM별 스케줄러의 L1 예약을 빼고 0에서 하한을 둔다. 남은 풀에 맞는 타일과 재사용이 있어야 HBM 이동을 줄인다.","The equation subtracts per-SM scheduler L1 reservations from declared L2 and clamps at zero. Tiles must fit and be reused in the remaining pool to reduce HBM traffic."),
  P("용량 식만으로 실제 캐시 적중률이 보장되지는 않는다.","Capacity alone does not guarantee physical cache hits."),
  P("이제 타일이 계층을 통과하며 만드는 MAC/MMA 비용을 본다.","Next, follow a tile through MAC/MMA cost levels."),
  "equation",("rp","schema")),
S("tile-pipeline","Z2",P("타일 비용 경로","Tile cost path"),P("D = A × B + C는 이동·재사용·점유의 합으로 비용을 만든다.","D = A × B + C incurs movement, reuse and occupancy costs."),
  [P("HBM → L2 → 이중버퍼 SMEM → 레지스터.","HBM → L2 → double-buffered SMEM → registers."),P("Tensor Core는 MMA, SIMT/SFU는 별도 계산.","Tensor Cores perform MMA; SIMT/SFU handle separate work."),P("타일이 커져 재사용이 늘어도 점유율은 줄 수 있다.","Larger tiles can improve reuse while reducing occupancy.")],
  P("HBM은 외부 데이터를 공급하고 L2는 여러 CTA가 다시 쓸 타일을 둔다. SM 안에서는 두 SMEM 버퍼를 번갈아 채우고 레지스터는 조각과 누산값을 보관한다. Tensor Core의 MMA와 SIMT/SFU의 softmax·exp2f는 별도 자원을 쓴다.","HBM supplies external data; L2 retains tiles reused across CTAs. Two SMEM buffers alternate, and registers hold fragments and accumulators. Tensor Core MMA and SIMT/SFU work such as softmax and exp2f consume distinct resources."),
  P("그림만으로 전송 지연이 모두 가려진다고 말할 수 없다.","The diagram does not establish that transfers are fully hidden."),
  P("MLA와 Fused MoE 빌더가 이 경로를 어떻게 계산하는지 본다.","Next, see how MLA and Fused MoE builders calculate this path."),
  "diagram:tile",("hatir_mla","hatir_moe")),
S("mla","Z2",P("MLA 비용 빌더","MLA cost builder"),P("latent-KV 타일을 query head 사이에서 재사용한다.","Reuse latent-KV tiles across query heads."),
  [P("mla.py가 L2·SMEM·레지스터 타일 계획을 만든다.","mla.py builds L2, SMEM and register tile plans."),P("double_buffer와 바깥 L2 타일 override를 구분한다.","Separate double_buffer from the outer L2 tile override."),P("rank/차원과 상태 바이트를 각각 확인한다.","Check rank/dimensions and state bytes separately.")],
  P("MLA builder는 latent KV를 여러 query head가 공유하는 경로를 표현한다. outer L2 tile과 double-buffered SMEM을 분리하고, QK MMA, SIMT softmax, SFU, PV 단계별로 자원을 산정한다.","The MLA builder represents latent KV shared across query heads. It separates the outer L2 tile from double-buffered SMEM and accounts for QK MMA, SIMT softmax, SFU and PV stages."),
  P("계획된 중첩 기회는 실측 완료를 뜻하지 않는다.","A planned overlap is not an observed measurement."),
  P("MoE는 라우팅 분포에 따라 expert 타일 방문 수가 달라진다.","MoE expert tile visits depend on routing."),
  "text",("hatir_mla","system")),
S("moe","Z2",P("Fused MoE 비용","Fused MoE cost"),P("라우팅·정렬·전문가 타일을 따라 데이터 의존 비용을 드러낸다.","Expose data-dependent costs through routing, alignment and expert tiles."),
  [P("source tile과 padded expert block을 코드 규칙에서 가져온다.","Take source tiles and padded expert blocks from code rules."),P("관측하지 않은 prefill 분포는 상한으로 둔다.","Treat unobserved prefill distributions as bounds."),P("per-expert 토큰 관측이 있으면 그 값으로 닫는다.","Use per-expert token observations when available.")],
  P("빌더는 라우팅과 expert alignment 뒤에 GEMM1, activation, GEMM2 단계를 구성한다. 전문가별 토큰 수가 관측되지 않으면 분포를 만들어내지 않고 pinned source의 패딩 상한을 쓴다.","The builder lays out GEMM1, activation and GEMM2 after routing and expert alignment. Without observed per-expert token counts, it does not invent a distribution; it uses the pinned source’s padding bound."),
  P("누락된 라우팅 입력은 정밀해 보이는 비용으로 바꾸지 않는다.","Missing routing inputs do not become false precision."),
  P("DeepEP도 전송 계약과 미지원 RDMA 비용을 나눠 닫는다.","DeepEP also separates transfer contracts from unsupported RDMA costs."),
  "text",("hatir_moe","hatir_deepep")),
S("deepep","Z2",P("DeepEP 경계","DeepEP boundary"),P("계약은 유도하고 미보정 외부 RDMA/IB 비용은 거부한다.","Derive the contract; reject uncalibrated external RDMA/IB cost."),
  [P("payload bytes·copy slots·metadata·topology를 닫는다.","Close payload bytes, copy slots, metadata and topology."),P("dispatch가 만들 metadata와 combine의 handle을 구분한다.","Separate dispatch metadata from the combine handle."),P("k_deep_ep는 DeepEPUnsupportedBoundary로 fail-closed한다.","k_deep_ep fails closed with DeepEPUnsupportedBoundary.")],
  P("derive_deep_ep_contract는 입력 형상과 설정에서 dispatch/combine payload, copy count, capacity slots, metadata, 참여 topology를 닫는다. 외부 deep_ep 커널과 RDMA/IB 계층 비용은 HAT 트윈에 표현되지 않으므로 k_deep_ep가 DeepEPUnsupportedBoundary를 일으킨다.","derive_deep_ep_contract closes dispatch/combine payload, copy count, capacity slots, metadata and topology from input shapes and settings. The external deep_ep kernel and RDMA/IB costs are not represented by the twin, so k_deep_ep raises DeepEPUnsupportedBoundary."),
  P("RDMA 실행 시간을 흉내 내지 않는다. 실행 가능한 L2 예제는 MLA와 MoE builder다.","No RDMA runtime is fabricated. Runnable L2 examples are the MLA and MoE builders."),
  P("다음은 호스트와 장치의 2-레인 시간 관계다.","Next is the two-lane host/device timing relation."),
  "diagram:deepep",("hatir_deepep",)),
S("host-lanes","Z2",P("호스트와 장치 두 레인","Host and device lanes"),P("다음 작업은 준비와 장치 가용 조건이 모두 끝난 뒤 시작한다.","The next task starts when preparation and device availability are both ready."),
  [P("Host V1의 여섯 단계를 분리 회계한다.","Account for six distinct Host V1 stages."),P("start B = max(ready B, free device).","start B = max(ready B, free device)."),P("합산 오차가 작아도 단계별 부호 상쇄를 점검한다.","Check substage sign cancellation even when total error is small.")],
  P("호스트 준비·스케줄링·런치와 장치 실행을 분리한다. B의 준비가 끝나도 A가 장치를 비우기 전에는 B를 시작할 수 없다. max-plus 시작점은 두 선행 조건 중 늦은 시점을 택한다.","Separate host preparation, scheduling and launch from device execution. B cannot start until A frees the device, even if B is ready. The max-plus start is the later dependency."),
  P("구간 길이는 개념적이다. 실제 대기는 timestamp receipt로 확인한다.","Intervals are schematic; verify actual waits with timestamp receipts."),
  P("다음은 세 lineage의 상태 표현이다.","Next are the state representations across lineages."),
  "diagram:host",("rp","sequence","validation")),
S("sequence-state","Z2",P("세 lineage의 상태","State across three lineages"),P("Dense GQA·Hybrid GDN+KV·MLA는 상태 공유 방식이 다르다.","Dense GQA, hybrid GDN+KV and MLA share state differently."),
  [P("3,264 B는 축소 fixture: 2×1,024 B FA + 1,216 B GDN.","3,264 B is a reduced fixture: 2×1,024 B FA + 1,216 B GDN."),P("DeepSeek MLA 576 dimensions = 512+64, TP rank 복제.","DeepSeek MLA’s 576 dimensions are 512+64, replicated per TP rank."),P("fixture를 실물 페이지 크기로 일반화하지 않는다.","Do not generalize the fixture to a physical page size.")],
  P("Dense GQA는 rank별 KV head를, Qwen hybrid는 KV와 GDN 상태 정렬을, DeepSeek MLA는 512 latent plus 64 rope dimensions를 가진다. 3,264 B는 두 Full-Attention 블록과 GDN payload를 합친 connector 테스트 입력이다.","Dense GQA has rank-local KV heads, hybrid Qwen aligns KV and GDN state, and DeepSeek MLA uses 512 latent plus 64 rope dimensions. The 3,264 B value is a connector-test input combining two Full-Attention blocks and GDN payload."),
  P("576은 차원 수이지 바이트 수가 아니다. 3,264 B는 실물 Qwen 페이지 수치가 아니다.","576 is a dimension count, not bytes. 3,264 B is not a physical Qwen page size."),
  P("상태를 tracker, 선점, spill 생명주기에 연결한다.","Connect state to tracking, preemption and spill."),
  "diagram:state",("system","fixture","sequence")),
S("lifecycle","Z2",P("상태 수명과 스필","State lifetime and spill"),P("참조 수·선점 순서·이동 방향을 분리해 기록한다.","Record references, preemption order and movement direction separately."),
  [P("RefCountedLiveBlockTracker로 생존 참조를 추적한다.","Track live references with RefCountedLiveBlockTracker."),P("LIFO 선점; PCIe pinned host_dram으로 spill/restore.","LIFO preemption; spill/restore through PCIe pinned host_dram."),P("tool_call_latency에서 외부 도구 대기를 분리한다.","Separate external-tool wait in tool_call_latency.")],
  P("블록 참조가 남아 있는 동안에는 live로 추적하고, 회수에는 LIFO 규칙을 적용한다. pinned host_dram을 통한 스필과 복원은 방향과 payload를 보존한다. 도구 호출이 있는 멀티턴 요청은 모델 생성과 외부 도구 대기 시간을 분리해야 한다.","Track a block as live while references remain, and apply LIFO for reclaim. Spill and restore through pinned host_dram preserve direction and payload. Multi-turn tool calls separate model generation from external-tool wait."),
  P("sequence 저장소 README는 일반 상태 제품과 실제 vLLM connector가 계획 단계라고 명시한다. 테스트/설계 범위를 실물 완료로 표현하지 않는다.","The sequence repository README marks general state and a real vLLM connector as planned; do not present test/design scope as a completed physical product."),
  P("다음은 256 GiB lazy-pool fixture의 정확한 의미다.","Next is the exact meaning of the 256 GiB lazy-pool fixture."),
  "image:tier",("sequence","rp","fixture")),
S("memory-tiers","Z2",P("확장 메모리 가설","Extended-memory hypothesis"),P("256 GiB는 128 GiB HBF + 128 GiB CXL 테스트 풀 선언이다.","256 GiB is a test-pool declaration: 128 GiB HBF plus 128 GiB CXL."),
  [P("초기화 시 0 B 선할당을 검사한다.","Check 0 B preallocation at initialization."),P("블록을 저장할 때만 실제 버퍼가 materialize된다.","Materialize buffers only when storing blocks."),P("byte-exact spill/restore round trip을 확인한다.","Check byte-exact spill/restore round trips.")],
  P("fixture는 두 on-demand tier의 선언 용량과 lazy initialization, round-trip 정확도를 검사한다. 이 값은 장비 탑재량이나 HBF 실측 대역폭을 뜻하지 않는다.","The fixture checks declared capacity, lazy initialization and round-trip fidelity for two on-demand tiers. It does not establish installed capacity or measured HBF bandwidth."),
  P("HBF/CXL 지연·수율은 실물 실리콘 계측이 아니다.","HBF/CXL latency and throughput are not physical measurements."),
  P("이제 Plane의 분석 탐색과 Validation gate를 본다.","Next, inspect Plane’s analytical exploration and the Validation gate."),
  "image:tier",("fixture","plane")),
S("dse","Z2",P("Plane DSE와 Validation","Plane DSE and Validation"),P("canonical_passthrough는 정준 결과를 한 번만 세고 동질 코호트를 지킨다.","canonical_passthrough counts one canonical result and protects homogeneous cohorts."),
  [P("Pareto 비교는 서로 비교 가능한 workload 안에서 한다.","Compare Pareto points within matched workloads."),P("56/60 FIXED는 별도 Stage B.1 audit tally다.","56/60 FIXED is a separate Stage B.1 audit tally."),P("Stage C CostLevel.L3 hat-replay는 로드맵이다.","Stage C CostLevel.L3 hat-replay is roadmap work.")],
  P("Plane은 twin과 kernel plan을 제출하고 정준 결과를 읽는다. Pareto 탐색은 서로 다른 workload를 합치지 않는다. Validation은 blind prediction, physical receipt와 post-repair 결과를 각기 다른 근거 등급으로 묶는다.","Plane submits the twin and kernel plan, then reads the canonical result. Pareto exploration does not combine different workloads. Validation keeps blind prediction, physical receipts and post-repair results at distinct evidence levels."),
  P("DSE frontier는 분석 결과이며 운영 workload 전반의 최적성을 보장하지 않는다.","A DSE frontier is analytical; it does not guarantee an optimum across production workloads."),
  P("이제 8개 figure에서 분모와 프로토콜을 확인한다.","Now inspect denominators and protocols across eight figures."),
  "diagram:dse",("plane","validation","ledger")),
S("fig1-cohort","Z3",P("Figure 1 · 코호트 분모","Figure 1 · cohort denominators"),P("V5.0의 64-case MAPE와 4xA100 회귀 gate는 분모가 다르다.","V5.0’s 64-case MAPE and 4xA100 regression gate use different denominators."),
  [P("Full48=[[VDCasesFullFortyEight]] = Direct OOT [[VDDirectOotCases]] + HTTP [[VDHttpCases]]; Window16=[[VDCasesWindowSixteen]].","Full48=[[VDCasesFullFortyEight]] = Direct OOT [[VDDirectOotCases]] + HTTP [[VDHttpCases]]; Window16=[[VDCasesWindowSixteen]]."),P("이 두 cohort 합계 [[VDCasesAll]]이 makespan MAPE 분모다.","These cohorts sum to [[VDCasesAll]], the makespan MAPE denominator."),P("Stage B.1 [[VDTransferCases]] cases와 4xA100 72-case KPI/case zero-bit gate는 별도다.","Stage B.1 [[VDTransferCases]] cases and the 4xA100 72-case KPI/case zero-bit gate are separate.")],
  P("Full48은 Direct OOT와 HTTP 사례를 합친 physical full-run cohort이고 Window16은 별도의 paired observation window다. Stage B.1 all_28은 transfer cases의 다른 실험 집단이다. 4xA100 regression은 KPI/case zero-bit parity만 검사해 파일 전체가 같다고 보증하지 않는다.","Full48 is the physical full-run cohort combining Direct OOT and HTTP cases; Window16 is a separate paired observation window. Stage B.1 all_28 is another transfer-case cohort. The 4xA100 regression checks KPI/case zero-bit parity only; it does not guarantee whole-file identity."),
  P("72를 MAPE 분모로 쓰거나 전체 파일이 byte-identical이라고 말하지 않는다.","Do not use 72 as the MAPE denominator or claim whole-file identity."),
  P("Figure 2는 물리 오차와 문헌 수치를 분리한다.","Figure 2 separates physical error from literature reports."),
  "chart:cohort",("ledger","validation"),1),
S("fig2-accuracy","Z3",P("Figure 2 · 정확도","Figure 2 · accuracy"),P("다른 workload와 metric은 별도 evidence lane에 둔다.","Different workloads and metrics stay in separate evidence lanes."),
  [P("HAT makespan MAPE: [[VDMakespanMapeAll]]% / [[VDCasesAll]] cases.","HAT makespan MAPE: [[VDMakespanMapeAll]]% / [[VDCasesAll]] cases."),P("rLLM-P TTFT/TPOT/throughput은 각기 다른 출력 지표다.","rLLM-P TTFT/TPOT/throughput are distinct output metrics."),P("동일 trace/hardware 전에는 win ratio를 주장하지 않는다.","Do not claim a win ratio without matched trace and hardware.")],
  P("물리 집단의 분모는 Full48 plus Window16이다. 문헌 쪽 rLLM-P 오차는 자체 평가를 인용하고 rLLM-A throughput은 H20 기준이다. 서로 다른 workload와 metric을 나누어 보여 주며, 한 논문의 오차로 다른 시스템을 나누지 않는다.","The physical denominator is Full48 plus Window16. The literature panel reports rLLM-P’s own evaluation and rLLM-A throughput on H20. Keep workloads and metrics separate; do not divide one paper’s error by another system’s error."),
  P("TTFT·TPOT·throughput·makespan label을 각 값에 붙여 둔다.","Keep TTFT, TPOT, throughput and makespan labels attached."),
  P("Figure 3는 protocol별 attribution WMAPE를 본다.","Figure 3 shows attribution WMAPE by protocol."),
  "chart:accuracy",("ledger",),2),
S("fig3-attribution","Z3",P("Figure 3 · attribution WMAPE","Figure 3 · attribution WMAPE"),P("관측 창과 회계 선택에 따라 보이는 host 작업이 달라진다.","Observation windows and accounting choices change visible host work."),
  [P("Full36 [[VDHostWmapeFullThirtySix]]%; Window16 [[VDHostWmapeWindowSixteen]]%.","Full36 [[VDHostWmapeFullThirtySix]]%; Window16 [[VDHostWmapeWindowSixteen]]%."),P("HTTP12 [[VDHostWmapeHttpTwelve]]%; host non-launch 별도 귀속.","HTTP12 [[VDHostWmapeHttpTwelve]]%; host non-launch work is separate."),P("부호 상쇄가 aggregate 안에 숨을 수 있다.","Sign cancellation can hide inside an aggregate.")],
  P("WMAPE는 지정된 host stage와 observation set의 pooled absolute error다. Full36, Window16, HTTP12는 서로 다른 관측 창과 호출 경로다. 하위 scheduler 오차가 aggregate보다 훨씬 클 수 있어 단계별 attribution을 함께 공개한다.","WMAPE is pooled absolute error over specified host stages and observations. Full36, Window16 and HTTP12 have different windows and call paths. A scheduler substage may have much larger error than the aggregate, so publish attribution by stage."),
  P("protocol-conditioned 값은 단일 leaderboard가 아니다.","Protocol-conditioned values are not one leaderboard."),
  P("Figure 4는 lineage state와 DSE frontier를 연결한다.","Figure 4 connects lineage state and DSE frontiers."),
  "chart:attribution",("ledger",),3),
S("fig4-lineage","Z3",P("Figure 4 · lineage와 DSE","Figure 4 · lineage and DSE"),P("상태 회계와 frontier는 workload lineage에 조건부다.","State accounting and frontiers are conditioned on workload lineage."),
  [P("[[VDLineageCount]] lineage; [[VDDsePoints]] design points.","[[VDLineageCount]] lineages; [[VDDsePoints]] design points."),P("[[VDDseComparableGroups]] comparable groups로 Pareto 조건을 제한한다.","[[VDDseComparableGroups]] comparable groups bound Pareto comparisons."),P("실측 [[VDDseMeasured]], A100 트윈 [[VDDseModeled]], HBF/LPX 가설 [[VDDseHypothesis]].","[[VDDseMeasured]] measured, [[VDDseModeled]] on the validated A100 twin, [[VDDseHypothesis]] HBF/LPX hypotheses.")],
  P("세 lineage의 상태 표현을 나누고 분석 DSE 점수와 비교 가능한 집단을 함께 표시한다. MLA rank/byte 같은 상태 변화와 하드웨어 선택은 별도의 축이다. Frontier는 같은 workload의 설계점 안에서만 해석한다.","Separate state representations across three lineages, then show analytical DSE points and comparable groups. State changes such as MLA rank/bytes and hardware choices are distinct axes. Interpret the frontier only within the same workload."),
  P("분석 frontier는 물리 성능 보증이 아니다.","An analytical frontier is not a physical performance guarantee."),
  P("Figure 5의 graph/eager pair를 본다.","Now inspect graph/eager pairs in Figure 5."),
  "chart:lineage",("ledger","dse_tiers"),4),
S("fig5-regimes","Z3",P("Figure 5 · graph와 eager","Figure 5 · graph and eager"),P("CUDAGraph와 eager는 각각 자기 cohort 안에서 비교한다.","Compare CUDAGraph and eager within their own cohorts."),
  [P("Graph off/on: [[VDGraphOff]]% / [[VDGraphOn]]%.","Graph off/on: [[VDGraphOff]]% / [[VDGraphOn]]%."),P("Eager off/on: [[VDEagerOff]]% / [[VDEagerOn]]%.","Eager off/on: [[VDEagerOff]]% / [[VDEagerOn]]%."),P("execution mode와 관측 창 label을 유지한다.","Keep execution-mode and observation-window labels.")],
  P("Graph pair는 Full48에서 concurrency C=[[VDHighLimit]]이고 eager C=[[VDLowLimit]]/[[VDNextLimit]]은 Window16에 속한다. execution mode와 관측 창을 분리해 읽고, 서로 다른 cohort의 오차를 한 효과로 합치지 않는다.","The graph pair uses Full48 at concurrency C=[[VDHighLimit]]; eager C=[[VDLowLimit]]/[[VDNextLimit]] belongs to Window16. Read execution mode and observation window separately; do not combine errors from different cohorts into one effect."),
  P("이는 cohort summaries이지 CUDAGraph의 보편 효과가 아니다.","These are cohort summaries, not universal CUDAGraph effects."),
  P("Figure 6은 MLA rank와 joint intervention을 본다.","Figure 6 covers MLA rank and joint intervention."),
  "chart:regimes",("ledger",),5),
S("fig6-intervention","Z3",P("Figure 6 · MLA rank과 intervention","Figure 6 · MLA rank and intervention"),P("rank 선택과 bridge/kernel 공동 변화는 서로 다른 크기를 바꾼다.","Rank choice and a joint bridge/kernel change affect different quantities."),
  [P("MLA rank [[VDMlaRankBase]] → [[VDMlaRankVariant]].","MLA rank [[VDMlaRankBase]] → [[VDMlaRankVariant]]."),P("state bytes [[VDMlaBytesBase]] → [[VDMlaBytesVariant]] ([[VDMlaBytesReduction]]% reduction).","State bytes [[VDMlaBytesBase]] → [[VDMlaBytesVariant]] ([[VDMlaBytesReduction]]% reduction)."),P("12/02-A1은 staged SMEM [[VDPilotSmem]] B와 bridge latency를 함께 바꿔 +[[VDPilotDelta]] ms다.","12/02-A1 jointly changes staged SMEM [[VDPilotSmem]] B and bridge latency, yielding +[[VDPilotDelta]] ms.")],
  P("MLA rank/byte pair is a source-bound model variation. The 12/02-A1 pilot changes bridge block latency and staged shared memory together, moving simulated makespan from baseline to joint configuration. Both settings changed, so this is not a physical GPU result or a single-variable effect.","MLA rank/byte values are a source-bound model variation. The 12/02-A1 pilot jointly changes bridge block latency and staged shared memory, moving simulated makespan from baseline to the joint configuration. Since both settings changed, this is not a physical GPU result or a single-variable effect."),
  P("+[[VDPilotDelta]] ms를 SMEM alone에 귀속하지 않는다.","Do not attribute +[[VDPilotDelta]] ms to SMEM alone."),
  P("Figure 7은 Stage B.1 repair와 regression gate를 분리한다.","Figure 7 separates Stage B.1 repair from the regression gate."),
  "chart:intervention",("ledger","plane"),6),
S("fig7-stage","Z3",P("Figure 7 · Stage B Complete","Figure 7 · Stage B Complete"),P("세 assembly × 세 lineage의 observed/unobserved cell을 함께 남긴다.","Show observed/unobserved cells across three assemblies and three lineages."),
  [P("3×3 matrix의 7 observed cells는 n=4이며, A100/H100 single-device Qwen은 unobserved.","The 3×3 matrix has seven observed cells at n=4; single-device A100/H100 Qwen is unobserved."),P("all_28 aggregate makespan MAPE: v5.1 [[VDBlindSpan]]% → v5.2 [[VDRepairSpan]]%.","all_28 aggregate makespan MAPE: v5.1 [[VDBlindSpan]]% → v5.2 [[VDRepairSpan]]%."),P("별도 audit tally: [[VDClosureFixed]] FIXED / [[VDClosurePartial]] PARTIAL / [[VDClosureOpen]] OPEN.","Separate audit tally: [[VDClosureFixed]] FIXED / [[VDClosurePartial]] PARTIAL / [[VDClosureOpen]] OPEN.")],
  P("행은 1×A100, 1×H100, 4×L40S assembly이고 열은 DeepSeek, Llama, Qwen lineage다. 7 observed cell에 각각 4 case가 들어가며 A100/H100 single-device Qwen cell은 unobserved다. v5.1은 preregistered blind lock이고 v5.2는 physical observation 뒤의 repair다. 56/2/2는 60개 audit item tally다.","Rows are 1×A100, 1×H100 and 4×L40S assemblies; columns are DeepSeek, Llama and Qwen lineages. Each of seven observed cells has four cases; A100/H100 single-device Qwen cells are unobserved. v5.1 is the preregistered blind lock; v5.2 is a post-observation physical repair. 56/2/2 is a separate tally of 60 audit items."),
  P("Post-hoc repair is not independent holdout accuracy. HBM diagnostics use separate denominators.","Post-hoc repair is not independent holdout accuracy. HBM diagnostics use separate denominators."),
  P("Figure 8 keeps PCIe spill separate from HBM diagnostics.","Figure 8 keeps PCIe spill separate from HBM diagnostics."),
  "chart:stage-b1",("ledger","plane","validation"),7),
S("fig8-pcie","Z3",P("Figure 8 · PCIe와 HBM","Figure 8 · PCIe and HBM"),P("방향별 PCIe 관측과 공식/진단 Live HBM 정의를 나눠 둔다.","Separate directional PCIe observations from official/diagnostic Live HBM definitions."),
  [P("[[VDSpillCases]] cases / [[VDSpillDirections]] directions; spill MAPE [[VDBlindSpill]]% → [[VDRepairSpill]]%.","[[VDSpillCases]] cases / [[VDSpillDirections]] directions; spill MAPE [[VDBlindSpill]]% → [[VDRepairSpill]]%."),P("H100 D2H [[VDSpillLow]]–[[VDSpillHigh]] and H2D [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s; Gen4×16 line rate [[VDLineRate]] GB/s.","H100 D2H [[VDSpillLow]]–[[VDSpillHigh]] and H2D [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s; Gen4×16 line rate [[VDLineRate]] GB/s."),P("Official Live HBM [[VDBlindHbm]]%→[[VDRepairHbm]]%; orphan [[VDOrphanAll]]%/[[VDOrphanHopper]]%, vLLM-only [[VDProcessAll]]%/[[VDProcessHopper]]% (all/H100).","Official Live HBM [[VDBlindHbm]]%→[[VDRepairHbm]]%; orphan [[VDOrphanAll]]%/[[VDOrphanHopper]]%, vLLM-only [[VDProcessAll]]%/[[VDProcessHopper]]% (all/H100).")],
  P("D2H/H2D payload rate는 assembly와 block size별로 측정하고 31.508 GB/s Gen4×16 ceiling과 따로 비교한다. Official Live HBM은 startup occupancy를 포함한다. orphan-profiler와 vLLM-only diagnostics는 H100 observations만 교체하고 all-case mean을 다시 계산한다.","D2H/H2D payload rates are measured by assembly and block size, then compared separately with the 31.508 GB/s Gen4×16 ceiling. Official Live HBM includes startup occupancy. Orphan-profiler and vLLM-only diagnostics replace only H100 observations and recompute all-case means."),
  P("A PCIe payload result does not calibrate HBF. Keep official and diagnostic HBM denominators side by side.","A PCIe payload result does not calibrate HBF. Keep official and diagnostic HBM denominators side by side."),
  P("마지막으로 오늘의 claim ceiling과 다음 실험을 요약한다.","Finally, summarize today’s claim ceiling and the next experiment."),
  "chart:pcie",("ledger","plane"),8),
S("regression-scope","Z3",P("회귀 분모 분리","Regression denominators"),P("64-case accuracy와 4xA100 72-case bit regression은 다른 질문에 답한다.","64-case accuracy and 72-case bit regression answer different questions."),
  [P("64 paired cases: Full48 + Window16; MAPE [[VDMakespanMapeAll]]%.","64 paired cases: Full48 + Window16; MAPE [[VDMakespanMapeAll]]%."),P("4xA100 canonical 72 cases: KPI/case zero-bit sections only.","4xA100 canonical 72 cases: KPI/case zero-bit sections only."),P("Full-file exact match를 주장하지 않는다.","Do not claim whole-file exact match.")],
  P("최종 상태를 말하기 전에 두 집단을 다시 분리한다. 64건은 physical accuracy 집단이다. 4xA100 72건은 선택된 정준 회귀 구간의 bit parity다. 두 결과는 서로 보완하지만 같은 검증으로 합쳐질 수 없다.","Before stating the result, separate the populations again. Sixty-four cases form the physical accuracy set. The 4xA100 seventy-two-case gate checks bit parity in selected canonical regression sections. They complement each other but cannot be merged into one validation."),
  P("2.04% MAPE를 4xA100 72-case gate에 배정하지 않는다.","Do not assign 2.04% MAPE to the 4xA100 72-case gate."),
  P("마지막 장에서 남은 한계와 Stage C를 본다.","The final slide covers remaining limits and Stage C."),
  "text",("ledger","validation")),
S("limits","Z3",P("한계와 청사진","Limits and roadmap"),P("오늘은 호출·상태 보존과 L2 비용을 말하고 L3를 약속하지 않는다.","Today covers call/state accounting and L2 cost; it does not promise L3."),
  [P("미관측 GPU/model 조합은 미관측으로 둔다.","Keep unobserved GPU/model cells marked unobserved."),P("외부 DeepEP RDMA/IB 비용은 fail-closed.","External DeepEP RDMA/IB cost fails closed."),P("Stage C는 CostLevel.L3 hat-replay와 인과 검증 계획이다.","Stage C plans CostLevel.L3 hat-replay and causal validation.")],
  P("Stage B.1의 post-hoc 수리는 blind prediction이 아니다. HBF/CXL fixture는 실물 사양이 아니고, DeepEP 외부 커널은 보정되지 않은 비용을 내지 않는다. 다음 단계는 frozen prediction과 전체 실행 receipt를 보존해 L3의 대기·전송·중첩을 확인하는 것이다.","Stage B.1 post-hoc repair is not a blind prediction. HBF/CXL fixtures are not product specifications, and DeepEP’s external kernel emits no uncalibrated cost. Next, preserve frozen predictions and full run receipts to test L3 waits, transfers and overlap."),
  P("미관측 조합, 실제 CXL/HBF 지연, 멀티노드 RDMA, L3 사건 재생은 열려 있다.","Unobserved cells, physical CXL/HBF latency, multi-node RDMA and L3 replay remain open."),
  P("HAT의 검증 가능한 제안으로 마무리한다.","Close with HAT’s verifiable proposal."),
  "text",("system","plane","validation","hatir_deepep")),
S("closing","Z3",P("요약","Takeaways"),P("실행 의미를 보존하고 증거 수준을 분리한 다음 인과를 검증한다.","Preserve execution semantics, separate evidence levels and then test causality."),
  [P("실제 vLLM 호출을 트윈 경로에 연결한다.","Connect vLLM calls to the twin path."),P("측정·진단·회귀 분모를 분리한다.","Separate measurement, diagnostic and regression denominators."),P("L3 비용은 사건 근거가 생길 때까지 보류한다.","Hold L3 cost until event evidence exists.")],
  P("HAT의 제안은 GPU 수치 하나가 아니라 호출·트윈·상태·검증을 같은 추적 경로에 배치하는 것이다. 공개 지표에는 분모와 출처가 붙고 사후 수정은 blind 결과와 분리된다. 이것이 다음 matched study와 L3 replay의 기준이다.","HAT’s proposal is to place calls, twin, state and validation on one trace, not to offer a single GPU number. Public metrics carry denominators and sources; post-hoc repairs stay separate from blind results. That is the baseline for matched studies and L3 replay."),
  P("이 덱은 승인된 public-safe 지표와 pinned code contracts만 요약하며 새 실측을 주장하지 않는다.","This deck summarizes public-safe metrics and pinned code contracts; it introduces no new measurement."),
  P("발표를 마치고 질문을 받는다.","End and invite questions."),
  "text",("ledger","system","validation")),
]


SLIDE_OVERRIDES = {
 "fig1-cohort":{
  "claim":P("오차 평가, Stage B.1 하드웨어 전이, 정준 회귀는 서로 다른 집단을 쓴다.","The 64-case MAPE cohort, Stage B.1 cases and 4xA100 regression gate have separate denominators."),
  "bullets":[P("Full48=[[VDCasesFullFortyEight]] = Direct OOT [[VDDirectOotCases]] + HTTP [[VDHttpCases]]; Window16=[[VDCasesWindowSixteen]]; total [[VDCasesAll]].","Full48=[[VDCasesFullFortyEight]] = Direct OOT [[VDDirectOotCases]] + HTTP [[VDHttpCases]]; Window16=[[VDCasesWindowSixteen]]; total [[VDCasesAll]]."),P("Stage B.1은 별도 물리 전이 케이스 [[VDTransferCases]]건이다.","Stage B.1 uses [[VDTransferCases]] transfer cases, a separate physical cohort."),P("4×A100 72케이스 회귀는 KPI와 케이스 구간의 비트 일치를 확인한다.","The 4xA100 72-case regression checks KPI/case zero-bit sections only.")],
  "talk":P("Full48에는 직접 OOT와 HTTP 계측이 들어 있다. Window16까지 합친 [[VDCasesAll]]건의 makespan MAPE는 [[VDMakespanMapeAll]]%다. 별도 72케이스의 회귀 검사는 KPI와 케이스 결과를 이전 정준 실행과 대조한다.","Full48 combines Direct OOT and HTTP runs, while Window16 is a paired observation window. The [[VDMakespanMapeAll]]% makespan MAPE uses those [[VDCasesAll]] physical cases. Stage B.1 has its own all_28 slice; the 72-case 4xA100 regression checks only canonical KPI/case sections."),
  "boundary":P("72-case regression은 MAPE 분모가 아니며 whole-file exact match도 아니다.","The 72-case regression is not the MAPE denominator and does not assert whole-file identity."),
 },
 "fig5-regimes":{
  "claim":P("두 쌍 모두 Full48의 동시성 C=[[VDHighLimit]]에서 prefix 캐싱을 비교한다.","Both pairs compare prefix caching within Full48 at concurrency C=[[VDHighLimit]]."),
  "bullets":[P("Graph off/on: [[VDGraphOff]]% / [[VDGraphOn]]%.","Graph off/on: [[VDGraphOff]]% / [[VDGraphOn]]%."),P("Eager off/on: [[VDEagerOff]]% / [[VDEagerOn]]%.","Eager off/on: [[VDEagerOff]]% / [[VDEagerOn]]%."),P("C=[[VDHighLimit]]은 동시 요청 수이지 64-case MAPE 분모가 아니다.","C=[[VDHighLimit]] is concurrency, not the 64-case MAPE denominator.")],
  "talk":P("Graph-off/on pair와 eager-off/on pair는 각각 자기 cohort에서 읽는다. Eager C=[[VDLowLimit]]과 C=[[VDNextLimit]] 행은 Window16이고, 다른 rows는 Full48이다. Execution mode와 observation window를 떼어내지 않는다.","Read the graph-off/on pair and eager-off/on pair within their own cohorts. Eager C=[[VDLowLimit]] and C=[[VDNextLimit]] rows use Window16; other rows use Full48. Keep execution mode attached to its observation window."),
 },
 "fig6-intervention":{
  "claim":P("MLA state change와 A1 bridge/kernel intervention은 다른 종류의 값이다.","MLA state changes and the A1 bridge/kernel intervention are different quantities."),
  "bullets":[P("MLA rank [[VDMlaRankBase]]→[[VDMlaRankVariant]]; bytes [[VDMlaBytesBase]]→[[VDMlaBytesVariant]].","MLA rank [[VDMlaRankBase]]→[[VDMlaRankVariant]]; bytes [[VDMlaBytesBase]]→[[VDMlaBytesVariant]]."),P("A1 changes bridge latency and [[VDPilotSmem]] B staged SMEM together.","A1 changes bridge latency and [[VDPilotSmem]] B staged SMEM together."),P("Combined simulated makespan delta: +[[VDPilotDelta]] ms; not physical.","Combined simulated makespan delta: +[[VDPilotDelta]] ms; not physical.")],
  "talk":P("MLA 표의 바이트 수는 모델에서 선택한 rank에 따라 달라진다. 12/02-A1에서 비교한 값은 시뮬레이션 실행 시간이다. 브리지 블록 지연과 staged SMEM을 함께 바꿨으므로 기준 실행과의 차이에는 두 변경의 효과가 함께 들어 있다.","The MLA byte counts follow from the rank in the model. In the 12/02-A1 simulation, the bridge block latency and staged shared memory changed together. The difference in makespan from the baseline therefore measures their combined effect."),
 },
 "fig7-stage":{
  "claim":P("Stage B Complete는 동일 실측에서 세 예측 버전의 오차를 비교한다.","Stage B Complete compares three prediction versions on the same observations."),
  "bullets":[P("[[VDTransferCases]]건: v5.1 [[VDBlindSpan]]% → v5.2 [[VDRepairSpan]]% → v5.3 [[VDFinalSpan]]% (makespan MAPE).","[[VDTransferCases]] cases: v5.1 [[VDBlindSpan]]% → v5.2 [[VDRepairSpan]]% → v5.3 [[VDFinalSpan]]% (makespan MAPE)."),P("v5.3 Dev12 평균 WMAPE [[VDFinalDev]]%, Host6 통합 WMAPE [[VDFinalHost]]%.","v5.3 mean Dev12 WMAPE [[VDFinalDev]]%, pooled Host6 WMAPE [[VDFinalHost]]%."),P("잔여 부호 상쇄 [[VDFinalCancel]]/[[VDTransferCases]]건.","Residual sign cancellation: [[VDFinalCancel]]/[[VDTransferCases]] cases.")],
  "talk":P("표는 동일한 관측 셀에서 v5.1과 v5.2를 비교한다. v5.1만 블라인드 예측이며 v5.2 및 v5.3은 실측 후 물리 수리다. Phase 3 감사 [[VDPhaseThreeFixed]]/[[VDHistoricalAuditItems]]에서 Stage B.1 [[VDClosureFixed]]/[[VDHistoricalAuditItems]]로 바뀌었다. Pre-Stage-C는 기존 해결 [[VDPreStageFixed]]건과 신규 [[VDPreStageNew]]건을 구분한다. 총 [[VDPreStageTotal]]건 중 [[VDPreStageTarget]]건 해결은 PSC-A1 확인을 기다리는 수리 목표다.","The matrix shows v5.1 and v5.2 on the observed cells. v5.1 was blind. v5.2 and v5.3 revised the physics after observation. The audit advanced from [[VDPhaseThreeFixed]]/[[VDHistoricalAuditItems]] in Phase 3 to [[VDClosureFixed]]/[[VDHistoricalAuditItems]] in Stage B.1. Pre-Stage-C records [[VDPreStageFixed]] historical fixes and [[VDPreStageNew]] new findings. The target of [[VDPreStageTarget]] out of [[VDPreStageTotal]] awaits PSC-A1 verification."),
  "boundary":P("표는 v5.1과 v5.2의 셀별 오차를 보존한다.","The matrix preserves v5.1 and v5.2 cell-level errors."),
  "visual":"matrix:stage-b1",
  "cite":["ledger","plane","stage_v53"],
 },
 "fig8-pcie":{
  "claim":P("spill 방향률과 official/diagnostic Live HBM은 별도 측정 정의다.","Directional spill rates and official/diagnostic Live HBM are separate measurement definitions."),
  "bullets":[P("v5.3, [[VDSpillCases]] cases: mean APE [[VDFinalSpill]]% spill / [[VDFinalRestore]]% restore.","v5.3, [[VDSpillCases]] cases: mean APE [[VDFinalSpill]]% spill / [[VDFinalRestore]]% restore."),P("D2H [[VDSpillLow]]–[[VDSpillHigh]], H2D [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s; line ceiling [[VDLineRate]].","D2H [[VDSpillLow]]–[[VDSpillHigh]], H2D [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s; line ceiling [[VDLineRate]]."),P("Official HBM [[VDBlindHbm]]→[[VDRepairHbm]]%; diagnostics orphan [[VDOrphanAll]]/[[VDOrphanHopper]], vLLM-only [[VDProcessAll]]/[[VDProcessHopper]]%.","Official HBM [[VDBlindHbm]]→[[VDRepairHbm]]%; diagnostics orphan [[VDOrphanAll]]/[[VDOrphanHopper]], vLLM-only [[VDProcessAll]]/[[VDProcessHopper]]%.")],
  "talk":P("스필 12건에서 전송 방향을 나누면 관측값은 24개다. 관측한 페이로드 처리량을 Gen4 x16의 선로 상한과 비교한다. 공식 Live HBM에는 기동 시점의 점유량도 들어간다. 두 진단에서는 H100의 관측값만 교체한 뒤 전체 오차를 다시 계산한다. 하나는 고아 프로파일러의 초과 점유분을 빼고 다른 하나는 vLLM 프로세스의 점유량만 센다.","Twelve spill cases contribute twenty-four directional observations. Compare payload throughput with the Gen4 x16 ceiling; they are not identical. Official Live HBM retains startup occupancy. Orphan-profiler and vLLM-only diagnostics replace H100 values and recompute all-case errors."),
  "boundary":P("PCIe payload는 HBF latency를 보정하지 않는다.","PCIe payload does not calibrate HBF latency."),
  "cite":["ledger","plane","stage_v53"],
 },
}
for _slide in SLIDES:
    if _slide["id"] in SLIDE_OVERRIDES:
        _slide.update(SLIDE_OVERRIDES[_slide["id"]])

# Each evidence plate uses the same public figure as the webbook and print edition.
PLATES = [
 [
  [
   "오차·전이·회귀의 세 분모",
   "Three evidence populations"
  ],
  [
   "Full48과 Window16이 물리 오차 코퍼스를 이룬다.",
   "Full48 and Window16 make up the physical error corpus."
  ],
  [
   "Full48은 직접 OOT 계측 [[VDDirectOotCases]]건과 HTTP 관측 [[VDHttpCases]]건으로 나뉜다. Stage B.1은 별도의 전이 실측 [[VDTransferCases]]건이다.",
   "Full48 includes [[VDDirectOotCases]] direct OOT runs and [[VDHttpCases]] HTTP observations. Stage B.1 contributes a separate transfer cohort of [[VDTransferCases]] cases."
  ],
  [
   "72케이스 정준 회귀의 판정 대상은 KPI와 케이스 구간이다.",
   "The 72-case canonical regression checks bit parity of KPI and case sections."
  ]
 ],
 [
  [
   "서빙 지표별 물리 예측 오차",
   "Physical prediction error by observable"
  ],
  [
   "총시간과 첫 토큰은 같은 실행에서도 다른 오차를 보인다.",
   "A run can have a well-predicted makespan and a poorly predicted first token."
  ],
  [
   "일곱 막대는 makespan의 전체·Full48·Window16 집계와 TTFT, TPOT, Live HBM, 예약 HBM이다. 각 막대는 자신의 관측값을 분모로 쓴다.",
   "The seven bars show whole-corpus and partitioned makespan, TTFT, TPOT, live HBM and reserved HBM. Each bar uses its own physical observable as the denominator."
  ],
  [
   "정확도 지표로 장비의 절대 속도를 비교할 수는 없다.",
   "Prediction agreement alone does not rank hardware speed."
  ]
 ],
 [
  [
   "호스트와 장치의 귀속 오차",
   "Host and device attribution"
  ],
  [
   "단계별 오차는 짧은 스케줄러 작업에도 남는다.",
   "Stage errors can persist even for a short host scheduler phase."
  ],
  [
   "Window16의 스케줄러 WMAPE와 여섯 호스트 단계의 합계 오차를 나란히 본다. Full36 직접 계측과 HTTP12 프록시의 관측 방식도 서로 다르다.",
   "Compare scheduler WMAPE with the six-stage host total in Window16. The Full36 direct and HTTP12 proxy cohorts use different observation protocols."
  ],
  [
   "장치 PMU 점유율과 커널 시간은 서로 다른 관측량이다.",
   "Device PMU shares and kernel durations measure different quantities."
  ]
 ],
 [
  [
   "계보 실행과 설계 공간",
   "Lineage execution and design space"
  ],
  [
   "한 계보에서 경로가 실행되는 것과 설계점의 성능을 측정하는 것은 별개다.",
   "Exercising a lineage and measuring a candidate machine answer different questions."
  ],
  [
   "왼쪽은 정준 경로를 거친 계보와 케이스를 센다. 오른쪽은 트윈이 평가한 설계점과 동일한 부하로 비교 가능한 그룹을 센다.",
   "The left panel counts lineages and executions through the canonical path. The right counts analytical design points and groups matched on workload."
  ],
  [
   "Pareto 비교는 같은 프롬프트·도착·세션 집합 안에서 성립한다.",
   "Compare Pareto dominance within matching prompts, arrivals and session populations."
  ]
 ],
 [
  [
   "실행 모드와 prefix 캐싱",
   "Execution mode and prefix caching"
  ],
  [
   "같은 동시성에서 캐싱을 켜도 두 모드의 오차가 같은 방향으로 움직이지 않는다.",
   "At matched concurrency, prefix caching moves graph and eager errors in different directions."
  ],
  [
   "Full48의 C=[[VDHighLimit]]에서 graph와 eager를 각각 캐싱 off/on으로 나눴다. y축은 각 셀의 makespan MAPE이며 캐싱 자체의 속도 향상률과 구분한다.",
   "Both pairs are Full48 at C=[[VDHighLimit]]. Within each mode, compare caching off and on. The vertical axis is makespan MAPE within that cell."
  ],
  [
   "정책 효과를 재려면 원시 실행 시간과 제공 부하도 함께 비교해야 한다.",
   "A policy effect requires matched offered work and a comparison of raw serving times."
  ]
 ],
 [
  [
   "MLA 상태와 공동 설계 민감도",
   "MLA state and joint design sensitivity"
  ],
  [
   "매개변수 변경이 실제로 바꾼 자원을 추적한다.",
   "Trace the resource that actually changes under an intervention."
  ],
  [
   "MLA latent rank를 바꾸면 토큰당 상태 바이트가 바뀐다. 12/02-A1에서는 브리지 지연과 SMEM을 함께 바꿔 makespan이 [[VDPilotDelta]] ms 늘었다.",
   "Changing MLA latent rank changes state bytes per token. In the 12/02-A1 pilot, a joint bridge and SMEM change increased simulated makespan by [[VDPilotDelta]] ms."
  ],
  [
   "두 요소 각각의 기여도에는 단일 변경 실험이 필요하다.",
   "Isolating each contribution requires single-intervention cells."
  ]
 ],
 [
  [
   "하드웨어 세대와 계보별 전이",
   "Transfer across assemblies and lineages"
  ],
  [
   "각 셀은 동일 케이스의 v5.1과 v5.2 makespan MAPE를 비교한다.",
   "Each cell compares v5.1 and v5.2 makespan MAPE on the same observed cases."
  ],
  [
   "1×A100과 1×H100의 Qwen3.6 셀은 미관측이다. 색은 사후 수정의 오차를, 셀의 두 수치는 블라인드 예측과 사후 수정을 차례로 표시한다.",
   "Single-A100 and single-H100 Qwen3.6 cells are unobserved. Color encodes repaired error. The pair of printed values retains the blind prediction for comparison."
  ],
  [
   "v5.2와 v5.3은 관측 후 수리했다. v5.3의 집계는 그림 아래에 표시한다.",
   "Only v5.1 tests blind transfer. The footer reports the v5.3 reevaluation."
  ]
 ],
 [
  [
   "PCIe 전송과 HBM의 관측 범위",
   "PCIe transfer and HBM observation scope"
  ],
  [
   "호스트가 협상한 링크와 HBM의 시작 점유량은 서로 다른 측정 경계다.",
   "The negotiated host link and startup HBM occupancy define different measurement boundaries."
  ],
  [
   "왼쪽은 전송 오차, 가운데는 D2H·H2D 페이로드 전송률과 선로 상한을 보여준다. 오른쪽은 공식 Live HBM과 H100 시작 점유량을 다시 정의한 진단값이다.",
   "Read transfer error on the left and directional payload rates against line rate in the middle. On the right, compare official live HBM with diagnostics that redefine startup occupancy on H100."
  ],
  [
   "PCIe 호스트 스필 실측으로는 HBF 접근 시간을 보정할 수 없다.",
   "PCIe host-spill observations do not calibrate HBF access time."
  ]
 ],
 [
  [
   "차세대 랙 여섯 종의 전력 Pareto",
   "Power-Pareto of six next-generation racks"
  ],
  [
   "결합 뷰의 최고 전성비는 AWS zHBM 4×3의 [[VDParetoAwsFourByThreeCombEff]] tokens/s/W이고, [[VDParetoSlaBand]] tokens/s/user 이상은 LPX만 닿는다.",
   "AWS zHBM 4×3 tops the combined view at [[VDParetoAwsFourByThreeCombEff]] tokens/s/W, and only LPX reaches [[VDParetoSlaBand]] tokens/s/user."
  ],
  [
   "DeepSeek-V4-Pro를 ISL [[VDParetoIslK]]K, OSL [[VDParetoOslK]]K, prefix 적중 [[VDParetoPrefixHit]]%로 서빙하는 [[VDParetoEvaluated]]개 운영점 가운데 [[VDParetoValid]]개가 용량 검사를 통과했다. 점선은 사용자당 속도와 와트당 처리량을 함께 최대화하는 전역 프런티어 [[VDParetoFrontierPoints]]개 기록이고, 라벨은 설계별 최고 tokens/s/W다. LPX는 [[VDParetoSlaUser]] tokens/s/user에서 [[VDParetoSlaEff]] tokens/s/W로 가장 빠르지만 결합 효율은 AWS 4×3보다 [[VDParetoLpxGapComb]]배 낮다.",
   "Of [[VDParetoEvaluated]] operating points serving DeepSeek-V4-Pro at ISL [[VDParetoIslK]]K, OSL [[VDParetoOslK]]K and a [[VDParetoPrefixHit]]% prefix hit, [[VDParetoValid]] pass the capacity check. The dashed line holds the [[VDParetoFrontierPoints]] records of the global frontier that maximizes per-user speed and tokens per watt together; labels mark each design's best tokens/s/W. LPX is fastest, at [[VDParetoSlaUser]] tokens/s/user and [[VDParetoSlaEff]] tokens/s/W, but its combined efficiency trails AWS 4×3 by [[VDParetoLpxGapComb]]×."
  ],
  [
   "선언 트윈에 대한 무보정 분석 예측이며 실리콘 실측이 아니다. Stage B 오차는 이 예측의 오차 범위가 아니다.",
   "This is an uncalibrated analytical prediction on declared twins, not a silicon measurement; Stage B errors are not its error band."
  ]
 ]
]
PUBLIC_CHART_TITLES = {i: P(*row[0]) for i, row in enumerate(PLATES, 1)}
EVIDENCE_SLIDES = []
for number, (title, claim, note, boundary) in enumerate(PLATES, 1):
    heading = P("그림 " + str(number) + " · " + title[0], "Figure " + str(number) + " · " + title[1])
    kicker = P("공개 분석 예측", "Public analytical prediction") if number == 9 else P("공개 실증 도표", "Public evidence")
    slide = S(f"public-figure-{number}", "Z3", kicker, heading,
              P(*claim), [P(*boundary)], P(*note), P(*boundary), P("", ""),
              f"image:fig{number}", ("ledger",))
    slide["public_figure"] = number
    EVIDENCE_SLIDES.append(slide)
# Stage 6A power-Pareto: one operating-point table and one insight panel (analytical_dse).
PARETO_SLIDES = [
 S("pareto-optima","Z3",P("차세대 설계 공간","Next-generation design space"),P("설계별 최고 전성비 운영점","Best-efficiency operating point per design"),
   P("같은 워크로드에서도 최적 병렬화와 메모리 배치는 설계마다 다르다.","One workload, six designs: the best parallel layout and memory placement differ by design."),
   [P("P/D 분리 서빙 · ISL [[VDParetoIslK]]K · OSL [[VDParetoOslK]]K · prefix 적중 [[VDParetoPrefixHit]]%.","Disaggregated P/D · ISL [[VDParetoIslK]]K · OSL [[VDParetoOslK]]K · [[VDParetoPrefixHit]]% prefix hit."),
    P("HBM5 랙 [[VDParetoHbmFiveRackKw]] kW는 AWS 4×3보다 효율이 [[VDParetoAwsOverHbmFive]]배 낮다.","The [[VDParetoHbmFiveRackKw]] kW HBM5 rack trails AWS 4×3 by [[VDParetoAwsOverHbmFive]]× in efficiency."),
    P("OpenAI 2계층 배치는 zHBM 단독보다 [[VDParetoSplitGain]]배 효율적이다.","OpenAI's two-tier placement is [[VDParetoSplitGain]]× as efficient as zHBM alone.")],
   P("표의 각 행은 설계마다 결합 뷰 tokens/s/W가 가장 높은 운영점이다. HBM4·HBM5·AWS 랙은 좁은 TP와 넓은 EP·DP에 모이지만 OpenAI는 zHBM 용량이 작아 TP를 키우고 decode KV를 LPDDR로 보낸다. NVIDIA 1H는 SiP가 많아 EP를 넓히고, LPX는 컴파일러가 가중치를 SRAM에 고정한 공간 샤딩으로만 유효하다. 배치 위치와 샤딩 열은 공개 원장의 열거 셀을 그대로 대조해 표시한다.","Each row is the operating point with the highest combined tokens/s/W for that design. The HBM4, HBM5 and AWS racks settle on narrow TP with wide EP and DP; OpenAI raises TP because zHBM is small and moves decode KV to LPDDR. NVIDIA 1H spreads EP over more SiPs, and LPX is valid only with the compiler's weight-stationary spatial sharding. Placement and sharding cells are checked against the enumerated cells of the public ledger."),
   P("운영점은 선언 트윈 위 무보정 예측이며 실측 최적점이 아니다.","These operating points are uncalibrated predictions on declared twins, not measured optima."),
   P("다음 장은 이 표가 가리키는 다섯 가지 설계 교훈이다.","Next: the five design lessons behind this table."),
   "table:pareto",("ledger",)),
 S("pareto-insights","Z3",P("차세대 설계 공간","Next-generation design space"),P("zHBM 코디자인 인사이트","zHBM co-design insights"),P("",""),
   [P("HBM5 [[VDParetoHbmFivePj]] pJ/B · [[VDParetoHbmFiveRackKw]] kW 대 zHBM 4×3 [[VDParetoAwsPj]] pJ/B · [[VDParetoAwsRackKw]] kW.","HBM5 [[VDParetoHbmFivePj]] pJ/B · [[VDParetoHbmFiveRackKw]] kW versus zHBM 4×3 [[VDParetoAwsPj]] pJ/B · [[VDParetoAwsRackKw]] kW."),
    P("KV를 LPDDR로 옮기면 decode 배치가 [[VDParetoTierZeroDecodeBatch]]에서 [[VDParetoSplitDecodeBatch]]로 커진다.","Moving KV to LPDDR raises the decode batch from [[VDParetoTierZeroDecodeBatch]] to [[VDParetoSplitDecodeBatch]]."),
    P("이더넷 홉 [[VDParetoEthernetHopNs]] ns에서 NVIDIA 1H의 최대 decode는 [[VDParetoNvidiaMaxDecode]] tokens/s/user다.","With [[VDParetoEthernetHopNs]] ns Ethernet hops, NVIDIA 1H peaks at [[VDParetoNvidiaMaxDecode]] tokens/s/user in decode."),
    P("LPX는 [[VDParetoLpxMaxDecode]] tokens/s/user지만 decode 효율은 AWS 4×3보다 [[VDParetoLpxGapDecode]]배 낮다.","LPX reaches [[VDParetoLpxMaxDecode]] tokens/s/user, yet its decode efficiency trails AWS 4×3 by [[VDParetoLpxGapDecode]]×.")],
   P("첫째, HBM5는 대역폭을 [[VDParetoHbmFiveOverFourBw]]배 늘렸지만 PHY 전력 때문에 결합 효율이 HBM4보다도 낮다. 둘째, zHBM과 LPDDR5X를 용량과 대역폭 역할로 나누면 배치가 커지고 효율이 오른다. 셋째, 스위치 홉이 길면 전문가 병렬 통신이 decode 단계의 [[VDParetoNvidiaFabricShare]]%를 차지한다. 넷째, 파이프라인을 나누지 않으면 1H 단층 적층은 배치 [[VDParetoNvidiaPpOneBatch]]에 묶이지만 4×3 적층은 [[VDParetoAwsPpOneBatch]]까지 담는다. 다섯째, LPX는 [[VDParetoSlaBand]] tokens/s/user 이상을 유일하게 충족하는 대신 [[VDParetoLpxMw]] MW를 쓴다. 적층 열저항은 평가기가 다루지 않는다.","First, HBM5 multiplies bandwidth by [[VDParetoHbmFiveOverFourBw]]×, yet PHY power leaves its combined efficiency below HBM4. Second, assigning capacity and bandwidth roles to zHBM and LPDDR5X enlarges the batch and raises efficiency. Third, long switch hops make expert-parallel traffic [[VDParetoNvidiaFabricShare]]% of the decode stage. Fourth, without pipeline splitting the single-high stack caps the batch at [[VDParetoNvidiaPpOneBatch]], while the 4×3 stack holds [[VDParetoAwsPpOneBatch]]. Fifth, LPX alone clears [[VDParetoSlaBand]] tokens/s/user but draws [[VDParetoLpxMw]] MW. The evaluator does not model stack thermal resistance."),
   P("인사이트는 무보정 전방 예측(L32)에서 나온 설계 가설이며, 실리콘 실측이나 보정된 세대 간 전이가 있어야 결과로 올라간다.","These insights are design hypotheses from an uncalibrated forward prediction (L32); silicon measurements or a calibrated cross-generation transfer are needed to promote them."),
   P("이제 회귀 분모로 돌아간다.","Return to the regression denominators."),
   "text",("ledger",)),
]
SLIDES = SLIDES[:-3] + EVIDENCE_SLIDES + PARETO_SLIDES + SLIDES[-3:]


# The new panels reuse the same labelled cells in the editable and web editions.
def panel_slide(key, title, bullets, talk, caution):
    return S(key, "Z2", P("공동설계", "Co-design"), title, P("", ""), bullets,
             talk, caution, P("", ""), "diagram:" + key, ("ledger",))

position = panel_slide("position", P("설계 질문을 두 축으로 배치한다", "Locate the design question on two axes"),
    [P("좌우는 고정 작업과 런타임 선택을 구분한다.", "Columns distinguish fixed work from runtime-selected work."),
     P("상하는 실측 비용과 분석 비용을 구분한다.", "Rows distinguish measured from analytical costs.")],
    P("오른쪽 아래에서는 같은 트레이스의 호출을 새 트윈으로 평가한다.", "In the lower right, evaluate trace-selected invocations on a new twin."),
    P("각 칸은 질문의 종류를 표시한다.", "Each cell describes a question, with no accuracy ranking."))
playbook = panel_slide("playbook", P("브리지와 SMEM의 기여를 분리한다", "Separate bridge and SMEM effects"),
    [P("동일 코호트에서 기준점과 결합점을 비교한다.", "Compare baseline and joint cells in a matched cohort."),
     P("12/02-A1의 결합 변화는 +[[VDPilotDelta]] ms다.", "12/02-A1 gives a joint change of +[[VDPilotDelta]] ms.")],
    P("같은 입력으로 단일 변경 두 조건을 실행해야 주효과와 상호작용을 나눌 수 있다.", "Run both single changes on identical inputs before estimating main effects or their interaction."),
    P("빈 단일 변경 셀은 향후 실험이다.", "The single-change cells are proposed experiments."))
budget = panel_slide("page-budget", P("같은 토큰 수에도 상태 예산은 다르다", "Equal token counts give unequal state budgets"),
    [P("2048 토큰에서 dense GQA는 [[VDDenseTwoKiState]] B/rank다.", "At 2048 tokens dense GQA needs [[VDDenseTwoKiState]] B per rank."),
     P("Hybrid는 [[VDHybridTwoKiState]] B/rank다.", "Hybrid needs [[VDHybridTwoKiState]] B per rank.")],
    P("페이지 수를 올림한 뒤 recurrent 상태를 한 번 더한다.", "Round the page count up, then add active recurrent state once."),
    P("이는 논리 상태 예산이다.", "These are logical state budgets."))
SLIDES.insert(3, position)
SLIDES.insert(next(i for i, s in enumerate(SLIDES) if s["id"] == "dse") + 1, playbook)
SLIDES.insert(next(i for i, s in enumerate(SLIDES) if s["id"] == "sequence-state") + 1, budget)

TABLE_A = [
[P("Accel-Sim","Accel-Sim"),P("GPU 명령","GPU instructions"),P("Warp scheduler","Warp scheduler"),P("사이클 시뮬레이션","Cycle simulation"),P("GPU pipeline","GPU pipeline")],
[P("LLMCompass","LLMCompass"),P("LLM 연산자","LLM operators"),P("Mapping search","Mapping search"),P("Tile model","Tile model"),P("Hardware template","Hardware template")],
[P("ASTRA-sim","ASTRA-sim"),P("분산 workload","Distributed workload"),P("Collective schedule","Collective schedule"),P("Compute workload","Compute workload"),P("Network topology","Network topology")],
[P("Vidur","Vidur"),P("요청 stream","Request stream"),P("Serving simulator","Serving simulator"),P("Profile predictor","Profile predictor"),P("Profiled deployment","Profiled deployment")],
[P("rLLM-P","rLLM-P"),P("Runtime steps","Runtime steps"),P("Native vLLM","Native vLLM"),P("Profile lookup/model","Profile lookup/model"),P("Profiled GPU","Profiled GPU")],
[P("rLLM-A","rLLM-A"),P("Runtime steps","Runtime steps"),P("Native vLLM","Native vLLM"),P("Analytical backend","Analytical backend"),P("Device parameters","Device parameters")],
[P("Timeloop","Timeloop"),P("Tensor/index workload","Tensor/index workload"),P("Mapspace search","Mapspace search"),P("Analytical cost","Analytical cost"),P("Compute/storage hierarchy","Compute/storage hierarchy")],
[P("SCALE-Sim","SCALE-Sim"),P("Layer/GEMM topology","Layer/GEMM topology"),P("Dataflow schedule","Dataflow schedule"),P("Cycle model","Cycle model"),P("Systolic array + buffers","Systolic array + buffers")],
[P("HAT V5.0","HAT V5.0"),P("Runtime calls","Runtime calls"),P("Native vLLM","Native vLLM"),P("Invocation model","Invocation model"),P("Resource hierarchy","Resource hierarchy")],
]
TABLE_B = [
[P("Accel-Sim","Accel-Sim"),P("GPU cache","GPU caches"),P("Trace boundary","Trace boundary"),P("GPU cycles","GPU cycles"),P("GPU counter","GPU counters"),P("GPU structure","GPU structures")],
[P("LLMCompass","LLMCompass"),P("Mapped tensor","Mapped tensors"),P("Operator boundary","Operator boundary"),P("Inference time","Inference time"),P("Operator / model","Operator / model"),P("Chip resources","Chip resources")],
[P("ASTRA-sim","ASTRA-sim"),P("Network traffic","Network traffic"),P("Workload input","Workload input"),P("Distributed time","Distributed time"),P("Communication","Communication"),P("Topology","Topology")],
[P("Vidur","Vidur"),P("Serving batch","Serving batches"),P("Serving model","Serving model"),P("Request latency","Request latency"),P("Serving workload","Serving workload"),P("Deployment","Deployment")],
[P("rLLM-P","rLLM-P"),P("Runtime cache","Runtime cache"),P("Frontend cost","Frontend cost"),P("Serving metrics","Serving metrics"),P("Serving trace","Serving trace"),P("Backend profile","Backend profile")],
[P("rLLM-A","rLLM-A"),P("Runtime cache","Runtime cache"),P("Frontend cost","Frontend cost"),P("Serving metrics","Serving metrics"),P("Serving trace","Serving trace"),P("Backend costs","Backend costs")],
[P("Timeloop","Timeloop"),P("Mapped tensor","Mapped tensors"),P("Mapping boundary","Mapping boundary"),P("Cycles","Cycles"),P("Component access counts","Component access counts"),P("Mapping / architecture","Mapping / architecture")],
[P("SCALE-Sim","SCALE-Sim"),P("Operand buffer","Operand buffers"),P("Layer boundary","Layer boundary"),P("Cycles","Cycles"),P("SRAM/DRAM trace","SRAM/DRAM trace"),P("Array shape / bandwidth","Array shape / bandwidth")],
[P("HAT V5.0","HAT V5.0"),P("Sequence page","Sequence pages"),P("Two lanes","Two lanes"),P("Step / request","Step / request"),P("Paired windows and runs","Paired windows and runs"),P("Twin / kernel plan","Twin / kernel plan")],
]

FIG_CAPTIONS = {
 1:P("물리·Stage B.1 evidence 범위","Physical and Stage B.1 evidence scopes"),
 2:P("V5 physical accuracy metrics","V5 physical accuracy metrics"),
 3:P("장치·호스트 attribution 오차","Device and host attribution error"),
 4:P("lineage와 design-space coverage","Lineage and design-space coverage"),
 5:P("실행 레짐 요약","Execution regime summaries"),
 6:P("상태 표현과 공동 민감도","State representation and joint sensitivity"),
 7:P("Stage B.1 assembly-by-lineage closure","Stage B.1 assembly-by-lineage closure"),
 8:P("전송 경계와 HBM diagnostics","Transfer boundaries and HBM diagnostics"),
}


DIAGRAMS = {
 "architecture":{
  "title":P("HAT 저장소 아키텍처","HAT repository architecture"),
  "desc":P("vLLM과 HAT의 여덟 저장소 사이 실행 및 거버넌스 계약을 보여준다.","Execution and governance contracts between vLLM and eight HAT repositories."),
  "nodes":[
   (8,20,128,44,P("vLLM","vLLM"),"input"),(152,20,128,44,P("HATTorch","HATTorch"),"hot"),
   (296,20,128,44,P("HATIR","HATIR"),"backend"),(440,20,128,44,P("hat-schema","hat-schema"),"store"),
   (584,20,128,44,P("hat-system","hat-system"),"store"),
   (52,148,140,44,P("hat-rp","hat-rp"),"store"),(216,148,140,44,P("hat-sequence","hat-sequence"),"store"),
   (380,148,140,44,P("hat-plane-rp2","hat-plane-rp2"),"store"),(544,148,140,44,P("hat-validation","hat-validation"),"store")],
  "edges":[(0,1),(1,2),(3,2),(5,6),(6,7),(7,8)]},
 "oot":{
  "title":P("vLLM OOT 확장 경로","vLLM OOT extension path"),
  "desc":P("요청 경로와 네 가지 확장 표면을 나란히 보여준다.","Request flow and four extension surfaces."),
  "nodes":[(12,28,156,48,P("API Server","API Server"),"input"),(196,28,156,48,P("EngineCore","EngineCore"),"backend"),
   (380,28,156,48,P("Workers","Workers"),"hot"),(564,28,144,48,P("HATTorch","HATTorch"),"store"),
   (16,144,164,44,P("Platform","Platform"),"store"),(196,144,164,44,P("AttentionBackend","AttentionBackend"),"store"),
   (376,144,164,44,P("CustomOp","CustomOp"),"store"),(556,144,156,44,P("KVConnector","KVConnector"),"store")],
  "edges":[(0,1),(1,2),(2,3)]},
 "capture":{
  "title":P("무가중치 캡처","Weightless capture"),
  "desc":P("PrivateUse1은 논리 텐서 호출을 HATIR로 일대일 전달한다.","PrivateUse1 passes logical tensor calls one-to-one to HATIR."),
  "nodes":[(18,56,156,56,P("vLLM OOT","vLLM OOT"),"input"),(200,56,156,56,P("PrivateUse1","PrivateUse1"),"hot"),
   (382,56,156,56,P("Weightless storage","Weightless storage"),"backend"),(564,56,144,56,P("HATIR","HATIR"),"store")],
  "edges":[(0,1),(1,2),(2,3)]},
 "twin":{
  "title":P("트윈과 보드 계약","Twin and board contract"),
  "desc":P("트윈 검증과 협상된 보드 링크가 비용 입력을 제한한다.","Twin validation and negotiated board link constrain cost inputs."),
  "nodes":[(12,56,156,56,P(".hw twin",".hw twin"),"input"),(196,56,156,56,P("strict validator","strict validator"),"hot"),
   (380,56,156,56,P("board resolver","board resolver"),"backend"),(564,56,144,56,P("cost model","cost model"),"store")],
  "edges":[(0,1),(1,2),(2,3)]},
 "tile":{
  "title":P("타일 데이터 경로","Tile data path"),
  "desc":P("타일은 HBM에서 L2, 이중 SMEM, 레지스터를 거쳐 실행 유닛에 도달한다.","Tiles travel from HBM through L2, double-buffered SMEM and registers to execution units."),
  "nodes":[(8,60,112,56,P("HBM","HBM"),"input"),(148,60,112,56,P("L2","L2"),"store"),
   (288,60,124,56,P("SMEM A/B","SMEM A/B"),"hot"),(440,60,112,56,P("Registers","Registers"),"store"),
   (580,60,124,56,P("Tensor Core","Tensor Core"),"backend")],
  "edges":[(0,1),(1,2),(2,3),(3,4)]},
 "deepep":{
  "title":P("DeepEP 계약 경계","DeepEP contract boundary"),
  "desc":P("계약을 유도한 뒤 미보정 외부 RDMA 비용을 fail-closed로 거부한다.","Derive the contract, then fail closed on uncalibrated external RDMA cost."),
  "nodes":[(12,60,156,56,P("dispatch input","dispatch input"),"input"),(196,60,156,56,P("copy slots","copy slots"),"backend"),
   (380,60,156,56,P("topology","topology"),"store"),(564,60,144,56,P("fail closed","fail closed"),"hot")],
  "edges":[(0,1),(1,2),(2,3)]},
 "host":{
  "title":P("호스트와 장치 2-레인","Two-lane host/device schedule"),
  "desc":P("준비와 장치 실행은 두 선행 조건이 모두 끝난 뒤 겹칠 수 있다.","Preparation and device work overlap only after both dependencies are ready."),
  "nodes":[(20,24,164,48,P("Host prepare A","Host prepare A"),"store"),(204,24,164,48,P("Host prepare B","Host prepare B"),"store"),
   (20,132,164,48,P("Device run A","Device run A"),"hot"),(204,132,164,48,P("Device run B","Device run B"),"backend"),
   (412,78,268,56,P("start B = max(ready, free)","start B = max(ready, free)"),"store")],
  "edges":[(0,1),(2,3)]},
 "state":{
  "title":P("세 가지 시퀀스 상태","Three sequence state forms"),
  "desc":P("Dense GQA, hybrid HMA와 latent MLA는 서로 다른 상태 공유 규칙을 갖는다.","Dense GQA, hybrid HMA and latent MLA use different state-sharing rules."),
  "nodes":[(20,60,184,60,P("Dense GQA","Dense GQA"),"backend"),(268,60,184,60,P("Hybrid KV + GDN","Hybrid KV + GDN"),"hot"),
   (516,60,184,60,P("Latent MLA","Latent MLA"),"store")],
  "edges":[]},
 "tiers":{
  "title":P("메모리 계층과 lazy pool","Memory tiers and lazy pools"),
  "desc":P("HBM, pinned DRAM, HBF/CXL 테스트 티어의 이동 경계를 나타낸다.","Movement boundaries across HBM, pinned DRAM and HBF/CXL test tiers."),
  "nodes":[(12,60,156,56,P("HBM","HBM"),"input"),(196,60,156,56,P("Pinned DRAM","Pinned DRAM"),"hot"),
   (380,60,156,56,P("HBF test","HBF test"),"store"),(564,60,144,56,P("CXL test","CXL test"),"store")],
  "edges":[(0,1),(1,2),(2,3)]},
 "dse":{
  "title":P("설계 탐색과 감사","Design exploration and audit"),
  "desc":P("정준 결과, 동질 코호트, Pareto 탐색, 독립 검증을 잇는다.","Canonical result, homogeneous cohort, Pareto exploration and independent validation."),
  "nodes":[(12,60,156,56,P("Twin + plan","Twin + plan"),"input"),(196,60,156,56,P("canonical pass","canonical pass"),"hot"),
   (380,60,156,56,P("Pareto cohort","Pareto cohort"),"backend"),(564,60,144,56,P("audit gate","audit gate"),"store")],
  "edges":[(0,1),(1,2),(2,3)]},
}

TABLE_HEADERS = {
 "compare-a":{"ko":["도구/시스템","작업 입력","스케줄링 위치","장치 비용","하드웨어 기술"],"en":["System","Work input","Scheduling locus","Device cost","Hardware description"]},
 "pareto":{"ko":["설계","TP · EP · DP · PP","배치 P / D","유닛 P:D","배치 위치","샤딩","tokens/s/W (P+D)"],"en":["Design","TP · EP · DP · PP","Batch P / D","Units P:D","Placement","Sharding","tokens/s/W (P+D)"]},
 "compare-b":{"ko":["도구/시스템","관심 상태","호스트 경계","시간 출력","검증 단위","설계 변수"],"en":["System","State of interest","Host boundary","Timing output","Validation unit","Design variable"]},
}

CHARTS = {
 "cohort":{"title":P("Selected series · Full48/Window16 case counts","Selected series · Full48/Window16 case counts"),"categories":[P("Full48","Full48"),P("Window16","Window16")],"series":[{"name":P("V5.0 cohort counts","V5.0 cohort counts"),"macros":["VDCasesFullFortyEight","VDCasesWindowSixteen"]}],"unit":"cases"},
 "accuracy":{"title":P("Selected series · Full48/Window16 makespan MAPE","Selected series · Full48/Window16 makespan MAPE"),"categories":[P("Full48","Full48"),P("Window16","Window16")],"series":[{"name":P("Makespan MAPE","Makespan MAPE"),"macros":["VDMakespanMapeFullFortyEight","VDMakespanMapeWindowSixteen"]}],"unit":"%"},
 "attribution":{"title":P("Selected series · host WMAPE by protocol","Selected series · host WMAPE by protocol"),"categories":[P("Full36","Full36"),P("Window16","Window16"),P("HTTP12","HTTP12")],"series":[{"name":P("Host WMAPE","Host WMAPE"),"macros":["VDHostWmapeFullThirtySix","VDHostWmapeWindowSixteen","VDHostWmapeHttpTwelve"]}],"unit":"%"},
 "lineage":{"title":P("Selected series · analytical DSE counts","Selected series · analytical DSE counts"),"categories":[P("DSE points","DSE points"),P("Comparable groups","Comparable groups")],"series":[{"name":P("Count","Count"),"macros":["VDDsePoints","VDDseComparableGroups"]}],"unit":"count"},
 "regimes":{"title":P("Selected series · graph/eager makespan MAPE","Selected series · graph/eager makespan MAPE"),"categories":[P("Graph off","Graph off"),P("Graph on","Graph on"),P("Eager off","Eager off"),P("Eager on","Eager on")],"series":[{"name":P("Cohort MAPE","Cohort MAPE"),"macros":["VDGraphOff","VDGraphOn","VDEagerOff","VDEagerOn"]}],"unit":"%"},
 "intervention":{"title":P("Selected series · MLA rank","Selected series · MLA rank"),"categories":[P("Rank base","Rank base"),P("Rank variant","Rank variant")],"series":[{"name":P("MLA rank","MLA rank"),"macros":["VDMlaRankBase","VDMlaRankVariant"]}],"unit":"rank"},
 "stage-b1":{"title":P("Selected series · Stage B.1 all_28 makespan MAPE","Selected series · Stage B.1 all_28 makespan MAPE"),"categories":[P("v5.1 blind-lock","v5.1 blind-lock"),P("v5.2 physics repair","v5.2 physics repair")],"series":[{"name":P("[[VDTransferCases]] transfer cases","[[VDTransferCases]] transfer cases"),"macros":["VDBlindSpan","VDRepairSpan"]}],"unit":"%"},
 "pcie":{"title":P("방향별 PCIe 전송 오차","Directional PCIe transfer error"),
         "categories":[P("v5.1 통합","v5.1 combined"),P("v5.2 통합","v5.2 combined"),
                       P("v5.3 스필","v5.3 spill"),P("v5.3 복원","v5.3 restore")],
         "series":[{"name":P("평균 APE (%)","Mean APE (%)"),
                    "macros":["VDBlindSpill","VDRepairSpill","VDFinalSpill","VDFinalRestore"]}],"unit":"%"},
}

ASSETS = {"hero":"hero-digital-twin.png","funnel":"multi-fidelity-funnel.png","tier":"tiered-memory-hierarchy.png"}
ASSETS.update({"fig"+str(i):"fig"+str(i)+".png" for i in range(1,10)})
PALETTE = {"ink":"#202E2C","mute":"#53625D","paper":"#FAF9F4","panel":"#FFFEFA","brand":"#185E50","green":"#4F8168","gold":"#9D6B31","red":"#9D462D","lav":"#6E6882","rule":"#B6C1BA","dark":"#182420","darkpanel":"#202E29","lightink":"#EFECE0","lightmute":"#BCC9C0","lightbrand":"#9BD6BC","lightaccent":"#F3AC89"}

# For each grid, cells read across the first row, then across the second.
PANELS = {
    "position": [P("고정 · 실측 커널", "Fixed · measured kernel"), P("런타임 · 서비스 계측", "Runtime · serving trace"),
                 P("고정 · 타일 비용", "Fixed · tile model"), P("런타임 · HAT 트윈", "Runtime · HAT twin")],
    "playbook": [P("기준 · 관측", "Baseline · observed"), P("브리지만 · 필요", "Bridge only · needed"),
                 P("SMEM만 · 필요", "SMEM only · needed"), P("결합 · 관측", "Joint · observed")],
    "page-budget": [P("길이 → 페이지", "Length → pages"), P("페이지 올림", "Round up pages"),
                    P("페이지 × 바이트", "Pages × bytes"), P("활성 상태 가산", "Add active state")],
    "why": [P("도착", "Arrivals"), P("KV 상주", "KV residency"), P("배치 선택", "Batch choice"), P("임계 경로", "Critical path")],
    "objectives": [P("호출 보존", "Capture calls"), P("자원 회계", "Account resources"), P("독립 검증", "Validate independently"), P("설계점 비교", "Compare designs")],
    "mla": [P("latent KV", "Latent KV"), P("L2 타일", "L2 tile"), P("head 간 재사용", "Cross-head reuse"), P("decode 비용", "Decode cost")],
    "moe": [P("top-k 라우팅", "Top-k routing"), P("expert 정렬", "Expert alignment"), P("GEMM · 활성화", "GEMM · activation"), P("routed sum", "Routed sum")],
    "regression-scope": [P("L1 · 논리량", "L1 · logical bytes"), P("64 · 물리", "64 · physical"), P("72 · 회귀", "72 · regression"), P("28 · 전이", "28 · transfer")],
    "limits": [P("1 · 동일 조건 비교", "1 · matched comparison"), P("2 · 단일 요인 분리", "2 · isolate each factor"), P("3 · 사건 재생", "3 · event replay")],
    "closing": [P("호출", "Invocation"), P("트윈", "Twin"), P("독립 관측", "Observation"), P("판정", "Verdict")],
    "pareto-insights": [P("① 2.5D HBM5 전력벽", "① 2.5D HBM5 power wall"), P("② zHBM·LPDDR 역할 분리", "② zHBM/LPDDR role split"),
                        P("③ 스케일업 홉 지연 벽", "③ Scale-up hop-latency wall"), P("④ 1H 적층 · ⑤ LPX SRAM", "④ 1H stack · ⑤ LPX SRAM")],
}
for slide in SLIDES:
    key = slide["id"]
    if key not in PANELS:
        continue
    if key == "objectives":
        slide["bullets"].append(P("동일 코호트의 설계점을 비교한다.", "Compare design points within a matched cohort."))
    slide["visual"] = "diagram:" + key
    DIAGRAMS[key] = {"title":slide["title"], "desc":slide["talk"], "edges":[],
                     "nodes":[(12 + (j % 2)*355, 14 + (j // 2)*108, 333, 88, label, "hot" if j == 0 else "store")
                              for j, label in enumerate(PANELS[key])]}

def macro(metrics,name,field="formatted"):
    entry=metrics.get(name)
    if not isinstance(entry,dict) or field not in entry:
        raise ValueError("missing compile-guide metric "+name)
    return entry[field]

def expand(text,metrics,html_mode=False):
    token=re.compile(r"\[\[(VD[A-Za-z]+)\]\]")
    out=[]
    start=0
    for m in token.finditer(text):
        raw=text[start:m.start()]
        val=str(macro(metrics,m.group(1)))
        out.append(html.escape(raw) if html_mode else raw)
        out.append('<span data-vd="'+m.group(1)+'">'+html.escape(val)+'</span>' if html_mode else val)
        start=m.end()
    tail=text[start:]
    out.append(html.escape(tail) if html_mode else tail)
    return "".join(out)

def words(text,lang):
    return len(re.findall(r"\S+",text)) if lang=="ko" else len(re.findall(r"\b[\w%.-]+\b",text))

QUESTIONS = {
 "cover":P("장치만 바뀔 때 어떤 실행 계약이 불변이어야 하는가?","Which execution contracts must stay invariant when the target changes?"),
 "why":P("커널을 바꾸기 전에 어떤 런타임 결정이 작업량을 바꾸는가?","Which runtime decisions change the work before kernel cost is applied?"),
 "objectives":P("두 비용 실행을 비교하기 전에 무엇을 같게 만들어야 하는가?","What must be held constant before two cost runs can be compared?"),
 "comparison-work":P("각 도구에서 하드웨어 변화는 어느 입력 경계로 들어오는가?","At which input boundary does a hardware change enter each model?"),
 "comparison-boundaries":P("직접 비교를 하려면 어떤 상태와 검증 단위가 맞아야 하는가?","Which state and validation units must align for a direct comparison?"),
 "fidelity":P("L3 주장을 하려면 어떤 사건 receipt가 더 필요한가?","Which event receipts would be needed to make an L3 claim?"),
 "architecture":P("요청 데이터가 각 경계를 지날 때 어느 계약이 소유하는가?","Which contract owns the data as a request crosses each boundary?"),
 "oot":P("vLLM의 어느 확장 표면이 관측 호출을 바꾸는가?","Which vLLM extension surface changes the observed invocation?"),
 "capture":P("0 B 캡처가 증명하는 것과 트윈에 남겨야 할 것은 무엇인가?","What does 0 B capture prove, and what still belongs in the twin?"),
 "twin":P("필수 자원이 빠졌다면 strict 경로는 어떻게 응답해야 하는가?","How should the strict path respond when a required resource is missing?"),
 "l2-pool":P("어떤 타일이 남은 영구 L2 풀 안에서 반복 사용되는가?","Which tiles are repeatedly reused inside the remaining persistent L2 pool?"),
 "tile-pipeline":P("요청 임계 경로에 있는 이동 홉은 어느 구간인가?","Which movement hop lies on the request’s critical path?"),
 "mla":P("MLA 비용 빌더가 어떤 재사용 가정을 타일 계획으로 표현하는가?","Which reuse assumption does the MLA builder encode in its tile plan?"),
 "moe":P("어떤 per-expert 관측이 실제 분포를 닫는 데 필요한가?","Which per-expert observations would close the actual distribution?"),
 "deepep":P("계약 근거는 어디서 끝나고 외부 transport 비용은 어디서 시작하는가?","Where does contract evidence end and external transport cost begin?"),
 "host-lanes":P("다음 실행의 max-plus 시작점을 결정하는 늦은 선행 조건은 무엇인가?","Which late dependency determines the next max-plus start?"),
 "sequence-state":P("코드 fixture에서 왔거나 실측으로 확인된 값은 각각 무엇인가?","Which values come from code fixtures and which are physically observed?"),
 "lifecycle":P("어떤 블록을 선점하고 이동 receipt에는 무엇을 남겨야 하는가?","Which block is preempted, and what must its movement receipt retain?"),
 "memory-tiers":P("선언된 용량만으로 실물 티어의 지연을 알 수 있는가?","Can declared capacity alone tell us physical tier latency?"),
 "dse":P("어떤 설계점들이 같은 workload 코호트에서 비교 가능한가?","Which design points are comparable within the same workload cohort?"),
 "fig1-cohort":P("2.04% MAPE의 분모는 어느 집단이며 회귀 게이트는 무엇을 확인하는가?","Which cases form the 2.04% MAPE denominator, and what does the regression gate check?"),
 "fig2-accuracy":P("문헌과 물리 결과의 workload 및 metric이 정말 같은가?","Do the literature and physical results use the same workload and metric?"),
 "fig3-attribution":P("pooling 뒤에도 어떤 host 단계 오차가 남는가?","Which host-stage error remains after pooling?"),
 "fig4-lineage":P("어떤 상태 계보가 현재 Pareto 비교 범위에 들어가는가?","Which state lineages belong in the current Pareto comparison?"),
 "fig5-regimes":P("각 graph/eager pair는 같은 창과 동시성에서 나온 값인가?","Does each graph/eager pair use the same window and concurrency?"),
 "fig6-intervention":P("브리지와 SMEM의 기여를 각각 구하려면 어떤 비교가 더 필요한가?","Which comparisons would isolate the contributions of the bridge and SMEM changes?"),
 "fig7-stage":P("어떤 assembly/lineage cell은 아직 관측되지 않았는가?","Which assembly/lineage cells remain unobserved?"),
 "fig8-pcie":P("공식 HBM과 진단 HBM은 각각 어떤 분모를 사용했는가?","Which denominator does official HBM use, and which does each diagnostic use?"),
 "public-figure-1":P("Full48·Window16·Stage B.1과 regression scope를 어떻게 나눠 읽는가?","How should Full48, Window16, Stage B.1 and the regression scope be separated?"),
 "public-figure-2":P("문헌 metric과 physical accuracy cohort는 어떤 점에서 다른가?","How do literature metrics differ from the physical accuracy cohort?"),
 "public-figure-3":P("어떤 attribution stage가 pooled error를 설명하는가?","Which attribution stages explain the pooled error?"),
 "public-figure-4":P("어떤 lineage와 workload 안에서 DSE frontier가 유효한가?","Within which lineage and workload is a DSE frontier valid?"),
 "public-figure-5":P("graph/eager pair마다 concurrency와 observation window는 무엇인가?","What concurrency and observation window belong to each graph/eager pair?"),
 "public-figure-6":P("어느 state 변화가 simulated intervention과 별개인가?","Which state changes are separate from the simulated intervention?"),
 "public-figure-7":P("7 observed assembly/lineage cells와 2 unobserved Qwen cells는 어디인가?","Where are the seven observed cells and two unobserved Qwen cells?"),
 "public-figure-8":P("D2H·H2D throughput과 공식·진단 HBM 분모는 어떻게 다르게 읽는가?","How should D2H/H2D throughput and official/diagnostic HBM denominators be read?"),
 "public-figure-9":P("전역 프런티어에 남은 운영점은 연산·메모리·패브릭 중 무엇 때문에 남았는가?","Which of compute, memory or fabric keeps each operating point on the global frontier?"),
 "pareto-optima":P("어느 설계가 용량 때문에 병렬화 선택지를 잃었는가?","Which designs lose parallel-layout options because of capacity?"),
 "pareto-insights":P("어떤 실리콘 실측이 다섯 가설 가운데 무엇을 먼저 확인하거나 반증할 수 있는가?","Which silicon measurement would confirm or refute which of the five hypotheses first?"),
 "regression-scope":P("zero-bit 검증이 덮는 섹션과 덮지 않는 범위는 무엇인가?","Which sections does the zero-bit check cover, and what scope does it not cover?"),
 "limits":P("어떤 증거를 추가해야 L3를 roadmap에서 결과로 올릴 수 있는가?","What evidence would move L3 from roadmap to a supported result?"),
 "closing":P("다음 matched experiment에서 먼저 고정할 조건은 무엇인가?","What should the next matched experiment freeze first?")
}

def notes(slide,lang,metrics):
    title=expand(slide["title"][lang],metrics).strip()
    claim=expand(slide["claim"][lang],metrics).strip()
    bullets=[expand(x[lang],metrics).strip() for x in slide["bullets"]]
    talk=expand(slide["talk"][lang],metrics).strip()
    boundary=expand(slide["boundary"][lang],metrics).strip()
    transition=expand(slide["next"][lang],metrics).strip()
    question=QUESTIONS.get(slide["id"], P("", ""))[lang]
    lead=(title.rstrip(". ") + ". " + claim).strip() if claim else title
    evidence=" ".join(b for b in bullets if b)
    return "\n\n".join(part for part in (lead,evidence,talk,question,boundary,transition) if part)

def citations(slide):
    return [CITES[k] for k in slide["cite"]]

def chart_values(key,metrics,lang):
    cfg=CHARTS[key]
    formatted=[]
    raw=[]
    for series in cfg["series"]:
        formatted.append([macro(metrics,m) for m in series["macros"]])
        raw.append([float(macro(metrics,m,"value")) for m in series["macros"]])
    categories=[c[lang] if isinstance(c,dict) else c for c in cfg["categories"]]
    series = [dict(entry, name=expand(entry["name"][lang], metrics)) for entry in cfg["series"]]
    return dict(cfg, categories=categories, series=series), formatted, raw

def transfer_matrix(lang, metrics):
    rows = [[P("장치 / 계보", "Assembly / lineage")[lang], "DeepSeek", "Llama", "Qwen3.6"]]
    for board, stem in [("1×A100","VDStageAOne"), ("1×H100","VDStageHOne"), ("4×L40S","VDStageLFour")]:
        row = [board]
        for lineage in ("DeepSeek", "Llama", "Qwen"):
            prefix = stem + lineage
            if prefix + "Cases" in metrics:
                before = macro(metrics, prefix + "Blind")
                after = macro(metrics, prefix + "Repair")
                n = macro(metrics, prefix + "Cases")
                row.append(f"{before}% → {after}% (n={n})")
            else:
                row.append(P("미관측", "Unobserved")[lang])
        rows.append(row)
    return rows


PARETO_DESIGNS = (("vr200-hbm4-nvl72","VrHbmFour","VR200 + HBM4"),("vr200-hbm5-nvl72","VrHbmFive","VR200 + HBM5"),
                  ("openai-zhbm-lpddr-rack72","OpenAi","OpenAI zHBM + LPDDR"),("aws-zhbm-4x3-rack72","AwsFourByThree","AWS zHBM 4×3"),
                  ("nvidia-zhbm-2x2-1h-rack256","NvidiaTwoByTwo","NVIDIA zHBM 2×2 1H"),("lpx-sram-10rack-2560lpu","LpxTenRack","LPX SRAM"))
# Short labels for the ledger's enumerated cells; an unknown cell raises instead of guessing.
PARETO_CELLS = {"tier0_only":P("Tier-0 단독","Tier-0 only"),"tier0_weights_tier1_kv":P("가중치 T0 · KV T1","Weights T0 · KV T1"),
                "vllm_dp_replicated":P("vLLM DP 복제","vLLM DP replicated"),"compiler_zero_dp_sharded":P("컴파일러 공간 샤딩","Compiler spatial sharding")}

def pareto_rows(lang,metrics):
    ledger=json.loads((ROOT/"data"/"hat-guide-ledger.json").read_text(encoding="utf-8"))["power_pareto_v54"]
    if ledger["claim_tier"]!="analytical_dse" or ledger["hw_order"]!=[hw for hw,_,_ in PARETO_DESIGNS]:
        raise ValueError("power-Pareto grade or design order differs from the public ledger")
    rows=[]
    for hw,stem,name in PARETO_DESIGNS:
        best=ledger["optimal"][hw]["combined"]["best_tok_per_w"]
        for cell in ("tier_placement","sharding_mode"):
            if best[cell] not in ledger["enumerations"][cell]:
                raise ValueError("enumerated cell outside the public ledger: "+best[cell])
        m=lambda field: macro(metrics,"VDPareto"+stem+field)
        rows.append([name, m("Tp")+" · "+m("Ep")+" · "+m("Dp")+" · "+m("Pp"), m("PrefillBatch")+" / "+m("DecodeBatch"),
                     m("PrefillUnits")+":"+m("DecodeUnits"), PARETO_CELLS[best["tier_placement"]][lang],
                     PARETO_CELLS[best["sharding_mode"]][lang], m("CombEff")])
    return rows

def table_rows(key,lang,metrics):
    if key=="pareto":
        return pareto_rows(lang,metrics)
    rows=TABLE_A if key=="compare-a" else TABLE_B
    return [[expand(cell[lang],metrics) for cell in row] for row in rows]

def text_obj(ident,text,x,y,w,h,size,color=None,bold=False,mono=False,italic=False,align="left"):
    run={"text":text,"size":size,"bold":bold,"italic":italic,"mono":mono,"color":color or PALETTE["ink"],"align":align,"space_after":0}
    return {"id":ident,"kind":"text","frame":{"x":x,"y":y,"w":w,"h":h},"z":0,"rotation":0,"visible":True,"content":{"runs":[run]},"style":{"anchor":"top","wrap":True}}

def shape_obj(ident,label,x,y,w,h,fill,ink,size=12):
    run={"text":label,"size":size,"bold":True,"italic":False,"mono":False,"color":ink,"align":"center","space_after":0}
    return {"id":ident,"kind":"shape","frame":{"x":x,"y":y,"w":w,"h":h},"z":2,"rotation":0,"visible":True,"content":{"text":{"runs":[run]}},
            "style":{"fill":fill,"edge":PALETTE["rule"],"line_width":0.8,"rounded":False,"anchor":"middle"}}

def connector_obj(ident,x1,y1,x2,y2):
    return {"id":ident,"kind":"connector","frame":{"x":min(x1,x2),"y":min(y1,y2),"w":abs(x2-x1),"h":abs(y2-y1)},"z":1,"rotation":0,"visible":True,
            "content":{"x1":x1,"y1":y1,"x2":x2,"y2":y2},"style":{"color":PALETTE["mute"],"line_width":1.4,"arrow":True}}

def diagram_objects(key,slide_id,lang):
    cfg=DIAGRAMS[key]
    nodes=cfg["nodes"]
    scale=0.79
    ox,oy=361,218
    objects=[]
    for j,(a,b) in enumerate(cfg["edges"]):
        x,y,w,h,_,_=nodes[a]
        tx,ty,tw,th,_,_=nodes[b]
        sx,sy=ox+(x+w)*scale,oy+(y+h/2)*scale
        ex,ey=ox+tx*scale,oy+(ty+th/2)*scale
        if abs(sy-ey)<1:
            objects.append(connector_obj(slide_id+"-edge-"+str(j),sx,sy,ex,ey))
        elif abs(sx-ex)<1:
            objects.append(connector_obj(slide_id+"-edge-"+str(j),sx,sy,ex,ey))
        else:
            mid=(sx+ex)/2
            objects.extend([connector_obj(slide_id+"-edge-"+str(j)+"a",sx,sy,mid,sy),
                            connector_obj(slide_id+"-edge-"+str(j)+"b",mid,sy,mid,ey),
                            connector_obj(slide_id+"-edge-"+str(j)+"c",mid,ey,ex,ey)])
    for j,(x,y,w,h,label,role) in enumerate(nodes):
        fill,ink=PALETTE["paper"],PALETTE["ink"]
        if role=="hot": fill,ink=PALETTE["brand"],PALETTE["paper"]
        elif role in ("input","store"): fill,ink="#E9EEE7",PALETTE["ink"]
        objects.append(shape_obj(slide_id+"-node-"+str(j),label[lang],ox+x*scale,oy+y*scale,w*scale,h*scale,fill,ink,11))
    return objects

def caption_text(slide,lang):
    if slide.get("public_figure"):
        return PUBLIC_CHART_TITLES[slide["public_figure"]][lang]
    if slide.get("figure"):
        return FIG_CAPTIONS[slide["figure"]][lang]
    return ""

def make_objects(slide,lang,metrics,job):
    title=expand(slide["title"][lang],metrics)
    section=expand(slide["section"][lang],metrics)
    claim=expand(slide["claim"][lang],metrics)
    visual=slide["visual"]
    objs=[text_obj(slide["id"]+"-kicker",section.upper(),48,24,850,20,11,PALETTE["brand"],True,True),
          text_obj(slide["id"]+"-title",title,48,50,860,50,30,PALETTE["ink"],True)]
    if claim.strip():
        objs.append(text_obj(slide["id"]+"-claim",claim,48,106,864,56,20,PALETTE["brand"],True))
    if visual == "matrix:stage-b1":
        cells = transfer_matrix(lang, metrics)
        objs.append({"id": "transfer-matrix", "kind": "table", "frame": {"x":359,"y":177,"w":570,"h":210},
                     "z":1,"rotation":0,"visible":True,"content":{"rows":4,"cols":4,"cells":cells},
                     "style":{"header":True,"size":14}})
    elif visual.startswith("table:"):
        key=visual.split(":")[1]
        heads=TABLE_HEADERS[key][lang]
        rows=table_rows(key,lang,metrics)
        cells=[heads]+rows
        objs.append({"id":slide["id"]+"-table","kind":"table","frame":{"x":333,"y":157,"w":602,"h":325},"z":1,"rotation":0,"visible":True,"content":{"rows":len(cells),"cols":len(heads),"cells":cells},"style":{"header":True,"size":9.5}})
    elif visual.startswith("image:"):
        key=visual.split(":")[1]
        filename=ASSETS[key]
        if key.startswith("fig"):
            n=int(key[3:]); alt=PUBLIC_CHART_TITLES[n][lang]
            frame={"x":359,"y":176,"w":570,"h":307}
        else:
            alt={"hero":P("실물 가속기와 대응하는 디지털 트윈","Digital twin paired with a physical accelerator"),
                 "funnel":P("다중 충실도 퍼널 개념 삽화","Concept illustration of a multi-fidelity funnel"),
                 "tier":P("메모리 티어 개념 삽화","Concept illustration of memory tiers")}[key][lang]
            if key=="hero":
                objs[1]=text_obj(slide["id"]+"-title",title,48,92,420,120,34,PALETTE["ink"],True)
                objs[2]=text_obj(slide["id"]+"-claim",claim,48,228,420,80,19,PALETTE["brand"],True)
                frame={"x":500,"y":122,"w":390,"h":250}
            else:
                frame={"x":500,"y":178,"w":382,"h":232}
        objs.append({"id":slide["id"]+"-image","kind":"image","frame":frame,"z":1,"rotation":0,"visible":True,"content":{"asset":filename,"fit":"contain","alt":alt},"style":{}})
    elif visual=="equation":
        objs.append({"id":slide["id"]+"-equation","kind":"equation","frame":{"x":369,"y":194,"w":540,"h":72},"z":1,"rotation":0,"visible":True,
                     "content":{"latex":"96-55.46875=40.53125","alt":"AD102 residual L2 in MiB"},"style":{"size":30,"color":PALETTE["ink"],"align":"center"}})
        objs.append(text_obj(slide["id"]+"-l2","L2_free = max(0, C_L2 - N_SM × scheds × C_L1)",369,286,540,64,15,PALETTE["brand"],True,True))
    elif visual.startswith("diagram:"):
        objs.extend(diagram_objects(visual.split(":")[1],slide["id"],lang))
    elif visual.startswith("chart:"):
        key=visual.split(":")[1]
        cfg,formatted,raw=chart_values(key,metrics,lang)
        series=[{"name":s["name"],"values":raw[i]} for i,s in enumerate(cfg["series"])]
        objs.append({"id":slide["id"]+"-chart","kind":"chart","frame":{"x":359,"y":182,"w":566,"h":264},"z":1,"rotation":0,"visible":True,
                     "content":{"chart_type":"bar","categories":cfg["categories"],"series":series},"style":{}})
        summary=" · ".join(cfg["categories"][i]+": "+formatted[0][i] for i in range(len(cfg["categories"])))
        objs.append(text_obj(slide["id"]+"-values",summary,359,451,566,42,12,PALETTE["brand"],True))
    bullets=[expand(b[lang],metrics) for b in slide["bullets"]]
    width = 248 if visual.startswith("table:") else 276
    gap = 76 if len(bullets) == 4 else 93
    for i, bullet in enumerate(bullets):
        top = (324 + i * 62) if slide["id"] == "cover" else 176 + i * gap
        objs.append(text_obj(slide["id"]+"-mark-"+str(i), "•", 47, top, 14, 25, 14, PALETTE["brand"]))
        objs.append(text_obj(slide["id"]+"-bullet-"+str(i), bullet, 65, top, 390 if slide["id"] == "cover" else width, 58 if slide["id"] == "cover" else gap-3, 15, PALETTE["ink"]))
    cap=caption_text(slide,lang)
    if cap:
        label=("Public Figure "+str(slide["public_figure"])) if slide.get("public_figure") else ("Selected series "+str(slide["figure"]))
        objs.append(text_obj(slide["id"]+"-caption",label+" · "+cap,48,506,864,20,9,PALETTE["mute"],False,False,True))
    objs.append(text_obj(slide["id"]+"-footer","HAT  ·  "+lang.upper(),48,528,864,10,8,PALETTE["mute"],False,True))
    return objs

def svg_diagram(key,lang,ident):
    cfg=DIAGRAMS[key]
    title=cfg["title"][lang]
    desc=cfg["desc"][lang]
    out=[f'<svg class="diagram" viewBox="0 0 720 250" role="img" aria-labelledby="{ident}-title {ident}-desc">',
         f'<title id="{ident}-title">{html.escape(title)}</title>',f'<desc id="{ident}-desc">{html.escape(desc)}</desc>',
         f'<defs><marker id="{ident}-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="currentColor"/></marker></defs>']
    nodes=cfg["nodes"]
    for a,b in cfg["edges"]:
        x,y,w,h,_,_=nodes[a]; tx,ty,tw,th,_,_=nodes[b]
        sx,sy=x+w,y+h/2; ex,ey=tx,ty+th/2
        if abs(sy-ey)<1: path=f"M{sx} {sy} H{ex}"
        elif abs(sx-ex)<1: path=f"M{sx} {sy} V{ey}"
        else:
            mid=round((sx+ex)/2)
            path=f"M{sx} {sy} H{mid-8} Q{mid} {sy} {mid} {sy+8} V{ey-8} Q{mid} {ey} {mid+8} {ey} H{ex}"
        out.append(f'<path class="edge" d="{path}" marker-end="url(#{ident}-arrow)"/>')
    for x,y,w,h,label,role in nodes:
        hot=role=="hot"
        fill="var(--brand)" if hot else "var(--panel)"
        stroke="var(--brand)" if hot else "var(--rule)"
        ink="var(--paper)" if hot else "var(--ink)"
        out.append(f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}"/>')
        out.append(f'<text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" fill="{ink}">{html.escape(label[lang])}</text></g>')
    out.append("</svg>")
    return "".join(out)

def svg_chart(key,lang,ident,metrics):
    cfg,formatted,raw=chart_values(key,metrics,lang)
    vals=raw[0]; labels=cfg["categories"]
    maxv=max(vals) if vals else 1
    maxv=maxv*1.12 if maxv else 1
    left,top,pw,ph=66,24,620,190
    out=[f'<svg class="chart-svg" viewBox="0 0 720 286" role="img" aria-labelledby="{ident}-title {ident}-desc">',
         f'<title id="{ident}-title">{html.escape(cfg["title"][lang])}</title>',
         f'<desc id="{ident}-desc">{html.escape(" · ".join(labels))}</desc>']
    for i in range(5):
        y=top+ph*i/4
        out.append(f'<line x1="{left}" y1="{y}" x2="{left+pw}" y2="{y}" class="gridline"/>')
    step=pw/max(1,len(vals)); bw=min(64,step*.56)
    for i,(label,value,fmt) in enumerate(zip(labels,vals,formatted[0])):
        bh=ph*value/maxv; x=left+i*step+(step-bw)/2; y=top+ph-bh
        out.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="3" class="bar {"focal" if i==len(vals)-1 else ""}"/>')
        out.append(f'<text x="{x+bw/2}" y="{max(18,y-7)}" text-anchor="middle" class="value">{html.escape(fmt)}</text>')
        out.append(f'<text x="{x+bw/2}" y="{top+ph+24}" text-anchor="middle" class="axis-label">{html.escape(label)}</text>')
    out.append(f'<text x="{left}" y="{top+ph+54}" class="unit">{html.escape(cfg["unit"])}</text></svg>')
    return "".join(out)

def html_visual(slide,lang,metrics):
    visual=slide["visual"]
    if visual.startswith("table:") or visual=="matrix:stage-b1":
        if visual=="matrix:stage-b1":
            heads, *rows = transfer_matrix(lang, metrics)
        else:
            key=visual.split(":")[1]; heads=TABLE_HEADERS[key][lang]; rows=table_rows(key,lang,metrics)
        out=['<div class="matrix-scroll"><table class="matrix"><thead><tr>']
        out.extend('<th scope="col">'+html.escape(h)+'</th>' for h in heads)
        out.append("</tr></thead><tbody>")
        for row in rows:
            out.append("<tr>"+"".join('<td data-label="'+html.escape(label,quote=True)+'">'+html.escape(cell)+"</td>" for label,cell in zip(heads,row))+"</tr>")
        out.append("</tbody></table></div>")
        return "".join(out)
    if visual.startswith("diagram:"):
        return svg_diagram(visual.split(":")[1],lang,slide["id"])
    if visual.startswith("chart:"):
        return svg_chart(visual.split(":")[1],lang,slide["id"],metrics)
    if visual.startswith("image:"):
        key=visual.split(":")[1]
        if key.startswith("fig"):
            n=int(key[3:])
            return '<figure class="source-plate"><img src="../assets/charts/fig'+str(n)+'.png" alt="'+html.escape(PUBLIC_CHART_TITLES[n][lang])+'"></figure>'
        if key=="hero":
            return '<figure class="hero-figure"><img src="../assets/illustrations/hero-digital-twin.png" alt="'+html.escape(P("실물 가속기와 대응하는 디지털 트윈","A digital twin paired with a physical accelerator")[lang])+'"></figure>'
        if key=="funnel":
            cap=P("개념 삽화. 너비는 측정 통과율이 아니다.","Concept illustration. Widths are not measured pass rates.")[lang]
            return '<figure class="visual-image"><img src="../assets/illustrations/multi-fidelity-funnel.png" alt="'+html.escape(P("다중 충실도 퍼널","Multi-fidelity funnel")[lang])+'"><figcaption>'+html.escape(cap)+'</figcaption></figure>'
        cap=P("테스트 경계와 실물 사양을 구분한다.","Separates test boundaries from physical specifications.")[lang]
        return '<figure class="visual-image"><img src="../assets/illustrations/tiered-memory-hierarchy.png" alt="'+html.escape(P("메모리 티어","Memory tiers")[lang])+'"><figcaption>'+html.escape(cap)+'</figcaption></figure>'
    if visual=="equation":
        return '<div class="equation-card"><strong>AD102 · 96 − 55.46875 = 40.53125 MiB</strong><code>L2_free = max(0, C_L2 − N_SM × scheds × C_L1)</code></div>'
    return ""

def html_notes(slide,lang,metrics):
    out=[]
    for para in notes(slide,lang,metrics).split("\n\n"):
        out.append("<p>"+expand(para,metrics,True)+"</p>")
    sources=[]
    for key in slide["cite"]:
        citation=CITES[key]
        label=html.escape(citation["text"])
        if citation.get("url"):
            sources.append('<a href="'+html.escape(citation["url"],quote=True)+'" rel="noopener">'+label+'</a>')
        else:
            sources.append(label)
    out.append('<p class="note-sources"><strong>'+html.escape(P("근거","Sources")[lang])+":</strong> "+" · ".join(sources)+"</p>")
    return "".join(out)

def build_html(lang,metrics):
    slides=[]
    for i,s in enumerate(SLIDES):
        title=expand(s["title"][lang],metrics)
        section=expand(s["section"][lang],metrics)
        claim_text=expand(s["claim"][lang],metrics).strip()
        claim=expand(s["claim"][lang],metrics,True) if claim_text else ""
        bullets="".join("<li>"+expand(b[lang],metrics,True)+"</li>" for b in s["bullets"])
        visual=html_visual(s,lang,metrics)
        visual_block='<div class="visual">'+visual+'</div>' if visual else ""
        cap=caption_text(s,lang)
        caption=""
        if cap:
            label=("Public Figure "+str(s["public_figure"])) if s.get("public_figure") else ("Selected series "+str(s["figure"]))
            caption='<figcaption class="figure-caption"><b>'+label+'</b> · '+html.escape(cap)+'</figcaption>'
        active=" active" if i==0 else ""
        claim_block='' '<p class="claim">'+claim+'</p>' if claim else ""
        visual_block=('<div class="visual">'+visual+caption+'</div>') if visual else caption
        slides.append('<section class="slide '+s["visual"].split(":")[0]+active+'" id="slide-'+str(i+1)+'" data-slide-id="'+s["id"]+'" data-title="'+html.escape(title,quote=True)+'" data-zoom="'+s["zoom"]+'" aria-label="'+html.escape(title,quote=True)+'">'
          '<div class="slide-head"><p class="eyebrow">'+html.escape(section)+' <span class="zoom-tag">'+s["zoom"]+'</span></p><h1>'+html.escape(title)+'</h1>'+claim_block+'</div>'
          '<div class="slide-body"><ul class="points">'+bullets+'</ul>'+visual_block+'</div>'
          '<aside class="notes" hidden>'+html_notes(s,lang,metrics)+'</aside><p class="folio">'+str(i+1).zfill(2)+' / '+str(len(SLIDES))+'</p></section>')
    label=P("발표자 노트","Speaker notes")[lang]
    title=P("HAT: 요청에서 실리콘까지","HAT: from request to silicon")[lang]
    language=("English" if lang=="ko" else "한국어")
    altlang="en.html" if lang=="ko" else "index.html"
    result='<!doctype html><html lang="'+lang+'" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>'+html.escape(title)+' · HAT</title><link rel="stylesheet" href="deck.css"></head><body><a class="skip" href="#slide-1">'+html.escape(P("슬라이드로 건너뛰기","Skip to slides")[lang])+'</a><header class="mast"><a class="signature" href="../index.html"><span class="mark">H</span> HAT · '+html.escape(P("기술 발표","Technical briefing")[lang])+'</a><nav><a href="'+altlang+'">'+language+'</a><button id="theme-toggle" type="button">'+html.escape(P("명암","Theme")[lang])+'</button></nav></header><main id="deck" class="deck">'+ "".join(slides)+'</main><div class="controls" role="toolbar"><button id="prev" type="button" aria-label="Previous">←</button><span id="counter" aria-live="polite">01 / '+str(len(SLIDES))+'</span><button id="next" type="button" aria-label="Next">→</button><button id="notes-toggle" type="button">N · '+html.escape(label)+'</button><button id="overview-toggle" type="button">O · '+html.escape(P("목차","Overview")[lang])+'</button><button id="fullscreen" type="button">F · '+html.escape(P("전체 화면","Fullscreen")[lang])+'</button><a href="../index.html">'+html.escape(P("웹북","Book")[lang])+' ↗</a></div><div id="progress" class="progress" role="progressbar" aria-valuemin="1" aria-valuemax="'+str(len(SLIDES))+'" aria-valuenow="1"><span></span></div><aside id="notes-panel" class="notes-panel" hidden aria-label="'+html.escape(label)+'"><header><strong>'+html.escape(label)+'</strong><button id="notes-close" type="button">'+html.escape(P("닫기","Close")[lang])+'</button></header><div id="notes-content"></div></aside><aside id="overview-panel" class="overview-panel" hidden><header><strong>'+html.escape(P("목차","Overview")[lang])+'</strong><button id="overview-close" type="button">'+html.escape(P("닫기","Close")[lang])+'</button></header><div class="overview-grid">'+ "".join('<button type="button" data-go="'+str(i+1)+'"><b>'+str(i+1).zfill(2)+'</b><span>'+html.escape(s["title"][lang])+'</span></button>' for i,s in enumerate(SLIDES))+'</div></aside><script src="deck.js"></script></body></html>'

    if lang=="en":
        result=result.replace('href="../index.html"','href="../en/index.html"')
    return result

def make_document(lang,metrics,job):
    pages=[]
    for s in SLIDES:
        note=notes(s,lang,metrics); count=words(note,lang)
        if not note.strip(): raise ValueError("empty presenter notes: " + s["id"])
        pages.append({"id":s["id"],"title":expand(s["title"][lang],metrics),"section":expand(s["section"][lang],metrics),
          "notes":note,"citations":citations(s),"objects":make_objects(s,lang,metrics,job),"template":"presenter-mode-reveal","accent":"brand","background":"paper"})
    assets=[]
    for name in ASSETS.values():
        path=job/"assets"/name; raw=path.read_bytes()
        assets.append({"id":name,"mime":"image/png","pathWithinJob":"assets/"+name,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)})
    return {"version":"slidesmith.editable-deck/v1","canvas":{"width":960,"height":540,"unit":"pt","aspect":"16:9"},
      "theme":{"palette":PALETTE,"fonts":{"body":"Noto Sans CJK KR","heading":"Noto Sans CJK KR","mono":"Noto Sans Mono CJK KR"},
        "fontFallbacks":{"body":["Noto Sans CJK KR","Noto Sans KR"],"heading":["Noto Sans CJK KR","Noto Sans KR"],"mono":["Noto Sans Mono CJK KR"]},
        "fontScripts":{"body":{"Hang":"Noto Sans CJK KR"},"heading":{"Hang":"Noto Sans CJK KR"}},
        "accents":["brand","green","gold","red"],"themeColors":{"dk1":"ink","lt1":"paper","accent1":"brand","accent2":"green"},"background":"paper","master":"Blank"},
      "assets":assets,"pages":pages}

def png_public_metadata(path):
    raw=path.read_bytes()
    if raw[:8]!=b"\x89PNG\r\n\x1a\n":
        raise ValueError("chart asset is not a PNG: "+path.name)
    pos=8; dimensions=None; phys=None; meta={}
    while pos<len(raw):
        size=struct.unpack(">I",raw[pos:pos+4])[0]
        kind=raw[pos+4:pos+8]
        data=raw[pos+8:pos+8+size]
        if kind==b"IHDR": dimensions=struct.unpack(">II",data[:8])
        elif kind==b"pHYs": phys=struct.unpack(">IIB",data)
        elif kind==b"tEXt":
            key,value=data.split(b"\x00",1); meta[key.decode("latin1")]=value.decode("latin1")
        elif kind==b"zTXt":
            key,rest=data.split(b"\x00",1); meta[key.decode("latin1")]=zlib.decompress(rest[1:]).decode("latin1")
        pos+=12+size
    if not dimensions or not phys:
        raise ValueError("chart asset lacks dimensions or density metadata: "+path.name)
    dpi=(phys[0]*0.0254,phys[1]*0.0254)
    if abs(dpi[0]-300)>0.2 or abs(dpi[1]-300)>0.2:
        raise ValueError("chart asset is not 300 DPI: "+path.name)
    return raw,dimensions,dpi,meta

def prepare_public_chart_assets(job_roots):
    spec=json.loads((ROOT/"guide-spec.json").read_text(encoding="utf-8"))
    patterns=[re.compile(pattern) for pattern in spec.get("forbid_patterns",[])]
    chart_root=ROOT/"docs"/"assets"/"charts"
    receipts=[]
    for source in (ROOT / "docs/assets/illustrations").glob("*.png"):
        for job in job_roots:
            directory = job / "assets"
            directory.mkdir(parents=True, exist_ok=True)
            (directory / source.name).write_bytes(source.read_bytes())
    for number in range(1,10):
        source=chart_root/("fig"+str(number)+".png")
        raw,dimensions,dpi,metadata=png_public_metadata(source)
        if metadata.get("figure_id")!="fig"+str(number):
            raise ValueError("chart metadata figure_id mismatch: "+source.name)
        if metadata.get("ledger_sha256")!=PUBLIC_LEDGER_SHA:
            raise ValueError("chart ledger hash mismatch: "+source.name)
        for value in metadata.values():
            for pattern in patterns:
                if pattern.search(value):
                    raise ValueError("forbidden text in public chart metadata: "+source.name)
        for job in job_roots:
            target=job/"assets"/("fig"+str(number)+".png")
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
            if hashlib.sha256(target.read_bytes()).hexdigest()!=hashlib.sha256(raw).hexdigest():
                raise ValueError("SlideSmith chart asset hash mismatch: "+target.name)
        receipts.append({"figure":number,"sha256":hashlib.sha256(raw).hexdigest(),"pixels":dimensions,"dpi":[round(dpi[0],1),round(dpi[1],1)],"ledger_sha256":metadata["ledger_sha256"]})
    print(json.dumps({"public_chart_assets":receipts},ensure_ascii=False))

def scan_public_text(paths):
    spec=json.loads((ROOT/"guide-spec.json").read_text(encoding="utf-8"))
    patterns=[re.compile(pattern) for pattern in spec.get("forbid_patterns",[])]
    targets=list(paths)+[Path(__file__),ROOT/"docs"/"deck"/"deck.css",ROOT/"docs"/"deck"/"deck.js"]
    hits=[]
    for path in targets:
        if not path.exists():
            continue
        text=path.read_text(encoding="utf-8")
        for pattern in patterns:
            match=pattern.search(text)
            if match:
                hits.append(path.name+":"+pattern.pattern)
    if hits:
        raise ValueError("public boundary violations: "+", ".join(hits))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--metrics",required=True,type=Path)
    ap.add_argument("--job-ko",required=True,type=Path)
    ap.add_argument("--job-en",required=True,type=Path)
    args=ap.parse_args()
    metrics=json.loads(args.metrics.read_text(encoding="utf-8"))
    if len([k for k in metrics if k.startswith("VD")])<45: raise SystemExit("compile-guide metrics bootstrap is incomplete")
    slides_dir=ROOT/"slides"; web_dir=ROOT/"docs"/"deck"
    slides_dir.mkdir(parents=True,exist_ok=True); web_dir.mkdir(parents=True,exist_ok=True)
    prepare_public_chart_assets([args.job_ko,args.job_en])
    outputs=[]
    for lang,job in (("ko",args.job_ko),("en",args.job_en)):
        document=make_document(lang,metrics,job)
        doc_path=slides_dir/("hat-overview-"+lang+".json")
        html_path=web_dir/("index.html" if lang=="ko" else "en.html")
        doc_path.write_text(json.dumps(document,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        html_path.write_text(build_html(lang,metrics),encoding="utf-8")
        outputs.extend([doc_path,html_path])
        print(json.dumps({"lang":lang,"slides":len(document["pages"]),"assets":len(document["assets"]),"notes_min_words":min(words(x["notes"],lang) for x in document["pages"]),"notes_max_words":max(words(x["notes"],lang) for x in document["pages"]),"pptx_source":str(doc_path),"web":str(html_path)},ensure_ascii=False))
    scan_public_text(outputs)
    print("public text boundary: pass")

if __name__=="__main__":
    main()
