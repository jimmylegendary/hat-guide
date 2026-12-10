"""Shard block renderer shared by the builder and the shard validator.

A shard page is ``{slug, title{ko,en}, lead{ko,en}, sections[]}``; a section is
``{id, title{ko,en}, blocks[], subsections[{id, title, blocks[]}]}``. Inline text
supports ```code```, ``**bold**``, ``[[VDMacro]]``, ``{{ref:ID|label}}``,
``{{page:slug#anchor|label}}`` and ``\\(formula\\)``. Block types are listed in
``BLOCKS``. Everything authored is rendered identically for both editions except
the language-specific strings, so metric and code-reference sets stay symmetric.
"""
import sys

sys.dont_write_bytecode = True

from html import escape
import itertools
import keyword
import posixpath
import re

from portal_manifest import (CODE_REF, HEADING_ID, METRIC, PAGE, PINS, REFERENCE_FOR_REPO, RESERVED_IDS,
                             RESERVED_ID_PREFIXES, ZOOM_LEVELS, edition_path)

LANGS = ("ko", "en")
COT_LABELS = {
    "ko": ["① 1차 기술 결손", "② 런타임·물리 연쇄 왜곡", "③ 시스템·SoC 판별 불능", "④ End-Experience 실질적 손해"],
    "en": ["① Primary technical gap", "② Runtime and physical cascade", "③ System and SoC indiscernibility",
           "④ End-experience loss"],
}
CALLOUT_ICONS = {
    "note": "M12 11v6m0-11v2 M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
    "tip": "M9 18h6m-5 3h4 M9 16c0-3-4-3-4-8a7 7 0 0 1 14 0c0 5-4 5-4 8z",
    "important": "M12 2l10 10-10 10L2 12z M12 7v6m0 2v2",
    "warning": "M12 3l10 18H2z M12 9v5m0 2v2",
    "contract": "M5 3h10l4 4v14H5z M14 3v6h5 M8 14l2 2 5-5",
}
CALLOUT_LABELS = {"note": ("참고", "Note"), "tip": ("팁", "Tip"), "important": ("중요", "Important"),
                  "warning": ("주의", "Warning"), "contract": ("계약", "Contract")}
DIAGRAM_ROOTS = ("assets/diagrams/", "assets/likec4/")
WIDGET_ROOTS = ("assets/widgets/", "assets/likec4/")
EXPLORER_VIEWS = {"a100", "ncu", "zigzag", "trend-curves", "stage-b", "pcie", "dse", "power-pareto", "experiments"}
TEX_SYMBOLS = {
    "cdot": "·", "times": "×", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "approx": "≈", "neq": "≠",
    "sum": "∑", "prod": "∏", "to": "→", "rightarrow": "→", "leftarrow": "←", "infty": "∞", "in": "∈",
    "Delta": "Δ", "delta": "δ", "alpha": "α", "beta": "β", "gamma": "γ", "lambda": "λ", "mu": "μ",
    "rho": "ρ", "sigma": "σ", "tau": "τ", "theta": "θ", "pi": "π", "epsilon": "ε", "eta": "η",
    "min": "min", "max": "max", "log": "log", "lceil": "⌈", "rceil": "⌉", "lfloor": "⌊", "rfloor": "⌋",
    "quad": "\u2003", ",": "\u2009", "pm": "±", "mid": "∣", "sqrt": "√", "ldots": "…", "dots": "…",
}


class RenderError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise RenderError(message)


def pair(value, where):
    need(isinstance(value, dict) and all(isinstance(value.get(k), str) and value[k].strip() for k in LANGS),
         f"{where}: expected non-empty ko/en strings")
    return value


class Context:
    """Per-page rendering context (one edition)."""

    def __init__(self, slug, lang, metrics, site_dir=None):
        need(slug in PAGE and lang in LANGS, f"unknown page {slug}/{lang}")
        self.slug, self.lang, self.metrics, self.site_dir = slug, lang, metrics, site_dir
        self.path = edition_path(slug, lang)
        self.refs, self.macros, self.ids = set(), set(), set()
        self.counter = itertools.count(1)
        self.needs_explorer = False
        self.assets = set()

    def t(self, value):
        return value[self.lang]

    def url(self, site_relative):
        base = posixpath.dirname(self.path) or "."
        return posixpath.relpath(site_relative, base)

    def page_url(self, slug, anchor=""):
        need(slug in PAGE, f"unknown page link: {slug}")
        return self.url(edition_path(slug, self.lang)) + (f"#{anchor}" if anchor else "")

    def claim_id(self, ident, where):
        need(ident not in self.ids, f"{where}: duplicate id {ident}")
        self.ids.add(ident)
        return ident

    def heading_id(self, ident, where):
        need(isinstance(ident, str) and HEADING_ID.fullmatch(ident), f"{where}: invalid heading id {ident!r}")
        need(ident not in RESERVED_IDS and not ident.startswith(RESERVED_ID_PREFIXES),
             f"{where}: reserved heading id {ident}")
        return self.claim_id(ident, where)


# ------------------------------------------------------------------------------ inline
def metric_span(ctx, macro):
    need(macro in METRIC, f"unknown metric macro {macro}")
    need(macro in ctx.metrics, f"metric {macro} has no value in the bundle")
    ctx.macros.add(macro)
    row = ctx.metrics[macro]
    suffix = escape(METRIC[macro]["suffix"])
    return f'<span class="metric" data-vd="{macro}">{escape(row["formatted"])}</span>{suffix}'


def ref_link(ctx, ident, label=None):
    need(ident in CODE_REF, f"unknown code reference {ident}")
    ctx.refs.add(ident)
    ref = CODE_REF[ident]
    target = ctx.page_url(REFERENCE_FOR_REPO[ref["repo"]], "ref-" + ident)
    shown = label if label else ref["symbols"][0]
    title = f'{ref["repo"]}@{PINS[ref["repo"]][:8]} · {posixpath.basename(ref["path"])}'
    return (f'<a class="ref" data-code-ref="{escape(ident)}" href="{escape(target)}" '
            f'title="{escape(title)}"><code>{escape(shown)}</code></a>')


INLINE = re.compile(
    r"`(?P<code>[^`]+)`"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|\[\[(?P<macro>VD[A-Za-z]+)\]\]"
    r"|\{\{ref:(?P<ref>[A-Za-z0-9_.-]+)(?:\|(?P<reflabel>[^}]+))?\}\}"
    r"|\{\{page:(?P<page>[A-Za-z0-9/_.-]+)(?:#(?P<anchor>[A-Za-z0-9_-]+))?(?:\|(?P<pagelabel>[^}]+))?\}\}"
    r"|\\\((?P<math>.+?)\\\)")


def inline(text, ctx):
    need(isinstance(text, str), "expected inline text")
    out, end = [], 0
    for m in INLINE.finditer(text):
        out.append(escape(text[end:m.start()]))
        end = m.end()
        if m["code"] is not None:
            out.append(f"<code>{escape(m['code'])}</code>")
        elif m["bold"] is not None:
            out.append(f"<strong>{inline(m['bold'], ctx)}</strong>")
        elif m["macro"] is not None:
            out.append(metric_span(ctx, m["macro"]))
        elif m["ref"] is not None:
            out.append(ref_link(ctx, m["ref"], m["reflabel"]))
        elif m["page"] is not None:
            href = ctx.page_url(m["page"], m["anchor"] or "")
            label = m["pagelabel"] or PAGE[m["page"]]["title"][ctx.lang]
            out.append(f'<a href="{escape(href)}">{escape(label)}</a>')
        else:
            out.append(f'<span class="math-inline">{tex(m["math"])}</span>')
    out.append(escape(text[end:]))
    return "".join(out)


def plain_inline(text):
    """Inline text without markup, for attributes (labels, titles)."""
    text = re.sub(r"\{\{(?:ref|page):[^}|]+\|([^}]+)\}\}", r"\1", text)
    text = re.sub(r"\{\{(?:ref|page):([^}|#]+)[^}]*\}\}", r"\1", text)
    return re.sub(r"`|\*\*|\\\(|\\\)", "", text)


# ------------------------------------------------------------------------------ math
def _group(src, i):
    while i < len(src) and src[i] == " ":
        i += 1
    if i >= len(src) or src[i] != "{":
        return (src[i:i + 1], i + 1) if i < len(src) else ("", i)
    depth, start = 0, i
    for j in range(i, len(src)):
        if src[j] == "{":
            depth += 1
        elif src[j] == "}":
            depth -= 1
            if depth == 0:
                return src[start + 1:j], j + 1
    raise RenderError(f"unbalanced braces in formula: {src}")


def tex(src):
    """Small TeX subset to HTML: sub/superscripts, \\frac, \\mathrm and common symbols."""
    out, i = [], 0
    while i < len(src):
        c = src[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|,)", src[i:])
            if m:
                name = m.group(1)
                i += len(m.group(0))
                if name == "frac":
                    a, i = _group(src, i)
                    b, i = _group(src, i)
                    out.append(f'<span class="frac"><span class="num">{tex(a)}</span>'
                               f'<span class="den">{tex(b)}</span></span>')
                elif name in ("mathrm", "text", "mathbf", "operatorname", "texttt"):
                    a, i = _group(src, i)
                    out.append(f'<span class="mrm">{escape(a)}</span>')
                elif name in TEX_SYMBOLS:
                    out.append(TEX_SYMBOLS[name])
                else:
                    raise RenderError(f"unsupported formula command \\{name}")
                continue
            out.append(escape(src[i + 1:i + 2]))
            i += 2
            continue
        if c in "_^":
            tag = "sub" if c == "_" else "sup"
            a, i = _group(src, i + 1)
            out.append(f"<{tag}>{tex(a)}</{tag}>")
            continue
        if c in "{}":
            i += 1
            continue
        out.append(escape(c))
        i += 1
    return "".join(out)


# ------------------------------------------------------------------------------ code
LEXEMES = re.compile(r'''(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<comment>(?:\#|//)[^\n]*)'''
                     r'''|(?P<number>\b\d+(?:\.\d+)?\b)|(?P<word>[A-Za-z_][\w$]*)|(?P<punct>[{}\[\]:=|<>()])''')
KEYWORDS = {
    "python": set(keyword.kwlist), "json": {"true", "false", "null"}, "yaml": {"true", "false", "null"},
    "bash": {"cd", "git", "export", "for", "in", "do", "done", "env", "python3", "if", "then", "fi"},
    "cpp": {"class", "struct", "namespace", "return", "const", "final", "public", "static", "void", "auto",
            "template", "override", "nullptr", "using"},
    "typescript": {"export", "const", "function", "type", "interface", "return", "import", "from", "as"},
    "text": set(),
}


def highlight(source, lang):
    words = KEYWORDS.get(lang, set())
    pieces, end = [], 0
    for m in LEXEMES.finditer(source):
        pieces.append(escape(source[end:m.start()]))
        end = m.end()
        kind = m.lastgroup
        if kind == "word":
            kind = "keyword" if m.group() in words else None
        elif kind == "comment" and lang not in ("python", "bash", "yaml", "cpp", "typescript"):
            kind = None
        elif kind == "punct":
            kind = None
        value = escape(m.group())
        pieces.append(f'<span class="tok-{kind}">{value}</span>' if kind else value)
    return "".join(pieces) + escape(source[end:])


# ------------------------------------------------------------------------------ blocks
def b_paragraph(block, ctx, where):
    return f"<p>{inline(pair(block, where)[ctx.lang], ctx)}</p>"


def b_list(block, ctx, where):
    items = block.get("items")
    need(isinstance(items, list) and items, f"{where}: list needs items")
    tag = "ol" if block.get("ordered") else "ul"
    body = "".join(f"<li>{inline(pair(item, f'{where}.items')[ctx.lang], ctx)}</li>" for item in items)
    return f"<{tag}>{body}</{tag}>"


def b_cot(block, ctx, where):
    steps = block.get("steps")
    need(isinstance(steps, list) and len(steps) == 4, f"{where}: a chain-of-thought card needs exactly 4 steps")
    title = inline(pair(block.get("title"), f"{where}.title")[ctx.lang], ctx)
    ident = ctx.claim_id(f"cot-{next(ctx.counter)}", where)
    items = []
    for n, (step, label) in enumerate(zip(steps, COT_LABELS[ctx.lang]), 1):
        items.append(f'<li class="cot-step" data-step="{n}"><span class="cot-label">{label}</span>'
                     f'<p>{inline(pair(step, f"{where}.steps")[ctx.lang], ctx)}</p></li>')
    refs = block.get("refs", [])
    need(isinstance(refs, list), f"{where}: refs must be a list")
    evidence = ""
    if refs:
        word = "구현 근거" if ctx.lang == "ko" else "Implementation evidence"
        evidence = f'<p class="cot-refs">{word}: ' + ", ".join(ref_link(ctx, r) for r in refs) + "</p>"
    return (f'<figure class="cot" aria-labelledby="{ident}"><figcaption id="{ident}" class="cot-title">{title}'
            f'</figcaption><ol class="cot-steps">{"".join(items)}</ol>{evidence}</figure>')


def b_math(block, ctx, where):
    formula = block.get("formula")
    need(isinstance(formula, str) and formula.strip(), f"{where}: math needs a formula")
    caption = inline(pair(block.get("caption"), f"{where}.caption")[ctx.lang], ctx)
    steps = ""
    if block.get("derivation"):
        steps = '<ol class="math-steps">' + "".join(
            f"<li>{inline(pair(s, f'{where}.derivation')[ctx.lang], ctx)}</li>" for s in block["derivation"]) + "</ol>"
    label = escape(" ".join(formula.split()))
    return (f'<figure class="math-block"><div class="math" role="math" aria-label="{label}">{tex(formula)}</div>'
            f"<figcaption>{caption}</figcaption>{steps}</figure>")


def b_code(block, ctx, where):
    tabs = block.get("tabs")
    need(isinstance(tabs, list) and tabs, f"{where}: code needs tabs")
    n = next(ctx.counter)
    heads, panels = [], []
    for k, tab in enumerate(tabs):
        need(isinstance(tab, dict) and isinstance(tab.get("code"), str) and isinstance(tab.get("label"), str),
             f"{where}: code tab needs label and code")
        lang = tab.get("lang", "text")
        need(lang in KEYWORDS, f"{where}: unsupported code language {lang}")
        tab_id, panel_id = ctx.claim_id(f"tab-{n}-{k}", where), ctx.claim_id(f"panel-{n}-{k}", where)
        heads.append(f'<button type="button" role="tab" id="{tab_id}" aria-controls="{panel_id}" '
                     f'aria-selected="{str(k == 0).lower()}" tabindex="{0 if k == 0 else -1}">{escape(tab["label"])}</button>')
        hidden = "" if k == 0 else " hidden"
        panels.append(f'<pre role="tabpanel" id="{panel_id}" aria-labelledby="{tab_id}" tabindex="0" '
                      f'data-lang="{lang}"{hidden}><code>{highlight(tab["code"], lang)}</code></pre>')
    copy = "복사" if ctx.lang == "ko" else "Copy"
    ref = ""
    if block.get("ref"):
        word = "출처" if ctx.lang == "ko" else "Source"
        ref = f'<p class="code-source">{word}: {ref_link(ctx, block["ref"])}</p>'
    caption = ""
    if block.get("caption"):
        caption = f'<p class="code-caption">{inline(pair(block["caption"], f"{where}.caption")[ctx.lang], ctx)}</p>'
    return (f'<div class="code-panel">{caption}<div class="code-tools"><div role="tablist" aria-label="Code">'
            f'{"".join(heads)}</div><button type="button" class="copy">{copy}</button></div>{"".join(panels)}{ref}</div>')


def _cells(row, ctx, where):
    if isinstance(row, dict) and set(row) >= set(LANGS):
        cells = row[ctx.lang]
    else:
        cells = row
    need(isinstance(cells, list), f"{where}: table row must be a list")
    out = []
    for cell in cells:
        if isinstance(cell, dict):
            cell = pair(cell, where)[ctx.lang]
        need(isinstance(cell, (str, int, float)), f"{where}: invalid table cell")
        out.append(inline(str(cell), ctx))
    return out


def b_table(block, ctx, where):
    headers = _cells(block.get("headers"), ctx, f"{where}.headers")
    rows = block.get("rows")
    need(isinstance(rows, list) and rows, f"{where}: table needs rows")
    body = []
    for row in rows:
        cells = _cells(row, ctx, f"{where}.rows")
        need(len(cells) == len(headers), f"{where}: row width differs from headers")
        body.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    caption = inline(pair(block.get("caption"), f"{where}.caption")[ctx.lang], ctx)
    head = "".join(f'<th scope="col">{h}</th>' for h in headers)
    return (f'<div class="table-wrap" tabindex="0" role="region" aria-label="{escape(plain_inline(block["caption"][ctx.lang]))}">'
            f"<table><caption>{caption}</caption><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>")


def b_callout(block, ctx, where):
    kind = block.get("kind", "note")
    need(kind in CALLOUT_ICONS, f"{where}: unknown callout kind {kind}")
    title = inline(pair(block.get("title"), f"{where}.title")[ctx.lang], ctx)
    body = inline(pair(block.get("body"), f"{where}.body")[ctx.lang], ctx)
    label = CALLOUT_LABELS[kind][ctx.lang == "en"]
    icon = f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{CALLOUT_ICONS[kind]}"/></svg>'
    return (f'<aside class="callout callout-{kind}" aria-label="{label}">{icon}<div><p class="callout-title">'
            f"<strong>{title}</strong></p><p>{body}</p></div></aside>")


def _asset(block, ctx, where, roots, suffixes):
    src = block.get("src")
    need(isinstance(src, str) and src.startswith(roots) and ".." not in src.split("/")
         and src.endswith(suffixes), f"{where}: asset must live under {roots} and end with {suffixes}")
    ctx.assets.add(src)
    if ctx.site_dir is not None:
        need((ctx.site_dir / src).is_file(), f"{where}: missing asset {src}")
    return src


def inline_svg(text, prefix, label):
    """Prefix every id so several inline drawings can share one page."""
    text = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>|<!--.*?-->", "", text, flags=re.S | re.I).strip()
    need(text.startswith("<svg"), "inline drawing must start with <svg>")
    need(not re.search(r"<script\b|\son[a-z]+\s*=|javascript:", text, re.I), "scripted SVG cannot be inlined")
    need(not re.search(r"""(?:\s|^)(?:xlink:)?href\s*=\s*["'](?!#)""", text),
         "inline SVG may only link to its own fragments; use mode=object for external links")
    ids = sorted(set(re.findall(r'\sid="([^"]+)"', text)), key=len, reverse=True)
    for old in ids:
        new = f"{prefix}-{old}"
        text = re.sub(r'(\sid=")%s(")' % re.escape(old), rf"\g<1>{new}\2", text)
        text = text.replace(f"url(#{old})", f"url(#{new})")
        text = re.sub(r'((?:xlink:)?href=")#%s(")' % re.escape(old), rf"\g<1>#{new}\2", text)
        text = re.sub(r'(aria-(?:labelledby|describedby)=")([^"]*)(")',
                      lambda m: m[1] + " ".join(new if t == old else t for t in m[2].split()) + m[3], text)
    head, rest = text.split(">", 1)
    need(not head.endswith("/"), "inline drawing root must not be self-closing")
    classes = re.search(r'\sclass="([^"]*)"', head)
    drop = "role|aria-label|class" + ("|width|height" if "viewBox" in head else "")
    head = re.sub(r'\s(?:%s)="[^"]*"' % drop, "", head)
    merged = " ".join(filter(None, ["diagram-svg", classes[1] if classes else ""]))
    return f'{head} role="img" aria-label="{escape(label)}" class="{escape(merged)}">{rest}'


def b_diagram(block, ctx, where):
    src = _asset(block, ctx, where, DIAGRAM_ROOTS, (".svg",))
    mode = block.get("mode", "inline")
    need(mode in ("inline", "object"), f"{where}: diagram mode must be inline or object")
    alt = pair(block.get("alt"), f"{where}.alt")[ctx.lang]
    caption = inline(pair(block.get("caption"), f"{where}.caption")[ctx.lang], ctx)
    n = next(ctx.counter)
    if mode == "inline":
        if ctx.site_dir is not None:
            drawing = inline_svg((ctx.site_dir / src).read_text(encoding="utf-8"), f"svg{n}", alt)
        else:
            drawing = f'<div class="diagram-placeholder" role="img" aria-label="{escape(alt)}"></div>'
        body = f'<div class="diagram-frame" data-diagram="inline">{drawing}</div>'
    else:
        href = escape(ctx.url(src))
        body = (f'<div class="diagram-frame" data-diagram="object"><object type="image/svg+xml" data="{href}" '
                f'aria-label="{escape(alt)}" data-theme-sync><a href="{href}">{escape(alt)}</a></object></div>')
    full = escape(ctx.url(src))
    open_label = "원본 SVG 열기" if ctx.lang == "ko" else "Open the SVG"
    return (f'<figure class="diagram" id="{ctx.claim_id(f"fig-{n}", where)}">{body}<figcaption>{caption} '
            f'<a class="diagram-open" href="{full}">{open_label}</a></figcaption></figure>')


def b_widget(block, ctx, where):
    src = _asset(block, ctx, where, WIDGET_ROOTS, (".html",))
    title = pair(block.get("title"), f"{where}.title")[ctx.lang]
    height = block.get("height", 560)
    need(type(height) is int and 240 <= height <= 1600, f"{where}: widget height out of range")
    caption = ""
    if block.get("caption"):
        caption = f"<figcaption>{inline(pair(block['caption'], f'{where}.caption')[ctx.lang], ctx)}</figcaption>"
    n = next(ctx.counter)
    url = ctx.url(src)
    return (f'<figure class="widget" id="{ctx.claim_id(f"widget-{n}", where)}"><iframe class="widget-frame" '
            f'src="{escape(url)}?lang={ctx.lang}&amp;theme=light" title="{escape(title)}" loading="lazy" '
            f'height="{height}" data-widget data-widget-src="{escape(url)}"></iframe>{caption}</figure>')


def b_metrics(block, ctx, where):
    items = block.get("items")
    need(isinstance(items, list) and items, f"{where}: metrics block needs items")
    cards = []
    for item in items:
        need(isinstance(item, dict) and item.get("macro") in METRIC, f"{where}: unknown metric in grid")
        label = pair(item.get("label") or METRIC[item["macro"]]["label"], f"{where}.label")[ctx.lang]
        cards.append(f'<div class="kpi"><dt>{inline(label, ctx)}</dt><dd>{metric_span(ctx, item["macro"])}</dd></div>')
    return f'<dl class="kpi-grid">{"".join(cards)}</dl>'


def b_explorer(block, ctx, where):
    view = block.get("view")
    need(view in EXPLORER_VIEWS, f"{where}: unknown explorer view {view}")
    ctx.needs_explorer = True
    caption = inline(pair(block.get("caption"), f"{where}.caption")[ctx.lang], ctx)
    n = next(ctx.counter)
    note = ("탐색기는 이 페이지와 함께 배포된 정준 원장 번들에서 행을 읽는다."
            if ctx.lang == "ko" else "The explorer reads its rows from the canonical bundle shipped with this page.")
    return (f'<figure class="explorer" id="{ctx.claim_id(f"explorer-{n}", where)}" data-explorer="{view}">'
            f'<figcaption>{caption}</figcaption><div class="explorer-mount" aria-live="polite">'
            f'<p class="explorer-fallback">{note}</p></div></figure>')


def b_zoom(block, ctx, where):
    target = block.get("target")
    need(target in PAGE, f"{where}: unknown zoom target {target}")
    here, there = PAGE[ctx.slug]["zoom"], PAGE[target]["zoom"]
    need(ZOOM_LEVELS.index(there) > ZOOM_LEVELS.index(here), f"{where}: zoom target must be a deeper level")
    anchor = block.get("anchor", "article")
    label = inline(pair(block.get("label"), f"{where}.label")[ctx.lang], ctx)
    href = escape(ctx.page_url(target, anchor))
    word = "확대" if ctx.lang == "ko" else "Zoom in"
    return (f'<p class="zoom-link"><a data-zoom-next="{href}" href="{href}"><span class="zoom-level">{here} → {there}'
            f'</span> <span class="zoom-word">{word}:</span> {label}</a></p>')


def b_image(block, ctx, where):
    src = _asset(block, ctx, where, ("assets/",), (".png", ".jpg", ".webp", ".svg"))
    alt = pair(block.get("alt"), f"{where}.alt")[ctx.lang]
    caption = inline(pair(block.get("caption"), f"{where}.caption")[ctx.lang], ctx)
    return (f'<figure class="image"><img src="{escape(ctx.url(src))}" alt="{escape(alt)}" loading="lazy">'
            f"<figcaption>{caption}</figcaption></figure>")


BLOCKS = {
    "p": b_paragraph, "list": b_list, "cot": b_cot, "math": b_math, "code": b_code, "table": b_table,
    "callout": b_callout, "diagram": b_diagram, "widget": b_widget, "metrics": b_metrics,
    "explorer": b_explorer, "zoom": b_zoom, "image": b_image,
}


def render_blocks(blocks, ctx, where):
    need(isinstance(blocks, list), f"{where}: blocks must be a list")
    out = []
    for i, block in enumerate(blocks):
        need(isinstance(block, dict) and block.get("type") in BLOCKS, f"{where}[{i}]: unknown block type")
        out.append(BLOCKS[block["type"]](block, ctx, f"{where}[{i}]"))
    return "".join(out)


def render_article(page, ctx):
    """Return (head_html, sections_html, toc, sections_meta) for the authored content of a page."""
    slug = page.get("slug")
    need(slug == ctx.slug, "page slug differs from the rendering context")
    title = pair(page.get("title"), f"{slug}.title")[ctx.lang]
    lead = pair(page.get("lead"), f"{slug}.lead")[ctx.lang]
    toc, meta, parts = [], [], []
    sections = page.get("sections")
    need(isinstance(sections, list) and sections, f"{slug}: sections required")
    for s_index, section in enumerate(sections):
        where = f"{slug}.sections[{s_index}]"
        need(isinstance(section, dict), f"{where}: section must be an object")
        ident = ctx.heading_id(section.get("id"), where)
        heading = inline(pair(section.get("title"), f"{where}.title")[ctx.lang], ctx)
        body = render_blocks(section.get("blocks", []), ctx, f"{where}.blocks")
        children = []
        for c_index, sub in enumerate(section.get("subsections", []) or []):
            sub_where = f"{where}.subsections[{c_index}]"
            sub_id = ctx.heading_id(sub.get("id"), sub_where)
            sub_heading = inline(pair(sub.get("title"), f"{sub_where}.title")[ctx.lang], ctx)
            sub_body = render_blocks(sub.get("blocks", []), ctx, f"{sub_where}.blocks")
            children.append(f'<div class="subsection"><h3 id="{sub_id}">{sub_heading}</h3>{sub_body}</div>')
            toc.append(("h3", sub_id, sub_heading))
            meta.append(("h3", sub_id, sub_heading, f'<h3 id="{sub_id}">{sub_heading}</h3>{sub_body}'))
        toc.insert(len(toc) - len(children), ("h2", ident, heading))
        html = f'<section class="doc-section"><h2 id="{ident}">{heading}</h2>{body}{"".join(children)}</section>'
        meta.insert(len(meta) - len(children), ("h2", ident, heading, html))
        parts.append(html)
    head = (f'<div class="page-head"><h1>{escape(title)}</h1><p class="lead">{inline(lead, ctx)}</p></div>')
    return head, "".join(parts), toc, meta
