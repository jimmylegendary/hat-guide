"""Inline diagrams for the two editions. Coordinates share a 720-unit canvas."""
from html import escape


def diagrams(en):
    def t(ko, english):
        return english if en else ko

    def text(x, y, label, cls=""):
        return f'<text class="{cls}" x="{x}" y="{y}" text-anchor="middle">{escape(label)}</text>'

    def box(x, y, w, h, label, hot=False, attrs=""):
        style = "node hot" if hot else "node"
        return (f'<g {attrs}><rect class="{style}" x="{x}" y="{y}" width="{w}" height="{h}" rx="5"/>'
                + text(x+w/2, y+h/2+5, label) + "</g>")

    def wire(d, key):
        return f'<path class="wire" d="{d}" marker-end="url(#tip-{key})"/>'

    def fig(key, height, content, caption, scope, interactive=False):
        role = "group" if interactive else "img"
        return f'''<figure class="bookfig"><div class="diagram-scroll" tabindex="0"><svg viewBox="0 0 720 {height}" role="{role}" aria-label="{escape(caption)}">
        <defs><marker id="tip-{key}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z"/></marker></defs>
        {content}</svg></div><figcaption><b>{caption}</b><br>{scope}</figcaption></figure>'''

    def chain(key, labels, captions, connected=True):
        step = 690 / len(labels)
        result = ""
        for i, (label, caption) in enumerate(zip(labels, captions)):
            x = 15+i*step
            result += box(x, 28, step-18, 50, label, i==len(labels)-1)
            result += text(x+(step-18)/2, 106, caption,"small")
            if connected and i<len(labels)-1:
                result += wire(f"M{x+step-18} 53h17",key)
        return result

    parts = {}
    parts["funnel"] = fig("funnel", 160, "".join(
        f'<path class="node {"hot" if i==2 else ""}" d="M{x} 16 L{x+195} {24+12*i} L{x+195} {133-12*i} L{x} 145 Z"/>'
        + text(x+97,75,label)+text(x+97,99,small,"small")
        for i,(x,label,small) in enumerate([(20,"L1",t("호출 · 바이트 보존","Work & bytes")),(252,"L2",t("자원별 서비스 시간","Resource service time")),(484,"L3",t("사건 재생 · 예정","Event replay · planned"))])),
        t("후보를 거를 때마다 필요한 증거가 달라진다.","Each filter calls for different evidence."),
        t("폭은 후보 수의 개념도다. 각 단계의 통과율은 측정하지 않았다.","Widths illustrate screening. They do not encode measured acceptance rates."))

    parts["runtime"]=fig("runtime",205, chain("runtime",["API Server","EngineCore","Workers"],[t("요청을 받는다","Accept requests"),t("스텝을 편성한다","Schedule steps"),t("연산을 호출한다","Invoke operations")])+wire("M578 114v24","runtime")+box(35,141,652,44,"Platform  ·  AttentionBackend  ·  CustomOp  ·  KVConnector",True),
      t("vLLM V1에서 요청이 연산 호출로 내려가는 경로","From a request to an operator in vLLM V1"),
      t("아래 줄은 네 확장 표면을 묶어 표시한다. 실제 호출 주체는 플러그인마다 다르다.","The lower band groups four extension surfaces. Their callers differ."))

    repos = [
     ("hat-system",t("공통 실행 계약과 버전 경계를 정의한다. 런타임 조립은 HATTorch가 맡는다.","Defines versioned execution contracts. HATTorch composes the running system.")),
     ("hat-schema",t("하드웨어 트윈과 r2_runtime_ports 인터페이스를 정의한다. 코어에서 HATTorch로 역수입하지 않는다.","Owns the twin and r2_runtime_ports interfaces so core packages can avoid reverse imports of HATTorch.")),
     ("hattorch",t("vLLM 호출을 캡처하고 트윈·자원 상태와 함께 커널 평가를 요청한다.","Captures vLLM dispatch and evaluates invocations against the twin and resource state.")),
     ("hatir",t("호출의 타일 배치와 자원 요구를 풀어 비용과 귀속을 계산한다.","Maps tiles and resource demands to cost and attribution.")),
     ("hat-sequence",t("세션별 상태의 수명, 재사용, 선점, 배치 정책을 소유한다.","Owns session lifetime, reuse, preemption and placement policy.")),
     ("hat-rp",t("티어별 자원 원장을 관리하고 용량과 이미 할당한 바이트를 함께 기록한다.","Accounts for capacity and live allocations separately in each tier.")),
     ("hat-plane-rp2",t("잡과 트윈을 제시하고 정준 실행 결과를 그대로 보여준다. 같은 결과를 이중으로 세지 않는다.","Submits the job and twin and surfaces the canonical result. This readback is one observation.")),
     ("hat-validation",t("고정 예측과 독립 실측을 동일 케이스로 결합하고 잔차와 회귀를 검사한다.","Joins frozen predictions to independent physical receipts and checks residuals and regressions."))]
    # Top row follows the core contract from provider to consumer.
    positions=[(8,195),(8,70),(562,70),(382,70),(205,22),(205,116),(205,195),(562,195)]
    edges=["M159 83L202 49","M159 100l43 31","M357 46l22 36","M357 138l22 -36",
           "M535 92h24","M357 217h280v-100","M654 116v76"]
    g="".join(wire(d,"repos") for d in edges)
    for i, ((name,detail),(x,y)) in enumerate(zip(repos,positions)):
        attrs=f'role="button" tabindex="0" aria-pressed="{str(i==0).lower()}" aria-label="{name}" data-repo="{name}" data-detail="{escape(detail, quote=True)}"'
        g+=box(x,y,150,43,name,attrs=attrs)
    g += wire("M83 114v140h105", "repos") + box(193,235,258,38,"SequenceMaterializerPort")
    g += wire("M451 254h95", "repos") + box(551,235,159,38,"hat-sequence")
    g += wire("M83 254v53h105", "repos") + box(193,288,258,38,"DeviceRuntimePort")
    g += wire("M451 307h95", "repos") + box(551,288,159,38,"HATTorch")
    parts["repos"]=fig("repos",340,g,t("저장소를 선택하면 입력과 책임을 확인할 수 있다.","Select a repository to inspect its contract."),
      t("화살표는 코어 계약의 공급자에서 소비자로 향한다. 하단은 거버넌스·잡 제출·검증 경계다.","Arrows lead from core contract provider to consumer. The lower row shows governance, submission and validation."),True)+f'<p class="graph-detail" aria-live="polite">{repos[0][0]} — {repos[0][1]}</p>'

    parts["tile"]=fig("tile",190,chain("tile",["HBM","L2","SMEM A/B","Registers","MMA"],[t("외부 용량","Capacity"),t("타일 재사용","Tile reuse"),t("두 버퍼 교대","Double buffer"),t("누산 조각","Fragments"),t("행렬 누산","Accumulate")])+box(160,135,395,35,"SIMT  ·  SFU exp2f  ·  softmax",True)+wire("M500 113v18","tile"),
       t("한 타일의 이동과 계산 장치","Tile movement and execution units"),
       t("버퍼 교대는 겹침의 기회를 준다. 그림만으로 전송 지연이 모두 가려진다고 볼 수 없다.","Alternating buffers permit overlap. This view does not establish how much latency is hidden."))

    lane= text(56,53,"Host")+text(56,120,"Device")
    for x,y,w,label,hot in [(100,24,162,t("준비 A","Prepare A"),False),(265,24,155,t("준비 B","Prepare B"),False),(265,92,218,t("실행 A","Execute A"),True),(485,92,166,t("실행 B","Execute B"),True)]:
        lane+=box(x,y,w,45,label,hot)
    lane+=wire("M259 70l14 19","host")+wire("M418 67l67 24","host")+text(360,167,"start B = max(ready B, free device)","small")
    parts["host"]=fig("host",188,lane,t("준비가 끝나도 장치가 빌 때까지 기다린다.","Work starts when both dependencies are ready."),
      t("구간 길이는 개념적이다. 런치 대기와 동기화의 실제 길이는 타임스탬프로 검증해야 한다.","Intervals are schematic. Launch waits and synchronization require timestamps."))
    parts["state"]=fig("state",145,chain("state",["Dense GQA","Hybrid HMA","Latent MLA"],[t("KV 헤드 분할","KV heads per rank"),t("KV + GDN 정렬","KV + GDN alignment"),t("각 rank에 복제","Replicated per rank")], connected=False),
      t("토큰 하나가 늘어날 때의 상태 표현","State representations as context grows"),
      t("세 열은 서로 다른 모델 계보다. 가중치와 런타임 예약은 별도로 더한다.","Columns are alternative model lineages. Weights and runtime reservations enter separately."))
    parts["validation"]=fig("audit",138,chain("audit",[t("예측 봉인","Freeze"),t("실측 영수증","Observe"),t("케이스 결합","Pair cases"),t("오차 분해","Decompose")],["v5.1","physical","case ID","v5.1 / v5.2"]),
      t("블라인드 전이와 사후 수정을 같은 표본에서 비교한다.","Compare blind transfer and repair on the same observed cases."),
      t("v5.2는 실측 뒤의 식 수정이다. 독립 블라인드 표본을 추가한 결과가 아니다.","v5.2 equations were repaired after observation. Those receipts are reused."))
    parts["tier"]=fig("tier",168,box(32,54,150,48,"HBM")+box(294,54,158,48,"Pinned DRAM",True)+box(525,54,166,48,"CXL / HBF")+wire("M184 64h106","tier")+wire("M292 93H185","tier")+text(235,48,"D2H","small")+text(234,121,"H2D","small")+text(608,131,t("설계 가설","Design hypothesis"),"small"),
      t("PCIe 스필과 확장 메모리의 증거 경계","Measured PCIe spill and hypothetical memory tiers"),
      t("오른쪽 티어는 별도 설계점이다. PCIe 스필 실측으로 HBF 접근 시간을 보정할 수 없다.","The right-hand tier is a separate design point. PCIe spill receipts do not calibrate HBF access time."))
    return parts
