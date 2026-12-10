"""Deterministic synthetic shards and assets for engine rehearsals and self-tests.

The prose is generated from a technical vocabulary with a seeded PRNG so that a
full 30-slug, two-edition site clears the depth limits and the repetition limits
without any authored content. Every page is labelled as a synthetic rehearsal.
"""
import sys

sys.dont_write_bytecode = True

import itertools
import random

from portal_manifest import CODE_REFS, LIMITS, METRICS, PAGE, PAGES, SHARDS, ZOOM_LEVELS, ZOOM_NEXT

EN_NOUNS = """accelerator address allocator anchor arbiter assembly attention backend bandwidth barrier batch bias
block boundary budget buffer bucket cache capacity capture carrier cascade channel checkpoint chiplet cluster cohort
collective column compiler component concurrency connector contract controller cost counter crossbar cycle dataflow
decoder denominator descriptor device digest dispatch domain driver edge engine envelope epoch estimator event
evidence executor expert extent fabric factor fence fidelity footprint frontier gate generation geometry granularity
graph guard handoff headroom hierarchy histogram horizon host index instance interconnect interval invariant
invocation journal junction kernel latency launch layer lease ledger level lineage link loader locality loop
mapping margin matrix memory mesh metric migration mode model module monitor namespace network node occupancy
offset operand operator oracle overhead overlap packet page parameter partition pass path payload phase pipeline
placement plane plan platform policy pool port prefix probe profile projection queue rack range rank ratio
receipt recipe reduction region register registry replay request reservoir residency resource rhythm roofline
route runtime sample scheduler schema scope segment sequence session shard signal silicon slice slot snapshot
socket spill stage state step storage stream stride substrate surface switch symbol table tensor throughput tier
tile timeline token topology trace traffic transfer trend twin unit vector window workload""".split()
EN_ADJ = """adaptive aligned analytical asynchronous balanced bounded canonical causal coherent compact composite
concurrent conservative consistent continuous declared deterministic direct discrete distributed dynamic effective
elastic explicit external fused granular heterogeneous hierarchical idle immutable implicit incremental independent
inner integral isolated latent layered linear local logical measured modular monotone native nominal observed
opaque optimistic ordered outer paged parallel partial physical pinned pooled predictive preregistered primary
private projected quantized realizable reduced remote replicated resident residual reversible scalar sealed sequential
shared sparse spatial speculative stateful static steady strict structural symmetric temporal tiered transient
uniform unified upstream verified virtual weightless""".split()
EN_VERBS = """absorbs accounts aggregates aligns allocates amortizes anchors attributes balances binds bounds buffers
calibrates caps captures carries checks classifies collapses commits compares composes computes constrains converts
couples decomposes defers derives dispatches distributes emits enforces evaluates evicts exposes extends fences
filters folds forwards gates grows guards hides holds isolates joins keeps launches lowers maps measures merges
mirrors models normalizes observes orders overlaps pins places prices probes projects propagates publishes queues
rebinds reclaims records reduces refines rejects releases replays reports reserves resolves restores routes samples
schedules seals separates serializes shapes shares spills splits stages streams substitutes summarizes tags tiles
traces transfers translates unfolds updates validates weighs widens""".split()
EN_PREP = "across after against along among around before behind beneath beside between beyond during inside near through under within without".split()
EN_ADV = """carefully cleanly closely consistently directly evenly exactly explicitly faithfully gradually independently
jointly locally narrowly predictably promptly quietly rarely reliably safely sharply steadily strictly tightly""".split()

KO_NOUNS = """가속기 주소 할당기 앵커 중재기 조립 어텐션 백엔드 대역폭 장벽 배치 편향 블록 경계 예산 버퍼 버킷 캐시 용량 포착
운반체 연쇄 채널 체크포인트 칩렛 클러스터 코호트 집합통신 열 컴파일러 컴포넌트 동시성 커넥터 계약 제어기 비용 계수기
크로스바 주기 데이터흐름 디코더 분모 서술자 디바이스 요약값 디스패치 도메인 드라이버 엣지 엔진 외피 에폭 추정기 이벤트
근거 실행기 전문가 구간 패브릭 요인 펜스 충실도 점유면적 프런티어 게이트 세대 형상 입도 그래프 가드 인계 여유분 계층
히스토그램 지평 호스트 색인 인스턴스 상호연결 간격 불변식 호출 저널 접합부 커널 지연 런치 레이어 임대 원장 레벨 계보
링크 적재기 지역성 루프 매핑 여백 행렬 메모리 메시 지표 이주 모드 모델 모듈 감시기 이름공간 네트워크 노드 점유 오프셋
피연산자 연산자 오라클 오버헤드 중첩 패킷 페이지 매개변수 분할 패스 경로 적재물 단계 파이프라인 배치안 평면 계획 플랫폼
정책 풀 포트 프리픽스 탐침 프로파일 투영 큐 랙 범위 순위 비율 영수증 레시피 축약 영역 레지스터 레지스트리 재생 요청 저장소
거주 자원 리듬 루프라인 경로망 런타임 표본 스케줄러 스키마 범위권 세그먼트 시퀀스 세션 샤드 신호 실리콘 조각 슬롯 스냅숏
소켓 스필 스테이지 상태 스텝 기억장치 스트림 보폭 기판 표면 스위치 심볼 표 텐서 처리량 티어 타일 시간축 토큰 위상
트레이스 트래픽 전송 추세 트윈 단위 벡터 창 워크로드""".split()
KO_ADJ = """적응형 정렬된 분석적 비동기 균형잡힌 유한한 정준 인과적 일관된 압축형 복합 동시 보수적 연속적 선언된 결정론적 직접
이산 분산 동적 실효 탄력적 명시적 외부 융합된 세밀한 이종 계층적 유휴 불변 암묵적 점진적 독립적 내부 적분 격리된 잠재
층상 선형 국소 논리적 실측 모듈형 단조 고유 명목 관측된 불투명 낙관적 순서있는 외곽 페이지형 병렬 부분 물리적 고정된
풀링된 예측적 사전등록된 일차 사설 투영된 양자화된 실현가능한 축소된 원격 복제된 상주 잔여 가역적 스칼라 봉인된 순차
공유된 희소 공간적 투기적 상태보유 정적 정상 엄격한 구조적 대칭 시간적 계층형 일시적 균일한 통합된 상류 검증된 가상
무중량""".split()
KO_VERBS = """흡수한다 회계한다 집계한다 정렬한다 할당한다 상각한다 고정한다 귀속한다 균형잡는다 결합한다 제한한다 완충한다
포착한다 운반한다 점검한다 분류한다 접는다 확정한다 비교한다 합성한다 계산한다 제약한다 변환한다 연결한다 분해한다
미룬다 도출한다 배분한다 내보낸다 강제한다 평가한다 축출한다 드러낸다 확장한다 거른다 전달한다 판정한다 키운다 지킨다
격리한다 잇는다 유지한다 띄운다 낮춘다 사상한다 측정한다 병합한다 비춘다 모델링한다 정규화한다 관측한다 정렬시킨다
겹친다 고정시킨다 배치한다 가격매긴다 탐침한다 투영한다 전파한다 공표한다 대기시킨다 재결합한다 회수한다 기록한다
줄인다 다듬는다 거부한다 해제한다 재생한다 보고한다 예약한다 해석한다 복원한다 경로잡는다 표본화한다 스케줄한다
봉인한다 분리한다 직렬화한다 성형한다 공유한다 스필한다 쪼갠다 적재한다 흘려보낸다 치환한다 요약한다 표시한다
타일링한다 추적한다 옮긴다 번역한다 펼친다 갱신한다 검증한다 가늠한다 넓힌다""".split()
KO_ADV = "신중하게 깔끔하게 촘촘하게 일관되게 곧바로 고르게 정확히 명시적으로 충실하게 점진적으로 독립적으로 함께 국소적으로 좁게 예측가능하게 즉시 조용히 드물게 안정적으로 안전하게 날카롭게 꾸준히 엄격하게 빠듯하게".split()


def _josa(word, pair):
    code = ord(word[-1]) - 0xAC00
    has_final = 0 <= code < 11172 and code % 28 != 0
    return word + (pair[0] if has_final else pair[1])


class Prose:
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def en_sentence(self):
        r = self.rng
        n = lambda: r.choice(EN_NOUNS)  # noqa: E731
        a = lambda: r.choice(EN_ADJ)  # noqa: E731
        forms = [
            lambda: f"The {a()} {n()} {r.choice(EN_VERBS)} every {a()} {n()} {r.choice(EN_PREP)} the {n()} {n()}",
            lambda: f"Each {n()} {r.choice(EN_VERBS)} a {a()} {n()} and {r.choice(EN_VERBS)} its {n()} {r.choice(EN_ADV)}",
            lambda: f"A {a()} {n()} {r.choice(EN_PREP)} the {a()} {n()} {r.choice(EN_VERBS)} {n()} {n()} {r.choice(EN_ADV)}",
            lambda: f"When the {n()} {r.choice(EN_VERBS)} {a()} {n()}, the {n()} {r.choice(EN_VERBS)} the {a()} {n()}",
            lambda: f"{a().capitalize()} {n()} {n()} {r.choice(EN_VERBS)} the {n()} while {a()} {n()} {r.choice(EN_VERBS)} {n()}",
        ]
        return r.choice(forms)() + "."

    def ko_sentence(self):
        r = self.rng
        n = lambda: r.choice(KO_NOUNS)  # noqa: E731
        a = lambda: r.choice(KO_ADJ)  # noqa: E731
        forms = [
            lambda: f"{a()} {_josa(n(), '은는')} {a()} {_josa(n(), '을를')} {r.choice(KO_ADV)} {r.choice(KO_VERBS)}",
            lambda: f"{_josa(n(), '과와')} {a()} {_josa(n(), '이가')} 함께 {n()} {_josa(n(), '을를')} {r.choice(KO_VERBS)}",
            lambda: f"{a()} {n()} 위에서 {_josa(n(), '은는')} {a()} {n()} {_josa(n(), '을를')} {r.choice(KO_VERBS)}",
            lambda: f"{_josa(n(), '이가')} {a()} {_josa(n(), '을를')} 만나면 {n()} {_josa(n(), '은는')} {r.choice(KO_VERBS)}",
            lambda: f"{a()} {n()} {_josa(n(), '은는')} {a()} {n()} 사이에서 {r.choice(KO_ADV)} {r.choice(KO_VERBS)}",
        ]
        text = r.choice(forms)()
        return text[:-1] + "다." if text.endswith("다") else text + "."

    def paragraph(self, lang, sentences):
        make = self.en_sentence if lang == "en" else self.ko_sentence
        return " ".join(make() for _ in range(sentences))


def _pair(prose, n_ko, n_en, prefix=None):
    ko, en = prose.paragraph("ko", n_ko), prose.paragraph("en", n_en)
    if prefix:
        ko, en = prefix[0] + " " + ko, prefix[1] + " " + en
    return {"type": "p", "ko": ko, "en": en}


def _deeper(slug):
    target = ZOOM_NEXT.get(slug)
    return target if target and ZOOM_LEVELS.index(PAGE[target]["zoom"]) > ZOOM_LEVELS.index(PAGE[slug]["zoom"]) else None


def _general_page(slug, prose, macros, refs, number):
    """Six sections, twelve subsections and every authored block type."""
    sections = []
    ref_cycle = itertools.cycle(refs)
    macro_cycle = itertools.cycle(macros)
    for s in range(6):
        sid = f"part-{s + 1}"
        blocks = [_pair(prose, 18, 9)]
        if s == 0:
            blocks.append({"type": "cot", "title": {"ko": "이 요소가 없다면", "en": "Without this element"},
                           "steps": [{"ko": prose.ko_sentence(), "en": prose.en_sentence()} for _ in range(4)],
                           "refs": [next(ref_cycle)]})
            picked = [next(macro_cycle) for _ in range(3)]
            blocks.append({"type": "metrics", "items": [{"macro": m} for m in picked]})
        elif s == 1:
            blocks.append({"type": "math", "formula": r"E_{2} = \sum_{k} c^{L2}_{k} + \frac{B_{carry}}{W_{L1}} \cdot \rho",
                           "caption": {"ko": "합성 누적 비용 식", "en": "Synthetic cumulative cost"},
                           "derivation": [{"ko": prose.ko_sentence(), "en": prose.en_sentence()}]})
            blocks.append({"type": "table",
                           "caption": {"ko": "합성 비교 표", "en": "Synthetic comparison table"},
                           "headers": {"ko": ["항목", "값", "근거"], "en": ["Item", "Value", "Evidence"]},
                           "rows": [{"ko": [f"행 {i}", f"[[{next(macro_cycle)}]]", f"{{{{ref:{next(ref_cycle)}}}}}"],
                                     "en": [f"Row {i}", "", ""]} for i in range(3)]})
            for row in blocks[-1]["rows"]:
                row["en"][1], row["en"][2] = row["ko"][1], row["ko"][2]
        elif s == 2:
            ref = next(ref_cycle)
            blocks.append({"type": "code", "ref": ref, "caption": {"ko": "합성 코드 예시", "en": "Synthetic code sample"},
                           "tabs": [{"label": "Python", "lang": "python",
                                     "code": f"def probe_{number}_{s}(twin):\n    return twin.capacity // 2  # synthetic\n"},
                                    {"label": "Shell", "lang": "bash", "code": f"echo synthetic-{number}-{s}\n"}]})
            blocks.append({"type": "callout", "kind": ["note", "tip", "important", "warning", "contract"][number % 5],
                           "title": {"ko": "합성 주석", "en": "Synthetic note"},
                           "body": {"ko": prose.ko_sentence(), "en": prose.en_sentence()}})
        elif s == 3:
            blocks.append({"type": "diagram", "src": "assets/diagrams/fixture-inline.svg", "mode": "inline",
                           "alt": {"ko": "합성 인라인 도면", "en": "Synthetic inline drawing"},
                           "caption": {"ko": "인라인 SVG는 페이지 테마를 그대로 따른다.",
                                       "en": "Inline SVG follows the page theme."}})
        elif s == 4:
            if number % 3 == 0:
                blocks.append({"type": "widget", "src": "assets/widgets/fixture-widget.html", "height": 320,
                               "title": {"ko": "합성 위젯", "en": "Synthetic widget"},
                               "caption": {"ko": "위젯은 언어·테마 매개변수와 postMessage를 받는다.",
                                           "en": "The widget receives language and theme parameters and postMessage."}})
            deeper = _deeper(slug)
            if deeper:
                blocks.append({"type": "zoom", "target": deeper,
                               "label": {"ko": "더 깊은 해상도의 장", "en": "The deeper-resolution chapter"}})
        else:
            blocks.append({"type": "list", "ordered": True,
                           "items": [{"ko": prose.ko_sentence(), "en": prose.en_sentence()} for _ in range(3)]})
            blocks.append({"type": "diagram", "src": "assets/diagrams/fixture-object.svg", "mode": "object",
                           "alt": {"ko": "합성 오브젝트 도면", "en": "Synthetic object drawing"},
                           "caption": {"ko": "오브젝트 SVG는 테마 속성을 동기화한다.",
                                       "en": "Object SVG receives the theme attribute."}})
        subsections = []
        for c in range(2):
            subsections.append({"id": f"part-{s + 1}-{c + 1}", "title": {
                "ko": f"세부 {s + 1}.{c + 1}", "en": f"Detail {s + 1}.{c + 1}"},
                "blocks": [_pair(prose, 18, 9), _pair(prose, 18, 9)]})
        sections.append({"id": sid, "title": {"ko": f"합성 절 {s + 1}", "en": f"Synthetic section {s + 1}"},
                         "blocks": blocks, "subsections": subsections})
    return sections


def _exempt_page(slug, prose, macros):
    views = {"reference/r7-empirical-case-explorer": ["a100", "ncu", "zigzag", "trend-curves", "stage-b", "pcie",
                                                      "experiments"],
             "reference/r8-power-pareto-and-dse-explorer": ["power-pareto", "dse"]}.get(slug, [])
    sections = []
    for s in range(3):
        blocks = [_pair(prose, 36, 26), _pair(prose, 36, 26)]
        if s == 0 and macros:
            blocks.append({"type": "metrics", "items": [{"macro": m} for m in macros]})
        if s == 1:
            for view in views:
                blocks.append({"type": "explorer", "view": view,
                               "caption": {"ko": f"합성 탐색기 · {view}", "en": f"Synthetic explorer · {view}"}})
            if slug == "index":
                blocks.append({"type": "diagram", "src": "assets/diagrams/fixture-inline.svg", "mode": "inline",
                               "alt": {"ko": "합성 지도", "en": "Synthetic map"},
                               "caption": {"ko": "같은 도면을 두 번 넣어도 id가 겹치지 않는다.",
                                           "en": "Inlining the same drawing twice keeps ids unique."}})
                blocks.append({"type": "diagram", "src": "assets/diagrams/fixture-inline.svg", "mode": "inline",
                               "alt": {"ko": "합성 지도 2", "en": "Synthetic map 2"},
                               "caption": {"ko": "두 번째 인라인 사본", "en": "Second inline copy"}})
            if slug == "reference/r9-architecture-and-flow-atlas":
                blocks.append({"type": "widget", "src": "assets/widgets/fixture-widget.html", "height": 360,
                               "title": {"ko": "합성 아틀라스 위젯", "en": "Synthetic atlas widget"}})
        if s == 2 and _deeper(slug):
            blocks.append({"type": "zoom", "target": _deeper(slug),
                           "label": {"ko": "다음 해상도", "en": "Next resolution"}})
        sections.append({"id": f"overview-{s + 1}", "title": {"ko": f"합성 개요 {s + 1}", "en": f"Synthetic overview {s + 1}"},
                         "blocks": blocks, "subsections": []})
    return sections


def synthetic_shards(seed=20261211):
    """Return {shard_id: shard} for all seven shards (60 rendered documents)."""
    prose = Prose(seed)
    macros = [m["macro"] for m in METRICS]
    refs = [r["id"] for r in CODE_REFS]
    general = [p for p in PAGES if not p["depth_exempt"]]
    per_page_macros = {p["slug"]: macros[i::len(general)] for i, p in enumerate(general)}
    per_page_refs = {p["slug"]: refs[i::len(general)] or refs[:1] for i, p in enumerate(general)}
    shards = {}
    for shard_id, slugs in SHARDS.items():
        pages = []
        for slug in slugs:
            row = PAGE[slug]
            number = int(row["number"][1:]) if row["number"].startswith("R") else int(row["number"])
            if row["depth_exempt"]:
                sections = _exempt_page(slug, prose, macros[:6] if slug == "index" else [])
            else:
                mac = (per_page_macros[slug] or macros[:2]) + macros[:1]
                sections = _general_page(slug, prose, mac, per_page_refs[slug], number)
            pages.append({"slug": slug, "title": dict(row["title"]),
                          "lead": {"ko": "합성 리허설 문서다. 본문은 결정론적 생성기가 만든 검증용 문장이다.",
                                   "en": "Synthetic rehearsal document generated deterministically for engine checks."},
                          "sections": sections})
        shards[shard_id] = {"schema": "hat-guide-shard@1", "shard": shard_id, "pages": pages}
    return shards


FIXTURE_INLINE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 200" width="640" height="200" class="fixture">
<title id="t">Synthetic flow</title>
<style>.box{fill:var(--surface,#f6f7f9);stroke:var(--line-strong,#c3cad3)}.lbl{fill:var(--ink,#1b1f24);font:14px sans-serif}.arr{stroke:var(--accent,#2b59c3);stroke-width:2;fill:none}</style>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--accent,#2b59c3)"/></marker></defs>
<rect class="box" x="20" y="60" width="160" height="70" rx="10"/><text class="lbl" x="100" y="100" text-anchor="middle">capture</text>
<rect class="box" x="240" y="60" width="160" height="70" rx="10"/><text class="lbl" x="320" y="100" text-anchor="middle">kernel</text>
<rect class="box" x="460" y="60" width="160" height="70" rx="10"/><text class="lbl" x="540" y="100" text-anchor="middle">replay</text>
<path class="arr" d="M180 95H236" marker-end="url(#arrow)"/><path class="arr" d="M400 95H456" marker-end="url(#arrow)"/>
<a href="#t"><text class="lbl" x="320" y="170" text-anchor="middle">link to own title</text></a>
</svg>
"""

FIXTURE_OBJECT_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 160" width="480" height="160">
<style>:root{--fg:#1b1f24;--bg:#ffffff}:root[data-theme="dark"]{--fg:#e4e8ee;--bg:#0f1216}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--fg:#e4e8ee;--bg:#0f1216}}
rect{fill:var(--bg);stroke:var(--fg)}text{fill:var(--fg);font:14px sans-serif}</style>
<rect x="10" y="10" width="460" height="140" rx="12"/><text x="240" y="86" text-anchor="middle">synthetic object drawing</text>
</svg>
"""

FIXTURE_WIDGET_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Synthetic widget</title>
<style>body{margin:0;font:14px system-ui,sans-serif;padding:16px;background:#fff;color:#1b1f24}
body.dark{background:#0f1216;color:#e4e8ee}</style>
<script defer src="fixture-widget.js"></script></head>
<body><p id="state">synthetic widget</p></body></html>
"""

FIXTURE_WIDGET_JS = """(function () {
  var params = new URLSearchParams(location.search);
  function apply(theme, lang) {
    document.body.classList.toggle("dark", theme === "dark");
    document.getElementById("state").textContent = "synthetic widget · " + (lang || "ko") + " · " + theme;
    parent.postMessage({ type: "hat:height", height: document.documentElement.scrollHeight }, "*");
  }
  window.addEventListener("message", function (e) {
    if (e.data && e.data.type === "hat:theme") { apply(e.data.theme, e.data.lang); }
  });
  apply(params.get("theme") || "light", params.get("lang"));
})();
"""


def write_fixture_assets(site_dir):
    """Write the fixture drawings and widget into a rehearsal site."""
    files = {
        "assets/diagrams/fixture-inline.svg": FIXTURE_INLINE_SVG,
        "assets/diagrams/fixture-object.svg": FIXTURE_OBJECT_SVG,
        "assets/widgets/fixture-widget.html": FIXTURE_WIDGET_HTML,
        "assets/widgets/fixture-widget.js": FIXTURE_WIDGET_JS,
    }
    for name, text in files.items():
        path = site_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return sorted(files)


__all__ = ["synthetic_shards", "write_fixture_assets", "Prose", "LIMITS"]
