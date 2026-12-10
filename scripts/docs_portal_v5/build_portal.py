"""Build the two-track, 30-slug bilingual HAT Guide portal and its guide-spec.

Inputs are the seven shards (``g2_s1.json`` ... ``g3_s3.json``) and the canonical
bundle; outputs are 60 pages (``<slug>.html`` and ``en/<slug>.html``), the search
index, the portal assets, a version-free ``examples/kernel_costs.py``, an empty
``.nojekyll`` and a Veridraft ``guide-spec@1`` file with no deliverables. Every page
links the committed site-root ``favicon.ico`` by a relative URL (the build never
writes or removes it).

Example (all paths explicit; nothing is written to a default location)::

    build_portal.py --shards-dir SHARDS --out-dir SITE --spec-out SPEC \\
        [--repo-map-mode relative|absolute] [--repos-root DIR] [--bundle FILE]
"""
import sys

sys.dont_write_bytecode = True

import argparse
from html import escape
import json
import os
from pathlib import Path
import posixpath
import shutil

from portal_common import REPO_ROOT, dump_json, ensure_veridraft, read_json, repos_root, write_text

ensure_veridraft()

from veridraft.core.guide_site import PortalDocument  # noqa: E402
from veridraft.core.paper_qa import derived_display  # noqa: E402
from veridraft.core.prepared import numeric, pointer  # noqa: E402

from portal_blocks import Context, RenderError, render_article  # noqa: E402
from portal_manifest import (BASE_FORBID_PATTERNS, CANONICAL_FORBID_PATTERNS, CODE_REFS, LIMITS, METRICS,  # noqa: E402
                             PAGE, PAGES, PARTS, PINS, REFERENCE_FOR_REPO, REPO_LABEL, SHARDS, SLUGS, TRACKS,
                             ZOOM_LEVELS, ZOOM_NEXT, edition_path)

HERE = Path(__file__).resolve().parent
LANGS = ("ko", "en")
ARTIFACT_ID = "canonical_bundle"
BUNDLE_PATH = "data/canonical-v5-bundle.json"
ASSET_FILES = ("docs-v5.css", "docs-v5.js", "explorer-data.js")
SEARCH_INDEX = "assets/v5/search-index.json"
UI = {
    "ko": {"skip": "본문으로 이동", "search": "검색", "menu": "문서 메뉴", "toc": "이 페이지에서",
           "nav": "문서 탐색", "home": "포털 홈", "prev": "← 이전", "next": "다음 →", "theme": "테마 전환",
           "lang": "EN", "lang_name": "English", "close": "닫기", "placeholder": "문서·지표·심볼 검색",
           "zoom": "다음 해상도로 확대", "pinned": "고정 커밋 심볼 계약", "symbols": "심볼", "role": "역할",
           "source": "고정 출처", "tracks": "트랙", "neighbors": "이전·다음 문서", "results": "검색 결과",
           "pinned_note": "{repos}의 고정 커밋에서 실존을 검증한 심볼 계약 {count}건이다. .py 파일은 AST 심볼로, 그 밖의 파일은 단어 경계로 대조한다."},
    "en": {"skip": "Skip to content", "search": "Search", "menu": "Document menu", "toc": "On this page",
           "nav": "Documentation", "home": "Portal home", "prev": "← Previous", "next": "Next →",
           "theme": "Toggle theme", "lang": "한국어", "lang_name": "Korean", "close": "Close",
           "placeholder": "Search documents, metrics or symbols", "zoom": "Zoom in to the next resolution",
           "pinned": "Pinned symbol contract", "symbols": "Symbols", "role": "Role", "source": "Pinned source",
           "tracks": "Tracks", "neighbors": "Previous and next documents", "results": "Search results",
           "pinned_note": "{count} symbol contracts verified at the pinned commits of {repos}: "
                          "Python files by AST symbol, other files by word boundary."},
}


def plain(fragment):
    return " ".join("".join(PortalDocument(fragment).body).split())


def snippet(text, limit=280):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    return cut[:cut.rfind(" ")] if " " in cut else cut


def metric_values(bundle_path):
    data = json.loads(Path(bundle_path).read_bytes())
    values = {}
    for m in METRICS:
        number = numeric(pointer(data, m["pointer"]))
        values[m["macro"]] = {"value": number, "formatted": derived_display({"digits": m["digits"]}, number)}
    return values


def load_shards(directory):
    pages = {}
    for shard_id, slugs in SHARDS.items():
        path = Path(directory) / f"{shard_id}.json"
        if not path.is_file():
            raise SystemExit(f"missing shard {path.name}")
        shard = read_json(path)
        if shard.get("shard") != shard_id:
            raise SystemExit(f"{path.name}: shard id mismatch")
        got = [p.get("slug") for p in shard.get("pages", [])]
        if got != slugs:
            raise SystemExit(f"{path.name}: expected slugs {slugs}, got {got}")
        pages.update((p["slug"], p) for p in shard["pages"])
    return pages


# ------------------------------------------------------------------------------ chrome
def sidebar(slug, lang, ctx):
    ui, row = UI[lang], PAGE[slug]
    active = row["track"] if row["track"] != "home" else "A"
    current = ' aria-current="page"'

    def link(target):
        p = PAGE[target]
        title = p["title"][lang]
        title = title[len(p["number"]) + 3:] if title.startswith(p["number"] + " · ") else title
        label = f'<span class="side-num">{p["number"]}</span> {escape(title)}'
        return f'<a href="{escape(ctx.page_url(target))}"{current if target == slug else ""}>{label}</a>'

    parts = [f'<a class="side-home" href="{escape(ctx.page_url("index"))}"'
             f'{current if slug == "index" else ""}>{escape(ui["home"])}</a>']
    book = []
    for number, labels in PARTS.items():
        members = [p["slug"] for p in PAGES if p["track"] == "A" and p["part"] == number]
        book.append(f'<details class="side-part" open><summary>{escape(labels[lang])}</summary>'
                    + "".join(link(s) for s in members) + "</details>")
    parts.append(f'<details class="side-track" data-track="A"{" open" if active == "A" else ""}>'
                 f'<summary>{escape(TRACKS["A"][lang])}</summary>{"".join(book)}</details>')
    reference = [p["slug"] for p in PAGES if p["track"] == "B"]
    parts.append(f'<details class="side-track" data-track="B"{" open" if active == "B" else ""}>'
                 f'<summary>{escape(TRACKS["B"][lang])}</summary>{"".join(link(s) for s in reference)}</details>')
    return f'<nav data-docs-sidebar aria-label="{escape(ui["nav"])}">{"".join(parts)}</nav>'


def pinned_symbols(slug, lang, ctx):
    repos = [repo for repo, target in REFERENCE_FOR_REPO.items() if target == slug]
    if not repos:
        return None
    ui = UI[lang]
    rows = []
    for ref in CODE_REFS:
        if ref["repo"] not in repos:
            continue
        ident = ref["id"]
        ctx.claim_id("ref-" + ident, "pinned symbols")
        ctx.refs.add(ident)
        symbols = ", ".join(f"<code>{escape(s)}</code>" for s in ref["symbols"])
        source = (f'{escape(REPO_LABEL[ref["repo"]])} · <code>{escape(posixpath.basename(ref["path"]))}</code> · '
                  f'<code>{PINS[ref["repo"]][:12]}</code>')
        rows.append(f'<tr id="ref-{escape(ident)}" data-code-ref="{escape(ident)}"><td><code>{escape(ident)}</code></td>'
                    f'<td>{symbols}</td><td>{escape(ref["role"][lang])}</td><td>{source}</td></tr>')
    heading = escape(ui["pinned"])
    table = (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{heading}"><table class="symbol-table">'
             f'<caption>{heading}</caption><thead><tr><th scope="col">ID</th><th scope="col">{escape(ui["symbols"])}</th>'
             f'<th scope="col">{escape(ui["role"])}</th><th scope="col">{escape(ui["source"])}</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>')
    names = ", ".join(REPO_LABEL[r] for r in repos)
    note = ui["pinned_note"].format(repos=names, count=len(rows))
    html = (f'<section class="doc-section generated"><h2 id="pinned-symbols">{heading}</h2>'
            f'<p>{escape(note)}</p>{table}</section>')
    return "pinned-symbols", heading, html


def zoom_card(slug, lang, ctx):
    target = ZOOM_NEXT.get(slug)
    if not target:
        return ""
    here, there = PAGE[slug]["zoom"], PAGE[target]["zoom"]
    assert ZOOM_LEVELS.index(there) > ZOOM_LEVELS.index(here)
    href = escape(ctx.page_url(target, "article"))
    title = escape(PAGE[target]["title"][lang])
    return (f'<aside class="zoom-card" id="zoom-in"><a data-zoom-next="{href}" href="{href}">'
            f'<span class="zoom-level">{here} → {there}</span><span class="zoom-word">{escape(UI[lang]["zoom"])}</span>'
            f'<strong>{title}</strong></a></aside>')


def neighbors(slug, lang, ctx):
    i = SLUGS.index(slug)
    out = []
    for delta, marker, key in ((-1, "prev", "prev"), (1, "next", "next")):
        j = i + delta
        if 0 <= j < len(SLUGS):
            other = SLUGS[j]
            out.append(f'<a class="neighbor-{marker}" data-docs-{marker} href="{escape(ctx.page_url(other))}">'
                       f'<small>{escape(UI[lang][key])}</small><span>{escape(PAGE[other]["title"][lang])}</span></a>')
    return f'<nav class="neighbors" aria-label="{escape(UI[lang]["neighbors"])}">{"".join(out)}</nav>'


def crumb(slug, lang):
    row = PAGE[slug]
    pieces = [TRACKS[row["track"]][lang]]
    if row["part"]:
        pieces.append(PARTS[row["part"]][lang])
    return " · ".join(escape(p) for p in pieces)


# ------------------------------------------------------------------------------ page
def render_page(page, lang, metrics, site_dir, index):
    slug = page["slug"]
    ctx = Context(slug, lang, metrics, site_dir)
    ui = UI[lang]
    ctx.claim_id("article", "chrome")
    ctx.claim_id("sidebar", "chrome")
    head, body, toc, meta = render_article(page, ctx)
    generated = pinned_symbols(slug, lang, ctx)
    sections = body
    if generated:
        gid, gtitle, ghtml = generated
        sections += ghtml
        toc.append(("h2", gid, gtitle))
        meta.append(("h2", gid, gtitle, ghtml))
    sections += zoom_card(slug, lang, ctx)
    path = edition_path(slug, lang)
    title_text = plain(f"<h1>{escape(page['title'][lang])}</h1>")
    head_text = plain(head)
    lead_text = head_text[len(title_text):].strip() if head_text.startswith(title_text) else head_text
    index.append({"edition": lang, "path": path, "anchor": "", "title": title_text,
                  "text": snippet(lead_text or title_text),
                  "page_title": title_text, "track": PAGE[slug]["track"]})
    for level, ident, heading, html in meta:
        text = snippet(plain(html))
        index.append({"edition": lang, "path": path, "anchor": ident, "title": plain(heading),
                      "text": text, "page_title": title_text, "track": PAGE[slug]["track"], "level": level})
    toc_links = "".join(f'<a class="toc-{level}" href="#{ident}">{heading}</a>' for level, ident, heading in toc)
    root = ctx.url("index.html").removesuffix("index.html") or "./"
    mirror_lang = "en" if lang == "ko" else "ko"
    mirror = escape(posixpath.relpath(edition_path(slug, mirror_lang), posixpath.dirname(path) or "."))
    track = PAGE[slug]["track"]
    tabs = "".join(
        f'<a class="track-tab" href="{escape(ctx.page_url(first))}"{" aria-current=\"true\"" if track == key else ""}>'
        f'{escape(TRACKS[key][lang])}</a>'
        for key, first in (("A", SLUGS[1]), ("B", SLUGS[21])))
    scripts = ""
    if ctx.needs_explorer:
        scripts += f'<script defer src="{escape(ctx.url("assets/v5/explorer-data.js"))}"></script>'
    scripts += f'<script defer src="{escape(ctx.url("assets/v5/docs-v5.js"))}"></script>'
    theme_boot = ("<script>try{var t=localStorage.getItem('hat-guide-theme');"
                  "if(t==='light'||t==='dark'){document.documentElement.setAttribute('data-theme',t);}}catch(e){}</script>")
    doc = f"""<!doctype html>
<html lang="{lang}" data-root="{escape(root)}" data-edition="{lang}" data-slug="{escape(slug)}" data-track="{track}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title_text)} · HAT Guide</title>
<meta name="description" content="{escape(snippet(plain(head), 160))}">
<link rel="icon" href="{escape(ctx.url("favicon.ico"))}" type="image/x-icon">
<link rel="stylesheet" href="{escape(ctx.url("assets/v5/docs-v5.css"))}">
{theme_boot}
{scripts}
</head>
<body>
<a class="skip" href="#article">{escape(ui["skip"])}</a>
<header class="topbar">
<button type="button" class="menu-toggle" aria-controls="sidebar" aria-expanded="false" aria-label="{escape(ui["menu"])}">☰</button>
<a class="brand" href="{escape(ctx.page_url("index"))}"><span class="brand-mark" aria-hidden="true">H</span><span>HAT Guide</span></a>
<nav class="track-tabs" aria-label="{escape(ui["tracks"])}">{tabs}</nav>
<div class="tools">
<button type="button" class="search-button" data-docs-search aria-haspopup="dialog" aria-keyshortcuts="Control+K Meta+K"><span>{escape(ui["search"])}</span><kbd>Ctrl K</kbd></button>
<a class="lang-switch" data-docs-lang-switch href="{mirror}" hreflang="{mirror_lang}" lang="{mirror_lang}" title="{escape(ui["lang_name"])}">{escape(ui["lang"])}</a>
<button type="button" class="theme-toggle" aria-pressed="false" aria-label="{escape(ui["theme"])}"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z"/></svg></button>
</div>
</header>
<div class="layout">
<button type="button" class="scrim" hidden aria-label="{escape(ui["close"])}"></button>
<aside id="sidebar" class="sidebar">{sidebar(slug, lang, ctx)}</aside>
<main id="article" data-zoom="{PAGE[slug]["zoom"]}">
<p class="crumb">{crumb(slug, lang)}</p>
{head}
{sections}
{neighbors(slug, lang, ctx)}
</main>
<aside class="rail"><p class="rail-title">{escape(ui["toc"])}</p><nav data-docs-toc aria-label="{escape(ui["toc"])}">{toc_links}</nav></aside>
</div>
<dialog class="search-dialog" id="search-dialog" aria-label="{escape(ui["search"])}">
<form method="dialog" class="search-head"><label class="visually-hidden" for="search-input">{escape(ui["search"])}</label>
<input id="search-input" type="search" autocomplete="off" spellcheck="false" placeholder="{escape(ui["placeholder"])}">
<button type="submit" class="search-close" aria-label="{escape(ui["close"])}">Esc</button></form>
<ul id="search-results" class="search-results" aria-label="{escape(ui["results"])}"></ul>
</dialog>
</body>
</html>
"""
    out = Path(site_dir) / path
    write_text(out, doc)
    return ctx


# ------------------------------------------------------------------------------ spec
def repo_location(name, mode, root, spec_dir):
    target = Path(root) / name
    if mode == "absolute":
        return str(target)
    return os.path.relpath(target, spec_dir)


def guide_spec(spec_dir, site_dir, mode, root, artifact_repo):
    exempt = [edition_path(p["slug"], lang) for lang in LANGS for p in PAGES if p["depth_exempt"]]
    limits = LIMITS["general"]
    return {
        "schema": "guide-spec@1",
        "site_root": os.path.relpath(site_dir, spec_dir),
        "artifacts": [{"id": ARTIFACT_ID, "repo": os.path.relpath(artifact_repo, spec_dir),
                       "path": BUNDLE_PATH, "commit": "HEAD"}],
        "metrics": [{"macro": m["macro"], "artifact": ARTIFACT_ID, "pointer": m["pointer"], "digits": m["digits"],
                     "scale": 1, "unit": m["unit"]} for m in METRICS],
        "derived_metrics": [],
        "code_refs": [{"id": r["id"], "repo": repo_location(r["repo"], mode, root, spec_dir), "path": r["path"],
                       "commit": PINS[r["repo"]], "symbols": r["symbols"]} for r in CODE_REFS],
        "editions": [{"id": lang, "entry": edition_path("index", lang),
                      "pages": [edition_path(s, lang) for s in SLUGS[1:]]} for lang in LANGS],
        "deliverables": [],
        "required_zoom_levels": list(ZOOM_LEVELS),
        "forbid_patterns": BASE_FORBID_PATTERNS + CANONICAL_FORBID_PATTERNS,
        "docs_portal": {
            "search_index": SEARCH_INDEX,
            "min_doc_pages_per_edition": len(SLUGS),
            "require_sidebar_nav": True, "require_toc_nav": True,
            "require_prev_next_chain": True, "require_lang_switch_mirror": True,
            "depth_exempt_pages": exempt,
            "min_body_chars_per_edition": dict(LIMITS["edition_chars"]),
            "min_doc_body_chars": {"ko": limits["ko_chars"], "en": limits["en_chars"]},
            "min_doc_words": {"ko": limits["ko_words"], "en": limits["en_words"]},
            "min_h3_per_doc": limits["h3"], "require_h3_toc": True,
            "max_repeated_block_ratio": LIMITS["max_repeated_block_ratio"],
            "max_repeated_ngram_ratio": LIMITS["max_repeated_ngram_ratio"],
            "ngram_size": LIMITS["ngram_size"],
        },
    }


def copy_assets(source_dir, site_dir):
    target = Path(site_dir) / "assets/v5"
    target.mkdir(parents=True, exist_ok=True)
    for name in ASSET_FILES:
        src, dst = Path(source_dir) / name, target / name
        if not src.is_file():
            raise SystemExit(f"missing portal asset {src.name}")
        if dst.exists() and dst.resolve() == src.resolve():
            continue
        shutil.copyfile(src, dst)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--shards-dir", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path, help="site root (Veridraft site_root)")
    parser.add_argument("--spec-out", required=True, type=Path, help="guide-spec.json to write")
    parser.add_argument("--repo-map-mode", choices=("relative", "absolute"), default="relative")
    parser.add_argument("--repos-root", help="directory holding the pinned HAT repositories")
    parser.add_argument("--bundle", type=Path, default=REPO_ROOT / BUNDLE_PATH)
    parser.add_argument("--artifact-repo", type=Path, help="Git repository that commits the bundle "
                        "(default: the directory of --spec-out)")
    parser.add_argument("--assets-src", type=Path, default=REPO_ROOT / "docs/assets/v5")
    args = parser.parse_args(argv)
    site_dir = args.out_dir.resolve()
    spec_out = args.spec_out.resolve()
    spec_dir = spec_out.parent
    artifact_repo = (args.artifact_repo or spec_dir).resolve()
    if not (artifact_repo / BUNDLE_PATH).is_file():
        raise SystemExit(f"the artifact repository has no {BUNDLE_PATH}")
    if (artifact_repo / BUNDLE_PATH).read_bytes() != args.bundle.read_bytes():
        raise SystemExit("the committed bundle differs from --bundle")
    metrics = metric_values(args.bundle)
    pages = load_shards(args.shards_dir)
    site_dir.mkdir(parents=True, exist_ok=True)
    copy_assets(args.assets_src, site_dir)
    index, summary = [], {"pages": 0, "metrics": {}, "code_refs": {}}
    try:
        for lang in LANGS:
            macros, refs = set(), set()
            for slug in SLUGS:
                ctx = render_page(pages[slug], lang, metrics, site_dir, index)
                macros |= ctx.macros
                refs |= ctx.refs
                summary["pages"] += 1
            summary["metrics"][lang] = sorted(macros)
            summary["code_refs"][lang] = sorted(refs)
    except RenderError as exc:
        raise SystemExit(f"render error: {exc}")
    if summary["metrics"]["ko"] != summary["metrics"]["en"] or summary["code_refs"]["ko"] != summary["code_refs"]["en"]:
        raise SystemExit("edition metric or code-reference sets differ")
    write_text(site_dir / SEARCH_INDEX, json.dumps({"version": 1, "entries": index}, ensure_ascii=False) + "\n")
    examples = site_dir / "examples"
    examples.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "examples" / "kernel_costs.py", examples / "kernel_costs.py")
    (site_dir / ".nojekyll").write_bytes(b"")
    spec = guide_spec(spec_dir, site_dir, args.repo_map_mode, repos_root(args.repos_root), artifact_repo)
    write_text(spec_out, dump_json(spec, indent=2))
    print(json.dumps({"pages": summary["pages"], "search_entries": len(index),
                      "metrics_used": len(summary["metrics"]["ko"]), "code_refs_used": len(summary["code_refs"]["ko"]),
                      "spec": spec_out.name, "repo_map_mode": args.repo_map_mode, "deliverables": 0}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
