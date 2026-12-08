"""Bilingual reference documents, in reading order."""

PAGES = [
    (
        "reference/evidence-explorer",
        "근거 탐색기",
        "Evidence explorer",
        "표시값에서 JSON 포인터로, 구현 역할에서 고정 커밋의 심볼로 이동합니다.",
        "Trace displayed values to JSON pointers and implementation roles to pinned symbols.",
        "값과 구현을 검산하는 법",
        "Verify a value or implementation",
        "지표 키로 검색하면 표시값과 단위, 원장 경로를 확인할 수 있습니다. 파생값은 입력 두 개와 연산 정의를 함께 보세요. 코드 심볼은 같은 이름이라도 버전에 따라 달라질 수 있으므로 경로와 커밋을 함께 고정합니다.",
        "Search a metric key to find its value, units and ledger path. For a derived value, inspect the two operands and operation. Resolve a symbol against both its source path and commit so that later definitions cannot change the interpretation.",
    ),
    (
        "reference/publications-and-downloads",
        "출판물과 다운로드",
        "Publications and downloads",
        "백서 PDF, 편집용 PowerPoint, 웹 발표기와 실행 예제를 제공합니다.",
        "Read the whitepaper, edit the PowerPoint, present in a browser or run the kernel example.",
        "용도에 맞는 자료 선택",
        "Choose the artifact for your task",
        "발표자는 웹덱에서 방향키로 이동하며 노트를 열 수 있습니다. 수식과 근거를 인쇄할 때는 해당 언어의 PDF를, 도표나 설명을 편집할 때는 PowerPoint를 사용하세요. 다운로드 후에도 수치의 적용 범위는 원장의 코호트와 관측 구간을 따릅니다.",
        "Use the arrow keys and speaker notes in the web deck. Choose the PDF for printed equations and evidence or the PowerPoint for editable figures. Downloaded values retain the cohort and observation window of the ledger.",
    ),
]
