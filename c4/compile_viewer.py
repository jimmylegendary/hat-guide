#!/usr/bin/env python3
"""Compile a `likec4 export json` model into the static HAT Guide C4 viewer.

Input : the layouted model that `likec4 export json` produced from c4/*.likec4
Output: <out>/{index.html, likec4-viewer.css, likec4-viewer.js, likec4-views.json}

The compiler is a gate as much as a converter. It exits non-zero and removes its
output when
  * the exported view set is not exactly the six documented views,
  * any element, relationship, view or step that the viewer shows lacks its Korean twin,
  * a navigateTo target is not one of the six views,
  * the generated files contain a forbidden pattern (external URL, data URI, UUID,
    CDN host, absolute host path, internal address, retired product or version names).

Run through c4/build_likec4.sh; standalone use:
    python3 -B c4/compile_viewer.py --export likec4.json --out docs/assets/likec4 --likec4-version 1.59.0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

EXPECTED_VIEWS = ("system_mirror", "module_contracts", "zero_mod_boot", "l1_flow", "l2_flow", "l3_flow")
IMPLICIT_VIEWS = {"index"}          # LikeC4 always adds a root view; it is not part of the six-view contract
BADGE_TAGS = ("roadmap", "oracle", "witness")

# Korean twins for the specification-level labels (the DSL cannot carry them).
KIND_KO = {
    "actor": "사람",
    "external": "외부 증거",
    "real_layer": "실제 시스템 스택 계층",
    "module": "HAT 모듈",
    "part": "모듈 구성요소",
    "substrate": "PrivateUse1 기판",
    "artifact": "계약 산출물",
    "cost": "유효 비용",
    "gate": "Fail-closed 게이트",
}
REL_KIND = {
    "mirrors": {"en": "Mirror pairing", "ko": "미러 대응"},
    "produces": {"en": "Produces", "ko": "산출"},
    "consumes": {"en": "Consumes", "ko": "소비"},
}


def _p(*parts: str) -> re.Pattern[str]:
    """Build a pattern from fragments so this source never contains the patterns it forbids."""
    return re.compile("".join(parts))


FORBIDDEN = {
    "external url": _p(r"https?", r":/", r"/"),
    "data uri": _p(r"\bda", r"ta:"),
    "css data url": _p(r"url\(\s*['\"]?da", r"ta:"),
    "uuid": re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"),
    "cdn host": _p(r"\bcd", r"n\."),
    "absolute host path": _p(r"/ho", r"me/"),
    "internal address": _p(r"100\.103\.", r"147\.31"),
    "retired rp package name": _p(r"\bha", r"tos\b"),
    "retired mock name": _p(r"hat-vllm-", r"mo", r"ck"),
    "retired trace name": _p(r"\bhat", r"race\b"),
    "retired product word": _p(r"\bs", r"aw\b"),
    "past version 4.x": _p(r"\bv", r"4\.\d"),
    "past version 5.x": _p(r"\bv", r"5\.\d"),
    "past version suffix": _p(r"-v", r"5\b"),
    "past version key": _p(r"\bv", r"5[1-4]\b"),
}

MARK = re.compile(r"^@(ko\.title|ko\.desc|code)\s+(.+?)\s*$")


class Problems:
    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, where: str, what: str) -> None:
        self.items.append(f"{where}: {what}")

    def __bool__(self) -> bool:
        return bool(self.items)


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value.get("txt") or value.get("md") or "").strip()


def split_marked(raw: str):
    """Split a bilingual block into (english text, ko title, ko desc, code anchors)."""
    english, ko_title, ko_desc, code = [], None, None, []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        m = MARK.match(line)
        if not m:
            english.append(line)
        elif m.group(1) == "ko.title":
            ko_title = m.group(2)
        elif m.group(1) == "ko.desc":
            ko_desc = m.group(2)
        else:
            code.append(m.group(2))
    return " ".join(english), ko_title, ko_desc, code


def as_list(value) -> list[str]:
    if value is None:
        return []
    return [str(x) for x in value] if isinstance(value, list) else [str(value)]


def rnd(value: float) -> float:
    return round(float(value), 1)


def compile_model(raw: dict, likec4_version: str, model_sha: str, problems: Problems) -> dict:
    if raw.get("_stage") != "layouted":
        problems.add("export", f"expected a layouted model, got stage {raw.get('_stage')!r}")
    elements, relations, views = raw["elements"], raw["relations"], raw["views"]
    spec = raw["specification"]

    present = set(views) - IMPLICIT_VIEWS
    for vid in EXPECTED_VIEWS:
        if vid not in present:
            problems.add("views", f"missing view {vid!r}")
    for vid in sorted(present - set(EXPECTED_VIEWS)):
        problems.add("views", f"unexpected view {vid!r}; the contract is exactly {list(EXPECTED_VIEWS)}")

    def el_pair(eid: str, field: str, where: str):
        el = elements.get(eid)
        if el is None:
            problems.add(where, f"unknown element {eid!r}")
            return {"en": eid, "ko": eid}
        meta = el.get("metadata") or {}
        if field == "title":
            en, ko = el.get("title"), meta.get("title_ko")
        else:
            en, ko = text_of(el.get("description")), meta.get("description_ko")
        if field == "title" and not en:
            problems.add(where, f"element {eid!r} has no English title")
        if field == "title" and not ko:
            problems.add(where, f"element {eid!r} lacks metadata.title_ko")
        if field == "desc" and en and not ko:
            problems.add(where, f"element {eid!r} lacks metadata.description_ko")
        return {"en": en or "", "ko": ko or ""}

    kinds_out: dict[str, dict] = {}
    used_kinds: set[str] = set()

    def note_kind(kind: str, where: str) -> None:
        if kind in used_kinds:
            return
        used_kinds.add(kind)
        sk = (spec.get("elements") or {}).get(kind)
        if sk is None:
            problems.add(where, f"kind {kind!r} is not declared in specification")
            return
        if kind not in KIND_KO:
            problems.add("compile_viewer.py", f"KIND_KO has no Korean label for kind {kind!r}")
        style = sk.get("style") or {}
        kinds_out[kind] = {
            "notation": {"en": sk.get("notation") or kind, "ko": KIND_KO.get(kind, kind)},
            "shape": style.get("shape", "rectangle"),
            "color": style.get("color", "primary"),
        }

    views_out = []
    for vid in EXPECTED_VIEWS:
        v = views.get(vid)
        if v is None:
            continue
        where = f"view {vid}"
        dynamic = v.get("_type") == "dynamic"
        t_en = v.get("title") or ""
        d_en, ko_t, ko_d, _ = split_marked(text_of(v.get("description")))
        if not t_en:
            problems.add(where, "no English title")
        if not ko_t:
            problems.add(where, "description lacks an @ko.title line")
        if not ko_d:
            problems.add(where, "description lacks an @ko.desc line")

        nodes_out = []
        for n in v["nodes"]:
            eid = n["id"]
            note_kind(n["kind"], f"{where} node {eid}")
            el = elements.get(eid) or {}
            meta = el.get("metadata") or {}
            owner = None
            if "." in eid:
                owner = el_pair(eid.split(".")[0], "title", f"{where} owner of {eid}")
            nav = n.get("navigateTo")
            if nav and nav not in EXPECTED_VIEWS:
                problems.add(where, f"node {eid!r} navigates to {nav!r}, which is not one of the six views")
            if nav == vid:
                problems.add(where, f"node {eid!r} navigates to its own view")
            nodes_out.append({
                "id": eid,
                "x": rnd(n["x"]), "y": rnd(n["y"]), "w": rnd(n["width"]), "h": rnd(n["height"]),
                "shape": n.get("shape", "rectangle"), "color": n.get("color", "primary"), "kind": n["kind"],
                "tags": [tg for tg in (n.get("tags") or [])],
                "navigateTo": nav, "parent": n.get("parent"), "children": n.get("children") or [],
                "level": n.get("level", 0),
                "title": el_pair(eid, "title", where), "desc": el_pair(eid, "desc", where),
                "tech": el.get("technology") or "",
                "owner": owner, "repo": meta.get("repo") or "", "code": as_list(meta.get("code")),
            })

        steps_out, edge_step = [], {}
        if dynamic:
            order: list[str] = []
            for item in v.get("flow") or []:
                if isinstance(item, str):
                    order.append(item)
                else:
                    order.extend(x for x in item.get("flow", []) if isinstance(x, str))
            for i, eid in enumerate(order, 1):
                edge_step[eid] = i

        edges_out = []
        for e in v["edges"]:
            ewhere = f"{where} edge {e['id']}"
            label_en = e.get("label") or ""
            label = {"en": label_en, "ko": ""}
            e_desc = {"en": "", "ko": ""}
            e_code: list[str] = []
            if dynamic:
                if e["id"] not in edge_step:
                    problems.add(ewhere, "edge is not part of the step flow")
                en_notes, ko_title, ko_desc, e_code = split_marked(text_of(e.get("notes")))
                if en_notes:
                    problems.add(ewhere, "notes must only carry @ko.title / @ko.desc / @code lines")
                if not label_en:
                    problems.add(ewhere, "step has no English title")
                if not ko_title:
                    problems.add(ewhere, "notes lack an @ko.title line")
                if not ko_desc:
                    problems.add(ewhere, "notes lack an @ko.desc line")
                desc_en = text_of(e.get("description"))
                if not desc_en:
                    problems.add(ewhere, "step has no English description")
                label["ko"] = ko_title or ""
                e_desc = {"en": desc_en, "ko": ko_desc or ""}
                steps_out.append({
                    "n": edge_step.get(e["id"], 0), "edge": e["id"],
                    "title": dict(label), "desc": dict(e_desc), "code": e_code,
                })
            elif label_en:
                titles = set()
                for rid in e.get("relations") or []:
                    rel = relations.get(rid) or {}
                    titles.add((rel.get("title") or "", (rel.get("metadata") or {}).get("title_ko") or ""))
                if len(titles) != 1:
                    problems.add(ewhere, f"label {label_en!r} maps to {len(titles)} distinct relationship titles; keep one title per drawn edge")
                else:
                    t_en2, t_ko2 = next(iter(titles))
                    if t_en2 != label_en:
                        problems.add(ewhere, f"edge label {label_en!r} differs from relationship title {t_en2!r}")
                    if not t_ko2:
                        problems.add(ewhere, f"relationship {label_en!r} lacks metadata.title_ko")
                    label["ko"] = t_ko2
            kind = e.get("kind")
            if kind and kind not in REL_KIND:
                problems.add(ewhere, f"relationship kind {kind!r} has no label in REL_KIND")
            lb = e.get("labelBBox")
            edges_out.append({
                "id": e["id"], "source": e["source"], "target": e["target"],
                "points": [[rnd(p[0]), rnd(p[1])] for p in e["points"]],
                "labelBox": {"x": rnd(lb["x"]), "y": rnd(lb["y"]), "w": rnd(lb["width"]), "h": rnd(lb["height"])} if lb else None,
                "line": e.get("line", "dashed"), "head": e.get("head", "normal"), "tail": e.get("tail"),
                "color": e.get("color", "gray"), "kind": kind, "dir": e.get("dir"),
                "label": label, "desc": e_desc, "code": e_code,
            })

        if dynamic:
            steps_out.sort(key=lambda s: s["n"])
            if [s["n"] for s in steps_out] != list(range(1, len(steps_out) + 1)):
                problems.add(where, "step numbers are not contiguous from 1")

        b = v["bounds"]
        views_out.append({
            "id": vid, "type": "dynamic" if dynamic else "static",
            "title": {"en": t_en, "ko": ko_t or ""}, "desc": {"en": d_en, "ko": ko_d or ""},
            "bounds": {"x": rnd(b["x"]), "y": rnd(b["y"]), "width": rnd(b["width"]), "height": rnd(b["height"])},
            "nodes": nodes_out, "edges": edges_out, "steps": steps_out,
        })

    return {
        "schema": 1,
        "generator": f"likec4 {likec4_version} export json + c4/compile_viewer.py",
        "likec4": likec4_version,
        "modelSha256": model_sha,
        "views": views_out,
        "kinds": kinds_out,
        "relKinds": REL_KIND,
    }


def scan(path: Path, text: str, problems: Problems) -> None:
    for name, pat in FORBIDDEN.items():
        m = pat.search(text)
        if m:
            line_no = text.count("\n", 0, m.start()) + 1
            problems.add(f"{path.name}:{line_no}", f"forbidden pattern ({name}): {m.group(0)!r}")


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--export", required=True, help="likec4 export json output")
    ap.add_argument("--out", required=True, help="output directory (docs/assets/likec4)")
    ap.add_argument("--likec4-version", default="unknown")
    ap.add_argument("--viewer-src", default=str(here / "viewer"))
    args = ap.parse_args()

    out = Path(args.out)
    src = Path(args.viewer_src)
    problems = Problems()

    raw = json.loads(Path(args.export).read_text(encoding="utf-8"))
    digest = hashlib.sha256()
    for f in sorted(here.glob("*.likec4")):
        digest.update(f.name.encode()), digest.update(f.read_bytes())
    model = compile_model(raw, args.likec4_version, digest.hexdigest(), problems)

    data_text = json.dumps(model, ensure_ascii=False, indent=1) + "\n"
    css = (src / "likec4-viewer.css").read_text(encoding="utf-8")
    js = (src / "likec4-viewer.js").read_text(encoding="utf-8")
    html = (src / "index.html").read_text(encoding="utf-8")
    asset_hash = hashlib.sha256((data_text + css + js).encode()).hexdigest()[:10]
    html = html.replace("@@ASSET_HASH@@", asset_hash)

    outputs = {
        "index.html": html, "likec4-viewer.css": css,
        "likec4-viewer.js": js, "likec4-views.json": data_text,
    }
    for name, text in outputs.items():
        scan(Path(name), text, problems)
    if "@@" in html:
        problems.add("index.html", "an unreplaced @@ placeholder remains")

    if problems:
        print("compile_viewer: FAILED", file=sys.stderr)
        for line in problems.items:
            print("  - " + line, file=sys.stderr)
        return 2

    out.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (out / name).write_text(text, encoding="utf-8")

    nodes = sum(len(v["nodes"]) for v in model["views"])
    edges = sum(len(v["edges"]) for v in model["views"])
    steps = sum(len(v["steps"]) for v in model["views"])
    print(f"compile_viewer: ok views={len(model['views'])} nodes={nodes} edges={edges} steps={steps} "
          f"assets={asset_hash} out={out.name}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
