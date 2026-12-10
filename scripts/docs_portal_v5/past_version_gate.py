"""Latest-canonical gate: no past versions, retired module names or repair chronicles.

Rules are assembled from fragments at run time so this file never contains the
tokens it forbids. Three families are enforced:

* version  - dotted (four/five point x), compact (four/five + digit), hyphen or
             underscore suffixes and bare four/five tokens;
* legacy   - retired module and product names;
* history  - repair-chronicle markers.

Allowed spellings (vLLM, V100, VR200, DeepSeek-V2/V4, Llama-3.1, Qwen3.6,
HATRPEventV3 and the mandated portal asset names) never trigger a rule. In a
``guide-spec.json`` only the pinned HAT RP package directory inside
``code_refs[].path`` is exempt from the legacy family, because Veridraft must read
that path verbatim; every exemption is counted in the report.

Usage::

    past_version_gate.py [--self-test] [--repo DIR] [--json] [PATH ...]
"""
import sys

sys.dont_write_bytecode = True

import argparse
from html import unescape
import json
from pathlib import Path
import re
import subprocess

V = "v"
FOUR_FIVE = "[45]"
RP_PACKAGE = "hat" + "os"

# Allowed spellings are masked before any rule runs.
ALLOW = [
    re.compile(r"(?i)\bdeep" + r"seek[\x2d ]" + V + r"[0-9]+(?:\x2e[0-9]+)?"),
    re.compile(r"(?i)\bdocs\x2d" + V + r"5\x2e(?:css|js)\b"),
    re.compile(r"(?i)\bcanonical\x2d" + V + r"5\x2dbundle\x2ejson\b"),
    re.compile(r"(?i)\bdocs_portal_" + V + r"5\b"),
]

RULES = [
    ("version/dotted", re.compile(r"(?i)(?<![A-Za-z0-9])" + V + FOUR_FIVE + r"\x2e[0-9]")),
    ("version/compact", re.compile(r"(?i)(?<![A-Za-z0-9])" + V + FOUR_FIVE + r"[0-9](?![0-9.])(?!\s+[HMLCSQTAZ][0-9\x2d])")),
    ("version/suffix", re.compile(r"(?i)[\x2d_]" + V + FOUR_FIVE + r"(?![A-Za-z0-9])")),
    ("version/bare", re.compile(r"(?i)(?<![A-Za-z0-9/._\x2d])" + V + FOUR_FIVE + r"(?![A-Za-z0-9/._\x2d])")),
    ("legacy/rp-package", re.compile(r"(?i)\b" + RP_PACKAGE + r"\b")),
    ("legacy/mock-engine", re.compile(r"(?i)hat[\x2d_ ]?vllm[\x2d_ ]?m" + "ock")),
    ("legacy/trace-module", re.compile(r"(?i)\bhat" + "race" + r"\b")),
    ("legacy/product-line", re.compile(r"(?i)\bs" + "aw" + r"\b")),
    ("history/repair-figure", re.compile(r"(?<![0-9.])9" + "22" + r"\x2e1" + r"0(?![0-9])")),
    ("history/repair-before-after", re.compile("수리" + r"\s*" + "전후")),
    ("history/post-incident", re.compile(r"(?i)post[\s_\x2d]?m" + "ortem")),
]

TEXT_SUFFIXES = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".svg", ".md", ".txt", ".py", ".xml",
                 ".likec4", ".ts", ".yaml", ".yml", ".tex", ".csv", ".sh"}


def mask(text):
    for pattern in ALLOW:
        text = pattern.sub(lambda m: " " * len(m.group()), text)
    return text


def scan_text(text, where="<text>"):
    """Return a list of violations in ``text`` (raw, HTML-unescaped and JSON-decoded)."""
    found = []
    variants = [text]
    unescaped = unescape(text)
    if unescaped != text:
        variants.append(unescaped)
    seen = set()
    for variant in variants:
        masked = mask(variant)
        for rule, pattern in RULES:
            for match in pattern.finditer(masked):
                start = max(0, match.start() - 24)
                excerpt = variant[start:match.end() + 24].replace("\n", " ")
                key = (rule, match.start(), variant is text)
                if key in seen:
                    continue
                seen.add(key)
                found.append({"where": where, "rule": rule, "excerpt": excerpt})
    return found


def json_strings(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield f"{path}/{key}#key", str(key)
            yield from json_strings(item, f"{path}/{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from json_strings(item, f"{path}/{i}")
    elif isinstance(value, str):
        yield path, value


def scan_json_document(data, where, spec_mode=False):
    """Scan every key and string; in spec mode exempt only the pinned RP package directory."""
    found, exempted = [], 0
    locators = set()
    if spec_mode and isinstance(data, dict):
        for i, ref in enumerate(data.get("code_refs", []) or []):
            if (isinstance(ref, dict) and str(ref.get("repo", "")).rstrip("/").endswith("hat-rp")
                    and str(ref.get("path", "")).startswith(RP_PACKAGE + "/")):
                locators.add(f"/code_refs/{i}/path")
    for path, value in json_strings(data):
        hits = scan_text(value, f"{where}:{path}")
        if path in locators:
            kept = [h for h in hits if h["rule"] != "legacy/rp-package"]
            exempted += len(hits) - len(kept)
            hits = kept
        found.extend(hits)
    return found, exempted


def scan_file(path, display=None, spec_mode=None):
    """Scan the display name (relative path) and, for text files, the content."""
    path = Path(path)
    display = display or path.name
    data = path.read_bytes()
    found = scan_text(display, f"{display}#name")
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return found, 0, False
    text = data.decode("utf-8-sig", errors="replace")
    exempted = 0
    if path.suffix.lower() == ".json":
        try:
            document = json.loads(text)
        except ValueError:
            document = None
        if document is not None:
            is_spec = spec_mode if spec_mode is not None else path.name == "guide-spec.json"
            hits, exempted = scan_json_document(document, display, spec_mode=is_spec)
            found.extend(hits)
            if not is_spec:
                found.extend(scan_text(text, display))
            return found, exempted, True
    found.extend(scan_text(text, display))
    return found, exempted, True


def iter_paths(targets):
    """Yield (path, display) pairs; display names are relative to the scanned directory."""
    for target in targets:
        target = Path(target)
        if target.is_dir():
            for path in sorted(target.rglob("*")):
                if path.is_file() and ".git" not in path.relative_to(target).parts:
                    yield path, path.relative_to(target).as_posix()
        elif target.is_file():
            yield target, target.name
        else:
            raise FileNotFoundError(str(target))


def repo_files(repo):
    out = subprocess.check_output(["git", "-C", str(repo), "--no-optional-locks", "ls-files", "-co",
                                   "--exclude-standard", "-z"])
    for name in out.decode().split("\0"):
        if name:
            yield Path(repo) / name, name


def scan(paths):
    report = {"scanned_files": 0, "text_files": 0, "violations": [], "exempted_locators": 0}
    for path, display in paths:
        found, exempted, textual = scan_file(path, display)
        report["scanned_files"] += 1
        report["text_files"] += int(textual)
        report["violations"].extend(found)
        report["exempted_locators"] += exempted
    report["violation_count"] = len(report["violations"])
    return report


def self_test():
    """Positive spellings must pass; past versions, retired names and chronicles must fail."""
    hyphen, dot = "\x2d", "\x2e"
    allowed = [
        "vLLM serves the model on a PrivateUse1 device",
        "V100 and VR200 HBM4 NVL72 are hardware names",
        "DeepSeek" + hyphen + V.upper() + "2" + hyphen + "Lite and DeepSeek" + hyphen + V.upper() + "4" + hyphen + "Pro",
        "deepseek" + hyphen + V + "4" + hyphen + "pro" + hyphen + "6hw" + hyphen + "power" + hyphen + "pareto",
        "Llama" + hyphen + "3" + dot + "1" + hyphen + "8B and Qwen3" + dot + "6" + hyphen + "35B" + hyphen + "A3B",
        "HATRPEvent" + "V3 and HATRPEventLedger" + "V3",
        "../assets/" + V + "5/docs" + hyphen + V + "5" + dot + "css and docs" + hyphen + V + "5" + dot + "js",
        "data/canonical" + hyphen + V + "5" + hyphen + "bundle" + dot + "json",
        "assets/" + V + "5/explorer" + hyphen + "data" + dot + "js",
        "latency 9" + "22" + dot + "1034 ms is an ordinary number",
        "HAT RP keeps the address-space ledger",
        "PCIe Gen4 x16 at 31.5 GB/s",
    ]
    forbidden = {
        "version/dotted": ["engine " + V + "4" + dot + "3 twin", "HAT " + V.upper() + "5" + dot + "0 release",
                           "Stage B " + V + "5" + dot + "3 column"],
        "version/compact": ["key " + V + "53" + "_errors", "power_pareto_" + V + "54", "a100 twin " + V + "43 file"],
        "version/suffix": ["a100" + hyphen + "sxm4" + hyphen + "80gb" + hyphen + "1gpu" + hyphen + V + "5",
                           "case" + hyphen + V + "5__meta", "ledger_" + V + "5 table", "worker_" + V + "4 module"],
        "version/bare": ["the HAT " + V + "5 engine", V.upper() + "4" + " pipeline"],
        "legacy/rp-package": ["the " + RP_PACKAGE + " daemon", "old " + RP_PACKAGE.upper() + " layer"],
        "legacy/mock-engine": ["hat" + hyphen + "vllm" + hyphen + "m" + "ock runner"],
        "legacy/trace-module": ["the hat" + "race tool"],
        "legacy/product-line": ["S" + "AW" + hyphen + "03 product"],
        "history/repair-figure": ["error 9" + "22" + dot + "10% before"],
        "history/repair-before-after": ["수리 " + "전후 비교"],
        "history/post-incident": ["a post" + "mortem note"],
    }
    cases = []
    for text in allowed:
        hits = scan_text(text)
        if hits:
            raise AssertionError(f"allowed spelling rejected: {text!r} -> {hits}")
        cases.append({"expect": "pass", "rule": None})
    for rule, texts in forbidden.items():
        for text in texts:
            hits = {h["rule"] for h in scan_text(text)}
            if rule not in hits:
                raise AssertionError(f"rule {rule} missed: {text!r}")
            cases.append({"expect": "fail", "rule": rule})
    # HTML entities and JSON escapes are decoded before matching.
    encoded = "Stage &#98;" + "&#x3a;" + " " + V + "5&#46;2"
    if not any(h["rule"] == "version/dotted" for h in scan_text(encoded)):
        raise AssertionError("entity-encoded version missed")
    cases.append({"expect": "fail", "rule": "version/dotted(entity)"})
    escaped, _ = scan_json_document(json.loads('{"note": "\\u0076' + '5' + '\\u002e1"}'), "fixture")
    if not escaped:
        raise AssertionError("JSON-escaped version missed")
    cases.append({"expect": "fail", "rule": "version/dotted(json)"})
    # Spec mode exempts exactly the pinned package directory in code_refs[].path.
    spec = {"code_refs": [{"repo": "../hat-rp", "path": RP_PACKAGE + "/extent.py", "symbols": ["Extent"]}],
            "notes": "keeps " + RP_PACKAGE + " out of prose"}
    hits, exempted = scan_json_document(spec, "guide-spec.json", spec_mode=True)
    if exempted != 1 or [h["rule"] for h in hits] != ["legacy/rp-package"]:
        raise AssertionError(f"spec-mode exemption is not exact: {hits} / {exempted}")
    cases.append({"expect": "exempt-locator-only", "rule": "legacy/rp-package"})
    other = {"code_refs": [{"repo": "../hattorch", "path": RP_PACKAGE + "/x.py", "symbols": ["X"]}]}
    hits, exempted = scan_json_document(other, "guide-spec.json", spec_mode=True)
    if exempted or not hits:
        raise AssertionError("exemption leaked to another repository")
    cases.append({"expect": "fail", "rule": "legacy/rp-package(other-repo)"})
    passed = len(cases)
    if passed < 24:
        raise AssertionError(f"self-test too small: {passed}")
    return {"self_test_cases": passed, "allowed": len(allowed),
            "rejected": sum(1 for c in cases if c["expect"] == "fail")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to scan")
    parser.add_argument("--self-test", action="store_true", help="run the rule self-test first")
    parser.add_argument("--repo", type=Path, action="append", default=[],
                        help="scan the tracked and untracked (not ignored) files of a Git repository")
    parser.add_argument("--json", action="store_true", help="print the full report")
    args = parser.parse_args(argv)
    if not (args.self_test or args.paths or args.repo):
        parser.error("nothing to do")
    result = {}
    if args.self_test:
        result["self_test"] = self_test()
    sources = list(iter_paths(args.paths))
    for repo in args.repo:
        sources.extend(repo_files(repo))
    if sources:
        report = scan(sources)
        result.update(report)
        if not args.json:
            result["violations"] = report["violations"][:20]
    print(json.dumps(result, ensure_ascii=False, indent=None if not args.json else 1))
    return 1 if result.get("violation_count") else 0


if __name__ == "__main__":
    sys.exit(main())
