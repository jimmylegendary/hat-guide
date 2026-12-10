"""Validate authored portal shards before they are built.

Checks, per shard (``--shard ID FILE``) or for all seven (``--all DIR``):

1. latest-canonical gate: past versions, retired names and repair chronicles;
2. publication denylist: host paths, internal addresses, workspace or instance ids,
   UUIDs and e-mail addresses;
3. code references: registered in the manifest, symbols present at the pinned
   40-hex commits (``.py`` by AST, other files by word boundary), and identical
   ko/en sets per page; metric macros registered and identical per page;
4. depth and structure measured with Veridraft's own article parser on the
   rendered authored content: general pages KO >= 15,500 chars and >= 2,800 words,
   EN >= 22,000 chars and >= 3,050 words, H2 >= 5, H3 >= 10; exempt pages
   (index, R7, R8, R9) KO >= 6,500 chars and EN >= 1,500 words; with ``--all``
   the edition totals KO >= 430,000 and EN >= 610,000 chars; repeated paragraph
   ratio <= 0.03 and repeated 8-gram ratio <= 0.05 over the non-exempt pages.

``--self-test`` verifies the full pinned symbol contract, builds the synthetic
seven-shard fixture (60 documents) and runs positive and negative cases.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import copy
from html import unescape
import json
from pathlib import Path
import re
import time

from portal_common import REPO_ROOT, ensure_veridraft, git_blob, repos_root

ensure_veridraft()

from veridraft.core.compile_guide import check_symbols  # noqa: E402
from veridraft.core.guide_portal import block_ngrams, repeated_ratio  # noqa: E402
from veridraft.core.guide_site import PortalDocument  # noqa: E402
from veridraft.core.paper_qa import derived_display  # noqa: E402
from veridraft.core.prepared import numeric, pointer  # noqa: E402

from portal_blocks import Context, RenderError, render_article  # noqa: E402
from portal_manifest import (BASE_FORBID_PATTERNS, CODE_REF, CODE_REFS, LIMITS, METRICS, PAGE, PINS, SHARDS,  # noqa: E402
                             SLUGS, SYMBOL_COUNT)
from past_version_gate import scan_json_document  # noqa: E402

LANGS = ("ko", "en")
BUNDLE = REPO_ROOT / "data" / "canonical-v5-bundle.json"
PUBLICATION = [re.compile(p) for p in BASE_FORBID_PATTERNS] + [
    re.compile(r"[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.I),
]
_BLOBS = {}


def metric_values(bundle_path=BUNDLE):
    data = json.loads(Path(bundle_path).read_bytes())
    return {m["macro"]: {"formatted": derived_display({"digits": m["digits"]}, numeric(pointer(data, m["pointer"])))}
            for m in METRICS}


def verify_refs(ref_ids, root):
    """Check every requested code reference at its pinned commit; return the symbol count."""
    count = 0
    for ident in sorted(ref_ids):
        ref = CODE_REF[ident]
        key = (ref["repo"], ref["path"])
        if key not in _BLOBS:
            _BLOBS[key] = git_blob(root / ref["repo"], PINS[ref["repo"]], ref["path"])[0]
        check_symbols(ref, _BLOBS[key])
        count += len(ref["symbols"])
    return count


def render_doc(page, lang, metrics):
    ctx = Context(page["slug"], lang, metrics, site_dir=None)
    head, body, _, _ = render_article(page, ctx)
    return ctx, PortalDocument("<main>" + head + body + "</main>")


def validate_shard(shard_id, shard, metrics, root, symbols=True):
    errors = []
    err = errors.append
    if not isinstance(shard, dict):
        return {"shard": shard_id, "pages": 0, "errors": ["missing shard or not a JSON object"], "ratios": {},
                "code_refs": 0, "symbols_checked": 0, "metrics": 0, "documents": {}}
    if shard.get("schema") != "hat-guide-shard@1":
        err("schema must be hat-guide-shard@1")
    if shard.get("shard") != shard_id:
        err(f"shard id mismatch: {shard.get('shard')!r} != {shard_id!r}")
    pages = shard.get("pages") if isinstance(shard.get("pages"), list) else []
    slugs = [p.get("slug") if isinstance(p, dict) else None for p in pages]
    if slugs != SHARDS.get(shard_id):
        err(f"incorrect slug set or order: expected {SHARDS.get(shard_id)}, got {slugs}")
    hits, _ = scan_json_document(shard, shard_id)
    for hit in hits[:10]:
        err(f"past-version gate: {hit['rule']} at {hit['where']}: {hit['excerpt']!r}")
    raw = unescape(json.dumps(shard, ensure_ascii=False))
    for pattern in PUBLICATION:
        match = pattern.search(raw)
        if match:
            err(f"publication denylist: {match.group()!r}")
    docs = {lang: [] for lang in LANGS}
    report, used_refs, used_macros = {}, set(), set()
    general, exempt = LIMITS["general"], LIMITS["exempt"]
    for page in pages:
        slug = page.get("slug") if isinstance(page, dict) else None
        if slug not in PAGE:
            continue
        row, sets = PAGE[slug], {}
        for lang in LANGS:
            try:
                ctx, doc = render_doc(page, lang, metrics)
            except (RenderError, KeyError, TypeError, AttributeError) as exc:
                err(f"{slug}/{lang}: {exc}")
                continue
            sets[lang] = (frozenset(ctx.macros), frozenset(ctx.refs))
            text = doc.article_text
            chars, words = len(text), len(text.split())
            h2 = sum(1 for tag, _, _ in doc.article_headings if tag == "h2")
            h3 = sum(1 for tag, _, _ in doc.article_headings if tag == "h3")
            report.setdefault(slug, {})[lang] = {"chars": chars, "words": words, "h2": h2, "h3": h3}
            if row["depth_exempt"]:
                if lang == "ko" and chars < exempt["ko_chars"]:
                    err(f"{slug}/ko: exempt page below {exempt['ko_chars']} chars ({chars})")
                if lang == "en" and words < exempt["en_words"]:
                    err(f"{slug}/en: exempt page below {exempt['en_words']} words ({words})")
            else:
                if chars < general[f"{lang}_chars"] or words < general[f"{lang}_words"]:
                    err(f"{slug}/{lang}: volume below minimum ({chars} chars, {words} words)")
                if h2 < general["h2"]:
                    err(f"{slug}/{lang}: H2 count {h2} below {general['h2']}")
                if h3 < general["h3"]:
                    err(f"{slug}/{lang}: H3 count {h3} below {general['h3']}")
                docs[lang].append(doc)
            report[slug][lang]["_doc"] = doc
        if len(sets) == 2:
            if sets["ko"][0] != sets["en"][0]:
                err(f"{slug}: ko/en metric sets differ: {sorted(sets['ko'][0] ^ sets['en'][0])}")
            if sets["ko"][1] != sets["en"][1]:
                err(f"{slug}: ko/en code_ref sets differ: {sorted(sets['ko'][1] ^ sets['en'][1])}")
            used_macros |= sets["ko"][0] | sets["en"][0]
            used_refs |= sets["ko"][1] | sets["en"][1]
    checked_symbols = 0
    if symbols and used_refs:
        try:
            checked_symbols = verify_refs(used_refs, root)
        except Exception as exc:  # noqa: BLE001 - report any git or symbol failure
            err(f"pinned symbol check failed: {exc}")
    ratios = {}
    for lang in LANGS:
        blocks = [b for doc in docs[lang] for b in doc.prose_blocks]
        block_ratio = repeated_ratio(b for b in blocks if len(b) >= 80)
        gram_ratio = repeated_ratio(block_ngrams(blocks, LIMITS["ngram_size"]))
        ratios[lang] = {"repeated_paragraphs": round(block_ratio, 6), "repeated_ngrams": round(gram_ratio, 6)}
        if block_ratio > LIMITS["max_repeated_block_ratio"]:
            err(f"{lang}: repeated paragraph ratio {block_ratio:.4f} exceeds {LIMITS['max_repeated_block_ratio']}")
        if gram_ratio > LIMITS["max_repeated_ngram_ratio"]:
            err(f"{lang}: repeated 8-gram ratio {gram_ratio:.4f} exceeds {LIMITS['max_repeated_ngram_ratio']}")
    return {"shard": shard_id, "pages": len(pages), "errors": errors, "ratios": ratios,
            "code_refs": len(used_refs), "symbols_checked": checked_symbols, "metrics": len(used_macros),
            "documents": report}


def strip_docs(result):
    out = dict(result)
    out["documents"] = {slug: {lang: {k: v for k, v in stats.items() if k != "_doc"} for lang, stats in langs.items()}
                        for slug, langs in result.get("documents", {}).items()}
    return out


def validate_all(shards, metrics, root, symbols=True):
    results = [validate_shard(sid, shards.get(sid), metrics, root, symbols) for sid in SHARDS]
    errors = [f"{r['shard']}: {e}" for r in results for e in r["errors"]]
    totals, eligible = {}, {}
    for lang in LANGS:
        totals[lang] = sum(stats[lang]["chars"] for r in results for slug, stats in r["documents"].items()
                           if lang in stats)
        limit = LIMITS["edition_chars"][lang]
        if totals[lang] < limit:
            errors.append(f"edition {lang}: total {totals[lang]} chars below {limit}")
        docs = [stats[lang]["_doc"] for r in results for slug, stats in r["documents"].items()
                if lang in stats and not PAGE[slug]["depth_exempt"]]
        blocks = [b for doc in docs for b in doc.prose_blocks]
        eligible[lang] = {"repeated_paragraphs": round(repeated_ratio(b for b in blocks if len(b) >= 80), 6),
                          "repeated_ngrams": round(repeated_ratio(block_ngrams(blocks, LIMITS["ngram_size"])), 6)}
        if eligible[lang]["repeated_paragraphs"] > LIMITS["max_repeated_block_ratio"]:
            errors.append(f"edition {lang}: repeated paragraph ratio too high")
        if eligible[lang]["repeated_ngrams"] > LIMITS["max_repeated_ngram_ratio"]:
            errors.append(f"edition {lang}: repeated 8-gram ratio too high")
    pages = sum(r["pages"] for r in results)
    if pages != len(SLUGS):
        errors.append(f"expected {len(SLUGS)} pages, found {pages}")
    return {"mode": "all", "pages": pages, "documents": pages * 2, "edition_chars": totals,
            "edition_ratios": eligible, "errors": errors, "shards": [strip_docs(r) for r in results]}


# ------------------------------------------------------------------------------ self-test
def self_test(root, bundle):
    from fixtures_synthetic import synthetic_shards
    started = time.time()
    if SYMBOL_COUNT < 120:
        raise AssertionError("symbol contract below 120 symbols")
    symbols = verify_refs({r["id"] for r in CODE_REFS}, root)
    metrics = metric_values(bundle)
    shards = synthetic_shards()
    full = validate_all(shards, metrics, root, symbols=False)
    if full["errors"]:
        raise AssertionError(f"synthetic seven-shard fixture rejected: {full['errors'][:5]}")
    cases = [{"case": "positive/all-seven-shards", "documents": full["documents"]}]
    base_general, base_exempt = shards["g2_s4"], shards["g3_s3"]
    for sid, shard in (("g2_s4", base_general), ("g3_s3", base_exempt)):
        result = validate_shard(sid, shard, metrics, root)
        if result["errors"]:
            raise AssertionError(f"positive shard {sid} rejected: {result['errors'][:3]}")
        cases.append({"case": f"positive/{sid}"})

    def first_para(page):
        return page["sections"][0]["blocks"][0]

    hyphen, dot = "\x2d", "\x2e"
    mutations = {
        "volume": lambda s: [sub["blocks"].__setitem__(slice(None), [{"type": "p", "ko": "짧다.", "en": "Short."}])
                             for sec in s["pages"][0]["sections"] for sub in sec["subsections"]],
        "H2": lambda s: s["pages"][0]["sections"].__delitem__(slice(4, None)),
        "H3": lambda s: [sec["subsections"].__delitem__(slice(None)) for sec in s["pages"][0]["sections"][:4]],
        "repeated paragraph": lambda s: s["pages"][0]["sections"][0]["blocks"].extend(
            [copy.deepcopy(first_para(s["pages"][0])) for _ in range(120)]),
        "8-gram": lambda s: s["pages"][0]["sections"][0]["blocks"].extend(
            [{"type": "p", "ko": first_para(s["pages"][0])["ko"] + f" 변형{i}",
              "en": first_para(s["pages"][0])["en"] + f" variant{i}"} for i in range(120)]),
        "unknown metric": lambda s: first_para(s["pages"][1]).update(
            ko=first_para(s["pages"][1])["ko"] + " [[VDUnregistered]]",
            en=first_para(s["pages"][1])["en"] + " [[VDUnregistered]]"),
        "unknown code reference": lambda s: first_para(s["pages"][1]).update(
            ko=first_para(s["pages"][1])["ko"] + " {{ref:nowhere.symbol}}",
            en=first_para(s["pages"][1])["en"] + " {{ref:nowhere.symbol}}"),
        "code_ref sets differ": lambda s: first_para(s["pages"][1]).update(
            ko=first_para(s["pages"][1])["ko"] + " {{ref:rp.extent}}"),
        "metric sets differ": lambda s: first_para(s["pages"][1]).update(
            en=first_para(s["pages"][1])["en"] + " [[VDTrendCurves]]"),
        "past-version gate: version/dotted": lambda s: first_para(s["pages"][2]).update(
            en=first_para(s["pages"][2])["en"] + " HAT " + "v" + "5" + dot + "3 engine"),
        "past-version gate: version/suffix": lambda s: first_para(s["pages"][2]).update(
            en=first_para(s["pages"][2])["en"] + " a100" + hyphen + "1gpu" + hyphen + "v" + "5 twin"),
        "past-version gate: legacy/rp-package": lambda s: first_para(s["pages"][2]).update(
            ko=first_para(s["pages"][2])["ko"] + " hat" + "os 계층"),
        "past-version gate: history/post-incident": lambda s: first_para(s["pages"][2]).update(
            en=first_para(s["pages"][2])["en"] + " a post" + "mortem"),
        "publication denylist": lambda s: first_para(s["pages"][0]).update(
            en=first_para(s["pages"][0])["en"] + " /" + "ho" + "me/sample"),
        "publication denylist ": lambda s: first_para(s["pages"][0]).update(
            en=first_para(s["pages"][0])["en"] + " " + ".".join(("100", "103", "147", "31"))),
        "publication denylist  ": lambda s: first_para(s["pages"][0]).update(
            en=first_para(s["pages"][0])["en"] + " wk" + "s_sample"),
        "publication denylist   ": lambda s: first_para(s["pages"][0]).update(
            en=first_para(s["pages"][0])["en"] + " " + "-".join("0" * n for n in (8, 4, 4, 4, 12))),
        "publication denylist    ": lambda s: first_para(s["pages"][0]).update(
            en=first_para(s["pages"][0])["en"] + " sample" + "@" + "example" + ".org"),
        "incorrect slug set": lambda s: s["pages"].pop(),
        "invalid heading id": lambda s: s["pages"][0]["sections"][0].update(id="Bad Id"),
        "reserved heading id": lambda s: s["pages"][0]["sections"][0].update(id="pinned-symbols"),
        "zoom target must be a deeper level": lambda s: s["pages"][0]["sections"][0]["blocks"].append(
            {"type": "zoom", "target": "index", "label": {"ko": "얕은", "en": "Shallow"}}),
        "exactly 4 steps": lambda s: s["pages"][0]["sections"][0]["blocks"][1]["steps"].pop(),
        "asset must live under": lambda s: s["pages"][0]["sections"][3]["blocks"].append(
            {"type": "diagram", "src": "../outside.svg", "alt": {"ko": "a", "en": "a"},
             "caption": {"ko": "a", "en": "a"}}),
    }
    for expected, mutate in mutations.items():
        shard = copy.deepcopy(base_general)
        mutate(shard)
        result = validate_shard("g2_s4", shard, metrics, root, symbols=False)
        if not any(expected.strip() in e for e in result["errors"]):
            raise AssertionError(f"mutation '{expected.strip()}' was not rejected: {result['errors'][:3]}")
        cases.append({"case": f"negative/{expected.strip()}"})
    exempt_short = copy.deepcopy(base_exempt)
    for section in exempt_short["pages"][0]["sections"]:
        section["blocks"] = [b for b in section["blocks"] if b["type"] != "p"] or [{"type": "p", "ko": "짧다.", "en": "Short."}]
    result = validate_shard("g3_s3", exempt_short, metrics, root, symbols=False)
    if not any("exempt page below" in e for e in result["errors"]):
        raise AssertionError("short exempt page was not rejected")
    cases.append({"case": "negative/exempt volume"})
    bogus = dict(CODE_REFS[0], symbols=["DefinitelyNotASymbol"])
    try:
        check_symbols(bogus, _BLOBS[(bogus["repo"], bogus["path"])])
    except ValueError as exc:
        if "missing code symbol" not in str(exc):
            raise
        cases.append({"case": "negative/missing pinned symbol"})
    else:
        raise AssertionError("missing pinned symbol was accepted")
    short_all = dict(shards)
    for sid in ("g2_s1", "g2_s2"):
        short_all[sid] = copy.deepcopy(shards[sid])
        for page in short_all[sid]["pages"]:
            for section in page["sections"]:
                for sub in section["subsections"]:
                    sub["blocks"] = []
    result = validate_all(short_all, metrics, root, symbols=False)
    if not any("edition" in e and "below" in e for e in result["errors"]):
        raise AssertionError("edition total below the minimum was not rejected")
    cases.append({"case": "negative/edition total"})
    return {"self_test_cases": len(cases), "positive": sum(c["case"].startswith("positive") for c in cases),
            "negative": sum(c["case"].startswith("negative") for c in cases),
            "pinned_code_refs": len(CODE_REFS), "pinned_symbols_verified": symbols,
            "synthetic_documents": full["documents"], "synthetic_edition_chars": full["edition_chars"],
            "synthetic_edition_ratios": full["edition_ratios"], "seconds": round(time.time() - started, 1)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--shard", choices=sorted(SHARDS), help="validate one shard file")
    modes.add_argument("--all", type=Path, metavar="DIR", help="validate the seven shard files in DIR")
    modes.add_argument("--self-test", action="store_true")
    parser.add_argument("file", type=Path, nargs="?")
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    parser.add_argument("--repos-root")
    parser.add_argument("--no-symbols", action="store_true", help="skip the pinned symbol check")
    parser.add_argument("--json", action="store_true", help="print per-document statistics")
    args = parser.parse_args(argv)
    root = repos_root(args.repos_root)
    if args.self_test:
        print(json.dumps(self_test(root, args.bundle), ensure_ascii=False))
        return 0
    metrics = metric_values(args.bundle)
    if args.shard:
        if args.file is None:
            parser.error("--shard needs a FILE")
        result = strip_docs(validate_shard(args.shard, json.loads(args.file.read_text(encoding="utf-8")),
                                           metrics, root, not args.no_symbols))
    else:
        shards = {}
        for sid in SHARDS:
            path = args.all / f"{sid}.json"
            shards[sid] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        result = validate_all(shards, metrics, root, not args.no_symbols)
    if not args.json:
        for item in ([result] if "shards" not in result else result["shards"]):
            item.pop("documents", None)
    print(json.dumps(result, ensure_ascii=False))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
