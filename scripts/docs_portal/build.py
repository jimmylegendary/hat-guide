"""Generate both portal editions from a Veridraft metrics-only build."""
import argparse
import itertools
from html import escape
import json
from pathlib import Path
import posixpath
import re

from veridraft.core.guide_site import PortalDocument
from architecture import diagram
from blocks import authored_sections, callout, code_panel, expand_text, table
from manifest_v4 import LEGACY, PACKS, PAGES as MANIFEST
from catalog import CHARTS
from explorer import ROLES
from scopes import scope
from walkthroughs import EXAMPLES as WALKS

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "docs"


GROUPS = {
    "getting-started": ("시작하기", "Getting started"), "concepts": ("핵심 개념", "Concepts"),
    "design": ("설계", "Design"), "hardware": ("하드웨어", "Hardware"),
    "resource-plane": ("자원 관리", "Resource plane"), "kernels": ("커널", "Kernels"),
    "sequence": ("시퀀스", "Sequence"), "benchmarks": ("벤치마크", "Benchmarks"),
    "reference": ("레퍼런스", "Reference"),
}
ROLES = {**ROLES, **{r["id"]: (r["role"]["ko"], r["role"]["en"])
                     for pack in PACKS for r in pack["new_code_refs"]}}


def plain(fragment):
    return " ".join("".join(PortalDocument(fragment).body).split())


def render(slug, lang, spec, metrics, index, pages, roles, site):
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
        return f'<a href="{href(other)}">{label or escape(pages[other]["title"][lang])}</a>'
    def metric(name):
        return f'<span data-vd="{name}">{escape(metrics[name]["formatted"])}</span>'
    def expand(s):
        return expand_text(s, metric)
    row = pages[slug]
    name, lead = expand(row["title"][lang]), expand(row["lead"][lang])
    key = slug.split("/")[-1]
    group = GROUPS[row["group"]][en]
    package, fidelity, zoom = map(escape, (row["package"], row["fidelity"], row["zoom"]))
    def entry(anchor, title, text):
        index.append(dict(edition=lang, path=path, anchor=anchor, title=plain(title), text=text,
                          section_label=group, page_title=plain(name)))
    entry("", name, plain(lead))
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
        for label, stem, ext in [(t("백서 PDF", "Whitepaper PDF"), "whitepaper", "pdf"),
                                 ("PowerPoint", "overview", "pptx"),
                                 (t("슬라이드 PDF", "Slides PDF"), "overview", "pdf")]:
            target = f"downloads/hat-{stem}-{ed}.{ext}"
            downloads.append(f'<a download href="{url(target)}">{label} · {ed.upper()}</a>')
    rail_links = f'<a href="{deck}">{t("웹 발표기", "Web presentation")} ↗</a>' + "".join(downloads[:3])
    refs = {r["id"]: r for r in spec["code_refs"]}
    panels = itertools.count(len(row["sections"]))
    for i, (anchor, title, body, children) in enumerate(authored_sections(
            row, lang, expand, href("reference/evidence-explorer"), panels)):
        child_links = []
        for sub_id, sub_title, sub_body in children:
            body += f'<div class="subsection"><h3 id="{sub_id}">{sub_title}</h3>{sub_body}</div>'
            child_links.append(f'<a class="toc-h3" href="#{sub_id}">{sub_title}</a>')
            entry(sub_id, sub_title, plain(sub_body))
        if i == 0:
            if row["diagram_id"]:
                body += diagram(row["diagram_id"], en)
            illustrations = {"overview": "multi-fidelity-funnel", "multi-fidelity": "multi-fidelity-funnel",
                             "hw-schema-overview": "tiered-memory-hierarchy"}
            if key in illustrations:
                body += artwork(illustrations[key], plain(name))
            if key == "index":
                cards = []
                for group_key, labels in GROUPS.items():
                    members = [k for k, page in pages.items() if page["group"] == group_key]
                    examples = [k for k in members if k != "index"][:2]
                    topics = "".join(link(k) for k in examples)
                    count = f'{len(members)} {t("문서", "documents")}'
                    cards.append(f'<div class="directory-card"><strong>{labels[en]}</strong><small>{count}</small>{topics}</div>')
                body += '<div class="directory-grid">' + "".join(cards) + '</div>'
        if i == len(row["sections"]) - 1:
            body += "".join(callout(item, lang, expand) for item in row.get("callouts", []))
        section(anchor, title, body)
        toc.extend(child_links)
    if row.get("code_tabs"):
        section("examples", t("코드 예제", "Code examples"), code_panel(row["code_tabs"], next(panels), t("복사","Copy")))
    walk = row["walkthrough"]
    if walk:
        title, steps, headers, rows = WALKS[walk]
        detail = "<ol>" + "".join(f"<li>{expand(s[en])}</li>" for s in steps) + "</ol>"
        section("walkthrough",title[en],detail+table([h[en] for h in headers],[[expand(c) for c in r] for r in rows],title[en]))
    if key in ("stage-b1-cross-generation", "epistemic-hygiene", "v5-a100-corpus"):
        values = [
            ["4×A100 · Full48 + Window16", metric("VDCasesAll"), "MAPE · makespan", metric("VDMakespanMapeAll")+"%", t("물리 실측","Physical comparison")],
            [t("정준 경로 회귀","Canonical regression"), "72", "KPI / cases", t("비트 일치","Bit parity"), t("회귀","Regression")],
            ["Stage B.1", metric("VDTransferCases"), "Live HBM", metric("VDRepairHbm")+"%", t("공식 · 기동 점유 포함","Official · includes startup")],
        ]
        for label, macro in [(t("Makespan 평균 APE", "Makespan mean APE"), "VDFinalSpan"),
                             (t("Dev12 평균 WMAPE", "Mean Dev12 WMAPE"), "VDFinalDev"),
                             (t("Host6 통합 WMAPE", "Pooled Host6 WMAPE"), "VDFinalHost")]:
            values.append(["Stage B · v5.3", metric("VDTransferCases"), label, metric(macro)+"%",
                           t("동일 실측 재평가", "Same-receipt reevaluation")])
        for pop,n,keys in [("Stage B.1",metric("VDTransferCases"),("VDOrphanAll","VDProcessAll")),("H100","8",("VDOrphanHopper","VDProcessHopper"))]:
            for observable,m in zip((t("고아 프로파일러 초과분 제거","Orphan excess removed"),t("vLLM 프로세스만","vLLM process only")),keys):
                values.append([pop,n,observable,metric(m)+"%",t("사후 진단","Post-observation diagnostic")])
        section("cohorts",t("코호트와 분모","Cohorts and denominators"),table([t("코호트","Cohort"),"n",t("대상","Observable"),t("결과","Result"),t("등급","Grade")],values,t("실측·회귀·진단의 비교 단위","Units of physical comparison, regression and diagnosis")))
    for number in row["charts"]:
        ko, english = CHARTS[number]
        caption = t(ko, english)
        target = url(f"assets/charts/fig{number}.png")
        section(f"fig-{number}",caption,f'<figure><a href="{target}"><img src="{target}" alt="{caption}" loading="lazy"></a><figcaption>{caption}</figcaption></figure>')
    if key == "evidence-explorer":
        bindings = {r["macro"]:r for r in spec["metrics"]+spec["derived_metrics"]}
        repo_names = sorted({Path(r["repo"]).name for r in refs.values()})
        options = "".join(f'<option>{repo}</option>' for repo in repo_names)
        controls = (f'<div class="explorer-controls" data-explorer-controls hidden>'
                    f'<label>{t("검색어","Search terms")}<input type="search" data-explorer-query></label>'
                    f'<label>{t("유형","Type")}<select data-explorer-type><option value="all">{t("전체","All")}</option>'
                    f'<option value="metrics">{t("지표","Metrics")}</option><option value="symbols">{t("심볼","Symbols")}</option></select></label>'
                    f'<label>{t("저장소","Repository")}<select data-explorer-repo><option value="all">{t("전체","All")}</option>'
                    f'<option>hat-guide</option>{options}</select></label><output data-explorer-count aria-live="polite"></output></div>')
        sections.insert(0, controls)
        for code in (False, True):
            items = []
            for ident, record in (refs if code else bindings).items():
                if code:
                    role = expand(roles[ident][en])
                    desc = f'<p>{role}</p><code>{escape(", ".join(record["symbols"]))}</code><p>{Path(record["repo"]).name} · {record["path"]}<br>{record["commit"]}</p>'
                else:
                    source_path = record.get("pointer") or f'{record["op"]}({record["numerator"]}, {record["denominator"]})'
                    cohort, denominator, grade = scope(record,metrics,en)
                    desc = (f'<p>{metric(ident)} {metrics[ident]["unit"]}</p><dl>'
                            f'<dt>{t("코호트","Cohort")}</dt><dd>{escape(cohort)}</dd>'
                            f'<dt>{t("분모·단위","Denominator / basis")}</dt><dd>{escape(denominator)}</dd>'
                            f'<dt>{t("근거 등급","Evidence grade")}</dt><dd>{grade}</dd></dl><code>{escape(source_path)}</code>')
                title = ", ".join(record["symbols"]) if code else ident
                entry(ident,escape(title),plain(desc))
                attr = f' data-code-ref="{ident}"' if code else ""
                repo = Path(record["repo"]).name if code else "hat-guide"
                kind = "symbols" if code else "metrics"
                items.append(f'<div class="record" data-explorer-kind="{kind}" data-explorer-source="{repo}"{attr}><h3 id="{ident}">{ident}</h3>{desc}</div>')
            heading = t("구현 심볼","Implementation symbols") if code else t("원장 지표","Ledger metrics")
            section("symbols" if code else "metrics",heading,f'<p>{heading} · {len(items)}</p>'+"".join(items),f'<p>{heading} · {len(items)}</p>')
    if key == "quickstart":
        section("source", t("실행 파일","Runnable source"), f'<p>{t("같은 트윈과 입력 형상으로 재실행하려면 전체 예제를 받으세요.","Download the complete example to rerun with the same twin and shapes.")}</p><a href="{url("examples/kernel_costs.py")}" download>kernel_costs.py ↓</a>')
    if key == "publications-and-downloads":
        section("files", t("발표 자료와 예제","Presentations and source example"),
                '<div class="file-list">'+f'<a href="{deck}">{t("웹 발표기","Web presentation")}</a>'+"".join(downloads)+f'<a href="{url("examples/kernel_costs.py")}" download>kernel_costs.py</a></div>')
    sidebar = []
    for group_id, labels in GROUPS.items():
        links = "".join(f'<a href="{href(k)}"' + (' aria-current="page"' if k == slug else '')
                        + f'>{expand(p["title"][lang])}</a>' for k, p in pages.items() if p["group"] == group_id)
        sidebar.append(f'<details {"open" if group_id == row["group"] else ""}><summary>{labels[en]}</summary>{links}</details>')
    order = list(pages)
    i = order.index(slug)
    neighbors = []
    for delta, marker, label in [(-1,"prev",t("← 이전","← Previous")), (1,"next",t("다음 →","Next →"))]:
        if 0 <= i+delta < len(order):
            other = order[i+delta]
            neighbors.append(f'<a data-docs-{marker} href="{href(other)}"><small>{label}</small>{expand(pages[other]["title"][lang])}</a>')
    top = "".join(link(k, label) for k, label in [
        ("getting-started/overview", t("시작하기", "Guides")), ("design/vllm-oot-integration", t("설계", "Design")),
        ("hardware/hw-schema-overview", t("하드웨어", "Hardware")), ("kernels/folded-tiling-and-roofline", t("커널", "Kernels")),
        ("benchmarks/v5-a100-corpus", t("벤치마크", "Benchmarks")), ("reference/python-api", t("레퍼런스", "Reference"))])
    heading = f'<div class="crumb">{t("문서","Docs")} <span> / </span> {group}</div><h1>{name}</h1><p class="lead">{lead}</p>'
    if key == "index":
        heading += artwork("hero-digital-twin",t("가속기와 서빙 트윈의 연결","Accelerator and serving twin"))
    else:
        heading += f'<div class="tags"><span>{package}</span><span>{fidelity}</span><span>{zoom}</span></div>'
    doc = f"""<!doctype html>
<html lang="{lang}" data-root="{url("assets/docs.js").removesuffix("assets/docs.js") or "./"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name} · HAT Docs</title><link rel="stylesheet" href="{url("assets/docs.css")}"><script defer src="{url("assets/docs.js")}"></script></head>
<body><a class="skip" href="#article">{t("본문으로 이동","Skip to content")}</a>
<header><button id="menu" aria-controls="sidebar" aria-expanded="false" aria-label="{t("문서 메뉴","Document menu")}">☰</button><a class="brand" href="{href("index")}"><span class="mark" aria-hidden="true">H</span> HAT Docs</a><span class="version">v5.3</span><button class="domain-toggle" aria-expanded="false" aria-controls="domains">{t("분야", "Topics")}</button><nav class="top" id="domains">{top}</nav><div class="tools"><button data-docs-search aria-haspopup="dialog">⌕ <span>{t("검색","Search")}</span> <kbd>Ctrl K</kbd></button><a data-docs-lang-switch href="{url(mirror+slug+".html")}">{t("EN","한국어")}</a><button id="theme" aria-label="{t("어두운 테마","Dark theme")}" aria-pressed="false">◐</button></div></header>
<div class="layout"><button class="shade" hidden aria-label="{t("메뉴 닫기","Close menu")}"></button><aside id="sidebar"><div class="rail-title">{t("문서 탐색","Documentation")}</div><nav data-docs-sidebar>{"".join(sidebar)}</nav></aside>
<main id="article" data-zoom="{zoom}">{heading}{"".join(sections)}<nav class="neighbors">{"".join(neighbors)}</nav></main>
<aside class="right"><div class="rail-title">{t("이 문서에서","On this page")}</div><nav data-docs-toc>{"".join(toc)}</nav><div class="related"><b>{t("관련 자료","Resources")}</b>{rail_links}</div></aside></div>
<dialog aria-label="{t("문서 검색","Search documentation")}"><form method="dialog"><label for="query">{t("문서 검색","Search documentation")}</label><button aria-label="{t("닫기","Close")}">Esc</button></form><input id="query" type="search" autocomplete="off" placeholder="{t("문서, 지표, 코드 심볼 검색","Search documents, metrics or symbols")}"><div id="results" aria-live="polite"></div></dialog></body></html>"""
    output = site / path
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(doc + "\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path)
    parser.add_argument("--spec", type=Path, default=ROOT / "guide-spec.json")
    parser.add_argument("--site-dir", type=Path, default=SITE)
    parser.add_argument("--shards-dir", type=Path)
    args = parser.parse_args()
    metrics = json.loads(args.metrics.read_text())
    spec = json.loads(args.spec.read_text())
    directory = args.shards_dir or Path(__file__).with_name("shards")
    files = [directory / f"shard_{n:02}.json" for n in range(1, 13)]
    missing = [p.name for p in files if not p.is_file()]
    if args.shards_dir and missing:
        parser.error("missing " + ", ".join(missing))
    pages, roles = LEGACY, dict(ROLES)
    if not missing:
        from validate_deep_shard import validate
        from manifest_v4 import symbol_keys
        pages = {}
        seen_symbols = set()
        registry = {r["id"]: r for r in spec["code_refs"]}
        for number, path in enumerate(files, 1):
            shard = json.loads(path.read_text())
            validate(number, shard)
            pages.update((p["slug"], p) for p in shard["pages"])
            for r in shard["new_code_refs"]:
                registered = registry.get(r["id"], {})
                if (any(registered.get(k) != r.get(k) for k in ("path", "commit", "symbols", "snapshot"))
                        or (args.spec.parent / registered["repo"]).resolve() != (ROOT / r["repo"]).resolve()):
                    parser.error(f"spec binding mismatch: {r['id']}")
                keys = symbol_keys(r)
                if keys & seen_symbols:
                    parser.error(f"duplicate cross-shard symbol: {r['id']}")
                seen_symbols.update(keys)
                roles[r["id"]] = (r["role"]["ko"], r["role"]["en"])
        pages = {slug: pages[slug] for slug in MANIFEST}
    if set(roles) != {r["id"] for r in spec["code_refs"]}:
        parser.error("code reference roles differ from spec")
    index = []
    for ed in spec["editions"]:
        for slug in pages:
            render(slug, ed["id"], spec, metrics, index, pages, roles, args.site_dir)
    (args.site_dir / "assets").mkdir(parents=True, exist_ok=True)
    (args.site_dir / "assets/search-index.json").write_text(json.dumps({"version":1,"entries":index},ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    main()
