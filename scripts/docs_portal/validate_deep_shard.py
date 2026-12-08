"""Validate one deep portal shard against the pinned authoring contract."""
import argparse
from collections import Counter
from functools import lru_cache
from html import unescape
from itertools import count
import json
from pathlib import Path
import re
import subprocess
import tempfile

from veridraft.core.compile_guide import check_symbols, metric_rows, read_source
from veridraft.core.guide_portal import block_ngrams, repeated_ratio
from veridraft.core.guide_site import PortalDocument

from blocks import authored_sections, expand_text
from manifest_v4 import (ALLOWED_REPOS, BASE_REFS, BASE_SYMBOLS, MACROS, PAGES, PINNED_COMMITS,
                         PHASE43_COMMITS, PREFIXES, ROOT, SPEC, TIER_LIMITS, existing_bindings,
                         symbol_keys)

RESERVED = {"article", "menu", "sidebar", "domains", "theme", "query", "results", "examples",
            "walkthrough", "cohorts", "symbols", "metrics", "source", "files"}
PATTERNS = [re.compile(s) for s in SPEC["forbid_patterns"]] + [
    re.compile(r"[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.I),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


@lru_cache(maxsize=1)
def metrics():
    blobs = {r["id"]: read_source(r, ROOT, False, {})[0] for r in SPEC["artifacts"]}
    return metric_rows(SPEC, blobs)


def expand(text):
    return expand_text(text, lambda m: f'<span data-vd="{m}">{metrics()[m]["formatted"]}</span>')


def check_records(records, number):
    ids, keys = set(), set(BASE_SYMBOLS)
    for r in records:
        ident, repo = r["id"], r["repo"]
        require(re.fullmatch(re.escape(PREFIXES[number]) + r"[A-Za-z0-9_-][\w.-]*", ident)
                and ident not in BASE_REFS and ident not in ids, "invalid or duplicate new reference ID")
        snapshot = r.get("snapshot", "historical")
        commits, extensions = {
            "historical": (PINNED_COMMITS, {".py"}),
            "phase43": (PHASE43_COMMITS, {".py", ".json", ".md"}),
        }[snapshot]
        require(repo in ALLOWED_REPOS[number] and r["commit"] == commits[repo]
                and Path(r["path"]).suffix in extensions, f"{ident}: source outside pinned shard scope")
        require(all(isinstance(r["role"][ed], str) and r["role"][ed].strip() for ed in ("ko", "en")),
                f"{ident}: missing bilingual role")
        blob, _ = read_source(r, ROOT, False, {})
        check_symbols(r, blob)
        new = symbol_keys(r)
        require(len(new) == len(r["symbols"]) and not new & keys, f"{ident}: duplicate AST symbol")
        keys.update(new)
        ids.add(ident)
    require(len(ids) >= 6, "need at least six new references")
    return ids


def measure(page, lang, known):
    slug = page["slug"]
    limits = TIER_LIMITS[PAGES[slug]["depth_tier"]]
    parts = []
    reserved = RESERVED | known | MACROS
    for h2, title, body, children in authored_sections(page, lang, expand, "explorer.html", count(len(page["sections"]))):
        parts.append(f'<section><h2 id="{h2}">{title}</h2>{body}')
        for h3, label, content in children:
            parts.append(f'<div class="subsection"><h3 id="{h3}">{label}</h3>{content}</div>')
        parts.append("</section>")
    html = "<main>" + "".join(parts) + "</main>"
    doc = PortalDocument(html)
    for _, key, title in doc.article_headings:
        require(title and re.fullmatch(r"[a-zA-Z][\w.-]*", key) and key not in reserved
                and not key.startswith(("fig-", "tip-", "tab-", "panel-")), f"{slug}: reserved or invalid heading")
    counts = Counter(tag for tag, _, _ in doc.article_headings)
    counts.update(tables=html.count("<table>"), math=html.count('class="math-block"'),
                  code=html.count('class="code-panel"'), callouts=html.count('class="note callout-'))
    for kind in ("h2", "h3", "tables", "math", "code", "callouts"):
        require(counts[kind] >= limits["min_" + kind], f"{slug}: insufficient {kind}")
    text = doc.article_text
    require(len(text) >= limits[lang + "_chars"] and len(text.split()) >= limits[lang + "_words"],
            f"{slug}/{lang}: insufficient volume")
    old_refs, old_macros = existing_bindings(slug)
    require(old_refs <= doc.refs <= known, f"{slug}/{lang}: unknown or missing inherited reference")
    require(old_macros <= {k for k, _ in doc.bindings}, f"{slug}/{lang}: missing inherited macro")
    return doc


def validate(number, shard):
    raw = unescape(json.dumps(shard, ensure_ascii=False))
    require(not any(p.search(raw) for p in PATTERNS), "forbidden publication text")
    require(set(re.findall(r"\[\[(VD[^\]]*)\]\]", raw)) <= MACROS, "unknown macro")
    require(shard.get("shard", number) == number, "incorrect shard number")
    pages = shard["pages"]
    expected = {slug for slug, row in PAGES.items() if row["shard"] == number}
    require(len(pages) == len(expected) and {p["slug"] for p in pages} == expected, "incorrect slug set")
    new = check_records(shard["new_code_refs"], number)
    known = BASE_REFS.keys() | new
    result = {"status": "ok", "shard": number, "new_code_refs": len(new)}
    for p in pages:
        slug = p["slug"]
        for k, v in PAGES[slug].items():
            require(type(p[k]) is type(v) and p[k] == v, f"{slug}: incorrect {k}")
        for field in ("title", "lead"):
            require(all(p[field][ed].strip() for ed in ("ko", "en")), f"{slug}: empty {field}")
    for lang in ("ko", "en"):
        docs = [measure(p, lang, known) for p in pages]
        used = set().union(*(d.refs for d in docs))
        require(new <= used, f"{lang}: unbound new reference")
        blocks = [b for doc in docs for b in doc.prose_blocks]
        block_ratio = repeated_ratio(b for b in blocks if len(b) >= 80)
        gram_ratio = repeated_ratio(block_ngrams(blocks, 8))
        require(block_ratio <= 0.03, f"{lang}: repeated paragraphs ({block_ratio:.4f})")
        require(gram_ratio <= 0.05, f"{lang}: repeated 8-grams ({gram_ratio:.4f})")
        result[lang] = dict(pages=len(docs), chars=sum(len(d.article_text) for d in docs),
                            repeated_blocks=block_ratio, repeated_ngrams=gram_ratio,
                            documents={page["slug"]: dict(chars=len(doc.article_text),
                                                          words=len(doc.article_text.split()),
                                                          **Counter(h[0] for h in doc.article_headings))
                                       for page, doc in zip(pages, docs)})
    return result


def fixture_page(slug, refs=()):
    """Bilingual, deterministic synthetic text exercises the complete single-shard CLI."""
    meta = PAGES[slug]
    page_id = list(PAGES).index(slug)
    def pair(text):
        return dict(ko=text, en=text)
    def paragraph(section, sub):
        label = f"{page_id:02}.{section}.{sub}."
        return {lang: " ".join(f"{word}{label}{i}" for i in range(205))
                for lang, word in (("en", "sample"), ("ko", "표본"))}
    sections = []
    for i in range(6):
        title = pair(f"Section {i}")
        example = dict(label="Python", lang="python", code=f"print({i})")
        table = dict(headers=pair(["Index"]), rows=[pair([str(i)])], caption=title)
        note = dict(kind="note", title=title, body=pair(f"Observation {i}"))
        children = [dict(id=f"detail-{i}-{j}", title=pair(f"Detail {i}.{j}"),
                         paragraphs=[paragraph(i, j)],
                         code_tabs=[example, dict(label="Shell", lang="bash", code=f"echo {j}")]) for j in (1, 2)]
        sections.append(dict(id=f"section-{i}", title=title, paragraphs=[paragraph(i, 0)],
                             subsections=children, code_block=example, table=table, callout=note,
                             math=dict(formula="a + b", caption=title, derivation=[title]), steps=[title]))
    old_refs, macros = existing_bindings(slug)
    parts = sections[0]["paragraphs"]
    for ident in sorted(old_refs | set(refs)):
        parts.append(dict(**pair("Source"), code_ref=ident))
    if macros:
        parts.append(pair(" ".join(f"[[{m}]]" for m in sorted(macros))))
    return dict(**meta, title=pair(slug), lead=pair("Synthetic integration fixture"), sections=sections)


def self_test():
    # Use pinned source from the public guide registry. Pick six distinct top-level
    # symbols from a single real file, outside the baseline inventory.
    import ast
    from copy import deepcopy
    r = next(r for r in BASE_REFS.values() if r["repo"] == "../hattorch"
             and r["path"].endswith("test_v5_p2_connector_and_watcher_audit.py"))
    tree = ast.parse(read_source(r, ROOT, False, {})[0])
    records = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            rec = dict(r, id=f"s01.sample-{len(records)}", symbols=[node.name],
                       role={"ko": "시험 심볼", "en": "Test symbol"})
            if not symbol_keys(rec) & BASE_SYMBOLS:
                records.append(rec)
            if len(records) == 6:
                break
    pages = [fixture_page(s, [r["id"] for r in records] if s == "index" else [])
             for s, meta in PAGES.items() if meta["shard"] == 1]
    original = dict(shard=1, pages=pages, new_code_refs=records)
    tmp = Path("/tmp/hat-paper-evidence/e1-u2/tmp")
    tmp.mkdir(parents=True, exist_ok=True)
    checks = []
    with tempfile.TemporaryDirectory(dir=tmp) as d:
        path = Path(d) / "shard_01.json"
        def check(label, obj, error=None):
            path.write_text(json.dumps(obj, ensure_ascii=False))
            try:
                validate(1, json.loads(path.read_text()))
            except ValueError as exc:
                if not error or error not in str(exc):
                    raise
            else:
                require(error is None, f"{label}: invalid fixture accepted")
            checks.append(label)
        check("positive", original)
        for label in ("volume", "h3", "paragraphs", "8-grams", "AST symbol", "macro"):
            obj = deepcopy(original)
            sections = obj["pages"][1]["sections"]
            p = sections[0]["paragraphs"][0]
            if label == "volume":
                for section in sections:
                    for part in [section, *section["subsections"]]:
                        part["paragraphs"][0]["en"] = "short"
            elif label == "h3":
                sections[0]["subsections"].pop()
            elif label in ("paragraphs", "8-grams"):
                for i in range(100):
                    sections[0]["paragraphs"].append({k: v + (f" {i}" if label == "8-grams" else "")
                                                      for k, v in p.items()})
            elif label == "AST symbol":
                obj["new_code_refs"][0].update(path=r["path"], symbols=r["symbols"])
            else:
                p["en"] += " [[VDUnregistered]]"
            check(label, obj, label)
        leaks = {
            "host-path": "/" + "ho" + "me/" + "sample",
            "host-address": ".".join(("100", "103", "147", "31")),
            "workspace": "wk" + "s_" + "sample",
            "instance": "s" + "rv_" + "sample",
            "uuid": "-".join("0" * n for n in (8, 4, 4, 4, 12)),
            "email": "sample" + "@" + "example" + ".org",
        }
        for label, leak in leaks.items():
            obj = deepcopy(original)
            obj["pages"][0]["sections"][0]["paragraphs"][0]["en"] += " " + leak
            check(label, obj, "forbidden publication text")
    return {"passed": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--shard", type=int, choices=range(1, 13))
    modes.add_argument("--self-test", action="store_true")
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.file is None) != args.self_test:
        parser.error("--shard requires one JSON file")
    try:
        result = self_test() if args.self_test else validate(args.shard, json.loads(args.file.read_text()))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"invalid shard: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
