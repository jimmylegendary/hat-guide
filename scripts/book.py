"""Build both book entrances from Veridraft's metrics.json."""
import argparse
import json
from html import escape
from pathlib import Path
from book_diagrams import diagrams

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ["01-runtime","02-hardware","03-kernels","04-state","05-validation"]


def edition(lang, metrics, references):
    en = lang == "en"
    def t(ko, english):
        return english if en else ko
    def v(key):
        macro = "VD" + key
        return f'<span data-vd="{macro}">{escape(metrics[macro]["formatted"])}</span>'
    def p(ko, english):
        return "<p>" + t(ko,english) + "</p>"
    def h(ko, english):
        return "<h3>" + t(ko,english) + "</h3>"
    def check(ko, english):
        return '<div class="check"><strong>'+t("읽기 점검","Checkpoint")+'</strong> · '+t(ko,english)+'</div>'
    def step(target, ko, english):
        return f'<a class="step" data-zoom-next="{target}" href="{target}">{t(ko,english)} →</a>'
    def table(head, rows):
        return '<table class="metric-table"><thead><tr>'+''.join(f"<th scope=col>{x}</th>" for x in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'
    prefix = "../" if en else ""
    title = t("LLM 서빙의 디지털 트윈","A digital twin for LLM serving")
    modes = [t("조감도","The idea"),t("실행 경로","Runtime"),t("메커니즘","Mechanisms"),t("기술 가이드","Design guides")]
    guides = [t("vLLM 호출은 어디에서 포착되는가","Capturing a vLLM invocation"),t("하드웨어 트윈과 보드 계약","Hardware twins and board resolution"),t("타일에서 커널 비용까지","From a tile to a kernel cost"),t("세션 상태의 할당과 이동","Session residency and migration"),t("설계 공간 탐색과 독립 검증","Design exploration and validation")]
    figures = diagrams(en)
    def artwork(name, desc, limit):
        return f'<figure class="bookfig"><img loading="lazy" src="{prefix}assets/illustrations/{name}.png" alt="{desc}"><figcaption><b>{desc}</b><br>{limit}</figcaption></figure>'

    chart_captions = [
        t("실측 오차 코퍼스, 하드웨어 전이, 정준 회귀는 각각 다른 질문에 답한다.","Physical error, hardware transfer and canonical regression use distinct cohorts."),
        t("Makespan, 첫 토큰, 토큰 간격, HBM 사용량은 각자 대응하는 실측값과 비교한다.","Makespan, first token, inter-token time and memory each use their own physical denominator."),
        t("동일한 총시간에서도 호스트 스케줄러와 장치 자원 귀속에는 큰 오차가 남을 수 있다.","Host scheduling and device attribution can retain large errors despite agreement on end-to-end time."),
        t("정준 경로의 계보별 실행 검증과 비교 가능한 분석 설계점의 수를 구분한다.","Canonical lineage executions and comparable analytical design points count different units."),
        t("높은 동시성에서 prefix 캐싱을 켰을 때 graph와 eager의 오차 변화 방향이 다르다.","At high concurrency, enabling prefix caching changes graph and eager prediction errors in different directions."),
        t("MLA rank 변경은 상태 바이트를 바꾼다. 브리지와 SMEM을 함께 바꾼 설계점에서는 두 효과가 합쳐진다.","MLA rank changes state bytes. The joint bridge and SMEM intervention measures their combined effect."),
        t("동일한 Stage B.1 관측값을 기준으로 v5.1 블라인드 예측과 v5.2 사후 수정을 비교한다.","Frozen v5.1 predictions and post-observation v5.2 repairs use the same Stage B.1 receipts."),
        t("방향별 PCIe 전송률과 HBM 시작 점유량 보정은 서로 다른 장치 경계를 검사한다.","Directional PCIe payload rates and HBM startup diagnostics test distinct device boundaries.")]
    def charts(*numbers):
        items = []
        for number in numbers:
            caption = chart_captions[number-1]
            src = f"{prefix}assets/charts/fig{number}.png"
            items.append(f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{caption}"></a><figcaption>{caption}</figcaption></figure>')
        return '<div class="charts">'+''.join(items)+'</div>'

    z0 = p("같은 프롬프트를 같은 GPU에 넣어도 직전 세션의 KV 페이지가 남아 있으면 첫 토큰을 받는 시간이 달라질 수 있다. GPU의 연산량만 더해서는 이 차이를 설명하기 어렵다. HAT(Hardware Abstraction Toolkit)는 vLLM이 실제로 편성한 일을 출발점으로 삼고, 바꿔 볼 하드웨어를 별도의 입력으로 받는다.",
           "Two requests with the same prompt can reach the first token at different times on the same GPU. One may reuse live KV pages while the other must allocate and fill them. HAT, the Hardware Abstraction Toolkit, takes the work that vLLM actually schedules and evaluates it against an independently specified machine.")
    z0 += p("설계자가 L2 캐시를 늘리는 경우를 보자. 재사용되는 타일이 새 용량에 들어가야 HBM 읽기를 줄일 수 있다. 그 읽기가 요청의 임계 경로에 있어야 사용자도 차이를 느낀다. 웹북은 이 두 조건을 하나의 요청 끝까지 따라간다.",
            "Suppose a designer increases the L2 cache. A reusable tile must fit in the added capacity before it can save a trip to memory. That trip must also lie on the request’s critical path before a user sees lower latency. Follow both conditions through a serving step.")
    z0 += figures["funnel"] + p("L1에서는 호출 수와 상태 바이트의 보존을 검사한다. L2에서는 트윈에 명시한 자원으로 그 일을 처리하는 시간을 추정하고 관측 구간을 맞춰 실측과 비교한다. L3는 동시 실행 사건의 의존성과 경합을 재생할 계획이다. 여기서 Z0~Z3는 독자의 읽기 깊이이며 L1~L3는 모델이 뒷받침하는 증거 수준이다.",
          "At L1, reconcile the work and bytes. At L2, estimate how specified resources serve that work and compare with physical observations in the same window. L3 is planned causal replay of overlapping events and contention. Z0 through Z3 on this site control reading depth. L1 through L3 describe model fidelity.")
    z0 += artwork("multi-fidelity-funnel",t("요청·자원·사건을 차례로 살펴보는 다중 충실도 모델","Successive views of requests, resources and events"),t("개념 삽화. 실측 결과는 아래 검증 표에 수록했다.","Concept illustration. Measured comparisons appear in the validation tables."))
    z0 += check("더 큰 캐시가 서빙 시간을 줄이려면 어떤 읽기를 제거해야 하는가?","Which memory reads must a larger cache remove for a request to finish earlier?")+step("#runtime","그 읽기를 일으키는 런타임 호출 추적","Trace the runtime call that issued the read")

    z1 = p("API Server가 요청을 받아 EngineCore로 보낸다. EngineCore는 현재 세션과 사용 가능한 페이지를 보고 이번 스텝에 넣을 토큰을 정한다. Worker는 그 배치의 attention과 expert 연산을 호출한다. 따라서 같은 모델이라도 도착 간격이나 페이지 상태가 달라지면 캡처되는 호출열이 달라질 수 있다.",
           "The API server hands requests to EngineCore, which selects tokens for the current step using session and page state. Workers invoke attention and expert operations for that batch. Changing arrivals or residency can therefore change the captured operation stream even when weights and prompts stay fixed.")
    z1 += figures["runtime"]+p("vLLM v0.26의 Platform은 장치 진입점을, AttentionBackend는 attention 경로를, CustomOp는 확장 연산을 연결한다. HatPolicySequenceKVConnector는 스케줄러와 워커가 같은 슬롯 크기로 상태 이동을 해석하게 한다. 설치 후 모듈 import 시점의 후킹과 PrivateUse1 디스패치로 HATTorch에 도달하면 Meta/hat:0에서 형상·자료형·호출을 기록한다. 이 캡처 경로의 물리 GPU 할당은 0 B다. 트윈에서 회계할 바이트는 따로 남는다.",
           "In vLLM v0.26, Platform provides the device entry, AttentionBackend routes attention and CustomOp connects extension operations. HatPolicySequenceKVConnector gives scheduler and worker a common slot size for state transfers. Post-install/import hooks and PrivateUse1 dispatch reach HATTorch, where Meta/hat:0 preserves shapes, dtypes and calls. Physical GPU allocation on this capture path is 0 B. The simulated state still consumes capacity in the twin.")
    z1 += h("누가 무엇을 소유하는가","Who owns each contract?")+figures["repos"]
    z1 += '<details><summary>'+t("저장소별 고정 커밋과 소스 계약 펼치기","Inspect pinned revisions and source contracts")+'</summary>'
    repo_names = sorted({Path(ref["repo"]).name for ref in references})
    for repo in repo_names:
        group = [ref for ref in references if Path(ref["repo"]).name == repo]
        z1 += f'<h4>{escape(repo)}</h4><code>{escape(group[0]["commit"])}</code><ul>'
        for ref in group:
            symbols = ", ".join(ref["symbols"])
            z1 += f'<li data-code-ref="{escape(ref["id"])}"><code>{escape(symbols)}</code><br><small>{escape(ref["path"])}</small></li>'
        z1 += '</ul>'
    z1 += '</details>'
    z1 += check("새 모델이 기존 연산만 조합한다면 무엇을 바꿔야 할까? 같은 디스패치를 재사용하고 새 형상과 상태 표현이 계약을 통과하는지 검사한다.","A new model composes existing primitives. Reuse the dispatch path, then check that its shapes and state representation pass the contracts.")+step("#physics","트윈과 타일이 시간을 결정하는 과정","Follow the twin and tile into the timing model")

    z2=h("하드웨어 입력을 결정하는 두 경계","Two boundaries in the hardware description")+p("트윈의 .hw 파일은 대역폭과 용량, 스케줄러 수, 실행 장치의 처리율을 공급한다. strict_zero_fallback=True에서는 필요한 값이 빠지면 소스까지 돌아가야 한다. 영구적으로 재사용할 수 있는 L2 풀은 max(0, C_L2 − N_SM × scheds × C_L1)이다. 스트리밍에 배정한 몫은 두 번째 타일에 다시 줄 수 없다.",
         "The .hw twin supplies capacities, bandwidths, scheduler counts and execution rates. With strict_zero_fallback=True, a missing required value must be traced to its source. The persistent L2 budget is max(0, C_L2 − N_SM × scheds × C_L1). Capacity reserved for streaming cannot also hold a second reusable tile.")
    z2+=p("보드 리졸버는 카드가 지원하는 최대 PCIe 세대와 호스트가 실제 협상한 세대 중 낮은 값을 택한다. 선로 정격은 상한이다. 페이지를 스필할 때는 방향, 전송 크기, 고정 비용까지 남겨야 같은 전송을 비교할 수 있다.",
         "The board resolver takes the lower of the card’s maximum PCIe generation and the host’s negotiated generation. Line rate bounds payload throughput. Preserve direction, payload size and fixed overhead to compare like transfers.")
    z2+=h("타일이 실행 슬롯을 점유하는 과정","How a tile occupies the machine")+figures["tile"]+p("행렬 누산 D = A × B + C는 피연산자 조각을 HBM에서 읽고, 재사용 가능한 타일을 L2에 두며, SMEM 버퍼 두 개를 번갈아 채운다. 레지스터 파일이 조각과 중간 누산값을 보관한다. Tensor Core는 MMA를 수행하고 SIMT와 SFU는 인덱싱·정규화·exp2f 같은 별도 일을 처리한다. 타일을 키우면 재사용이 늘어도 블록당 SMEM과 레지스터가 커져 동시에 상주할 블록 수가 줄 수 있다.",
         "For D = A × B + C, operands travel from HBM through reusable L2 tiles into alternating shared-memory buffers. Registers hold fragments and partial sums. Tensor Cores perform MMA while SIMT lanes and SFUs handle indexing, normalization and exp2f. A larger tile can improve reuse yet consume enough shared memory or registers to admit fewer resident blocks.")
    z2+=p("융합 MLA에서는 query head 사이에 latent-KV 타일을 재사용한다. Fused MoE에서는 라우팅된 토큰의 전문가별 분포가 타일 작업량을 바꾼다. DeepEP에는 dispatch/combine 페이로드와 복사 슬롯을 산출하는 계약이 있다. 외부 RDMA 비용을 요청하면 DeepEPUnsupportedBoundary가 발생한다.",
          "Fused MLA reuses a latent-KV tile across query heads. Fused MoE work depends on how routed tokens are distributed over experts. DeepEP derives dispatch/combine payloads and copy slots. Its cost entry raises DeepEPUnsupportedBoundary for uncalibrated external RDMA.")
    z2+=h("호스트 시간이 노출되는 조건","When host work reaches the critical path")+figures["host"]+p("호스트의 여섯 계정은 launch dispatch, 스케줄링, sampler 동기화, 입력 슬롯 준비, attention/GDN 메타데이터, KV 페이지 테이블이다. 다음 스텝의 준비가 이전 장치 실행 중에 끝나면 두 시간의 합보다 일찍 끝난다. 반대로 동기화가 준비를 막으면 그 대기가 첫 토큰이나 토큰 간격에 드러난다. 부호가 반대인 단계 오차를 먼저 더하면 상쇄되므로 절댓값을 단계별로 취해 WMAPE를 계산한다.",
            "Six host accounts retain launch dispatch, scheduling, sampler synchronization, input-slot preparation, attention/GDN metadata and KV page-table work. Preparation hidden behind the previous device step shortens elapsed time relative to a serial sum. A synchronization dependency can instead expose the wait in TTFT or inter-token time. Take absolute stage deviations before pooling WMAPE so opposite signs cannot cancel.")
    z2+=h("한 세션이 살아 있는 동안의 바이트","Bytes over the lifetime of a session")+figures["state"]+p("Dense GQA는 rank가 소유하는 KV 헤드에 따라 페이지가 자란다. Qwen3.6 HMA는 KV와 GDN 상태의 정렬된 페이지 및 세션별 recurrent 상태를 함께 센다. DeepSeek MLA는 latent와 위치 성분을 각 rank에 복제한다. 이 항을 tensor-parallel 차수로 다시 나누면 실제보다 넉넉한 트윈이 된다.",
            "Dense GQA grows pages with the KV heads owned by a rank. Qwen3.6 HMA counts aligned KV/GDN pages and per-session recurrent state. DeepSeek MLA replicates the latent and positional components on each rank. Dividing that term by tensor parallelism again creates capacity the machine does not have.")
    z2+=p("공유 prefix는 마지막 참조가 사라질 때 반환된다. LIFO 선점에서 방출할 세션을 정한 뒤 pinned host_dram으로 내보낼 페이지와 복원할 페이지를 따로 센다. 도구 호출 대기(tool_call_latency) 중에도 세션 상태는 남을 수 있다. 토큰이 생성되지 않는 구간의 메모리를 빠뜨리면 다음 요청의 입장 가능 시점도 달라진다.",
          "A shared prefix is released when its last reference disappears. After LIFO preemption selects a session, charge pages spilled to pinned host_dram and pages restored in the opposite direction. During tool_call_latency, a session may retain state without generating tokens. Ignoring this residency also changes when later requests can be admitted.")
    z2+='<p>'+t("Qwen3.6 HMA 페이지의 정렬 단위는","The Qwen3.6 HMA page spans")+f' {v("HybridTokens")} '+t("토큰이다. 커넥터의 축소 테스트는 KV(2 × 1,024 B)와 GDN(1,216 B)을 더해 슬롯당 3,264 B를 재현한다. 테스트의 256 GiB는 HBF와 CXL 논리 풀 각 128 GiB의 합이다. 슬롯을 쓸 때만 backing을 할당한다. DeepSeek 예에서는 512개 latent 성분과 위치 성분 64개를 합친 576차원 벡터를 각 rank가 지닌다.","tokens. A reduced connector fixture combines two 1,024 B KV slices with 1,216 B of GDN state to give a 3,264 B slot. Its 256 GiB total comprises logical HBF and CXL pools of 128 GiB each. On-demand backing allocates a slot when it is used. In the DeepSeek configuration each rank holds a 576-dimensional vector comprising 512 latent and 64 positional elements.")+'</p>'
    z2+=artwork("tiered-memory-hierarchy",t("메모리 티어와 데이터 이동","Memory tiers and data movement"),t("개념 삽화. 각 티어의 증거 범위는 이어지는 도식에 표시했다.","Concept illustration. The diagram below separates the evidence available for each tier."))+figures["tier"]
    z2+=h("어떤 비교를 같은 설계 문제로 볼 것인가","Which runs answer the same design question?")+p("HAT Plane은 canonical_passthrough로 정준 결과를 보여준다. 도착률, 프롬프트와 트레이스, 세션 집합이 같은 코호트 안에서만 Pareto 지배를 판정한다. 12/02-A1에서는 브리지 지연과 커널 SMEM을 함께 바꿨으므로 각각의 주효과를 분리하려면 단일 변경 실험 두 개가 더 필요하다.",
         "HAT Plane exposes the canonical result through canonical_passthrough. Compare Pareto dominance only within cohorts matched on arrivals, prompts, trace and session population. In the 12/02-A1 pilot, bridge latency and kernel shared memory changed together. Two single-intervention cells are needed to isolate their individual effects.")
    z2+=charts(4,6)
    z2+=figures["validation"]+check("낮은 makespan 오차를 보았다면 같은 케이스의 Host6·Dev12 오차와 Live HBM의 측정 분모를 확인한다.","For a low makespan error, inspect Host6 and Dev12 on the same cases and identify the Live HBM measurement denominator.")+step("#contracts","코드 계약과 관측값에서 확인","Inspect the code contracts and observations")

    z2+='<p>'+step("guides/03-kernels.html#z3","Z3에서 MLA · MoE 빌더 따라가기","Trace the MLA and MoE builders at Z3")+'</p>'
    z3 = '<div class="guide-list">'+''.join(f'<a class="guide-link" href="guides/{slug}.html#z3"><em>0{i+1}</em>{label}<span aria-hidden="true">↗</span></a>' for i,(slug,label) in enumerate(zip(SLUGS,guides)))+'</div>'
    z3 += '<p><a href="'+prefix+'examples/kernel_costs.py" download>'+t("실행 예제 내려받기 · Python","Download the runnable kernel example · Python")+'</a></p><p>'+t("guide-spec의 고정 커밋과 호환 Python 환경을 설치하고 hat-guide와 hat-schema를 같은 상위 디렉터리에 둔다. hat-guide 루트에서 아래 명령을 실행하면 A100 트윈으로 MLA와 MoE의 단계, 분석 시간, backing 바이트를 출력하고 DeepEP 예외 경계를 검사한다.","Install the pinned HATIR environment and its compatible Python runtime. With hat-guide and hat-schema as sibling checkouts, run the command from the hat-guide root to inspect MLA and MoE stages, analytical time and backing bytes on the A100 twin, then check the DeepEP exception boundary.")+'</p><p><code>python docs/examples/kernel_costs.py ../hat-schema/examples</code></p>'
    z3 += h("실측 범위와 검증 단위","Physical runs and their denominators")+p("전체 실행과 직접 관측 창을 구분한다. Full48과 Window16은 원장에 보존된 집단 이름이다. 공식 코퍼스의 수치는 아래에서 읽을 수 있다. scale_factor=1.0 조건은 짧은 계측 구간을 전체 실행 시간으로 늘려 쓰지 않는다는 뜻이다.",
         "Full48 and Window16 are retained cohort names. Keep whole runs and direct windows separate when interpreting their rows below. For scale_factor=1.0, the observed interval enters without extrapolating a short trace to a complete run.")
    z3 += '<p>'+t("4×A100 전체","Across the 4×A100 corpus")+f' ({v("CasesAll")} '+t("건","cases")+'), '+t("makespan MAPE는","makespan MAPE is")+f' {v("MakespanMapeAll")}%. '+t("Full48과 Window16의 오차는 각각","Full48 and Window16 give")+f' {v("MakespanMapeFullFortyEight")}% / {v("MakespanMapeWindowSixteen")}%. </p>'
    z3 += charts(1,2)
    z3 += table([t("관측량","Observable"),"v5.1 · blind","v5.2 · repair"],[(label,v("Blind"+key)+unit,v("Repair"+key)+unit) for label,key,unit in [("Makespan MAPE","Span","%"),("TTFT MAPE","First","%"),("TPOT MAPE","Token","%"),("Live HBM MAPE","Hbm","%"),("Host6 pooled WMAPE","Host","%"),("Dev12 mean WMAPE","Dev","%"),(t("부호 상쇄 케이스","Cases with cancellation"),"Cancel","")]])
    z3+='<p>'+t("Stage B.1에서 관측한","Stage B.1 covers")+f' {v("TransferCases")} '+t("건이 두 열의 공통 표본이다. 1×A100 및 1×H100의 Qwen3.6 조합은 미관측이다. 4×L40S Llama의 Host6 WMAPE는","observed cases in both columns. The single-A100 and single-H100 Qwen3.6 cells were unobserved. On 4×L40S Llama, Host6 WMAPE reaches")+f' {v("AdaLlamaHost")}%. </p>'
    cohorts = []
    for board, stem in [("1×A100","StageAOne"),("1×H100","StageHOne"),("4×L40S","StageLFour")]:
        values=[board]
        for lineage in ("DeepSeek","Llama","Qwen"):
            key = stem+lineage
            if "VD"+key+"Cases" in metrics:
                values.append(f'{v(key+"Blind")}% → {v(key+"Repair")}%<br><small>n = {v(key+"Cases")}</small>')
            else:
                values.append(t("미관측","Unobserved"))
        cohorts.append(values)
    z3+=h("어떤 계보에서 전이가 달라졌나","Where does transfer differ across lineages?")
    z3+=p("각 셀은 같은 장치·모델에서의 makespan MAPE를 v5.1 → v5.2 순으로 표시한다. n은 그 셀의 관측 건수다. 표본 수가 다른 셀의 오차율을 단순 평균하면 전체 코퍼스의 오차와 달라질 수 있다.",
          "Each cell gives makespan MAPE for v5.1 → v5.2 on the same board and lineage. The sample count n belongs to that cell. Averaging these percentages equally would give unequal weight to cases in differently sized cells.")
    z3+=table([t("장치","Assembly"),"DeepSeek","Llama","Qwen3.6"],cohorts)
    z3+=charts(7,8)
    z3+=h("분모를 바꾸면 HBM 오차도 달라진다","Changing the memory denominator")+table([t("v5.2 진단 조건","v5.2 diagnostic"),t("전체 MAPE","All-case MAPE"),"H100 MAPE"],[(t("고아 프로파일러 초과분 제거","Remove orphan profiler excess"),v("OrphanAll")+"%",v("OrphanHopper")+"%"),(t("vLLM 프로세스만","vLLM process only"),v("ProcessAll")+"%",v("ProcessHopper")+"%")])+p("두 재계산 모두 H100 관측치만 바꾼다. 공식 Live HBM에는 시작 시점 점유량이 포함된다. 표본을 재정의한 두 진단값은 공식 지표와 함께 보관한다.","Both diagnostics replace only the H100 observations. Official Live HBM retains startup occupancy. Keep the official metric alongside both recalculations.")
    z3+=charts(3,5)
    z3+=h("워크로드와 설계점의 단위","Workload and design-point counts")
    rows = [
      ("Full48","CasesFullFortyEight",""),("Window16","CasesWindowSixteen",""),("Direct OOT / Full48","DirectOotCases",""),("HTTP / Full48","HttpCases",""),("NCU kernel/phase anchors","AnchorPairs",""),
      ("CUPTI WMAPE · spin included","CuptiSpinIncludedWmape","%"),("CUPTI WMAPE · spin excluded","CuptiSpinExcludedWmape","%"),("Dev12 PMU WMAPE","DevTwelvePmuWmape","%"),
      (t("계보 실행 케이스","Canonical lineage executions"),"LineageCases",""),(t("분석 설계점","Analytical DSE points"),"DsePoints",""),(t("비교 가능 코호트","Matched cohorts"),"DseComparableGroups",""),
      ("PCIe spill cases","SpillCases",""),(t("방향별 관측","Directional observations"),"SpillDirections",""),("PCIe v5.1 MAPE","BlindSpill","%"),("PCIe v5.2 MAPE","RepairSpill","%"),
      ("D2H · H100 min","SpillLow"," GB/s"),("D2H · H100 max","SpillHigh"," GB/s"),("H2D · H100 min","RestoreLow"," GB/s"),("H2D · H100 max","RestoreHigh"," GB/s"),("Gen4 ×16","LineRate"," GB/s"),
      ("12/02-A1 · baseline","PilotBase"," ms"),("12/02-A1 · joint","PilotJoint"," ms"),("12/02-A1 · Δ","PilotDelta"," ms"),
      ("Audit · FIXED","ClosureFixed",""),("Audit · PARTIAL","ClosurePartial",""),("Audit · OPEN","ClosureOpen","")]
    z3+='<details><summary>'+t("코호트·프로토콜·설계점별 수치 열기","Inspect counts, protocols and design points")+'</summary>'+table([t("근거 단위","Evidence unit"),t("원장 값","Ledger value")],[(label,v(key)+unit) for label,key,unit in rows])+'</details>'
    z3+=p("별도의 72케이스 정준 회귀 검사는 KPI와 케이스 값의 비트 일치를 확인한다. 전체 파일 해시는 달랐다. 블라인드 예측이 물리 장비와 일치하는지는 별도 질문이다. Stage C에서는 도착, launch, 전송, 대기 사건의 타임스탬프를 보존해 L3 경합과 중첩을 검사할 예정이다.",
          "A separate 72-case canonical regression matches the KPI and case sections bit for bit. The full-file hashes differ. Transfer to physical hardware requires paired predictions and receipts. Stage C calls for timestamped arrivals, launches, transfers and waits to test L3 contention and overlap.")
    z3 += '<p><a href="https://github.com/jimmylegendary/hat-guide/blob/main/data/hat-guide-ledger.json">'+t("공개 수치 원장","Public numeric ledger")+'</a> · <a href="https://github.com/jimmylegendary/hat-guide/blob/main/guide-spec.json">'+t("포인터와 고정 소스 커밋","JSON pointers and pinned source revisions")+'</a></p>'
    z3+=check("재현할 수 있는 주장에 케이스 집합, 관측량, 코드 커밋, 미관측 경계를 함께 붙인다.","Record the cohort, observable, code revision and unobserved boundary for a reproducible claim.")
    sections = [("overview",t("하드웨어를 바꾸면 어떤 요청이 빨라질까?","Which request gets faster when hardware changes?"),z0),("runtime",t("스케줄러에서 커널 호출까지","From scheduler to kernel invocation"),z1),("physics",t("시간과 메모리를 결정하는 여섯 메커니즘","Six mechanisms behind time and memory"),z2),("contracts",t("코드와 실측으로 확인하기","Inspect the code and the measurements"),z3)]
    chapters=''.join(f'<section class="chapter" data-zoom="Z{i}" id="{ident}"><span class="badge">Z{i} · {modes[i]}</span><h2>{label}</h2>{body}</section>' for i,(ident,label,body) in enumerate(sections))
    toc=''.join(f'<li><a href="#{ident}">Z{i} · {modes[i]}</a></li>' for i,(ident,_,_) in enumerate(sections))
    filters=''.join(f'<button type="button" data-filter="{level}" aria-pressed="{str(i==0).lower()}">{label}</button>' for i,(level,label) in enumerate([("all",t("전체","All"))]+[(f"Z{x}",f"Z{x}") for x in range(4)]))
    deck=prefix+"deck/"+t("index.html","en.html")
    downloads=''.join(f'<li><a download href="{prefix}downloads/hat-{kind}-{locale}.{extension}">{label} · {locale.upper()} ↓</a></li>' for locale in [lang, "ko" if en else "en"] for kind,extension,label in [("whitepaper","pdf","PDF"),("overview","pptx","PowerPoint")])
    return f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} · HAT Guide</title><link rel="stylesheet" href="{prefix}assets/book.css"><script defer src="{prefix}assets/book.js"></script></head>
<body class="book"><a class="skip" href="#overview">{t("본문으로","Skip to book")}</a><header class="mast"><a href="index.html" class="signature"><span class="mark" aria-hidden="true">h</span> HAT Guide</a><nav><a href="{deck}">{t("발표 보기","Presentation")}</a><a href="{t('en/index.html','../index.html')}" lang="{t('en','ko')}">{t("English","한국어")}</a><button id="theme" type="button" aria-pressed="false">{t("다크 모드","Dark mode")}</button></nav></header>
<main><div class="hero"><div><p class="series">Hardware Abstraction Toolkit</p><h1>{title}</h1><p class="sub">{t("vLLM 요청 하나를 따라가며 하드웨어 설계가 토큰 지연과 메모리 사용량을 바꾸는 과정을 살펴본다.","Follow a vLLM request through scheduling, kernel execution and memory residency to see where a hardware change alters token latency.")}</p><div class="hero-actions"><a href="#overview">{t("웹북 읽기","Read the book")} ↓</a><a href="#downloads">{t("백서와 슬라이드","Whitepaper & slides")}</a></div></div>
<figure><img width="1672" height="941" src="{prefix}assets/illustrations/hero-digital-twin.png" alt="{t('실물 가속기 위에 겹쳐 그린 디지털 트윈','A wireframe twin above the physical accelerator')}"><figcaption>{t("물리 장치와 트윈의 대응을 표현한 개념 삽화","A physical accelerator and its model · concept illustration")}</figcaption></figure></div>
<div class="layout"><nav class="rail" aria-label="{t('웹북 목차','Book contents')}"><strong>{t("목차","Contents")}</strong><ul>{toc}</ul><p>{t('읽기 깊이','Reading depth')}</p><div class="filter">{filters}</div></nav><article>{chapters}
<section id="downloads" class="downloads"><h2>{t("백서와 발표 자료","Whitepapers and presentations")}</h2><p>{t("인쇄용 PDF와 편집 가능한 PowerPoint를 내려받거나 브라우저에서 발표자 노트와 함께 읽을 수 있다.","Download the print edition or editable slides, or present in the browser with speaker notes.")}</p><a href="{deck}">{t("웹 프레젠터 열기","Open web presenter")} →</a><ul>{downloads}</ul></section><footer>HAT Guide · {t('한국어판','English edition')}</footer></article></div></main></body></html>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("metrics", type=Path)
    args = parser.parse_args()
    metrics = json.loads(args.metrics.read_text())
    references = json.loads((ROOT / "guide-spec.json").read_text())["code_refs"]
    for lang, rel in [("ko","docs/index.html"),("en","docs/en/index.html")]:
        output = ROOT / rel
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(edition(lang, metrics, references),encoding="utf-8")
