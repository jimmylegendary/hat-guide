"""Generate both portal editions from a Veridraft metrics-only build."""
import argparse
from html import escape, unescape
import json
from pathlib import Path
import posixpath
import re

from veridraft.core.guide_site import PortalDocument
from catalog import CHARTS, GROUPS, IMPLEMENTATIONS, MATERIAL, PAGES
from contracts import GUIDES
from diagrams import diagrams
from fields import FIELDS
from examples import EXAMPLES
from explorer import ROLES
from scopes import scope
from walkthroughs import EXAMPLES as WALKS

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "docs"


def plain(fragment):
    return " ".join("".join(PortalDocument(fragment).body).split())


def table(headers, rows, caption):
    headings = "".join(f'<th scope="col">{h}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap" tabindex="0"><table><caption>{caption}</caption><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table></div>'


def code_panel(kind, en):
    tabs, panels = [], []
    for i, (label, code) in enumerate(EXAMPLES[kind]):
        selected = str(i == 0).lower()
        tabs.append(f'<button type="button" role="tab" id="tab-{i}" aria-controls="panel-{i}" aria-selected="{selected}">{label}</button>')
        panels.append(f'<pre role="tabpanel" id="panel-{i}" aria-labelledby="tab-{i}" tabindex="0" {"" if i == 0 else "hidden"}><code>{escape(code)}</code></pre>')
    return ('<div class="code-panel"><div class="code-tools"><div role="tablist" aria-label="Code">' + "".join(tabs)
            + '</div><button class="copy">' + ("Copy" if en else "복사") + '</button></div>' + "".join(panels) + '</div>')


def render(slug, lang, spec, metrics, index):
    en = lang == "en"
    def t(ko, english):
        return english if en else ko
    prefix, mirror = ("en/", "") if en else ("", "en/")
    path = prefix + slug + ".html"
    def url(target):
        return posixpath.relpath(target, posixpath.dirname(path) or ".")
    def href(other):
        return url(prefix + other + ".html")
    def link(other, label=None):
        return f'<a href="{href(other)}">{label or PAGES[other][1 + en]}</a>'
    def metric(name):
        return f'<span data-vd="{name}">{escape(metrics[name]["formatted"])}</span>'
    def expand(s):
        text = escape(unescape(s))
        text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        return re.sub(r"\[\[(VD\w+)\]\]", lambda m: metric(m[1]), text)
    row = PAGES[slug]
    name, lead = row[1 + en], row[3 + en]
    key = slug.split("/")[-1]
    kind, chapter, idx, figure, walk = MATERIAL[key]
    source = GUIDES[chapter][lang]["sections"][idx] if chapter else None
    zoom = source["zoom"] if source else ("Z0" if key == "index" else "Z3" if slug.startswith("reference/") else "Z2")
    def entry(anchor, title, text):
        index.append(dict(edition=lang, path=path, anchor=anchor, title=title, text=text))
    entry("", name, lead)
    toc, sections = [], []
    def section(anchor, title, body, searchable=None):
        entry(anchor, title, plain(searchable or body))
        toc.append(f'<a href="#{anchor}">{title}</a>')
        sections.append(f'<section><h2 id="{anchor}">{title}</h2>{body}</section>')
    def artwork(image, alt):
        return f'<img class="art" src="{url("assets/illustrations/" + image + ".png")}" alt="{alt}">'
    deck = url("deck/en.html" if en else "deck/index.html")
    downloads = []
    for ed in (lang, t("en", "ko")):
        for label, stem, ext in [("PDF", "whitepaper", "pdf"), ("PowerPoint", "overview", "pptx")]:
            target = f"downloads/hat-{stem}-{ed}.{ext}"
            downloads.append(f'<a download href="{url(target)}">{label} · {ed.upper()}</a>')
    rail_links = f'<a href="{deck}">{t("웹 발표기", "Web presentation")} ↗</a>' + "".join(downloads[:2])
    story = f"<p>{row[7 + en]}</p>"
    if key == "index":
        story += '<div class="routes">' + "".join(link(k, f'<small>{a}</small><b>{PAGES[k][1+en]} →</b>') for k,a in [
            ("getting-started/quickstart", t("직접 실행", "Run an example")),
            ("getting-started/ecosystem-map", t("구조 살펴보기", "Explore the architecture")),
            ("benchmarks/v5-a100-corpus", t("실측 대조", "Inspect measurements"))]) + '</div>'
    if figure:
        story += diagrams(en)[figure]
    if key in ("two-number-resource-model", "architecture", "hbm-accounting-and-kv-sizing"):
        story += table([t("원장 항목","Account"), t("예약 직후","After reservation"), t("첫 쓰기 이후","After first write")],
            [["nominal", t("대상 티어에 예약한 전체 바이트","All bytes reserved on the target tier"), t("기존 예약 유지","Reservation retained")],
             ["physical", "0 B", t("구체화된 슬롯의 호스트 바이트","Host bytes for the materialized slot")]],
            t("합성 lazy 풀 · 예약 한 건 · 슬롯 backing만 집계","Synthetic lazy pool · one reservation · slot backing only"))
    section("contract", row[5+en], story)
    package, fidelity, fields = FIELDS[key]
    parameters = [[label.split(" / ")[en] if label in ("호출열 / Invocation stream","트윈 / Twin","관측 창 / Window") else label, (ko,eng)[en]] for label,ko,eng in fields]
    section("parameters",t("입력과 판독 기준","Inputs and interpretation"),
            table([t("항목","Field"),t("의미와 적용 범위","Meaning and scope")],
                  parameters, package + " · " + fidelity))
    if source:
        paragraphs = "".join(f'<p data-code-ref="{ref}">{expand(s)} <a class="ref" href="{href("reference/evidence-explorer")}#{ref}">{ref}</a></p>' for s,ref in source["body"])
        section("implementation", source["title"], paragraphs + "<ul>" + "".join(f"<li>{expand(x)}</li>" for x in source["bullets"]) + "</ul>")
    refs = {r["id"]:r for r in spec["code_refs"]}
    if key in IMPLEMENTATIONS:
        rows = []
        for rid in IMPLEMENTATIONS[key]:
            symbol = escape(", ".join(refs[rid]["symbols"]))
            rows.append([f'<a data-code-ref="{rid}" href="{href("reference/evidence-explorer")}#{rid}"><code>{symbol}</code></a>', ROLES[rid][en]])
        section("interfaces", t("구현 접점","Implementation interfaces"), table([t("심볼","Symbol"),t("책임","Responsibility")], rows, t("고정 커밋 기준","At the pinned revisions")))
    if key == "overview" or key == "multi-fidelity":
        story = artwork("multi-fidelity-funnel",t("충실도별 분석 단계","Analysis by fidelity level"))
        section("levels",t("관측 수준","Observation levels"),"<p>"+t("L1의 호출·바이트 회계 위에 L2의 트윈 비용을 쌓습니다. L3 사건 재생은 Stage C에서 다룹니다.","L2 evaluates twin costs over the operations and bytes reconciled at L1. Stage C plans event replay at L3.")+"</p>"+story)
    if key == "hw-schema-overview":
        section("hierarchy", t("메모리 계층","Memory hierarchy"), "<p>"+t("서로 다른 대상의 L2 용량과 연산 leaf를 한 스택에 섞으면 실제로 존재하지 않는 경로의 비용이 나옵니다.","Combining L2 capacity from one target with another target’s compute leaf produces a cost for a path that does not exist.")+"</p>"+artwork("tiered-memory-hierarchy",t("트윈의 메모리 계층","Memory levels of a twin")))
    if walk:
        title, steps, headers, rows = WALKS[walk]
        detail = "<ol>" + "".join(f"<li>{expand(s[en])}</li>" for s in steps) + "</ol>"
        section("walkthrough",title[en],detail+table([h[en] for h in headers],[[expand(c) for c in r] for r in rows],title[en]))
    if key in ("stage-b1-cross-generation", "epistemic-hygiene", "v5-a100-corpus"):
        values = [
            ["4×A100 · Full48 + Window16", metric("VDCasesAll"), "MAPE · makespan", metric("VDMakespanMapeAll")+"%", t("물리 실측","Physical comparison")],
            [t("정준 경로 회귀","Canonical regression"), "72", "KPI / cases", t("비트 일치","Bit parity"), t("회귀","Regression")],
            ["Stage B.1", metric("VDTransferCases"), "Live HBM", metric("VDRepairHbm")+"% (≈ 6.65%)", t("공식 · 기동 점유 포함","Official · includes startup")],
        ]
        for pop,n,keys in [("Stage B.1",metric("VDTransferCases"),("VDOrphanAll","VDProcessAll")),("H100","8",("VDOrphanHopper","VDProcessHopper"))]:
            for observable,m in zip((t("고아 프로파일러 초과분 제거","Orphan excess removed"),t("vLLM 프로세스만","vLLM process only")),keys):
                values.append([pop,n,observable,metric(m)+"%",t("사후 진단","Post-observation diagnostic")])
        section("cohorts",t("코호트와 분모","Cohorts and denominators"),table([t("코호트","Cohort"),"n",t("대상","Observable"),t("결과","Result"),t("등급","Grade")],values,t("실측·회귀·진단의 비교 단위","Units of physical comparison, regression and diagnosis")))
    for number, ko, english in CHARTS.get(key, []):
        caption = t(ko, english)
        target = url(f"assets/charts/fig{number}.png")
        section(f"fig-{number}",caption,f'<figure><a href="{target}"><img src="{target}" alt="{caption}" loading="lazy"></a><figcaption>{caption}</figcaption></figure>')
    if key == "evidence-explorer":
        bindings = {r["macro"]:r for r in spec["metrics"]+spec["derived_metrics"]}
        for code in (False, True):
            items = []
            for ident, record in (refs if code else bindings).items():
                if code:
                    role = ROLES[ident][en]
                    desc = f'<p>{role}</p><code>{escape(", ".join(record["symbols"]))}</code><p>{Path(record["repo"]).name} · {record["path"]}<br>{record["commit"]}</p>'
                else:
                    source_path = record.get("pointer") or f'{record["op"]}({record["numerator"]}, {record["denominator"]})'
                    cohort, denominator, grade = scope(record,metrics,en)
                    desc = (f'<p>{metric(ident)} {metrics[ident]["unit"]}</p><dl>'
                            f'<dt>{t("코호트","Cohort")}</dt><dd>{escape(cohort)}</dd>'
                            f'<dt>{t("분모·단위","Denominator / basis")}</dt><dd>{escape(denominator)}</dd>'
                            f'<dt>{t("근거 등급","Evidence grade")}</dt><dd>{grade}</dd></dl><code>{escape(source_path)}</code>')
                title = ", ".join(record["symbols"]) if code else ident
                entry(ident,title,plain(desc))
                attr = f' data-code-ref="{ident}"' if code else ""
                items.append(f'<div class="record"{attr}><h3 id="{ident}">{ident}</h3>{desc}</div>')
            heading = t("구현 심볼","Implementation symbols") if code else t("원장 지표","Ledger metrics")
            section("symbols" if code else "metrics",heading,f'<p>{heading} · {len(items)}</p>'+"".join(items),f'<p>{heading} · {len(items)}</p>')
    if key == "quickstart":
        section("source", t("실행 파일","Runnable source"), f'<p>{t("같은 트윈과 입력 형상으로 재실행하려면 전체 예제를 받으세요.","Download the complete example to rerun with the same twin and shapes.")}</p><a href="{url("examples/kernel_costs.py")}" download>kernel_costs.py ↓</a>')
    if key == "publications-and-downloads":
        section("files", t("발표 자료와 예제","Presentations and source example"),
                '<div class="file-list">'+f'<a href="{deck}">{t("웹 발표기","Web presentation")}</a>'+"".join(downloads)+f'<a href="{url("examples/kernel_costs.py")}" download>kernel_costs.py</a></div>')
    code_note = {
        "hardware": t("독립 합성 .hw 발췌입니다. 아래 필드는 용량 계산을 설명하기 위한 축약 표기입니다.","Independent synthetic .hw sketch. The fields abbreviate a capacity calculation."),
        "kernel": t("guide 저장소 루트에서 CLI를 실행하세요. Python 탭은 예제에서 트윈을 선택한 직후의 호출입니다.","Run the CLI from the guide repository root. The Python tab shows the call after the example resolves the twin."),
        "evidence": t("guide 저장소 루트에서 공개 원장과 소스 바인딩을 조회합니다.","Inspect the public ledger and source bindings from the guide repository root."),
    }.get(kind,t("계산 과정을 확인하기 위한 독립 합성 입력입니다.","Independent synthetic inputs illustrate the calculation."))
    section("example",t("코드 예제","Code example"),f"<p>{code_note}</p>"+code_panel(kind,en))
    note = source["checkpoint"] if source else parameters[-1][1]
    icon = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-11v2"/></svg>'
    caution = f'<aside class="note">{icon}<div><b>{t("확인할 점","Checkpoint")}</b><p>{escape(note)}</p></div></aside>'
    sidebar = []
    for ko,eng,mod in GROUPS:
        active = any(r[0] == slug for r in mod.PAGES)
        if active:
            group = t(ko,eng)
        links = "".join(f'<a href="{href(r[0])}"'+(' aria-current="page"' if r[0]==slug else '')+f'>{r[1+en]}</a>' for r in mod.PAGES)
        sidebar.append(f'<details {"open" if active else ""}><summary>{t(ko,eng)}</summary>{links}</details>')
    order = list(PAGES)
    i = order.index(slug)
    neighbors = []
    for delta, marker, label in [(-1,"prev",t("← 이전","← Previous")), (1,"next",t("다음 →","Next →"))]:
        if 0 <= i+delta < len(order):
            other = order[i+delta]
            neighbors.append(f'<a data-docs-{marker} href="{href(other)}"><small>{label}</small>{PAGES[other][1+en]}</a>')
    top = "".join(link(k, label) for k,label in [("getting-started/overview",t("가이드","Guides")),("design/vllm-oot-integration",t("설계","Design")),("reference/evidence-explorer",t("레퍼런스","Reference"))])
    heading = f'<div class="crumb">{t("문서","Docs")} <span> / </span> {group}</div><h1>{name}</h1><p class="lead">{lead}</p>'
    if key == "index":
        heading += artwork("hero-digital-twin",t("가속기와 서빙 트윈의 연결","Accelerator and serving twin"))
    else:
        heading += f'<div class="tags"><span>{package}</span><span>{fidelity}</span><span>{zoom}</span></div>'
    doc = f"""<!doctype html>
<html lang="{lang}" data-root="{url("assets/docs.js").removesuffix("assets/docs.js") or "./"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name} · HAT Docs</title><link rel="stylesheet" href="{url("assets/docs.css")}"><script defer src="{url("assets/docs.js")}"></script></head>
<body><a class="skip" href="#article">{t("본문으로 이동","Skip to content")}</a>
<header><button id="menu" aria-controls="sidebar" aria-expanded="false" aria-label="{t("문서 메뉴","Document menu")}">☰</button><a class="brand" href="{href("index")}"><span class="mark" aria-hidden="true">H</span> HAT Docs</a><span class="version">v5.2</span><nav class="top">{top}</nav><div class="tools"><button data-docs-search aria-haspopup="dialog">⌕ <span>{t("검색","Search")}</span> <kbd>Ctrl K</kbd></button><a data-docs-lang-switch href="{url(mirror+slug+".html")}">{t("EN","한국어")}</a><button id="theme" aria-label="{t("어두운 테마","Dark theme")}" aria-pressed="false">◐</button></div></header>
<div class="layout"><button class="shade" hidden aria-label="{t("메뉴 닫기","Close menu")}"></button><aside id="sidebar"><div class="rail-title">{t("문서 탐색","Documentation")}</div><nav data-docs-sidebar>{"".join(sidebar)}</nav></aside>
<main id="article" data-zoom="{zoom}">{heading}{"".join(sections)}{caution}<nav class="neighbors">{"".join(neighbors)}</nav></main>
<aside class="right"><div class="rail-title">{t("이 문서에서","On this page")}</div><nav data-docs-toc>{"".join(toc)}</nav><div class="related"><b>{t("관련 자료","Resources")}</b>{rail_links}</div></aside></div>
<dialog aria-label="{t("문서 검색","Search documentation")}"><form method="dialog"><label for="query">{t("문서 검색","Search documentation")}</label><button aria-label="{t("닫기","Close")}">Esc</button></form><input id="query" type="search" autocomplete="off" placeholder="{t("문서, 지표, 코드 심볼 검색","Search documents, metrics or symbols")}"><div id="results" aria-live="polite"></div></dialog></body></html>"""
    output = SITE / path
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(doc + "\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path)
    args = parser.parse_args()
    metrics = json.loads(args.metrics.read_text())
    spec = json.loads((ROOT/"guide-spec.json").read_text())
    assert set(ROLES) == {r["id"] for r in spec["code_refs"]}
    index = []
    for ed in spec["editions"]:
        for slug in PAGES:
            render(slug, ed["id"], spec, metrics, index)
    (SITE/"assets/search-index.json").write_text(json.dumps({"version":1,"entries":index},ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    main()
