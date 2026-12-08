"""Bilingual benchmarks documents, in reading order."""

PAGES = [
    (
        "benchmarks/v5-a100-corpus",
        "v5 A100 실측 코퍼스",
        "The v5 A100 corpus",
        "Full48과 Window16의 관측 범위를 구분해 모델 오차를 읽습니다.",
        "Interpret model error within the observation windows of Full48 and Window16.",
        "같은 구간끼리 비교하기",
        "Pair equivalent intervals",
        "케이스마다 실측값을 분모로 절대 백분율 오차를 구한 뒤 평균합니다. Window16은 직접 관측한 구간만 비교합니다. KPI·cases 회귀는 두 실행 결과의 일치성을 검사하므로 물리 장비와의 오차 집계에 더할 수 없습니다.",
        "Compute absolute percentage error against each case's observation before averaging. Window16 covers only the directly observed interval. KPI and case regression tests compare execution outputs and contribute no new physical observations.",
    ),
    (
        "benchmarks/stage-b1-cross-generation",
        "Stage B.1 장치 간 전이",
        "Stage B.1 cross-generation transfer",
        "예측을 고정한 시점과 관측 후 식을 수정한 시점을 구분합니다.",
        "Distinguish frozen predictions from equations repaired after observation.",
        "동일 영수증으로 두 식 비교",
        "Evaluate two equations on the same receipts",
        "먼저 장치·모델·동시성으로 케이스를 맞춥니다. 공식 HBM에는 시작 점유량이 들어갑니다. H100의 관측값을 고쳐 다시 계산한 진단에서는 전체 집합과 H100 부분집합을 따로 기록하세요. 미관측 조합까지 일반화할 수 없습니다.",
        "Pair cases by assembly, model and concurrency. Official HBM includes startup occupancy. When H100 observations are revised for a diagnostic, report the full cohort and H100 subset separately. Unobserved combinations remain outside the result.",
    ),
]
