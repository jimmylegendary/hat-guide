#!/usr/bin/env python3
"""Build the bilingual technical-guide pages from the locked metric and code-ref inputs."""

from __future__ import annotations

from walkthroughs import EXAMPLES
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUIDE_SLUGS = (
    "01-runtime",
    "02-hardware",
    "03-kernels",
    "04-state",
    "05-validation",
)
METRIC_MARKER = re.compile(r"\[\[(VD[A-Za-z0-9]+)\]\]")


GUIDES = {
    "01-runtime": {
        "image": "hero-digital-twin.png",
        "ko": {
            "title": "런타임: vLLM에서 HATIR까지",
            "kicker": "기술 가이드 01 · 실행 경로",
            "lead": "vLLM이 모델을 실행하면 HAT은 각 연산을 관측합니다. 그 연산을 하드웨어 트윈과 비용 계약에 연결하는 경로를 따라가 봅니다.",
            "image_alt": "소프트웨어 연산과 하드웨어 트윈이 계층별로 연결되는 그림",
            "image_caption": "운영 스택과 하드웨어 트윈이 계약을 통해 만납니다.",
            "image_limit": "단순화 한계: 그림은 프로세스 경계와 캡처 시점을 생략하며, 실제 GPU 실행을 뜻하지 않습니다.",
            "sections": [
                {
                    "zoom": "Z0", "title": "무엇을 연결하는가",
                    "transition": "큰 그림에서 호출 경로를 확인한 뒤, 다음 단계에서 vLLM의 프로세스와 플러그인 경계를 분리합니다.",
                    "body": [
                        ("HAT의 런타임은 vLLM을 대체하는 서버가 아닙니다. vLLM이 구성한 모델 호출을 관측하고, 그 연산을 HATIR 커널 계약과 트윈에 투영해 분석 가능한 실행 그래프로 만듭니다.", "sys.canonical-contract"),
                        ("계약의 방향은 한쪽입니다. 입력 모델과 설정에서 캡처된 연산 그래프가 HATTorch를 거쳐 HATIR·자원 상태로 흐릅니다. 이 흐름은 제품 저장소 사이의 소유권이나 임의의 런타임 호출을 뜻하지 않습니다.", "hattorch.run-modeling"),
                    ],
                    "bullets": ["모델 로더와 serving control plane은 vLLM이 소유합니다.", "HAT은 연산·shape·dtype·자원 계약을 수집해 비용을 도출합니다.", "결과 등급은 캡처와 모델의 경계에 맞춰야 합니다."],
                    "checkpoint": "vLLM 요청이 어떤 캡처 입력으로 바뀌는지, 그 결과가 어느 비용 엔진으로 전달되는지 설명할 수 있으면 통과입니다.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "멀티프로세스와 OOT 플러그인",
                    "transition": "프로세스 이름을 따라가면 캡처 위치가 좁혀집니다. 다음 단계에서는 각 플러그인의 책임과 메타 디바이스 경계를 봅니다.",
                    "body": [
                        ("vLLM v0.26의 요청 흐름은 API Server → EngineCore → Workers입니다. HAT은 각 프로세스의 역할을 하나의 Python 루프로 흉내 내지 않고, vLLM의 out-of-tree(OOT) 확장점에 붙습니다.", "hattorch.capture-vllm"),
                        ("Platform은 장치와 실행 대상을 고르고, AttentionBackend는 attention 호출을 연결하며, CustomOp는 HAT 연산 경로를 등록합니다. HatPolicySequenceKVConnector는 KV 상태 정책을 serving 흐름과 연결하는 경계입니다.", "hattorch.runtime-warm"),
                    ],
                    "diagram": "runtime",
                    "diagram_caption": "vLLM 프로세스와 OOT 플러그인이 캡처 경로를 엽니다.",
                    "diagram_limit": "단순화 한계: 비동기 메시지 큐·worker rank 복제·오류 전파는 그리지 않았습니다.",
                    "bullets": ["플러그인 네 가지는 같은 일을 반복하지 않습니다.", "플러그인 등록은 vLLM의 확장 API를 통하며 vLLM 본체 수정은 요구하지 않습니다.", "프로세스 간 데이터 흐름은 캡처된 계약으로 요약됩니다."],
                    "checkpoint": "Platform, AttentionBackend, CustomOp, HatPolicySequenceKVConnector를 각각 한 문장으로 구분할 수 있으면 통과입니다.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "PrivateUse1와 0 B 캡처",
                    "transition": "플러그인 구조 위에서 실행 장치가 정해집니다. 다음 단계는 캡처 이후에도 유지해야 하는 검증 불변식을 정리합니다.",
                    "body": [
                        ("HATTorch는 PrivateUse1의 hat:0 장치와 Meta 텐서를 사용해 모델을 구성하고 호출을 캡처합니다. --load-format dummy는 실제 체크포인트의 가중치를 올리지 않는 경로이며, post-install/import 디스패치 훅은 설치된 OOT 확장을 vLLM 로딩 경계에 연결합니다.", "hattorch.runtime-warm"),
                        ("캡처 계약은 가중치가 만드는 물리 장치 메모리가 0 B임을 로드 후와 forward 후에 확인합니다. 이 값은 캡처 경로의 불변식이지 실제 가속기에서 inference를 실행했다는 뜻이 아닙니다. 수치 비교는 외삽을 끄고 scale factor [[VDScaleFactor]]을 유지합니다.", "hattorch.capture-vllm"),
                        ("공식 직접 OOT 사례 집합은 [[VDDirectOotCases]]건입니다. 이 집합의 범위와 결과 등급을 별도로 읽어야 하며, 이를 모든 모델·모든 serving 설정에 대한 지원 주장으로 넓히지 않습니다.", "hattorch.run-modeling"),
                    ],
                    "bullets": ["Meta 텐서는 shape·연산 흐름 관측에 쓰입니다.", "0 B 검사는 HATTorch 캡처 구현의 가드입니다.", "물리 실행 정확도와 실제 GPU 점유량은 별도 증거가 필요합니다."],
                    "checkpoint": "0 B 불변식이 무엇을 증명하고 무엇은 증명하지 않는지 구분할 수 있으면 통과입니다.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "캡처에서 비용 계약으로",
                    "transition": "여기까지의 경계가 하나의 정준 실행 경로를 이룹니다. 마지막 체크포인트에서 입력·계산·상한을 함께 확인합니다.",
                    "body": [
                        ("정준 경로는 무수정 vLLM → OOT → HATTorch(PrivateUse1/Meta) → HATIR입니다. HATTorch는 호출 순서, shape, dtype, 파라미터 footprint, KV/Mamba cache 사양을 캡처하고, HATIR는 호출별 커널 빌더와 트윈을 사용해 계층별 비용을 접습니다.", "hattorch.run-modeling"),
                        ("작업 파일을 통과하는 CLI는 같은 경로를 유지합니다. run_canonical_job_files는 입력 문서를 읽어 모델링을 실행하고 결과 JSON을 씁니다. 이 API를 모델명 분기나 수기 레이어 조립의 우회로로 바꾸면 source-lock 계약이 깨집니다.", "hattorch.run-job-files"),
                    ],
                    "bullets": ["근거: 실행 그래프와 트윈에 명시된 자원 파라미터.", "상한: Meta 캡처는 CUDA 커널 실행·수치 정확도·물리 지연 측정이 아닙니다.", "다음 가이드: 트윈에 없는 값은 기본값으로 메우지 않고 미해결로 남깁니다."],
                    "checkpoint": "모델 호출 → OOT → 캡처 그래프 → HATIR 비용으로 이어지는 한 경로를 재현 가능하게 가리키면 통과입니다.",
                },
            ],
        },
        "en": {
            "title": "Runtime: From vLLM to HATIR",
            "kicker": "Technical guide 01 · Execution path",
            "lead": "As vLLM runs a model, HAT observes its operators. Follow one operator from the runtime to its hardware twin and cost contract.",
            "image_alt": "Software operators connected to a hardware twin through layered contracts",
            "image_caption": "The serving stack meets the hardware twin through explicit contracts.",
            "image_limit": "Simplification limit: the diagram omits process boundaries and capture timing; it does not depict GPU execution.",
            "sections": [
                {
                    "zoom": "Z0", "title": "What the runtime connects",
                    "transition": "After the overview, the next layer separates vLLM’s processes and plugin boundaries.",
                    "body": [
                        ("HAT is not a replacement serving server. It observes the model calls constructed by vLLM and projects those operators through HATIR kernel contracts and a hardware twin into an analyzable execution graph.", "sys.canonical-contract"),
                        ("The contract flows in one direction: captured operators flow from the model and configuration through HATTorch into HATIR and resource state. That direction describes artifact flow; it does not imply arbitrary calls between repository owners or products.", "hattorch.run-modeling"),
                    ],
                    "bullets": ["vLLM owns model loading and the serving control plane.", "HAT captures operators, shapes, dtypes, and resource contracts for cost derivation.", "The result grade must match the capture and model boundaries."],
                    "checkpoint": "Pass when you can explain how a vLLM request becomes capture input and which cost engine receives it.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "Multiprocess flow and OOT plugins",
                    "transition": "Following the process names narrows down capture. Next, map each plugin’s responsibility and the Meta-device boundary.",
                    "body": [
                        ("The vLLM v0.26 request path is API Server → EngineCore → Workers. HAT attaches through vLLM’s out-of-tree (OOT) extension points instead of imitating each process in one Python loop.", "hattorch.capture-vllm"),
                        ("Platform selects the device and execution target; AttentionBackend connects attention calls; CustomOp registers HAT operator paths. HatPolicySequenceKVConnector is the serving boundary for KV-state policy.", "hattorch.runtime-warm"),
                    ],
                    "diagram": "runtime",
                    "diagram_caption": "vLLM processes and OOT plugins open the capture path.",
                    "diagram_limit": "Simplification limit: asynchronous queues, worker-rank replication, and error propagation are omitted.",
                    "bullets": ["The four plugins have separate jobs.", "Registration uses vLLM’s extension API; it does not require editing vLLM itself.", "Cross-process behavior is summarized by the captured contract."],
                    "checkpoint": "Pass when you can distinguish Platform, AttentionBackend, CustomOp, and HatPolicySequenceKVConnector in one sentence each.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "PrivateUse1 and the 0 B capture",
                    "transition": "The plugin structure selects an execution device. Next, state the invariants that must hold after capture.",
                    "body": [
                        ("HATTorch uses PrivateUse1 device hat:0 and Meta tensors to construct the model and capture calls. --load-format dummy avoids loading checkpoint weights; post-install/import dispatch hooks connect the installed OOT extensions at the vLLM loading boundary.", "hattorch.runtime-warm"),
                        ("The capture contract checks that physical device memory attributable to model weights is 0 B after loading and after forward. This is an invariant of the capture path, not evidence that inference ran on an accelerator. Numeric comparisons keep extrapolation off with scale factor [[VDScaleFactor]].", "hattorch.capture-vllm"),
                        ("The official direct OOT case set contains [[VDDirectOotCases]] cases. Read that scope and its result grade separately; it does not establish support for every model and serving configuration.", "hattorch.run-modeling"),
                    ],
                    "bullets": ["Meta tensors expose shapes and operator flow.", "The 0 B check is a guard in the HATTorch capture implementation.", "Physical execution correctness and real GPU occupancy require separate evidence."],
                    "checkpoint": "Pass when you can state what the 0 B invariant proves and what it does not prove.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "From capture to a cost contract",
                    "transition": "Together, these boundaries form one canonical execution path. The final checkpoint checks inputs, computation, and limits.",
                    "body": [
                        ("The canonical path is unmodified vLLM → OOT → HATTorch (PrivateUse1/Meta) → HATIR. HATTorch captures call order, shapes, dtypes, parameter footprint, and KV/Mamba cache specifications. HATIR folds per-call kernel-builder costs against the selected twin.", "hattorch.run-modeling"),
                        ("The job-file CLI keeps the same path. run_canonical_job_files reads an input document, runs modeling, and writes result JSON. Replacing that API with model-name branches or hand-built layer loops breaks the source-lock contract.", "hattorch.run-job-files"),
                    ],
                    "bullets": ["Evidence: captured execution graph and resource parameters declared by the twin.", "Limit: Meta capture is not CUDA execution, numerical validation, or physical latency measurement.", "Next guide: values missing from a twin remain unresolved rather than receiving defaults."],
                    "checkpoint": "Pass when you can point to one reproducible path from model call through OOT and capture into HATIR cost.",
                },
            ],
        },
    },
    "02-hardware": {
        "image": "tiered-memory-hierarchy.png",
        "ko": {
            "title": "하드웨어: 트윈과 협상된 링크",
            "kicker": "기술 가이드 02 · 자원 계약",
            "lead": "HAT의 하드웨어 트윈은 부품·메모리 계층·실행 대상을 선언합니다. 비용 모델은 트윈에 기록된 물리 특성과 실제 링크 협상 결과를 함께 사용합니다.",
            "image_alt": "가속기 연산부와 HBM, L2, 호스트 메모리 계층",
            "image_caption": "트윈은 메모리와 실행 계층을 관계로 나타냅니다.",
            "image_limit": "단순화 한계: 실제 보드 배선·NUMA 토폴로지·런타임 관측값은 생략했습니다.",
            "sections": [
                {
                    "zoom": "Z0", "title": "트윈은 입력 계약이다",
                    "transition": "트윈이 어떤 자원을 말하는지 확인했습니다. 다음 단계는 그 자원을 그래프와 실행 경로로 읽는 방법입니다.",
                    "body": [
                        ("`.hw` 파일은 HBM·DRAM·L2·공유 메모리·연산 leaf와 그 연결을 선언합니다. `hat-schema`는 파일을 읽고 검증하며, 트윈 자체는 실행 측정치나 비용 모델이 아닙니다.", "schema.level"),
                        ("상위 노드가 여러 엔진이나 가속기를 포함하면 계층 그래프를 보존해야 합니다. 자동으로 첫 번째 또는 가장 긴 경로를 선택하면 대상 자원이 달라질 수 있습니다.", "schema.level-graph"),
                    ],
                    "bullets": ["트윈은 선언된 구조와 값의 출처를 담습니다.", "측정된 값과 가정된 값은 별도 provenance로 구분합니다.", "검증된 트윈도 특정 물리 보드에서의 측정 증명은 아닙니다."],
                    "checkpoint": "트윈 검증과 실제 하드웨어 측정의 차이를 설명할 수 있으면 통과입니다.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "그래프에서 대상 스택으로",
                    "transition": "대상 선택이 고정되면 각 계층을 비용 입력에 연결할 수 있습니다. 다음에는 암묵적 기본값과 링크 상한을 다룹니다.",
                    "body": [
                        ("`LevelGraph`는 component tree와 여러 execution target을 유지합니다. 하나의 연산 비용을 계산할 때는 `stack(target)`처럼 선택한 대상의 외부 메모리부터 compute leaf까지 경로를 명시합니다.", "schema.level-graph"),
                        ("`LevelStack`은 선택된 실행 경로의 순서형 투영입니다. `validate_twin`은 구조적 오류를 찾아내지만 누락된 물리 파라미터를 측정하거나 비용 모델로 채우지는 않습니다.", "schema.validate-twin"),
                    ],
                    "diagram": "hardware",
                    "diagram_caption": "보드 선택, 대상 선택, 선언 자원이 하나의 경로를 만듭니다.",
                    "diagram_limit": "단순화 한계: 호스트·장치 간 모든 edge 종류와 동시 실행 대상은 나타내지 않았습니다.",
                    "bullets": ["다중 대상 트윈은 대상 ID를 요구합니다.", "Memory capacity와 bandwidth는 선택된 stack에 속한 값만 씁니다.", "잘못된 트윈과 불완전한 근거를 같은 상태로 취급하지 않습니다."],
                    "checkpoint": "특정 accelerator ID를 고른 뒤 HBM에서 compute leaf까지의 경로를 추적할 수 있으면 통과입니다.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "기본값을 닫고 링크를 협상한다",
                    "transition": "누락된 값이 비용을 조용히 낮추지 않도록 막았습니다. 마지막 단계에서는 그 계약이 L2 용량과 PCIe 속도에 미치는 영향을 살핍니다.",
                    "body": [
                        ("Strict twin에서는 `strict_zero_fallback=True`로 선언되지 않은 값의 조용한 대체를 막습니다. 값이 없으면 해당 경로는 unresolved 또는 실패로 남아야 합니다. 물리 필드의 의미와 역할 기본 residency는 `Level`에서 따로 정의됩니다.", "schema.level"),
                        ("Persistent L2 working pool은 `max(0, C_L2 − N_SM × scheds × C_L1)`로 산정합니다. 이 식은 SM별 scheduler가 점유하는 L1 working set을 L2 총용량에서 먼저 빼는 보수적 잔여 용량입니다. 음수 잔여는 사용 가능 용량 0으로 닫습니다.", "hatir.derive-multilevel"),
                        ("보드 해석기는 카드 최대 PCIe 세대와 실제 협상 세대 중 작은 값을 사용합니다. `resolve_board_from_nvidia_smi_outputs`가 link 값을 읽고, `_finalize_resolution`이 effective link를 닫습니다. 폭도 같은 원칙으로 처리합니다.", "schema.finalize-board-link"),
                    ],
                    "bullets": ["L2와 L1은 용량·재사용 경계가 다른 계층입니다.", "카드 사양의 최대 링크와 실제 협상 링크는 혼용하지 않습니다.", "누락 필드에 fallback을 넣기보다 계약을 실패시킵니다."],
                    "checkpoint": "L2 잔여 용량식과 PCIe effective generation의 `min(card_max, negotiated)` 규칙을 설명할 수 있으면 통과입니다.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "비용에 들어가는 물리 값",
                    "transition": "트윈과 보드 리졸버가 정한 값만 분석 입력입니다. 마지막 체크포인트에서 관측치·선언치·상한을 구분합니다.",
                    "body": [
                        ("`hatir.cost.derive_multilevel`은 선택한 stack의 boundary, 용량, bandwidth, tile, double-buffer 선언을 비용으로 접습니다. `residency`가 HATIR의 inter-kernel working-set 정책을 결정하지는 않습니다. `hw_cache`와 `sw_managed`의 의미는 스키마 역할에 따라 다릅니다.", "hatir.derive-multilevel"),
                        ("협상된 PCIe 세대가 제공되면 상한을 낮출 수는 있어도 높일 수는 없습니다. 협상 정보가 없을 때의 정책은 트윈의 strictness와 호출 계약에 따르며, 페이지가 관측값을 추정해 채우지 않습니다.", "schema.resolve-board-assembly"),
                    ],
                    "bullets": ["근거: 선택된 트윈과 명시적인 negotiated-link 입력.", "상한: 구조 검증은 보드 실측이나 PPA sign-off가 아닙니다.", "후속 비용: memory tier와 tile별 분석은 커널 가이드에서 다룹니다."],
                    "checkpoint": "각 입력값을 source-declared, observed, unresolved 중 하나로 표시할 수 있으면 통과입니다.",
                },
            ],
        },
        "en": {
            "title": "Hardware: Twins and negotiated links",
            "kicker": "Technical guide 02 · Resource contract",
            "lead": "A HAT hardware twin declares components, memory tiers, and execution targets. The cost model uses those hardware properties along with the negotiated link settings.",
            "image_alt": "Accelerator compute with HBM, L2, and host-memory tiers",
            "image_caption": "The twin describes memory and execution tiers as a connected structure.",
            "image_limit": "Simplification limit: board wiring, NUMA topology, and runtime observations are omitted.",
            "sections": [
                {
                    "zoom": "Z0", "title": "The twin is an input contract",
                    "transition": "Now that the declared resources are clear, the next layer shows how to read them as a graph and execution path.",
                    "body": [
                        ("A `.hw` file declares HBM, DRAM, L2, shared memory, compute leaves, and their connections. `hat-schema` reads and validates the file; the twin itself is neither a runtime measurement nor a cost model.", "schema.level"),
                        ("When a parent contains multiple engines or accelerators, retain the hierarchy as a graph. Automatically choosing the first or longest path can change the resource target.", "schema.level-graph"),
                    ],
                    "bullets": ["The twin records declared structure, values, and their provenance.", "Measured and assumed values need separate provenance.", "A structurally valid twin does not prove measurements on a physical board."],
                    "checkpoint": "Pass when you can distinguish twin validation from physical hardware measurement.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "From graph to selected stack",
                    "transition": "Once the target is fixed, each tier can enter the cost input. Next, close implicit defaults and link ceilings.",
                    "body": [
                        ("`LevelGraph` retains the component tree and multiple execution targets. To cost one operator, select its path explicitly, for example with `stack(target)`, from backing memory through the compute leaf.", "schema.level-graph"),
                        ("`LevelStack` is the ordered projection of that selected path. `validate_twin` detects structural errors; it does not measure missing physical parameters or fill them with a cost model.", "schema.validate-twin"),
                    ],
                    "diagram": "hardware",
                    "diagram_caption": "Board resolution, target selection, and declared resources form one path.",
                    "diagram_limit": "Simplification limit: not all host/device edge types or simultaneous targets are shown.",
                    "bullets": ["A multi-target twin requires a target ID.", "Only values in the selected stack enter its memory-capacity and bandwidth path.", "Invalid topology and incomplete evidence are distinct states."],
                    "checkpoint": "Pass when you can select an accelerator ID and trace its path from HBM to the compute leaf.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "Close defaults and resolve the link",
                    "transition": "Silent defaults can no longer lower a cost. The final layer follows this contract into L2 capacity and PCIe speed.",
                    "body": [
                        ("A strict twin sets `strict_zero_fallback=True` so undeclared values cannot be replaced silently. Missing values remain unresolved or fail the path. `Level` separately defines physical-field meaning and role-based residency defaults.", "schema.level"),
                        ("The persistent L2 working pool is `max(0, C_L2 − N_SM × scheds × C_L1)`. It subtracts the per-SM scheduler L1 working set from total L2 capacity first; negative remainder closes to zero usable capacity.", "hatir.derive-multilevel"),
                        ("Board resolution takes the smaller of the card’s PCIe maximum and the negotiated generation. `resolve_board_from_nvidia_smi_outputs` reads link facts and `_finalize_resolution` closes the effective link. Width follows the same rule.", "schema.finalize-board-link"),
                    ],
                    "bullets": ["L2 and L1 have different capacity and reuse boundaries.", "Do not conflate the card’s link maximum with its negotiated link.", "Fail the contract when a required field is absent instead of adding a fallback."],
                    "checkpoint": "Pass when you can state the remaining-L2 equation and `min(card_max, negotiated)` for PCIe generation.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "Physical inputs that enter cost",
                    "transition": "Only values chosen by the twin and board resolver enter analysis. The final checkpoint separates observations, declarations, and limits.",
                    "body": [
                        ("`hatir.cost.derive_multilevel` folds the selected stack’s boundaries, capacities, bandwidths, tiles, and double-buffer declarations into cost. `residency` does not define HATIR’s inter-kernel working-set policy; `hw_cache` and `sw_managed` have separate schema meanings.", "hatir.derive-multilevel"),
                        ("Negotiated PCIe data can lower a link ceiling but cannot raise it. When negotiation is absent, policy follows the twin’s strictness and call contract; the guide does not invent an observed value.", "schema.resolve-board-assembly"),
                    ],
                    "bullets": ["Evidence: the selected twin and explicit negotiated-link input.", "Limit: structural validation is not board measurement or PPA sign-off.", "Next: the kernel guide follows memory tiers and tiles into operator cost."],
                    "checkpoint": "Pass when you can classify each input as source-declared, observed, or unresolved.",
                },
            ],
        },
    },
    "03-kernels": {
        "image": "multi-fidelity-funnel.png",
        "ko": {
            "title": "커널: 타일에서 비용까지",
            "kicker": "기술 가이드 03 · HATIR L2",
            "lead": "HATIR가 커널 호출 하나의 비용을 계산하는 과정을 살펴봅니다. 타일마다 필요한 연산량과 메모리 계층 사이에서 재사용하는 데이터를 추적합니다.",
            "image_alt": "넓은 분석 수준에서 커널 경로와 비용 상세로 좁혀지는 흐름",
            "image_caption": "커널 분석은 호출 의미와 계층별 이동을 연결합니다.",
            "image_limit": "단순화 한계: 그림은 특정 커널의 occupancy, launch, synchronization 세부를 나타내지 않습니다.",
            "sections": [
                {
                    "zoom": "Z0", "title": "연산을 계층에 놓는다",
                    "transition": "한 연산의 의미를 확인했습니다. 다음에는 MAC 타일이 여러 메모리 경계를 통과하는 순서를 봅니다.",
                    "body": [
                        ("커널 빌더는 shape와 dtype에서 작업량을 구성하고, 트윈에서 memory/compute tier를 선택합니다. HATIR L2는 CUDA 실행을 수행하지 않고 분석 plan을 만듭니다.", "hatir.derive-multilevel"),
                        ("기본 행렬 연산은 `D = A × B + C`입니다. 타일은 전체 행렬을 작은 출력 블록과 축소 구간으로 나눠 중간 결과를 재사용 가능한 저장소에 유지합니다.", "hatir.mla-prefill"),
                    ],
                    "bullets": ["shape는 계산 도메인을 정합니다.", "tile은 저장소 경계에서 한 번에 다루는 부분 문제입니다.", "계산 수와 bytes는 서로 다른 비용 항목입니다."],
                    "checkpoint": "행렬식, 입력 shape, 출력 shape를 연결해 설명할 수 있으면 통과입니다.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "MAC/MMA 타일 경로",
                    "transition": "타일의 계산 의미를 고정했습니다. 다음 단계는 각 메모리 수준이 어떤 bytes를 받고 재사용하는지 추적합니다.",
                    "body": [
                        ("MAC은 입력 곱과 누산을 한 출력 위치에 누적하고, MMA는 타일 단위 행렬 곱을 Tensor Core 계층에 매핑합니다. HATIR plan은 kernel builder가 고른 tile과 공간 분할, accumulation 작업을 기록합니다.", "hatir.derive-multilevel"),
                        ("Fused MoE 빌더는 router/top-k, expert GEMM1, activation, GEMM2, combine을 의존 DAG로 표현합니다. Decode에서 선택된 expert weight를 읽는 항은 명시하고, 관측되지 않은 prefill 분포는 임의로 확정하지 않습니다.", "hatir.fused-moe"),
                    ],
                    "bullets": ["HBM bytes는 backing store 경계에서 시작합니다.", "중간 출력이 fusion tier에 남으면 반복 backing reads를 줄일 수 있습니다.", "동일한 상위 makespan도 하위 stage 오차를 상쇄할 수 있습니다."],
                    "checkpoint": "타일이 어떤 경계에서 재사용을 만들고 MoE stage가 어떻게 연결되는지 설명할 수 있으면 통과입니다.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "HBM → L2 → 두 SMEM 버퍼 → 레지스터",
                    "transition": "이제 각 저장소의 역할을 나눕니다. 마지막 기술 단계에서는 실제 빌더가 처리하는 MLA·MoE와 닫힌 DeepEP 경계를 확인합니다.",
                    "body": [
                        ("HBM은 tile이 처음 읽고 결과를 기록하는 backing tier입니다. L2는 여러 SM이 재사용할 수 있는 온칩 캐시 경계입니다. 두 개의 SMEM buffer는 한 tile을 계산하는 동안 다음 tile의 transfer를 겹치도록 스케줄링할 수 있습니다.", "hatir.derive-multilevel"),
                        ("레지스터 파일은 현재 thread가 직접 소비하는 값과 accumulator를 가깝게 유지합니다. Tensor Core는 MMA 같은 matrix 연산을, SIMT ALU는 scalar·비행렬 연산을, SFU는 `exp2f` 같은 특수 함수를 맡습니다.", "hatir.mla-decode-latent"),
                    ],
                    "diagram": "kernel",
                    "diagram_caption": "데이터는 backing memory부터 tile-local operand와 실행 유닛까지 흐릅니다.",
                    "diagram_limit": "단순화 한계: bank conflict, warp schedule, pipeline stall, 실제 occupancy는 생략했습니다.",
                    "bullets": ["SMEM double buffer는 명시된 LevelTiling 결정입니다.", "전송 중첩은 메모리 residency 역할과 독립적으로 모델링됩니다.", "각 tier의 capacity와 bandwidth는 선택한 twin에서 가져옵니다."],
                    "checkpoint": "HBM·L2·SMEM·register·Tensor Core/SIMT/SFU 각각의 역할을 설명할 수 있으면 통과입니다.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "MLA·MoE 예제와 DeepEP 경계",
                    "transition": "일반 tile 모델을 실제 빌더에 연결합니다. 마지막 체크포인트는 계산되는 비용과 거부되는 비용을 구분합니다.",
                    "body": [
                        ("실행 예제는 고정 HATIR·hat-schema 의존성에서 A100 트윈을 읽고 MLA latent decode와 fused MoE의 분석 plan을 실행합니다. 예제 출력의 시간과 bytes는 분석 비용이며 GPU에서 측정한 지연이 아닙니다. <a href=\"../examples/kernel_costs.py\">예제 소스 열기</a> · 예제 twin bundle 경로를 로컬에서 전달해 실행합니다.", "hatir.mla-decode-latent"),
                        ("MLA 빌더는 `[B,H,D_lat]` query와 단일 공유 latent KV head를 검사한 뒤 QK MMA, softmax SIMT/SFU, PV MMA, split-KV combine을 비용화합니다. MoE 빌더는 명시한 입력 shape와 top-k 계약을 검증해 fused stage DAG를 만듭니다.", "hatir.fused-moe"),
                        ("DeepEP은 in-tree wrapper가 제공하는 payload dtype, token-copy 범위, capacity slots, metadata, dispatch/combine topology까지만 도출합니다. RDMA/IB kernel body는 외부 라이브러리에 있고 fabric cost model이 그 hierarchy를 나타내지 못하므로 `k_deep_ep`는 `DeepEPUnsupportedBoundary`로 닫습니다.", "hatir.deep-ep-cost-boundary"),
                        ("유효한 입력은 `derive_deep_ep_contract`로 검사할 수 있습니다. 그 결과는 지원된 계약이지 외부 통신 비용이 아닙니다. 특히 EP>1은 inner NVLink와 필요한 outer RDMA/IB가 참여자 수를 정확히 닫아야 합니다.", "hatir.derive-deepep-contract"),
                    ],
                    "bullets": ["실행 예제: `python docs/examples/kernel_costs.py &lt;hat-schema examples directory&gt;`.", "MLA·MoE plan은 실제 HATIR builder에서 도출합니다.", "DeepEP RDMA/IB 비용은 계산하지 않으며 수치 주장을 만들지 않습니다."],
                    "checkpoint": "예제 출력의 analytical 등급과 DeepEP의 unsupported boundary를 구분하면 통과입니다.",
                },
            ],
        },
        "en": {
            "title": "Kernels: From tiles to cost",
            "kicker": "Technical guide 03 · HATIR L2",
            "lead": "Follow one kernel call through HATIR’s cost model. For each tile, trace the work it performs and the data it reuses across memory levels.",
            "image_alt": "A flow that narrows from broad analysis levels into kernel and cost detail",
            "image_caption": "Kernel analysis connects operator meaning to tier-by-tier movement.",
            "image_limit": "Simplification limit: the diagram omits kernel-specific occupancy, launch, and synchronization details.",
            "sections": [
                {
                    "zoom": "Z0", "title": "Place the operation in the hierarchy",
                    "transition": "After the operation meaning is clear, the next layer follows a MAC tile across memory boundaries.",
                    "body": [
                        ("A kernel builder derives work from shapes and dtype, then selects memory and compute tiers from the twin. HATIR L2 constructs an analytical plan; it does not execute CUDA.", "hatir.derive-multilevel"),
                        ("The base matrix operation is `D = A × B + C`. Tiling partitions the full matrix into smaller output blocks and reduction ranges so intermediate values can stay in reusable storage.", "hatir.mla-prefill"),
                    ],
                    "bullets": ["Shapes define the computation domain.", "A tile is the subproblem handled at a storage boundary.", "Operation count and bytes are separate cost terms."],
                    "checkpoint": "Pass when you can connect the matrix equation, input shapes, and output shape.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "The MAC/MMA tile path",
                    "transition": "The tile’s compute meaning is fixed. Next, trace which bytes each memory level receives and reuses.",
                    "body": [
                        ("A MAC accumulates an input product into one output location; MMA maps tile-level matrix multiplication onto the Tensor Core layer. A HATIR plan records the builder’s tile, spatial partition, and accumulation work.", "hatir.derive-multilevel"),
                        ("The fused MoE builder expresses router/top-k, expert GEMM1, activation, GEMM2, and combine as a dependency DAG. Decode reads selected expert weights explicitly; unobserved prefill distributions are not invented.", "hatir.fused-moe"),
                    ],
                    "bullets": ["HBM bytes begin at the backing-store boundary.", "Keeping an intermediate at the fusion tier can reduce repeated backing reads.", "Lower-stage errors can cancel inside the same top-level makespan."],
                    "checkpoint": "Pass when you can explain where a tile creates reuse and how MoE stages connect.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "HBM → L2 → two SMEM buffers → registers",
                    "transition": "Now separate each storage role. The final technical layer checks the MLA/MoE builders and the closed DeepEP boundary.",
                    "body": [
                        ("HBM is the backing tier that first supplies a tile and receives its result. L2 is the on-chip cache boundary that can serve reuse across SMs. Two SMEM buffers can schedule the next tile’s transfer while the current tile is computed.", "hatir.derive-multilevel"),
                        ("The register file keeps values and accumulators close to the consuming thread. Tensor Cores handle matrix operations such as MMA; SIMT ALUs handle scalar and non-matrix work; SFUs handle special functions such as `exp2f`.", "hatir.mla-decode-latent"),
                    ],
                    "diagram": "kernel",
                    "diagram_caption": "Data moves from backing memory through tile-local operands to execution units.",
                    "diagram_limit": "Simplification limit: bank conflicts, warp scheduling, pipeline stalls, and physical occupancy are omitted.",
                    "bullets": ["SMEM double buffering is an explicit LevelTiling decision.", "Transfer overlap is modeled independently from memory-residency roles.", "Tier capacities and bandwidths come from the selected twin."],
                    "checkpoint": "Pass when you can explain the roles of HBM, L2, SMEM, registers, and Tensor Core/SIMT/SFU.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "MLA, MoE, and the DeepEP boundary",
                    "transition": "Connect the general tile model to actual builders. The final checkpoint separates computed cost from rejected cost.",
                    "body": [
                        ("The runnable example loads an A100 twin from a supplied pinned HATIR and hat-schema environment, then runs MLA latent decode and fused-MoE analytical plans. Printed time and bytes are analytical cost, not GPU-measured latency. <a href=\"../../examples/kernel_costs.py\">Open the example source</a>; pass the local twin-bundle directory when running it.", "hatir.mla-decode-latent"),
                        ("The MLA builder checks `[B,H,D_lat]` queries and one shared latent KV head, then costs QK MMA, softmax SIMT/SFU, PV MMA, and split-KV combine. The MoE builder validates explicit input shapes and top-k contract before deriving the fused stage DAG.", "hatir.fused-moe"),
                        ("DeepEP derives only the payload dtype, token-copy bounds, capacity slots, metadata, and dispatch/combine topology exposed by its in-tree wrapper. The RDMA/IB kernel body is external, and the fabric model cannot represent that hierarchy, so `k_deep_ep` fails closed with `DeepEPUnsupportedBoundary`.", "hatir.deep-ep-cost-boundary"),
                        ("Valid inputs can be checked with `derive_deep_ep_contract`. That result is a supported contract, not an external communication cost. For EP>1, inner NVLink and required outer RDMA/IB levels must close the participant count exactly.", "hatir.derive-deepep-contract"),
                    ],
                    "bullets": ["Run with `python docs/examples/kernel_costs.py &lt;hat-schema examples directory&gt;`.", "MLA and MoE plans come from the actual HATIR builders.", "RDMA/IB cost is not computed; the guide makes no numeric claim for it."],
                    "checkpoint": "Pass when you distinguish the example’s analytical grade from DeepEP’s unsupported boundary.",
                },
            ],
        },
    },
    "04-state": {
        "image": "tiered-memory-hierarchy.png",
        "ko": {
            "title": "상태: KV, GDN, 공유와 스필",
            "kicker": "기술 가이드 04 · 시퀀스 상태",
            "lead": "시퀀스 상태가 차지하는 바이트 수와 메모리에 머무는 시간을 따로 추적합니다. prefix 공유, 하이브리드 캐시, 선점, 느린 계층으로의 이동에서 이 두 값이 어떻게 달라지는지 살펴봅니다.",
            "image_alt": "공유 상태와 계층 메모리의 배치 관계",
            "image_caption": "블록 상태는 중복 참조와 tier별 점유를 따로 추적합니다.",
            "image_limit": "단순화 한계: 그림은 물리 tensor 주소·실제 DMA·동시 세션 타이밍을 나타내지 않습니다.",
            "sections": [
                {
                    "zoom": "Z0", "title": "요청보다 오래 사는 상태",
                    "transition": "상태가 재사용되는 이유를 봤습니다. 다음에는 attention 계보별로 저장 형태와 정렬 계약을 구분합니다.",
                    "body": [
                        ("요청이 끝나도 공유 prefix나 직전 대화 turn의 상태는 캐시에 남을 수 있습니다. 시퀀스 모델은 단순한 tensor 크기 합이 아니라 고유 블록, 참조 수, private tail, tier 위치를 구분해야 합니다.", "sequence.live-snapshot"),
                        ("Dense GQA는 attention KV 블록을, 하이브리드 모델은 KV와 recurrent/GDN state를, MLA는 압축 latent vector를 다룹니다. 이들은 같은 cache manager에서 별도 group과 page geometry를 가질 수 있습니다.", "sequence.hybrid-page-spec"),
                    ],
                    "bullets": ["resident byte와 logical sequence byte는 같지 않을 수 있습니다.", "공유 prefix는 고유 블록을 한 번만 셉니다.", "모델 계보가 달라도 상태는 같은 schema를 통과해야 합니다."],
                    "checkpoint": "상태의 총합과 실제 고유 점유량이 왜 다를 수 있는지 설명할 수 있으면 통과입니다.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "GQA·하이브리드 HMA·MLA",
                    "transition": "각 계보의 상태 모양을 구분했습니다. 다음에는 page geometry와 reference-counted tracking이 점유량을 만드는 방식을 봅니다.",
                    "body": [
                        ("Dense GQA는 local KV head 수에 따라 attention block 크기를 계산합니다. Qwen3.6 하이브리드는 KV page와 30-layer GDN state snapshot의 경계를 함께 고려해 [[VDHybridTokens]]-token 정렬을 사용합니다.", "sequence.hybrid-page-spec"),
                        ("DeepSeek MLA는 512-dimension compressed KV rank와 64-dimension RoPE component를 합친 576-value latent vector를 TP rank마다 복제합니다. 이 모델은 K/V 두 벌을 저장하거나 head 차원으로 나누는 방식과 다릅니다.", "sequence.hybrid-page-spec"),
                        ("별도 connector/watcher audit fixture의 3,264 B/slot은 2 FA block × 1,024 B에 GDN 1,216 B를 더한 축소 검증 입력입니다. 이는 Qwen의 완전한 528-token HMA page 총량이나 실물 페이지 측정치가 아닙니다.", "hattorch.connector-audit-fixture"),
                    ],
                    "diagram": "state",
                    "diagram_caption": "계보별 KV/GDN/latent 상태가 공유와 tier 경계를 만납니다.",
                    "diagram_limit": "단순화 한계: 실제 model-specific page tensor와 cache allocator 내부 배열은 생략했습니다.",
                    "bullets": ["528-token alignment는 HMA page 계약입니다.", "3,264 B는 별도 소형 audit fixture의 slot 값입니다.", "576 차원 latent 값은 TP rank에 복제되는 MLA 표현입니다."],
                    "checkpoint": "528-token HMA 경계, 3,264 B fixture, 576차원 MLA latent를 서로 다른 수량으로 구분하면 통과입니다.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "Refcount, LIFO 선점, 느린 tier",
                    "transition": "블록의 소유 관계를 정했습니다. 마지막 단계는 모델링된 이동량과 실제 장치 전송을 분리합니다.",
                    "body": [
                        ("`RefCountedLiveBlockTracker`는 공유된 full-attention prefix와 GDN snapshot을 고유 블록으로 세고, partial block과 diverged tail은 sequence별 copy-on-write 영역으로 둡니다. 완료·선점 때 참조를 해제합니다.", "sequence.live-acquire"),
                        ("live HBM block이 부족할 때 policy engine은 LIFO로 가장 최근 활성 sequence부터 선점할 수 있습니다. `TieredSequenceCache`는 hot tier 점유와 spill/fetch/promote bookkeeping을 모델링합니다.", "sequence.cache-put"),
                        ("Multi-turn scheduler는 `tool_call_latency_ns` 구간 동안 다른 세션이 동일한 HBM 및 host_dram/HBF 용량을 두고 경쟁하는 경우를 재현합니다. 이는 시간창을 가진 시뮬레이션이지 live server의 observed tool wait가 아닙니다.", "sequence.multiturn-schedule"),
                        ("별도 test는 128 GiB HBF와 128 GiB CXL, 합계 256 GiB tier pool을 초기화 때 실제 bytes를 잡지 않고 metadata-only로 선언한 뒤 필요한 block만 materialize하는 동작을 확인합니다. 이는 256 GiB의 실물 HBF 용량이 아닙니다.", "hattorch.connector-audit-fixture"),
                    ],
                    "bullets": ["HBF와 CXL은 서로 다른 tier입니다.", "lazy capacity test는 예약 선언과 실제 materialized bytes를 구별합니다.", "LIFO 정책은 관측된 구현 정책이며 보편적인 최적 정책이라는 뜻은 아닙니다."],
                    "checkpoint": "선점 정책, lazy capacity, tool-wait contention이 각각 어떤 코드 계약인지 설명할 수 있으면 통과입니다.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "PCIe 예측과 구현의 상한",
                    "transition": "이동 경로를 비용으로 바꾸되 물리 실행을 주장하지 않습니다. 마지막 체크포인트는 측정·예측·시뮬레이션 등급을 분리합니다.",
                    "body": [
                        ("`pcie_host_dram_spill`은 pinned host_dram에 대한 D2H spill과 H2D restore를 방향별로 예측합니다. 협상 PCIe link와 twin의 tier physics가 입력이며 각 방향은 서로 다른 latency·bandwidth bottleneck을 가질 수 있습니다.", "hatir.pcie-spill-builder"),
                        ("Stage B.1 spill 정합은 [[VDSpillCases]] cases, [[VDSpillDirections]] directions를 포함하고 Blind-Lock [[VDBlindSpill]]%에서 물리 폐쇄 [[VDRepairSpill]]%로 바뀝니다. 이 값은 예측과 transfer evidence의 오차이며, 시뮬레이터가 실제 PCIe DMA를 수행했다는 증거가 아닙니다.", "hatir.pcie-spill-predictor"),
                        ("같은 transfer evidence의 D2H bandwidth는 [[VDSpillLow]]–[[VDSpillHigh]] GB/s, H2D restore는 [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s 범위입니다. 방향을 합산하지 말고 각 링크가 어느 bottleneck에서 닫혔는지 봅니다.", "hatir.pcie-spill-builder"),
                        ("`hat-sequence`의 policy engine은 cache-state, spill, preemption, multi-turn window를 시뮬레이션합니다. pinned source README는 실제 tensor 이동이나 live vLLM connector가 구현된 제품이라고 주장하지 않습니다.", "sequence.live-snapshot"),
                        ("HAT RP는 트윈에서 tier capacity와 runtime occupancy를 읽어 HBM peak·secondary-tier ledger를 계산합니다. `account_from_twin`은 자원 근거를 트윈에 결속하므로 sequence simulation 결과를 실물 allocation으로 바꾸지 않습니다.", "rp.account-from-twin"),
                        ("`derive_hma_dedup_live_kv_mamba_bytes`는 고유 shared KV와 GDN/Mamba state 점유를 분리합니다. 공유 블록을 요청별로 합산하는 naive total은 live resident bytes와 같지 않습니다.", "rp.derive-hma-live-bytes"),
                        ("`compute_hbm_peak_accounting`은 reserved peak와 active live 사용량을 별도 지표로 기록합니다. 두 값은 다른 질문에 답하므로 한 숫자로 합치지 않습니다.", "rp.compute-hbm-peak"),
                    ],
                    "bullets": ["측정값: 별도 transfer evidence의 PCIe 방향별 결과.", "예측값: twin과 negotiated link에서 유도한 분석 비용.", "시뮬레이션: 상태 정책과 세션 간 contention의 모델 결과."],
                    "checkpoint": "세 등급 중 하나를 각 수치에 붙이고 physical DMA 주장을 피하면 통과입니다.",
                },
            ],
        },
        "en": {
            "title": "State: KV, GDN, sharing, and spill",
            "kicker": "Technical guide 04 · Sequence state",
            "lead": "Track how many bytes each sequence holds and how long they stay resident. Follow that state through prefix sharing, hybrid caching, preemption and transfers to a slower tier.",
            "image_alt": "Shared sequence state placed across a tiered memory hierarchy",
            "image_caption": "Block state tracks shared references separately from occupancy by tier.",
            "image_limit": "Simplification limit: tensor addresses, physical DMA, and concurrent session timing are omitted.",
            "sections": [
                {
                    "zoom": "Z0", "title": "State can outlive a request",
                    "transition": "After seeing why state is reused, the next layer separates storage geometry by attention lineage.",
                    "body": [
                        ("A shared prefix or previous conversation turn can remain resident after a request ends. A sequence model must distinguish unique blocks, reference counts, private tails, and tier placement instead of summing logical tensor sizes.", "sequence.live-snapshot"),
                        ("Dense GQA uses attention KV blocks; a hybrid model combines KV with recurrent/GDN state; MLA uses compressed latent vectors. These lineages can share a manager while keeping distinct cache groups and page geometry.", "sequence.hybrid-page-spec"),
                    ],
                    "bullets": ["Resident bytes and logical per-sequence bytes can differ.", "A shared prefix counts as one unique block.", "Different model lineages still pass through the same state schema."],
                    "checkpoint": "Pass when you can explain why logical state totals can exceed unique resident occupancy.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "GQA, hybrid HMA, and MLA",
                    "transition": "The storage shape is now clear for each lineage. Next, see how page geometry and reference tracking produce occupancy.",
                    "body": [
                        ("Dense GQA derives attention-block size from local KV heads. The Qwen3.6 hybrid aligns KV pages with 30-layer GDN state snapshots at a [[VDHybridTokens]]-token boundary.", "sequence.hybrid-page-spec"),
                        ("DeepSeek MLA combines a 512-dimension compressed KV rank and a 64-dimension RoPE component into a 576-value latent vector replicated across TP ranks. This differs from storing separate K and V tensors or sharding across KV heads.", "sequence.hybrid-page-spec"),
                        ("A separate connector/watcher audit fixture uses 3,264 B/slot: two FA blocks × 1,024 B plus 1,216 B for GDN. It is a reduced validation input, not the total size of Qwen’s full 528-token HMA page or a physical page measurement.", "hattorch.connector-audit-fixture"),
                    ],
                    "diagram": "state",
                    "diagram_caption": "Lineage-specific KV/GDN/latent state crosses sharing and tier boundaries.",
                    "diagram_limit": "Simplification limit: model-specific page tensors and allocator arrays are omitted.",
                    "bullets": ["The 528-token alignment is an HMA page contract.", "3,264 B belongs to a separate small audit fixture.", "The 576-dimensional latent representation is replicated across TP ranks."],
                    "checkpoint": "Pass when you distinguish the 528-token HMA boundary, 3,264 B fixture, and 576-dimensional MLA latent.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "References, LIFO preemption, and slow tiers",
                    "transition": "Block ownership is explicit. The final layer separates modeled movement from physical device transfers.",
                    "body": [
                        ("`RefCountedLiveBlockTracker` counts shared full-attention prefixes and GDN snapshots as unique blocks, while partial blocks and diverged tails remain per-sequence copy-on-write state. It releases references when a sequence completes or is preempted.", "sequence.live-acquire"),
                        ("When live HBM blocks run out, the policy engine can preempt the most recently active sequence using LIFO. `TieredSequenceCache` models hot-tier occupancy and spill/fetch/promote bookkeeping.", "sequence.cache-put"),
                        ("The multi-turn scheduler models other sessions competing for finite HBM and host_dram/HBF capacity during each `tool_call_latency_ns` window. This is a timed simulation, not an observed tool-wait duration on a live server.", "sequence.multiturn-schedule"),
                        ("A separate test declares 128 GiB HBF and 128 GiB CXL tiers, 256 GiB total, without allocating their bytes at initialization; it materializes blocks only when needed. This is not 256 GiB of physical HBF capacity.", "hattorch.connector-audit-fixture"),
                    ],
                    "bullets": ["HBF and CXL are separate tiers.", "A lazy-capacity test distinguishes declared capacity from materialized bytes.", "LIFO is an implemented policy, not a claim that it is universally optimal."],
                    "checkpoint": "Pass when you can state the separate code contracts for preemption, lazy capacity, and tool-wait contention.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "PCIe prediction and implementation limits",
                    "transition": "Turn movement paths into cost without claiming physical execution. The final checkpoint separates measurement, prediction, and simulation grades.",
                    "body": [
                        ("`pcie_host_dram_spill` predicts D2H spill and H2D restore to pinned host_dram separately. Inputs include the negotiated PCIe link and tier physics from the twin; each direction can have a different latency and bandwidth bottleneck.", "hatir.pcie-spill-builder"),
                        ("Stage B.1 spill alignment covers [[VDSpillCases]] cases and [[VDSpillDirections]] directions. Error moves from Blind-Lock [[VDBlindSpill]]% to physical closure [[VDRepairSpill]]%. This is prediction error against transfer evidence; it does not show that the simulator performed PCIe DMA.", "hatir.pcie-spill-predictor"),
                        ("For the same transfer evidence, D2H bandwidth spans [[VDSpillLow]]–[[VDSpillHigh]] GB/s and H2D restore spans [[VDRestoreLow]]–[[VDRestoreHigh]] GB/s. Keep directions separate and identify which bottleneck closes each link.", "hatir.pcie-spill-builder"),
                        ("The `hat-sequence` policy engine simulates cache state, spill, preemption, and multi-turn windows. Its pinned source README does not claim that physical tensors move or that a live vLLM connector is implemented.", "sequence.live-snapshot"),
                        ("HAT RP reads tier capacity and runtime occupancy from the twin to build HBM-peak and secondary-tier ledgers. `account_from_twin` binds resource evidence to the twin; it does not turn a sequence simulation result into a physical allocation.", "rp.account-from-twin"),
                        ("`derive_hma_dedup_live_kv_mamba_bytes` separates occupancy for unique shared KV and GDN/Mamba state. A naive per-request sum is not the same as live resident bytes.", "rp.derive-hma-live-bytes"),
                        ("`compute_hbm_peak_accounting` records reserved peak and active live use as separate measures. They answer different questions and must not be collapsed into one number.", "rp.compute-hbm-peak"),
                    ],
                    "bullets": ["Measurement: separate transfer evidence for each PCIe direction.", "Prediction: analytical cost derived from the twin and negotiated link.", "Simulation: modeled state policy and cross-session contention."],
                    "checkpoint": "Pass when you assign one of these grades to every number and avoid claiming physical DMA.",
                },
            ],
        },
    },
    "05-validation": {
        "image": "multi-fidelity-funnel.png",
        "ko": {
            "title": "검증: 설계 탐색과 봉인 게이트",
            "kicker": "기술 가이드 05 · 증거의 범위",
            "lead": "HAT Plane은 후보를 비교하고 HAT Validation은 주장을 대조합니다. 결과를 읽을 때는 어떤 집단을 비교했는지, 오차를 어떤 값으로 나눴는지, 어느 결과까지 봉인했는지 확인합니다.",
            "image_alt": "설계 탐색 후보가 단계별 검증 게이트를 거쳐 봉인되는 흐름",
            "image_caption": "탐색 결과와 독립 검증 결과는 서로 다른 질문에 답합니다.",
            "image_limit": "단순화 한계: 개별 run의 원시 trace, 예외 입력, 수락 경계는 표시하지 않았습니다.",
            "sections": [
                {
                    "zoom": "Z0", "title": "후보와 증거를 구분한다",
                    "transition": "HAT Plane과 HAT Validation의 역할을 확인했습니다. 다음에는 후보 비교가 어떤 계약을 지키는지 봅니다.",
                    "body": [
                        ("HAT Plane은 `.hw` 트윈과 kernel 계획을 바꿔 비용·trade-off를 탐색하는 워크벤치입니다. `canonical_passthrough`는 비교 기준 경로를 그대로 전달하는 계약이므로, 새 모델이나 새 커널의 실측 성공을 대신하지 않습니다.", "plane.build-matrix"),
                        ("HAT Validation은 독립 실행에서 증거 identity, 그래프·자원 산출물, gate verdict를 대조하고 봉인합니다. 한쪽의 Pareto 후보가 다른 쪽의 독립 검증을 통과했다는 뜻은 아닙니다.", "validation.evaluate-verdict"),
                    ],
                    "bullets": ["DSE는 무엇을 비교할지 고릅니다.", "Validation은 선언·예측·측정 결과가 계약과 맞는지 검사합니다.", "후보가 좋아 보이는 것과 검증된 것은 다른 상태입니다."],
                    "checkpoint": "탐색 산출물과 독립 봉인 산출물의 역할을 구분하면 통과입니다.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "비교 가능한 cohort와 Pareto 보호",
                    "transition": "후보 집합의 동질성을 고정했습니다. 다음에는 실험 해상도와 실패가 남는 위치를 확인합니다.",
                    "body": [
                        ("Pareto 비교는 같은 모델 계보·하드웨어·실행 모드처럼 동질 조건을 유지한 cohort 안에서 해야 합니다. 다른 cohort의 points를 한 front에 섞으면 자원이나 정확도 차이가 최적화 효과처럼 보일 수 있습니다.", "plane.extract-kpis"),
                        ("HAT Plane의 matrix builder는 입력 조건을 명시적으로 확장하고, physics monotonicity 검사로 단순한 용량·대역폭 변경이 반대 방향 결과를 내는 오류를 찾습니다.", "plane.physics-monotonicity"),
                    ],
                    "diagram": "validation",
                    "diagram_caption": "설계 후보와 검증 산출물은 별도 파이프라인으로 연결됩니다.",
                    "diagram_limit": "단순화 한계: 적대적 gate 각각의 규칙과 재현 패키지 내부는 생략했습니다.",
                    "bullets": ["1:1 `canonical_passthrough`는 기준 경로의 identity를 보존합니다.", "cohort key는 비교 전에 고정합니다.", "Pareto front는 동일한 목적·제약 정의에서만 해석합니다."],
                    "checkpoint": "후보 두 점을 비교할 때 필요한 cohort 조건을 말할 수 있으면 통과입니다.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "정량 오차와 별도 회귀 집합",
                    "transition": "집계 오차의 분모를 고정했습니다. 마지막 단계에서는 blind-lock과 물리 폐쇄를 나란히 표시합니다.",
                    "body": [
                        ("Makespan MAPE는 VDCasesAll [[VDCasesAll]]개(Full [[VDCasesFullFortyEight]] + Window [[VDCasesWindowSixteen]])를 분모로 계산한 [[VDMakespanMapeAll]]%입니다. Full 구간은 [[VDMakespanMapeFullFortyEight]]%, Window 구간은 [[VDMakespanMapeWindowSixteen]]%로 분리합니다.", "plane.extract-kpis"),
                        ("별도의 72-case canonical regression은 `zero_bit_sections`의 KPI/case 일치만 검사합니다. 이 회귀 집합은 Makespan MAPE의 분모가 아니며, 오차 통계에 섞지 않습니다.", "validation.evaluate-verdict"),
                        ("Stage B.1의 Live HBM MAPE는 v5.1 Blind-Lock [[VDBlindHbm]]%와 v5.2 physical closure [[VDRepairHbm]]%를 각각 표시합니다. 이 두 값은 같은 필드의 서로 다른 단계 결과이며, total capacity나 실물 측정 보증을 뜻하지 않습니다.", "validation.evaluate-verdict"),
                    ],
                    "bullets": ["Makespan 분모: 64개, Full 48 + Window 16.", "Canonical regression: 별도 72개, KPI/case zero-bit 일치만.", "Stage B.1 closure: [[VDClosureFixed]] FIXED, [[VDClosurePartial]] PARTIAL, [[VDClosureOpen]] OPEN 중 미해결 항목도 보입니다."],
                    "checkpoint": "세 집합과 두 Live HBM 결과를 서로 다른 분모·단계로 설명할 수 있으면 통과입니다.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "민감도, 미해결 항목, 다음 단계",
                    "transition": "수치가 무엇을 포함하는지 정리했습니다. 마지막 체크포인트는 다음 해상도를 약속하되 현재 등급을 올려 말하지 않습니다.",
                    "body": [
                        ("HAT Plane의 12/02-A1 민감도는 SMEM [[VDPilotSmem]] B와 bridge 가정이 바뀌는 지점에서 [[VDPilotDelta]] ms의 변화를 보입니다. 이는 해당 구성에서 민감도를 확인한 결과이며 모든 모델·보드에 동일하게 적용되는 고정 비용은 아닙니다.", "plane.verify-reports"),
                        ("DSE 집합은 [[VDDsePoints]]개 점과 [[VDDseComparableGroups]]개 비교 가능한 그룹으로 나눠 읽습니다. 전체 점 수를 한 Pareto cohort의 크기로 오해하지 않습니다.", "plane.build-matrix"),
                        ("Stage B.1은 v5.1 Blind-Lock과 v5.2 physics closure를 분리해 오차 원인을 복구했습니다. 아직 PARTIAL·OPEN 항목은 남아 있으며, Stage C의 CostLevel.L3 hat-replay는 로드맵입니다. 현재 자료에서 L3 완료를 주장하지 않습니다.", "validation.seal-source"),
                    ],
                    "bullets": ["요약·상위 합계 옆에 하위 stage 절대 오차를 함께 둡니다.", "예측은 scale factor [[VDScaleFactor]]에서만 비교합니다.", "미해결 물리 경계는 다음 단계의 게이트로 남깁니다."],
                    "checkpoint": "현재 확인된 범위와 Stage C 목표를 분리해 말하면 통과입니다.",
                },
            ],
        },
        "en": {
            "title": "Validation: DSE and sealed gates",
            "kicker": "Technical guide 05 · Evidence scope",
            "lead": "HAT Plane compares candidates. HAT Validation checks the resulting claims. For each result, identify the comparison cohort, the denominator used to compute error and the scope of the seal.",
            "image_alt": "Design candidates moving through validation gates into a sealed result",
            "image_caption": "Design-space exploration and independent validation answer different questions.",
            "image_limit": "Simplification limit: raw per-run traces, adversarial inputs, and acceptance rules are omitted.",
            "sections": [
                {
                    "zoom": "Z0", "title": "Separate candidates from evidence",
                    "transition": "After assigning the Plane and Validation roles, the next layer checks the contracts used to compare candidates.",
                    "body": [
                        ("HAT Plane is a workbench for exploring cost and trade-offs by changing `.hw` twins and kernel plans. `canonical_passthrough` preserves the baseline path for comparison; it does not substitute for measured success on a new model or kernel.", "plane.build-matrix"),
                        ("HAT Validation compares evidence identity, graph/resource artifacts, and gate verdicts in an independent run, then seals the result. A Pareto candidate on one side has not thereby passed independent validation on the other.", "validation.evaluate-verdict"),
                    ],
                    "bullets": ["DSE selects what to compare.", "Validation checks whether declared, predicted, and measured results match their contracts.", "A promising candidate and a validated candidate are different states."],
                    "checkpoint": "Pass when you can distinguish exploration artifacts from independently sealed evidence.",
                    "next": "z1",
                },
                {
                    "zoom": "Z1", "title": "Comparable cohorts and Pareto protection",
                    "transition": "The candidate set is now homogeneous. Next, inspect experiment fidelity and where failures remain visible.",
                    "body": [
                        ("Pareto comparisons must stay within a homogeneous cohort, such as one model lineage, hardware, and execution mode. Combining points from different cohorts can make a resource or accuracy difference look like an optimization effect.", "plane.extract-kpis"),
                        ("The HAT Plane matrix builder expands explicit input conditions, while its physics-monotonicity check catches contradictions where a simple capacity or bandwidth change produces an opposite-direction result.", "plane.physics-monotonicity"),
                    ],
                    "diagram": "validation",
                    "diagram_caption": "Design candidates and validation artifacts flow through separate pipelines.",
                    "diagram_limit": "Simplification limit: individual adversarial gate rules and reproduction packages are omitted.",
                    "bullets": ["1:1 `canonical_passthrough` preserves the baseline path’s identity.", "Fix the cohort key before comparing points.", "Interpret a Pareto front only with the same objective and constraints."],
                    "checkpoint": "Pass when you can name the cohort conditions needed to compare two candidates.",
                    "next": "z2",
                },
                {
                    "zoom": "Z2", "title": "Quantitative error and separate regression set",
                    "transition": "The aggregate error denominator is fixed. The final layer presents blind-lock and physical closure side by side.",
                    "body": [
                        ("Makespan MAPE is [[VDMakespanMapeAll]]% over VDCasesAll [[VDCasesAll]] cases (Full [[VDCasesFullFortyEight]] + Window [[VDCasesWindowSixteen]]). The Full and Window segments are [[VDMakespanMapeFullFortyEight]]% and [[VDMakespanMapeWindowSixteen]]%, respectively.", "plane.extract-kpis"),
                        ("A separate 72-case canonical regression checks only KPI/case equality in `zero_bit_sections`. It is not the Makespan MAPE denominator and must not be mixed into the error statistic.", "validation.evaluate-verdict"),
                        ("Stage B.1 Live HBM MAPE is shown separately for v5.1 Blind-Lock at [[VDBlindHbm]]% and v5.2 physical closure at [[VDRepairHbm]]%. These are two stage results for the same field; they do not mean total capacity or a physical measurement guarantee.", "validation.evaluate-verdict"),
                    ],
                    "bullets": ["Makespan denominator: 64 cases, Full 48 + Window 16.", "Canonical regression: a separate 72 cases, KPI/case zero-bit equality only.", "Stage B.1 closure retains unresolved items: [[VDClosureFixed]] FIXED, [[VDClosurePartial]] PARTIAL, and [[VDClosureOpen]] OPEN."],
                    "checkpoint": "Pass when you can explain the three sets and the two Live HBM values with separate denominators and stages.",
                    "next": "z3",
                },
                {
                    "zoom": "Z3", "title": "Sensitivity, open items, and the next phase",
                    "transition": "The included evidence is now explicit. The final checkpoint states a higher-resolution goal without upgrading the current result grade.",
                    "body": [
                        ("The HAT Plane 12/02-A1 sensitivity changes by [[VDPilotDelta]] ms at a configuration using [[VDPilotSmem]] B of SMEM and a bridge assumption. This result is local to that sensitivity case, not a fixed cost for every model and board.", "plane.verify-reports"),
                        ("Read the DSE space as [[VDDsePoints]] points across [[VDDseComparableGroups]] comparable groups. The total point count is not the size of one Pareto cohort.", "plane.build-matrix"),
                        ("Stage B.1 separates v5.1 Blind-Lock from v5.2 physics closure to repair error causes. PARTIAL and OPEN items remain. Stage C CostLevel.L3 hat-replay is a roadmap; this evidence does not claim L3 is complete.", "validation.seal-source"),
                    ],
                    "bullets": ["Show lower-stage absolute errors alongside summaries and top-level totals.", "Compare predictions only at scale factor [[VDScaleFactor]].", "Carry unresolved physics boundaries forward as gates for the next phase."],
                    "checkpoint": "Pass when you distinguish confirmed scope from the Stage C target.",
                },
            ],
        },
    },
}


DIAGRAMS = {
    "runtime": {
        "ko": '<svg viewBox="0 0 900 180" role="img" aria-label="vLLM API Server, EngineCore, Workers, OOT plugins, HATTorch, and HATIR flow"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="12" y="52" width="150" height="64" rx="4"/><rect x="188" y="52" width="145" height="64" rx="4"/><rect x="360" y="52" width="135" height="64" rx="4"/><rect x="522" y="34" width="160" height="100" rx="4"/><rect x="711" y="52" width="174" height="64" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M162 84H184 M333 84H356 M495 84H518 M682 84H707"/></g><g text-anchor="middle"><text x="87" y="80">API Server</text><text x="87" y="102" class="small">vLLM</text><text x="260" y="80">EngineCore</text><text x="260" y="102" class="small">vLLM</text><text x="427" y="80">Workers</text><text x="427" y="102" class="small">multiprocess</text><text x="602" y="63">OOT boundary</text><text x="602" y="88" class="small">Platform · AttentionBackend</text><text x="602" y="109" class="small">CustomOp · KV connector</text><text x="798" y="80">HATTorch → HATIR</text><text x="798" y="102" class="small">capture → cost</text></g></svg>',
        "en": '<svg viewBox="0 0 900 180" role="img" aria-label="vLLM process flow through OOT plugins, HATTorch, and HATIR"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="12" y="52" width="150" height="64" rx="4"/><rect x="188" y="52" width="145" height="64" rx="4"/><rect x="360" y="52" width="135" height="64" rx="4"/><rect x="522" y="34" width="160" height="100" rx="4"/><rect x="711" y="52" width="174" height="64" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M162 84H184 M333 84H356 M495 84H518 M682 84H707"/></g><g text-anchor="middle"><text x="87" y="80">API Server</text><text x="87" y="102" class="small">vLLM</text><text x="260" y="80">EngineCore</text><text x="260" y="102" class="small">vLLM</text><text x="427" y="80">Workers</text><text x="427" y="102" class="small">multiprocess</text><text x="602" y="63">OOT boundary</text><text x="602" y="88" class="small">Platform · AttentionBackend</text><text x="602" y="109" class="small">CustomOp · KV connector</text><text x="798" y="80">HATTorch → HATIR</text><text x="798" y="102" class="small">capture → cost</text></g></svg>',
    },
    "hardware": {
        "ko": '<svg viewBox="0 0 900 190" role="img" aria-label="보드 리졸버에서 실행 대상과 메모리 경로를 선택하는 도식"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="20" y="55" width="180" height="70" rx="4"/><rect x="250" y="55" width="175" height="70" rx="4"/><rect x="475" y="55" width="175" height="70" rx="4"/><rect x="700" y="55" width="175" height="70" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M200 90H246 M425 90H471 M650 90H696"/></g><g text-anchor="middle"><text x="110" y="82">Board facts</text><text x="110" y="105" class="small">card max · negotiated PCIe</text><text x="337" y="82">Target selection</text><text x="337" y="105" class="small">explicit execution path</text><text x="562" y="82">Twin stack</text><text x="562" y="105" class="small">HBM · L2 · SMEM · compute</text><text x="787" y="82">Cost inputs</text><text x="787" y="105" class="small">capacity · bandwidth · tile</text></g></svg>',
        "en": '<svg viewBox="0 0 900 190" role="img" aria-label="Board resolution selects an execution target and memory path"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="20" y="55" width="180" height="70" rx="4"/><rect x="250" y="55" width="175" height="70" rx="4"/><rect x="475" y="55" width="175" height="70" rx="4"/><rect x="700" y="55" width="175" height="70" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M200 90H246 M425 90H471 M650 90H696"/></g><g text-anchor="middle"><text x="110" y="82">Board facts</text><text x="110" y="105" class="small">card max · negotiated PCIe</text><text x="337" y="82">Target selection</text><text x="337" y="105" class="small">explicit execution path</text><text x="562" y="82">Twin stack</text><text x="562" y="105" class="small">HBM · L2 · SMEM · compute</text><text x="787" y="82">Cost inputs</text><text x="787" y="105" class="small">capacity · bandwidth · tile</text></g></svg>',
    },
    "kernel": {
        "ko": '<svg viewBox="0 0 900 260" role="img" aria-label="HBM에서 L2, 두 SMEM 버퍼, 레지스터를 지나 Tensor Core, SIMT, SFU로 흐르는 타일"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="22" y="82" width="110" height="70" rx="4"/><rect x="162" y="82" width="110" height="70" rx="4"/><rect x="302" y="45" width="135" height="64" rx="4"/><rect x="302" y="125" width="135" height="64" rx="4"/><rect x="467" y="82" width="115" height="70" rx="4"/><rect x="612" y="25" width="125" height="58" rx="4"/><rect x="612" y="101" width="125" height="58" rx="4"/><rect x="612" y="177" width="125" height="58" rx="4"/><rect x="767" y="82" width="112" height="70" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M132 117H158 M272 117L298 77 M272 117L298 157 M437 77L463 108 M437 157L463 126 M582 117H608 M737 54L763 96 M737 130H763 M737 206L763 138"/></g><g text-anchor="middle"><text x="77" y="111">HBM</text><text x="77" y="133" class="small">backing</text><text x="217" y="111">L2</text><text x="217" y="133" class="small">reuse</text><text x="369" y="72">SMEM A</text><text x="369" y="94" class="small">current tile</text><text x="369" y="152">SMEM B</text><text x="369" y="174" class="small">next tile</text><text x="524" y="111">Registers</text><text x="524" y="133" class="small">thread local</text><text x="674" y="50">Tensor Core</text><text x="674" y="72" class="small">MMA</text><text x="674" y="126">SIMT ALU</text><text x="674" y="148" class="small">scalar</text><text x="674" y="202">SFU</text><text x="674" y="224" class="small">exp2f</text><text x="823" y="111">D = A × B + C</text><text x="823" y="133" class="small">accumulate</text></g></svg>',
        "en": '<svg viewBox="0 0 900 260" role="img" aria-label="A tile flows from HBM through L2, two SMEM buffers, and registers to Tensor Core, SIMT, and SFU"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="22" y="82" width="110" height="70" rx="4"/><rect x="162" y="82" width="110" height="70" rx="4"/><rect x="302" y="45" width="135" height="64" rx="4"/><rect x="302" y="125" width="135" height="64" rx="4"/><rect x="467" y="82" width="115" height="70" rx="4"/><rect x="612" y="25" width="125" height="58" rx="4"/><rect x="612" y="101" width="125" height="58" rx="4"/><rect x="612" y="177" width="125" height="58" rx="4"/><rect x="767" y="82" width="112" height="70" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M132 117H158 M272 117L298 77 M272 117L298 157 M437 77L463 108 M437 157L463 126 M582 117H608 M737 54L763 96 M737 130H763 M737 206L763 138"/></g><g text-anchor="middle"><text x="77" y="111">HBM</text><text x="77" y="133" class="small">backing</text><text x="217" y="111">L2</text><text x="217" y="133" class="small">reuse</text><text x="369" y="72">SMEM A</text><text x="369" y="94" class="small">current tile</text><text x="369" y="152">SMEM B</text><text x="369" y="174" class="small">next tile</text><text x="524" y="111">Registers</text><text x="524" y="133" class="small">thread local</text><text x="674" y="50">Tensor Core</text><text x="674" y="72" class="small">MMA</text><text x="674" y="126">SIMT ALU</text><text x="674" y="148" class="small">scalar</text><text x="674" y="202">SFU</text><text x="674" y="224" class="small">exp2f</text><text x="823" y="111">D = A × B + C</text><text x="823" y="133" class="small">accumulate</text></g></svg>',
    },
    "state": {
        "ko": '<svg viewBox="0 0 900 200" role="img" aria-label="공유 prefix와 copy-on-write tail이 HBM, host DRAM, HBF 및 CXL 계층에 배치되는 도식"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="18" y="48" width="205" height="105" rx="4"/><rect x="270" y="48" width="170" height="105" rx="4"/><rect x="487" y="48" width="165" height="105" rx="4"/><rect x="698" y="48" width="180" height="105" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M223 100H266 M440 100H483 M652 100H694"/></g><g text-anchor="middle"><text x="120" y="74">Prefix + state</text><text x="120" y="99" class="small">shared refs · COW tail</text><text x="120" y="124" class="small">KV · GDN · MLA latent</text><text x="355" y="83">HBM</text><text x="355" y="109" class="small">live blocks</text><text x="570" y="83">host_dram</text><text x="570" y="109" class="small">pinned tier</text><text x="788" y="83">HBF / CXL</text><text x="788" y="109" class="small">declared capacity</text></g></svg>',
        "en": '<svg viewBox="0 0 900 200" role="img" aria-label="Shared prefixes and copy-on-write tails placed across HBM, host DRAM, HBF, and CXL"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="18" y="48" width="205" height="105" rx="4"/><rect x="270" y="48" width="170" height="105" rx="4"/><rect x="487" y="48" width="165" height="105" rx="4"/><rect x="698" y="48" width="180" height="105" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M223 100H266 M440 100H483 M652 100H694"/></g><g text-anchor="middle"><text x="120" y="74">Prefix + state</text><text x="120" y="99" class="small">shared refs · COW tail</text><text x="120" y="124" class="small">KV · GDN · MLA latent</text><text x="355" y="83">HBM</text><text x="355" y="109" class="small">live blocks</text><text x="570" y="83">host_dram</text><text x="570" y="109" class="small">pinned tier</text><text x="788" y="83">HBF / CXL</text><text x="788" y="109" class="small">declared capacity</text></g></svg>',
    },
    "validation": {
        "ko": '<svg viewBox="0 0 900 220" role="img" aria-label="트윈과 모델 후보가 DSE를 거쳐 cohort 비교와 독립 검증 및 봉인으로 이어지는 도식"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="20" y="70" width="155" height="72" rx="4"/><rect x="220" y="70" width="165" height="72" rx="4"/><rect x="430" y="40" width="180" height="60" rx="4"/><rect x="430" y="120" width="180" height="60" rx="4"/><rect class="hot" x="668" y="70" width="210" height="72" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M175 106H216 M385 106L426 70 M385 106L426 150 M610 70L664 97 M610 150L664 115"/></g><g text-anchor="middle"><text x="97" y="98">Twin + kernel</text><text x="97" y="120" class="small">declared input</text><text x="302" y="98">HAT Plane DSE</text><text x="302" y="120" class="small">candidate points</text><text x="520" y="65">Homogeneous cohort</text><text x="520" y="88" class="small">Pareto comparison</text><text x="520" y="145">Independent gates</text><text x="520" y="167" class="small">evidence + seal</text><text x="773" y="98">Result grade</text><text x="773" y="120" class="small">measured · predicted · open</text></g></svg>',
            "en": '<svg viewBox="0 0 900 220" role="img" aria-label="Twin and model candidates flow through DSE, cohort comparison, independent validation, and sealing"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z"/></marker></defs><g class="node"><rect x="20" y="70" width="155" height="72" rx="4"/><rect x="220" y="70" width="165" height="72" rx="4"/><rect x="430" y="40" width="180" height="60" rx="4"/><rect x="430" y="120" width="180" height="60" rx="4"/><rect class="hot" x="668" y="70" width="210" height="72" rx="4"/></g><g class="wire" marker-end="url(#arrow)"><path d="M175 106H216 M385 106L426 70 M385 106L426 150 M610 70L664 97 M610 150L664 115"/></g><g text-anchor="middle"><text x="97" y="98">Twin + kernel</text><text x="97" y="120" class="small">declared input</text><text x="302" y="98">HAT Plane DSE</text><text x="302" y="120" class="small">candidate points</text><text x="520" y="65">Homogeneous cohort</text><text x="520" y="88" class="small">Pareto comparison</text><text x="520" y="145">Independent gates</text><text x="520" y="167" class="small">evidence + seal</text><text x="773" y="98">Result grade</text><text x="773" y="120" class="small">measured · predicted · open</text></g></svg>',
    },
}


def load_metrics(path: Path) -> dict[str, dict[str, str]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    metrics = {}
    for key, value in document.items():
        if isinstance(value, dict) and isinstance(value.get("formatted"), str):
            metrics[key] = value
    return metrics


def load_code_refs(path: Path) -> dict[str, dict[str, object]]:
    document = json.loads(path.read_text(encoding="utf-8"))
    references = document.get("code_refs", document.get("references"))
    if not isinstance(references, list):
        raise ValueError("code-reference input must contain a code_refs array")
    result = {item["id"]: item for item in references}
    return result


def expand_metrics(text: str, metrics: dict[str, dict[str, str]]) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in metrics:
            raise ValueError(f"metric {key} is absent from the locked metrics input")
        return f'<span data-vd="{html.escape(key, quote=True)}">{html.escape(metrics[key]["formatted"])}</span>'

    return METRIC_MARKER.sub(replace, text)


def render_figure(language: str, page: dict[str, object], section: dict[str, object], slug: str) -> str:
    kind = section.get("diagram")
    if not kind:
        return ""
    diagram = DIAGRAMS[str(kind)][language]
    title = html.escape(str(section["diagram_caption"]))
    limit = html.escape(str(section["diagram_limit"]))
    return (
        f'<figure class="bookfig"><div class="diagram-scroll">{diagram}</div>'
        f'<figcaption><strong>{title}</strong><br><span>{limit}</span></figcaption></figure>'
    )


def render_section(language: str, section: dict[str, object], slug: str, metrics, refs) -> tuple[str, Counter, Counter]:
    zoom = str(section["zoom"])
    anchor = zoom.lower()
    next_anchor = str(section.get("next") or "")
    ref_counts: Counter = Counter()
    metric_counts: Counter = Counter()
    paragraphs = []
    for body, ref_id in section["body"]:
        if ref_id not in refs:
            raise ValueError(f"unknown code reference {ref_id}")
        ref_counts[ref_id] += 1
        body_html = expand_metrics(str(body), metrics)
        metric_counts.update(METRIC_MARKER.findall(str(body)))
        paragraphs.append(
            f'<p data-code-ref="{html.escape(ref_id, quote=True)}">{body_html} '
            f'<a class="ref-mark" href="#src-{html.escape(ref_id, quote=True)}" aria-label="Source reference">↗</a></p>'
        )
    bullets = "".join(f"<li>{expand_metrics(str(item), metrics)}</li>" for item in section["bullets"])
    metric_counts.update(
        key
        for item in section["bullets"]
        for key in METRIC_MARKER.findall(str(item))
    )
    diagram = render_figure(language, {}, section, slug)
    next_link = ""
    if next_anchor:
        next_label = "다음 해상도로" if language == "ko" else "Next resolution"
        next_link = (
            f'<a class="step" href="#{next_anchor}" data-zoom-next="#{next_anchor}">{next_label} →</a>'
        )
    next_attr = f' data-zoom-next="#{next_anchor}"' if next_anchor else ""
    zoom_name = html.escape(zoom)
    title = html.escape(str(section["title"]))
    transition = html.escape(str(section["transition"]))
    checkpoint_label = "체크포인트" if language == "ko" else "Checkpoint"
    checkpoint = html.escape(str(section["checkpoint"]))
    return (
        f'<section class="chapter" id="{anchor}" data-zoom="{zoom_name}"'
        f'{next_attr}>'
        f'<p class="series"><span class="badge">{zoom_name}</span> · {"해상도" if language == "ko" else "Resolution"}</p>'
        f'<h2>{title}</h2><p class="lead">{transition}</p>'
        f'{"".join(paragraphs)}{diagram}<ul>{bullets}</ul>'
        f'<div class="check"><strong>{checkpoint_label}</strong><br>{checkpoint}</div>{next_link}</section>',
        ref_counts,
        metric_counts,
    )


def render_walkthrough(slug, language, metrics):
    title, steps, columns, rows = EXAMPLES[slug]
    i = int(language == "en")
    heading = ("수치 대입 워크스루", "Worked numerical walkthrough")[i]
    def cell(value):
        return expand_metrics(html.escape(value), metrics)
    header = "".join(f"<th>{html.escape(pair[i])}</th>" for pair in columns)
    body = "".join("<tr>" + "".join(f"<td>{cell(x)}</td>" for x in row) + "</tr>" for row in rows)
    items = "".join(f"<li>{cell(pair[i])}</li>" for pair in steps)
    return (f'<section class="walkthrough"><h2>{heading}</h2><h3>{title[i]}</h3><ol>{items}</ol>'
            f'<div class="diagram-scroll"><table class="metric-table"><thead><tr>{header}</tr></thead>'
            f'<tbody>{body}</tbody></table></div></section>')


def write_print_examples(language):
    i = int(language == "en")
    def tex(value):
        value = value.replace("%", r"\%").replace("_", r"\_")
        for char, replacement in {"²": "$^2$", "³": "$^3$", "⁶": "$^6$", "⁹": "$^9$", "≈": r"$\approx$", "−": "$-$"}.items():
            value = value.replace(char, replacement)
        return METRIC_MARKER.sub(lambda m: "\\" + m[1] + "{}", value)
    lines = [r"% Generated by scripts/guides_build.py from the web walkthroughs."]
    diagrams = [r"\ServingDiagram", r"\MemoryDiagram", "", r"\MemoryDiagram", r"\EvidenceDiagram"]
    for (title, steps, columns, rows), diagram in zip(EXAMPLES.values(), diagrams):
        lines.extend([r"\wpsection{Z3}{" + tex(title[i]) + "}", r"\begin{enumerate}"])
        lines.extend(r"\item " + tex(pair[i]) for pair in steps)
        lines.extend([r"\end{enumerate}", r"\begin{center}\small",
                      r"\begin{tabular}{" + "l" * len(columns) + r"}\toprule",
                      " & ".join(tex(c[i]) for c in columns) + r"\\\midrule"])
        lines.extend(" & ".join(tex(c) for c in row) + r"\\" for row in rows)
        lines.extend([r"\bottomrule\end{tabular}\end{center}", diagram])
    (ROOT / "latex" / f"worked-{language}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_page(language: str, slug: str, guide, image_name: str, metrics, refs) -> tuple[str, Counter, Counter]:
    english = language == "en"
    lang_label = "한국어" if english else "English"
    language_href = f"../../guides/{slug}.html" if english else f"../en/guides/{slug}.html"
    overview_href = "../index.html"
    asset_prefix = "../../assets" if english else "../assets"
    title = html.escape(str(guide["title"]))
    kicker = html.escape(str(guide["kicker"]))
    lead = html.escape(str(guide["lead"]))
    alt = html.escape(str(guide["image_alt"]), quote=True)
    caption = html.escape(str(guide["image_caption"]))
    image_limit = html.escape(str(guide["image_limit"]))
    image = html.escape(image_name, quote=True)
    css = f"{asset_prefix}/book.css"
    js = f"{asset_prefix}/book.js"
    strings = {
        "skip": "본문으로 건너뛰기" if not english else "Skip to content",
        "brand": "HAT 기술 가이드" if not english else "HAT Technical Guides",
        "book": "웹북" if not english else "Webbook",
        "zoom": "해상도" if not english else "Resolution",
        "all": "전체" if not english else "All",
        "sources": "고정 소스 코드 참조" if not english else "Pinned source references",
        "prev": "이전" if not english else "Previous",
        "next": "다음" if not english else "Next",
    }
    sections = []
    ref_counts: Counter = Counter()
    metric_counts: Counter = Counter()
    for section in guide["sections"]:
        page, section_refs, section_metrics = render_section(language, section, slug, metrics, refs)
        sections.append(page)
        ref_counts.update(section_refs)
        metric_counts.update(section_metrics)
    worked = render_walkthrough(slug, language, metrics)
    if slug == "02-hardware":
        fields = [
            ("capacity_bytes", "B", "용량", "Capacity"),
            ("bandwidth_bps", "B/s", "계층 전송률", "Tier transfer rate"),
            ("clock_hz", "Hz", "클록", "Clock frequency"),
            ("instances / count", "1", "병렬 유닛 수", "Parallel units"),
        ]
        spec_rows = "".join(f"<tr><td><code>{field}</code></td><td>{unit}</td><td>{en if english else ko}</td></tr>"
                            for field, unit, ko, en in fields)
        worked = worked.replace("<ol>", f'<table class="metric-table"><caption>.hw</caption><tbody>{spec_rows}</tbody></table><ol>', 1)
    # Keep the worked example inside its Z3 chapter so depth filtering also applies to it.
    sections[-1] = sections[-1].removesuffix("</section>") + worked + "</section>"
    ids = sorted(ref_counts)
    source_rows = []
    for ref_id in ids:
        item = refs[ref_id]
        repo = str(item["repo"]).removeprefix("../")
        symbols = ", ".join(str(s) for s in item["symbols"])
        label = html.escape(f'{repo} · {item["path"]} · {symbols}')
        source_rows.append(f'<li id="src-{html.escape(ref_id, quote=True)}"><code>{label}</code></li>')
    nav = [
        ("01-runtime", "런타임" if not english else "Runtime"),
        ("02-hardware", "하드웨어" if not english else "Hardware"),
        ("03-kernels", "커널" if not english else "Kernels"),
        ("04-state", "상태" if not english else "State"),
        ("05-validation", "검증" if not english else "Validation"),
    ]
    nav_html = "".join(
        f'<li><a href="{name}.html"{(" aria-current=page" if name == slug else "")}>{label}</a></li>'
        for name, label in nav
    )
    controls = "".join(
        f'<button type="button" data-filter="{level}" aria-pressed="{"true" if level == "all" else "false"}">{label}</button>'
        for level, label in (("all", strings["all"]), ("Z0", "Z0"), ("Z1", "Z1"), ("Z2", "Z2"), ("Z3", "Z3"))
    )
    shell = f'''<!doctype html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{title} · HAT</title>
  <link rel="stylesheet" href="{css}">
  <script src="{js}" defer></script>
</head>
<body class="book">
  <a class="skip" href="#contract">{strings["skip"]}</a>
  <header class="mast">
    <a class="signature" href="{overview_href}"><span class="mark" aria-hidden="true">H</span><span>{strings["brand"]}</span></a>
    <nav aria-label="Site navigation">
      <a href="{overview_href}">{strings["book"]}</a>
      <a href="{language_href}" lang="{'ko' if english else 'en'}">{lang_label}</a>
      <button id="theme" type="button" aria-label="Toggle color theme" aria-pressed="false">◐</button>
    </nav>
  </header>
  <main id="contract" data-zoom="Z3">
    <header class="hero">
      <div><p class="series">{kicker}</p><h1>{title}</h1><p class="sub">{lead}</p><p><span class="badge">Z3 · {"심층 계약" if not english else "Deep contract"}</span></p></div>
      <figure><img src="{asset_prefix}/illustrations/{image}" alt="{alt}"><figcaption><strong>{caption}</strong><br><span>{image_limit}</span></figcaption></figure>
    </header>
    <div class="layout">
      <aside class="rail">
        <p>{strings["zoom"]}</p><div class="filter" aria-label="Filter by resolution">{controls}</div>
        <ul>{nav_html}</ul>
      </aside>
      <article>{''.join(sections)}</article>
    </div>
    <footer id="sources"><h2>{strings["sources"]}</h2><ul>{''.join(source_rows)}</ul><p>{"이 페이지의 Z0→Z3 단계는 같은 가이드를 점차 자세히 펼칩니다." if not english else "The Z0→Z3 sections progressively deepen the same guide."}</p></footer>
  </main>
</body>
</html>
'''
    return shell, ref_counts, metric_counts


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        raise SystemExit("usage: guides_build.py METRICS_JSON GUIDE_SPEC_JSON")
    metrics = load_metrics(Path(argv[1]))
    refs = load_code_refs(Path(argv[2]))
    directories = {"ko": ROOT / "docs/guides", "en": ROOT / "docs/en/guides"}
    for directory in directories.values():
        directory.mkdir(parents=True, exist_ok=True)
    for slug in GUIDE_SLUGS:
        rendered = {}
        for language in ("ko", "en"):
            page, code_counts, metric_counts = render_page(
                language, slug, GUIDES[slug][language], str(GUIDES[slug]["image"]), metrics, refs
            )
            rendered[language] = (page, code_counts, metric_counts)
        if rendered["ko"][1] != rendered["en"][1]:
            raise ValueError(f"KO/EN data-code-ref mismatch in {slug}")
        if rendered["ko"][2] != rendered["en"][2]:
            raise ValueError(f"KO/EN data-vd mismatch in {slug}")
        for language, directory in directories.items():
            (directory / f"{slug}.html").write_text(rendered[language][0], encoding="utf-8")
    for language in directories:
        write_print_examples(language)
    print(f"built {len(GUIDE_SLUGS) * 2} guide pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
