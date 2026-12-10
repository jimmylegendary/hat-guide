"""Population, denominator and evidence grade for individual ledger records."""


def scope(record, metrics, en):
    key = record["macro"][2:]
    pointer = record.get("pointer", "")
    def tr(ko, english):
        return english if en else ko
    def value(name):
        return metrics["VD"+name]["formatted"]
    if not pointer:
        operands = record["numerator"] + " / " + record["denominator"]
        return operands, record["op"], tr("파생 계산","Derived")
    if pointer.startswith("/stage_b_complete/"):
        if "/pcie/" in pointer:
            return "v5.3 · PCIe", "n = "+value("SpillCases"), tr("방향별 실측 대조","Directional physical comparison")
        return "Stage B · v5.3", "n = "+value("TransferCases"), tr("동일 실측 재평가","Same-receipt reevaluation")
    if pointer.startswith("/audit_history/"):
        epoch = {"phase3": "Phase 3 · 2026-12-07", "pre_stage_c": "Pre-Stage-C · 2026-12-09"}
        cohort = epoch[pointer.split("/")[2]]
        if "/remediation_target/" in pointer:
            return cohort, "PSC-A1", tr("검증 대기 목표","Target awaiting verification")
        basis = tr("기존 감사 항목", "Historical audit items")
        if key in {"PreStageNew", "PreStageTotal"}:
            basis = tr("확장된 감사 원장", "Expanded audit ledger")
        return cohort, basis, tr("감사 집계","Audit count")
    if pointer.startswith("/power_pareto_v54/"):
        if "/twins/" in pointer:
            return (tr("차세대 랙 트윈 여섯 종","Six next-generation rack twins"), tr("선언된 트윈 값","Declared twin value"),
                    tr("가설 등급 사양 · 실리콘 실측 없음","Hypothesis-grade specification · no silicon measured"))
        return ("DeepSeek-V4-Pro · Stage 6A", "n = "+value("ParetoValid")+tr(" 유효 운영점"," valid operating points"),
                tr("분석 DSE · 무보정 전방 예측","Analytical DSE · uncalibrated forward prediction"))
    if pointer.startswith("/phase43/"):
        return "Phase 4.3 · HATIR", "iter_registered_ops()", tr("내장 연산 명세","Built-in operation specs")
    if pointer.startswith("/dse_evidence/"):
        return "HAT Plane DSE", "n = "+value("DsePoints"), tr("하드웨어 근거 등급","Hardware evidence tier")
    if "/by_assembly_x_lineage/" in pointer:
        cell = pointer.split("/")[4]
        if key == "AdaLlamaHost":
            n = value("StageLFourLlamaCases")
        else:
            stem = key.removesuffix("Blind").removesuffix("Repair").removesuffix("Cases")
            n = value(stem+"Cases")
        return cell.replace("__"," · "), "n = "+n, tr("실측 대조","Physical comparison")
    if key.startswith(("Orphan","Process")):
        hopper = key.endswith("Hopper")
        return ("H100" if hopper else "Stage B.1"), ("n = 8" if hopper else "n = "+value("TransferCases")), tr("사후 진단","Diagnostic")
    if "/all_28/" in pointer:
        return "Stage B.1", "n = "+value("TransferCases"), tr("공식 실측 대조","Official physical comparison")
    if "/pcie_host_dram_spill/" in pointer:
        if "/entries/" in pointer:
            return "H100 · PCIe", pointer.split("/observed/")[0].split("spill/")[1], tr("단일 방향 실측","One directional observation")
        return "PCIe · D2H / H2D", value("SpillCases")+tr("건 · "," cases · ")+value("SpillDirections")+tr("방향 관측"," directional observations"), tr("실측 대조","Physical comparison")
    if pointer.startswith("/stage_b1/"):
        if "/audit/" in pointer:
            return "Stage B.1", tr("감사 항목 60개","60 audit items"), tr("감사 집계","Audit count")
        if "line_bandwidth" in pointer:
            return "PCIe Gen4 ×16", tr("링크 한 방향","One link direction"), tr("정격 상한","Specification ceiling")
        if "/cases/" in pointer:
            return "H100", pointer.split("diagnostic/")[1].rsplit("/",1)[0], tr("기동 점유 진단","Startup diagnostic")
        if key == "DriverBase":
            return "Stage B.1", tr("드라이버 기준 점유","Driver baseline occupancy"), tr("진단 기준","Diagnostic baseline")
        if key == "LockLead":
            return "Stage B.1", tr("예측 봉인과 관측 사이","Seal-to-observation interval"), tr("시간 기록","Timestamp evidence")
        return "Stage B.1", "n = "+value("TransferCases"), tr("관측 집계","Observed count")
    if pointer.startswith("/regime_breakdowns/"):
        return "4×A100 · "+pointer.split("/")[2]+" "+pointer.split("/")[3], "n = "+value("CohortSize"), tr("실측 하위 집합","Physical slice")
    if pointer.startswith("/state_scaling_laws/"):
        family=pointer.split("/")[3]
        lengths={"TwoKi":"2048","EightKi":"8192","SixteenKi":"16384","ThirtyTwoKi":"32768","SixtyFourKi":"65536"}
        n=next((tokens+" tokens / rank" for stem,tokens in lengths.items() if stem in key), tr("페이지 또는 활성 상태 1개","One page or active state"))
        return family, n, tr("상태 표현식","State accounting")
    group=record["result_id"]
    if group=="pilot":
        return "12/02-A1", tr("기준·결합 설계 한 쌍","One baseline/joint design pair"), tr("분석 설계점","Analytical design point")
    if group=="literature":
        return "rLLM", tr("인용 연구의 해당 실험 구성","Cited study’s own experimental setting"), tr("문헌 보고값","Literature")
    if group=="design":
        return "HAT Plane DSE", tr("비교 조건이 일치하는 설계점 집합","Matched design-point groups"), tr("분석 탐색","Analytical exploration")
    if group=="lineage":
        if key.startswith("Mla"):
            return "MLA", tr("동일 문맥에서 rank 폭 변경","Fixed context, varied latent width"), tr("상태 회계","State accounting")
        return tr("정준 계보 실행","Canonical lineage runs"), tr("계보별 실행 집합","Per-lineage execution set"), tr("실행 집계","Execution count")
    if "FullThirtySix" in key or key=="DirectOotCases":
        cohort="Full36 · direct OOT"
    elif "Http" in key:
        cohort="HTTP12"
    elif "WindowSixteen" in key:
        cohort="Window16"
    elif "FullFortyEight" in key:
        cohort="Full48"
    elif any(token in key for token in ("Cupti","DevTwelve","AnchorPairs")):
        cohort=tr("장치별 프로파일러 관측","Device profiler observations")
    elif key=="LiveHbmWorstKvOn":
        cohort=tr("KV 사용 조건의 최악 케이스","Worst case with KV enabled")
    else:
        cohort="Full48 + Window16"
    return "4×A100",cohort,tr("실측 코퍼스","Physical corpus")
